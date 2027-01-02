<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useAppStore, PILLARS } from '@/stores/app'
import { useGoalsStore } from '@/stores/goals'
import { useWorkspaceStore } from '@/stores/workspace'
import { extractError } from '@/services/api'
import { celebrate } from '@/utils/celebrate'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'
import Charts from '@/components/Common/Charts.vue'
import GoalFormModal from '@/components/Goals/GoalFormModal.vue'
import AkhandDiya from '@/components/Common/AkhandDiya.vue'
import DinacharyaStrip from '@/components/Dashboard/DinacharyaStrip.vue'
import SankalpLoader from '@/components/Common/SankalpLoader.vue'
import { t } from '@/utils/i18n'

const router = useRouter()
const auth = useAuthStore()
const app = useAppStore()
const goalsStore = useGoalsStore()
const ws = useWorkspaceStore()

const loading = ref(true)
const showCreateModal = ref(false)
const quickNote = ref('')
const quickMood = ref('grateful')
const savingNote = ref(false)
const busyHabitId = ref(null)
const completingMs = ref(false)
const calmFocus = ref((() => {
  try { return localStorage.getItem('sankalp_calm_focus') === 'true' } catch { return false }
})())
function setCalmFocus(val) {
  calmFocus.value = Boolean(val)
  try { localStorage.setItem('sankalp_calm_focus', calmFocus.value ? 'true' : 'false') } catch { /* ignore */ }
}

const MOODS = [
  { key: 'grateful', label: 'Grateful' },
  { key: 'determined', label: 'Focused' },
  { key: 'calm', label: 'Calm' },
  { key: 'reflective', label: 'Reflective' }
]

const greeting = computed(() => {
  const hr = new Date().getHours()
  if (hr < 12) return t('greeting_morning')
  if (hr < 17) return t('greeting_afternoon')
  return t('greeting_evening')
})

const DINACHARYA_SLOTS = ['Morning', 'Afternoon', 'Evening', 'Night']

const currentSlot = computed(() => {
  const hr = new Date().getHours()
  if (hr < 12) return 'Morning'
  if (hr < 17) return 'Afternoon'
  if (hr < 21) return 'Evening'
  return 'Night'
})

const dinacharyaBlocks = computed(() =>
  DINACHARYA_SLOTS.map((slot) => ({
    slot,
    isNow: slot === currentSlot.value,
    items: ws.habits.filter((h) => (h.timeOfDay || 'Morning') === slot)
  }))
)

const kshamaHabit = computed(() =>
  ws.habits.find(
    (h) =>
      (h.completedDates?.length || 0) >= 2 &&
      Number(h.streak || 0) === 0 &&
      !h.weekStatus?.[todayIso.value]
  ) || null
)

const movingHabitId = ref(null)
async function moveHabitSlot(habit, dir) {
  if (movingHabitId.value !== null) return
  movingHabitId.value = habit.id
  const idx = DINACHARYA_SLOTS.indexOf(habit.timeOfDay || 'Morning')
  const nextIdx = (idx + dir + DINACHARYA_SLOTS.length) % DINACHARYA_SLOTS.length
  const nextSlot = DINACHARYA_SLOTS[nextIdx]
  try {
    await ws.updateHabit(habit.id, { timeOfDay: nextSlot })
    app.toast(`Moved “${habit.title}” to ${nextSlot}`, 'info')
  } catch (err) {
    app.toast(extractError(err, 'Could not move ritual.'), 'error')
  } finally {
    movingHabitId.value = null
  }
}

const todayIso = computed(() => ws.today || ws.days[ws.days.length - 1] || new Date().toISOString().slice(0, 10))
const summary = computed(() => goalsStore.analytics?.summary || {})
const tapasya = computed(() => goalsStore.analytics?.tapasya || null)
const pulse = computed(() => goalsStore.analytics?.dailyPulse || {})
const delta = computed(() => goalsStore.analytics?.momentumDelta || {})
const focusStats = computed(() => goalsStore.analytics?.focusStats || {})
const nextMilestone = computed(() => goalsStore.analytics?.nextMilestone || null)
const nextBadge = computed(() => goalsStore.analytics?.nextBadge || null)
const insights = computed(() => goalsStore.analytics?.insights || [])

const onboardingDismissed = ref(
  typeof localStorage !== 'undefined' && localStorage.getItem('sankalp_onboarding_done') === '1'
)
const onboardingSteps = computed(() => [
  {
    id: 'goal',
    label: 'Pledge your first Sankalp',
    hint: 'Create a goal or adopt a curated Blueprint',
    done: (summary.value.totalGoals || 0) >= 1,
    action: () => (showCreateModal.value = true),
    cta: 'New Sankalp'
  },
  {
    id: 'habit',
    label: 'Add a Daily Sadhana ritual',
    hint: 'Small daily actions compound into mastery',
    done: (summary.value.habitsCount || 0) >= 1,
    action: () => router.push('/app/sadhana'),
    cta: 'Add Ritual'
  },
  {
    id: 'focus',
    label: 'Complete 1 Dhyana Focus block',
    hint: 'Even a 5m Breath session earns +15 XP',
    done: (summary.value.focusSessionsCount || 0) >= 1,
    action: () => startFocusOn({ minutes: 5 }),
    cta: 'Try 5m Focus'
  }
])
const showOnboarding = computed(
  () => !onboardingDismissed.value && onboardingSteps.value.some((s) => !s.done)
)
function dismissOnboarding() {
  onboardingDismissed.value = true
  try {
    localStorage.setItem('sankalp_onboarding_done', '1')
  } catch {
    // ignore storage errors
  }
}

function openAppPreview() {
  window.dispatchEvent(new CustomEvent('sankalp:open-tour'))
}

const ringCircumference = 2 * Math.PI * 26
const pulseRingOffset = computed(() => {
  const pct = pulse.value.todayPct || 0
  return ringCircumference * (1 - Math.min(100, Math.max(0, pct)) / 100)
})

const showAdminCacheBadge = computed(() => auth.isAdmin && Boolean(goalsStore.analytics?.cached))
const cacheLabel = computed(() =>
  app.health?.services?.redis === 'connected' ? 'Redis Cached' : 'Cached'
)

const pillarChartItems = computed(() => {
  const colors = {
    dharma: 'var(--pillar-dharma)',
    artha: 'var(--pillar-artha)',
    kama: 'var(--pillar-kama)',
    moksha: 'var(--pillar-moksha)'
  }
  const ps = goalsStore.analytics?.pillarStats || {}
  return PILLARS.map((p) => ({
    ...p,
    color: colors[p.key],
    count: ps[p.key]?.count || 0,
    avgProgress: ps[p.key]?.avgProgress || 0
  }))
})

const momentumItems = computed(() =>
  (goalsStore.analytics?.weeklyMomentum || []).map((d) => ({
    date: d.date,
    label: d.label,
    value: d.completed,
    total: Math.max(1, d.total)
  }))
)

async function load() {
  loading.value = true
  try {
    await Promise.all([
      goalsStore.fetchAnalytics(),
      ws.fetchHabits(),
      app.quotes.length ? Promise.resolve() : app.fetchQuotes()
    ])
  } catch (err) {
    app.toast(extractError(err, 'Could not load dashboard metrics.'), 'error')
  } finally {
    loading.value = false
  }
}

function isAtRisk(habit) {
  return (habit.streak || 0) >= 2 && !habit.weekStatus?.[todayIso.value]
}

async function toggleTodayHabit(habit) {
  if (busyHabitId.value === habit.id) return
  busyHabitId.value = habit.id
  const wasChecked = Boolean(habit.weekStatus?.[todayIso.value])
  try {
    const res = await ws.toggleHabit(habit.id, todayIso.value)
    if (res?.queued) {
      app.toast('Saved offline — will sync automatically when online.', 'info')
      return
    }
    await goalsStore.fetchAnalytics()
    if (!wasChecked) {
      if (pulse.value.allDoneToday) {
        celebrate({ xp: 10, label: 'Purna Sadhana! All rituals done 🔥', tone: 'complete', intense: true })
      } else if (habit.goalTitle) {
        celebrate({ xp: 10, label: `→ ${habit.goalTitle}`, tone: 'tick' })
      } else {
        celebrate({ xp: 10, label: habit.title, tone: 'tick' })
      }
    }
  } catch (err) {
    app.toast(extractError(err, 'Could not update habit.'), 'error')
  } finally {
    busyHabitId.value = null
  }
}

async function completeFocusMilestone() {
  const nm = nextMilestone.value
  if (!nm || completingMs.value) return
  completingMs.value = true
  try {
    const goal = await goalsStore.toggleMilestone(nm.goalId, nm.milestoneId, { completed: true })
    if (goal?.status === 'completed' || nm.remainingCount === 1) {
      celebrate({ xp: 100, label: 'Sankalp Siddha! Goal Completed', tone: 'complete', intense: true })
    } else {
      celebrate({ xp: 25, label: 'Milestone Completed', tone: 'milestone' })
    }
    await goalsStore.fetchAnalytics()
  } catch (err) {
    app.toast(extractError(err, 'Could not complete milestone.'), 'error')
  } finally {
    completingMs.value = false
  }
}

function startFocusOn(detail) {
  window.dispatchEvent(new CustomEvent('sankalp:open-focus', { detail }))
}

async function saveQuickJournal() {
  const text = quickNote.value.trim()
  if (!text || savingNote.value) return
  savingNote.value = true
  try {
    await ws.createEntry({
      title: text.slice(0, 72),
      entryDate: todayIso.value,
      mood: quickMood.value,
      gratitude: text
    })
    quickNote.value = ''
    celebrate({ xp: 20, label: 'Swadhyaya Logged', tone: 'milestone' })
    app.toast('Reflection saved to Swadhyaya journal.', 'success')
    await goalsStore.fetchAnalytics()
  } catch (err) {
    app.toast(extractError(err, 'Could not save reflection.'), 'error')
  } finally {
    savingNote.value = false
  }
}

async function handleCreate(payload, done) {
  try {
    await goalsStore.createGoal(payload)
    showCreateModal.value = false
    celebrate({ xp: 15, label: 'New Sankalp Pledged', tone: 'tick' })
    app.toast('New Sankalp pledged!', 'success')
    await goalsStore.fetchAnalytics()
  } catch (err) {
    app.toast(extractError(err, 'Could not create goal.'), 'error')
  } finally {
    done()
  }
}

onMounted(load)
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1>{{ greeting }}, {{ auth.user?.name?.split(' ')[0] }}</h1>
        <p>{{ auth.user?.motto || 'Tend your Sankalp with quiet, steady effort today.' }}</p>
      </div>
      <div class="dash-head-actions">
        <button
          id="dashboard-calm-focus-toggle"
          type="button"
          role="switch"
          :aria-checked="calmFocus"
          class="calm-pill"
          :class="{ active: calmFocus }"
          title="Hide charts and extra metrics so you only see your Diya, today's rituals, next step, and reflection."
          @click="setCalmFocus(!calmFocus)"
        >
          <span class="calm-pill-dot" aria-hidden="true"></span>
          <span>Calm Focus</span>
        </button>
        <button class="btn btn-outline" @click="startFocusOn({ minutes: 25 })">
          <HeritageIcon name="clock" :size="16" /> Focus 25m
        </button>
        <button class="btn btn-primary" @click="showCreateModal = true">
          <HeritageIcon name="plus" :size="16" /> {{ t('btn_new_sankalp') }}
        </button>
      </div>
    </div>

    <SankalpLoader
      v-if="loading"
      variant="dashboard"
      title="Gathering today’s rituals…"
    />

    <template v-else>
      <!-- Tapasya Rank & Daily Pulse Bar -->
      <section v-if="tapasya" class="tapasya-bar manuscript-panel" :class="{ 'has-next-badge': Boolean(nextBadge) }">
        <div class="tap-left">
          <div class="pulse-ring-wrap">
            <svg viewBox="0 0 64 64" class="pulse-ring">
              <circle cx="32" cy="32" r="26" class="pulse-track" />
              <circle
                cx="32"
                cy="32"
                r="26"
                class="pulse-fill"
                :class="{ done: pulse.allDoneToday }"
                :stroke-dasharray="ringCircumference"
                :stroke-dashoffset="pulseRingOffset"
              />
            </svg>
            <span class="pulse-val">{{ pulse.todayPct || 0 }}%</span>
          </div>
          <div>
            <div class="tap-badges">
              <span class="badge badge-gold">Lv {{ tapasya.level }} · {{ tapasya.title }}</span>
              <span v-if="pulse.allDoneToday" class="badge badge-success">Purna Sadhana ✓</span>
              <span v-else-if="pulse.atRiskCount > 0" class="badge badge-high">
                {{ pulse.atRiskCount }} streak{{ pulse.atRiskCount === 1 ? '' : 's' }} at risk
              </span>
              <span v-if="delta.deltaPct > 0" class="badge badge-artha" style="text-transform: none">
                ↑ +{{ delta.deltaPct }}% vs last week
              </span>
            </div>
            <div class="tap-xp-row">
              <strong>{{ tapasya.xp }} XP</strong>
              <span v-if="tapasya.nextTitle">
                · {{ tapasya.xpToNext }} XP to <strong>{{ tapasya.nextTitle }}</strong>
              </span>
              <span v-else> · Highest rank attained</span>
              <span v-if="delta.perfectDaysLast30 > 0" class="tap-meta">
                · {{ delta.perfectDaysLast30 }} perfect day{{ delta.perfectDaysLast30 === 1 ? '' : 's' }} (30d)
              </span>
              <span v-if="focusStats.totalMinutes > 0" class="tap-meta">
                · {{ focusStats.totalMinutes }}m focused
              </span>
            </div>
            <div class="progress-track tap-track">
              <div class="progress-fill" :class="{ done: !tapasya.nextTitle }" :style="{ width: tapasya.progressPct + '%' }"></div>
            </div>
          </div>
        </div>
        <AkhandDiya :pct="pulse.todayPct || 0" />
        <div v-if="nextBadge" class="tap-next-badge">
          <div class="tnb-top">
            <HeritageIcon name="award" :size="14" />
            <span>Next Badge: <strong>{{ nextBadge.title }}</strong></span>
          </div>
          <div class="progress-track" style="height: 6px; margin-top: 6px">
            <div class="progress-fill" :style="{ width: nextBadge.progressPct + '%' }"></div>
          </div>
          <div class="tnb-sub">{{ nextBadge.current }}/{{ nextBadge.target }} · {{ nextBadge.remaining }} more to unlock</div>
        </div>
      </section>

      <!-- First-Run Day-1 Onboarding Checklist -->
      <section v-if="showOnboarding" class="surface-card card-pad onb-card">
        <div class="card-head" style="margin-bottom: 12px">
          <div>
            <h3>Prarambh — Start in 60 Seconds</h3>
            <p class="head-sub">Complete these 3 small steps to unlock your full daily rhythm.</p>
          </div>
          <div style="display: flex; gap: 6px; flex-wrap: wrap">
            <button type="button" class="btn btn-peacock btn-sm" @click="openAppPreview">
              <HeritageIcon name="sparkles" :size="13" /> App Preview
            </button>
            <button type="button" class="btn btn-ghost btn-sm" @click="dismissOnboarding">Dismiss</button>
          </div>
        </div>
        <div class="onb-grid">
          <div v-for="step in onboardingSteps" :key="step.id" class="onb-step" :class="{ done: step.done }">
            <div class="onb-step-head">
              <span class="ti-check" :class="{ checked: step.done }">
                <HeritageIcon v-if="step.done" name="check" :size="13" />
              </span>
              <strong>{{ step.label }}</strong>
            </div>
            <span class="onb-hint">{{ step.hint }}</span>
            <div class="onb-step-foot">
              <button v-if="!step.done" type="button" class="btn btn-outline btn-sm" @click="step.action()">
                {{ step.cta }}
              </button>
              <span v-else class="badge badge-success">Done ✓</span>
            </div>
          </div>
        </div>
      </section>

      <!-- Actionable Daily Cockpit -->
      <div class="cockpit-grid">
        <!-- Left: Today's Sadhana Interactive Checklist -->
        <section class="surface-card card-pad">
          <div class="card-head">
            <div>
              <h3>Today’s Sadhana Rituals</h3>
              <p class="head-sub">{{ pulse.doneToday || 0 }} of {{ pulse.totalHabits || 0 }} completed today</p>
            </div>
            <router-link to="/app/sadhana" class="card-link">7-Day View →</router-link>
          </div>

          <div v-if="!ws.habits.length" class="dash-empty">
            No daily rituals yet.
            <router-link to="/app/sadhana" class="card-link">Add your first Sadhana →</router-link>
          </div>
          <div v-else class="today-list">
            <button
              v-for="h in ws.habits"
              :key="h.id"
              type="button"
              class="today-item"
              :class="{ done: h.weekStatus?.[todayIso], risk: isAtRisk(h), pending: ws.isPendingSync(h.id, todayIso) }"
              :disabled="busyHabitId === h.id"
              @click="toggleTodayHabit(h)"
            >
              <span class="ti-check" :class="{ checked: h.weekStatus?.[todayIso] }">
                <HeritageIcon v-if="h.weekStatus?.[todayIso]" name="check" :size="13" />
              </span>
              <span class="ti-main">
                <strong>{{ h.title }}</strong>
                <span class="ti-meta">
                  {{ h.timeOfDay }}
                  <span v-if="h.goalTitle"> · → {{ h.goalTitle }}</span>
                  <span v-if="ws.isPendingSync(h.id, todayIso)" class="risk-text"> · Pending sync</span>
                  <span v-else-if="isAtRisk(h)" class="risk-text"> · Protect {{ h.streak }}d flame!</span>
                </span>
              </span>
              <span class="badge" :class="h.weekStatus?.[todayIso] ? 'badge-success' : 'badge-gold'">
                🔥 {{ h.streak }}d
              </span>
            </button>
          </div>
        </section>

        <!-- Right: Focus of the Day (Zeigarnik) + 60-Second Swadhyaya -->
        <div class="cockpit-right">
          <section class="surface-card card-pad">
            <div class="card-head" style="margin-bottom: 10px">
              <h3>Focus of the Day</h3>
              <span v-if="nextMilestone" class="badge" :class="`badge-${nextMilestone.pillar}`">{{ nextMilestone.pillar }}</span>
            </div>
            <template v-if="nextMilestone">
              <div class="focus-goal-title">{{ nextMilestone.goalTitle }}</div>
              <div class="focus-ms-row">
                <span class="focus-ms-label">Next step:</span>
                <strong>{{ nextMilestone.milestoneTitle }}</strong>
              </div>
              <div class="progress-track" style="height: 7px; margin: 10px 0">
                <div class="progress-fill" :style="{ width: nextMilestone.progress + '%' }"></div>
              </div>
              <div class="focus-foot">
                <span class="head-sub">
                  {{ nextMilestone.progress }}% · {{ nextMilestone.remainingCount }} step{{ nextMilestone.remainingCount === 1 ? '' : 's' }} left
                </span>
                <div style="display: flex; gap: 8px; flex-wrap: wrap">
                  <button
                    type="button"
                    class="btn btn-outline btn-sm"
                    @click="startFocusOn({ goalId: nextMilestone.goalId, minutes: 25 })"
                  >
                    <HeritageIcon name="clock" :size="13" /> Focus
                  </button>
                  <button
                    type="button"
                    class="btn btn-primary btn-sm"
                    :disabled="completingMs"
                    @click="completeFocusMilestone"
                  >
                    <HeritageIcon name="check" :size="13" /> Complete (+25 XP)
                  </button>
                </div>
              </div>
            </template>
            <div v-else class="dash-empty" style="padding: 8px 0">
              All milestones complete! Start a new Sankalp or explore Blueprints.
            </div>
          </section>

          <section class="surface-card card-pad">
            <div class="card-head" style="margin-bottom: 10px">
              <h3>60-Second Swadhyaya</h3>
              <span v-if="pulse.journaledToday" class="badge badge-success">Logged today ✓</span>
              <span v-else class="badge badge-gold">+20 XP</span>
            </div>
            <div v-if="pulse.journaledToday" class="journal-done-row">
              <span>Today’s reflection is recorded. Your mind is clearer for tomorrow.</span>
              <router-link to="/app/journal" class="card-link">Open Journal →</router-link>
            </div>
            <form v-else @submit.prevent="saveQuickJournal" class="micro-journal">
              <div class="mood-chips">
                <button
                  v-for="m in MOODS"
                  :key="m.key"
                  type="button"
                  class="mood-chip"
                  :class="{ active: quickMood === m.key }"
                  @click="quickMood = m.key"
                >
                  {{ m.label }}
                </button>
              </div>
              <div class="mj-row">
                <textarea
                  v-model="quickNote"
                  class="textarea mj-textarea"
                  rows="2"
                  placeholder="One win or gratitude from today..."
                  aria-label="Quick reflection note"
                  @keydown.ctrl.enter.prevent="saveQuickJournal"
                  @keydown.meta.enter.prevent="saveQuickJournal"
                ></textarea>
                <div class="mj-foot">
                  <span class="mj-hint">Cmd/Ctrl + Enter to save</span>
                  <button type="submit" class="btn btn-peacock btn-sm" :disabled="!quickNote.trim() || savingNote">
                    {{ savingNote ? 'Saving…' : 'Save Reflection' }}
                  </button>
                </div>
              </div>
            </form>
          </section>
        </div>
      </div>

      <!-- Kshama — Gentle Comeback (zero shame) -->
      <section
        v-if="kshamaHabit"
        class="surface-card card-pad kshama-banner"
      >
        <div class="kshama-copy">
          <span class="badge badge-gold">Kshama · Gentle Comeback</span>
          <h3>Welcome back to “{{ kshamaHabit.title }}”</h3>
          <p class="head-sub">
            {{ kshamaHabit.microVersion || 'Just 2 minutes today keeps the flame warm — resting never erases past effort.' }}
          </p>
        </div>
        <button
          type="button"
          class="btn btn-primary btn-sm kshama-cta"
          :disabled="busyHabitId === kshamaHabit.id"
          @click="toggleTodayHabit(kshamaHabit)"
        >
          Complete 2m Floor Today
        </button>
      </section>

      <template v-if="!calmFocus">
      <!-- Daily Dinacharya Time-Block Flow -->
      <DinacharyaStrip
        v-if="ws.habits.length"
        :blocks="dinacharyaBlocks"
        :today-iso="todayIso"
        :moving-habit-id="movingHabitId"
        @move="moveHabitSlot"
      />

      <!-- Smart Drishti Insights -->
      <section v-if="insights.length" class="insights-row">
        <div
          v-for="(ins, idx) in insights"
          :key="idx"
          class="surface-card insight-card"
          :class="`ins-${ins.kind}`"
        >
          <div class="ins-body">
            <strong>{{ ins.title }}</strong>
            <p>{{ ins.body }}</p>
          </div>
          <button type="button" class="btn btn-outline btn-sm" @click="router.push(ins.actionRoute)">
            {{ ins.actionLabel }}
          </button>
        </div>
      </section>

      <!-- Daily Subhashita Banner -->
      <section v-if="app.currentQuote" class="manuscript-panel dash-quote" style="margin-top: 20px">
        <div class="dq-body">
          <span class="badge badge-gold" style="align-self: flex-start">Daily Subhashita</span>
          <p class="dq-sk sanskrit">{{ app.currentQuote.sanskrit }}</p>
          <p class="dq-en editorial-serif">“{{ app.currentQuote.meaning }}”</p>
          <span class="dq-src">— {{ app.currentQuote.source }}</span>
        </div>
        <button class="btn btn-outline btn-sm" @click="app.nextQuote()">
          <HeritageIcon name="refresh" :size="14" /> Next Verse
        </button>
      </section>

      <!-- KPI Row -->
      <div class="kpi-grid" style="margin-top: 20px">
        <div class="surface-card kpi-card">
          <div>
            <div class="kpi-label">Active Sankalps</div>
            <div class="kpi-value">{{ (summary.activeGoals || 0) + (summary.inProgressGoals || 0) }}</div>
            <div class="kpi-sub">{{ summary.totalGoals || 0 }} total pledges</div>
          </div>
          <div class="kpi-icon badge-dharma"><HeritageIcon name="target" :size="20" /></div>
        </div>
        <div class="surface-card kpi-card">
          <div>
            <div class="kpi-label">Completed (Siddha)</div>
            <div class="kpi-value">{{ summary.completedGoals || 0 }}</div>
            <div class="kpi-sub">{{ summary.completedMilestones || 0 }}/{{ summary.totalMilestones || 0 }} milestones</div>
          </div>
          <div class="kpi-icon badge-success"><HeritageIcon name="check" :size="20" /></div>
        </div>
        <div class="surface-card kpi-card">
          <div>
            <div class="kpi-label">Avg Completion</div>
            <div class="kpi-value">{{ summary.avgProgress || 0 }}%</div>
            <div class="kpi-sub">{{ summary.overdueGoals || 0 }} needing review</div>
          </div>
          <div class="kpi-icon badge-artha"><HeritageIcon name="chart" :size="20" /></div>
        </div>
        <div class="surface-card kpi-card">
          <div>
            <div class="kpi-label">Best Sadhana Streak</div>
            <div class="kpi-value">{{ summary.bestStreak || 0 }}d</div>
            <div class="kpi-sub">{{ summary.journalCount || 0 }} reflections</div>
          </div>
          <div class="kpi-icon badge-kama"><HeritageIcon name="flame" :size="20" /></div>
        </div>
      </div>

      <!-- Charts Grid -->
      <div class="dash-grid">
        <div class="surface-card card-pad">
          <div class="card-head">
            <h3>Purushartha Balance</h3>
            <router-link to="/app/goals" class="card-link">View All →</router-link>
          </div>
          <Charts type="pillars" :items="pillarChartItems" />
        </div>

        <div class="surface-card card-pad">
          <div class="card-head">
            <h3>7-Day Sadhana Momentum</h3>
            <router-link to="/app/sadhana" class="card-link">Open Tracker →</router-link>
          </div>
          <Charts type="bars" :items="momentumItems" />
        </div>
      </div>

      <!-- Bottom Grid: Focus Deadlines & Quick Actions -->
      <div class="dash-grid" style="margin-top: 20px">
        <div class="surface-card card-pad">
          <div class="card-head">
            <h3>Upcoming Milestones &amp; Deadlines</h3>
            <router-link to="/app/goals" class="card-link">Manage →</router-link>
          </div>
          <div v-if="!(goalsStore.analytics?.upcomingDeadlines?.length)" class="dash-empty">
            No upcoming deadlines. Add a target date to stay focused.
          </div>
          <div v-else class="deadline-list">
            <div
              v-for="g in goalsStore.analytics.upcomingDeadlines"
              :key="g.id"
              class="deadline-row"
              @click="router.push({ path: '/app/goals', query: { goal: g.id } })"
            >
              <div style="min-width: 0; flex: 1">
                <div style="display: flex; align-items: center; gap: 7px; margin-bottom: 4px">
                  <span class="badge" :class="`badge-${g.pillar}`">{{ g.pillar }}</span>
                  <span v-if="g.isOverdue" class="badge badge-high">Overdue</span>
                </div>
                <strong class="dl-title">{{ g.title }}</strong>
                <div class="progress-track" style="margin-top: 6px; height: 6px">
                  <div class="progress-fill" :style="{ width: g.progress + '%' }"></div>
                </div>
              </div>
              <div class="dl-right">
                <strong>{{ g.progress }}%</strong>
                <span>{{ g.targetDate }}</span>
              </div>
            </div>
          </div>
        </div>

        <div class="surface-card card-pad">
          <div class="card-head">
            <h3>Quick Rituals</h3>
            <span class="badge badge-gold" v-if="showAdminCacheBadge">{{ cacheLabel }}</span>
          </div>
          <div class="quick-grid">
            <button class="quick-tile" @click="showCreateModal = true">
              <HeritageIcon name="plus" :size="20" />
              <strong>New Sankalp</strong>
              <span>Create a goal with milestones</span>
            </button>
            <button class="quick-tile" @click="router.push({ path: '/app/goals', query: { decompose: '1' } })">
              <HeritageIcon name="sparkles" :size="20" />
              <strong>Smart Plan</strong>
              <span>Turn a goal into 5 steps + habits</span>
            </button>
            <button class="quick-tile" @click="startFocusOn({ minutes: 25 })">
              <HeritageIcon name="clock" :size="20" />
              <strong>Dhyana Timer</strong>
              <span>Start a 25m deep focus block</span>
            </button>
            <button class="quick-tile" @click="router.push('/app/templates')">
              <HeritageIcon name="scroll" :size="20" />
              <strong>Blueprints</strong>
              <span>Adopt curated goal templates</span>
            </button>
            <button class="quick-tile" @click="router.push('/app/analytics')">
              <HeritageIcon name="award" :size="20" />
              <strong>Drishti &amp; Badges</strong>
              <span>Review growth &amp; honors</span>
            </button>
            <button class="quick-tile" @click="router.push('/app/journal')">
              <HeritageIcon name="book" :size="20" />
              <strong>Swadhyaya</strong>
              <span>Write a quiet evening reflection</span>
            </button>
          </div>
        </div>
      </div>
      </template>
    </template>

    <GoalFormModal :open="showCreateModal" @close="showCreateModal = false" @save="handleCreate" />
  </div>
</template>

<style scoped>
.tapasya-bar {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: stretch;
  gap: 16px 20px;
}
.tapasya-bar.has-next-badge {
  grid-template-columns: minmax(0, 1.35fr) auto minmax(220px, 0.78fr);
}
.tap-left {
  display: flex;
  align-items: center;
  gap: 16px;
  min-width: 0;
}
.pulse-ring-wrap {
  position: relative;
  width: 66px;
  height: 66px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
}
.pulse-ring {
  width: 66px;
  height: 66px;
  transform: rotate(-90deg);
}
.pulse-track {
  fill: none;
  stroke: var(--border-strong);
  stroke-width: 6;
}
.pulse-fill {
  fill: none;
  stroke: var(--saffron);
  stroke-width: 6;
  stroke-linecap: round;
  transition: stroke-dashoffset 0.5s ease;
}
.pulse-fill.done {
  stroke: var(--tulsi);
}
.pulse-val {
  position: absolute;
  font-size: 0.78rem;
  font-weight: 800;
  color: var(--text-primary);
  font-variant-numeric: tabular-nums;
}
.tap-badges {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  margin-bottom: 6px;
}
.tap-xp-row {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 2px 5px;
  font-size: 0.84rem;
  line-height: 1.45;
  color: var(--text-secondary);
  font-variant-numeric: tabular-nums;
}
.tap-meta {
  color: var(--text-muted);
  white-space: nowrap;
}
.tap-track {
  height: 8px;
  margin-top: 8px;
  max-width: 420px;
}
.tap-next-badge {
  display: flex;
  flex-direction: column;
  justify-content: center;
  min-width: 0;
  padding: 12px 15px;
  border-radius: 14px;
  border: 1px solid var(--border-strong);
  background: var(--bg-surface);
}
.tnb-top {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 0.79rem;
  color: var(--sindoor);
}
.tnb-top strong {
  color: var(--text-primary);
}
.tnb-sub {
  margin-top: 6px;
  font-size: 0.74rem;
  color: var(--text-muted);
  white-space: nowrap;
}
.dash-head-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.calm-pill {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 8px 13px;
  border-radius: 99px;
  border: 1px solid var(--border-strong);
  background: var(--bg-surface);
  color: var(--text-secondary);
  font-size: 0.83rem;
  font-weight: 600;
  transition: all var(--t-fast);
}
.calm-pill:hover {
  border-color: var(--gold);
  color: var(--sindoor);
}
.calm-pill.active {
  background: var(--gold-soft);
  border-color: var(--gold);
  color: var(--sindoor);
}
.calm-pill-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--border-strong);
  transition: background var(--t-fast), box-shadow var(--t-fast);
}
.calm-pill.active .calm-pill-dot {
  background: var(--saffron);
  box-shadow: 0 0 8px rgba(200, 109, 31, 0.55);
}
.onb-card {
  margin-top: 16px;
}
.onb-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}
.onb-step {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 8px;
  padding: 14px;
  border-radius: 12px;
  border: 1px solid var(--border);
  background: var(--bg-inset);
}
.onb-step.done {
  opacity: 0.82;
  background: var(--bg-surface);
}
.onb-step-head {
  display: flex;
  align-items: center;
  gap: 9px;
}
.onb-step-head strong {
  font-size: 0.87rem;
  line-height: 1.28;
}
.onb-hint {
  font-size: 0.76rem;
  line-height: 1.4;
  color: var(--text-muted);
}
.onb-step-foot {
  margin-top: auto;
  padding-top: 4px;
}
.today-item.pending {
  border-style: dashed;
  border-color: #d97706;
}
.cockpit-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr);
  gap: 18px;
  margin-top: 20px;
  margin-bottom: 20px;
  align-items: start;
}
.cockpit-right {
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.kshama-banner {
  margin-bottom: 20px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
  border-color: color-mix(in srgb, var(--gold) 50%, var(--border));
}
.kshama-copy {
  flex: 1 1 280px;
  min-width: 0;
}
.kshama-copy h3 {
  margin-top: 8px;
  font-size: 1.02rem;
  line-height: 1.32;
}
.kshama-cta {
  flex-shrink: 0;
  white-space: nowrap;
}
.head-sub {
  font-size: 0.8rem;
  color: var(--text-muted);
  margin-top: 2px;
}
.today-list {
  display: flex;
  flex-direction: column;
  gap: 9px;
}
.today-item {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 11px 13px;
  border-radius: 12px;
  border: 1px solid var(--border);
  background: var(--bg-inset);
  text-align: left;
  transition: all var(--t-fast);
}
.today-item:hover:not(:disabled) {
  border-color: var(--gold);
  background: var(--bg-surface);
}
.today-item.done {
  opacity: 0.84;
  background: var(--bg-surface);
}
.today-item.risk {
  border-color: rgba(217, 119, 6, 0.55);
  box-shadow: 0 0 0 1px rgba(217, 119, 6, 0.14);
}
.ti-check {
  width: 26px;
  height: 26px;
  border-radius: 50%;
  border: 1.5px solid var(--border-strong);
  background: var(--bg-surface);
  color: #fff;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  transition: all var(--t-fast);
}
.ti-check.checked {
  background: linear-gradient(135deg, var(--saffron), var(--sindoor));
  border-color: var(--gold);
}
.ti-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 1px;
}
.ti-main strong {
  font-size: 0.9rem;
  color: var(--text-primary);
}
.today-item.done .ti-main strong {
  text-decoration: line-through;
  color: var(--text-muted);
}
.ti-meta {
  font-size: 0.76rem;
  color: var(--text-muted);
}
.risk-text {
  color: #c2410c;
  font-weight: 700;
}
.focus-goal-title {
  font-size: 1.02rem;
  font-weight: 700;
  line-height: 1.32;
  color: var(--text-primary);
}
.focus-ms-row {
  margin-top: 4px;
  font-size: 0.86rem;
  color: var(--text-secondary);
}
.focus-ms-label {
  color: var(--text-muted);
  margin-right: 4px;
}
.focus-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}
.mood-chips {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  margin-bottom: 10px;
}
.mood-chip {
  padding: 5px 11px;
  border-radius: 99px;
  border: 1px solid var(--border);
  background: var(--bg-inset);
  color: var(--text-secondary);
  font-size: 0.76rem;
  font-weight: 600;
  transition: border-color var(--t-fast), color var(--t-fast), background var(--t-fast);
}
.mood-chip:hover {
  border-color: var(--gold);
  color: var(--text-primary);
}
.mood-chip.active {
  background: var(--bg-surface);
  border-color: var(--gold);
  color: var(--sindoor);
}
.mj-row {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.mj-textarea {
  min-height: 76px;
  resize: vertical;
  font-size: 0.88rem;
  line-height: 1.48;
}
.mj-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}
.mj-hint {
  font-size: 0.73rem;
  color: var(--text-muted);
}
.journal-done-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
  font-size: 0.86rem;
  color: var(--text-secondary);
}
.insights-row {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 14px;
  margin-top: 18px;
}
.insight-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 16px;
  border-left: 3px solid var(--gold);
}
.insight-card.ins-warning {
  border-left-color: #d97706;
}
.insight-card.ins-success {
  border-left-color: var(--tulsi);
}
.insight-card.ins-focus {
  border-left-color: var(--sindoor);
}
.ins-body strong {
  font-size: 0.88rem;
  display: block;
}
.ins-body p {
  font-size: 0.78rem;
  color: var(--text-secondary);
  margin-top: 2px;
}
.dash-quote {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 18px;
  flex-wrap: wrap;
}
.dq-body {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-width: 780px;
}
.dq-sk {
  font-size: 1.08rem;
  font-weight: 600;
  color: var(--sindoor);
  margin-top: 4px;
}
.dq-en {
  font-size: 1.18rem;
  font-style: italic;
  color: var(--text-primary);
}
.dq-src {
  font-size: 0.8rem;
  color: var(--text-muted);
  font-weight: 600;
}
.dash-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
  margin-top: 20px;
}
.card-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 14px;
  gap: 10px;
}
.card-head h3 {
  font-size: 1.04rem;
}
.card-link {
  font-size: 0.82rem;
  font-weight: 700;
  color: var(--sindoor);
  white-space: nowrap;
}
.deadline-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.deadline-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  padding: 12px;
  border-radius: 12px;
  border: 1px solid var(--border);
  background: var(--bg-inset);
  cursor: pointer;
  transition: border-color var(--t-fast);
}
.deadline-row:hover {
  border-color: var(--gold);
}
.deadline-row > div:first-child {
  min-width: 0;
  flex: 1;
}
.dl-title {
  font-size: 0.9rem;
  display: block;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.dl-right {
  text-align: right;
  font-size: 0.78rem;
  flex-shrink: 0;
}
.dl-right strong {
  display: block;
  font-size: 0.95rem;
  color: var(--sindoor);
}
.dl-right span {
  color: var(--text-muted);
}
.dash-empty {
  color: var(--text-muted);
  font-size: 0.9rem;
  padding: 14px 0;
}
.quick-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}
.quick-tile {
  text-align: left;
  padding: 16px;
  border-radius: 14px;
  border: 1px solid var(--border);
  background: var(--bg-inset);
  display: flex;
  flex-direction: column;
  gap: 5px;
  color: var(--sindoor);
  transition: all var(--t-fast);
}
.quick-tile:hover {
  border-color: var(--gold);
  background: var(--bg-surface);
  transform: translateY(-2px);
  box-shadow: var(--shadow-sm);
}
.quick-tile strong {
  color: var(--text-primary);
  font-size: 0.92rem;
}
.quick-tile span {
  color: var(--text-muted);
  font-size: 0.78rem;
}
@media (max-width: 1160px) {
  .tapasya-bar.has-next-badge {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .tapasya-bar.has-next-badge .tap-left {
    grid-column: 1 / -1;
  }
}
@media (max-width: 980px) {
  .onb-grid,
  .cockpit-grid,
  .dash-grid {
    grid-template-columns: minmax(0, 1fr);
  }
  .tap-next-badge {
    width: 100%;
    max-width: none;
  }
}
@media (max-width: 600px) {
  .tapasya-bar,
  .tapasya-bar.has-next-badge {
    grid-template-columns: minmax(0, 1fr);
  }
  .onb-card .card-head {
    flex-direction: column;
    align-items: stretch;
  }
  .mj-foot {
    flex-direction: column;
    align-items: stretch;
  }
  .mj-hint {
    display: none;
  }
}
@media (max-width: 560px) {
  .quick-grid {
    grid-template-columns: 1fr;
  }
}
.slot-move-btn {
  border: 1px solid var(--border);
  background: var(--bg-surface);
  color: var(--text-secondary);
  border-radius: 6px;
  padding: 0 5px;
  font-size: 0.72rem;
  line-height: 1.4;
  cursor: pointer;
}
.slot-move-btn:hover {
  border-color: var(--gold);
  color: var(--sindoor);
}
</style>
