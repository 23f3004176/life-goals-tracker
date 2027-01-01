<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { extractError } from '@/services/api'
import { celebrate } from '@/utils/celebrate'
import { useWorkspaceStore } from '@/stores/workspace'
import { useGoalsStore } from '@/stores/goals'
import { useAppStore, PILLARS } from '@/stores/app'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'
import EmptyState from '@/components/Common/EmptyState.vue'
import SadhanaHeatmap from '@/components/Common/SadhanaHeatmap.vue'
import ToggleSwitch from '@/components/Common/ToggleSwitch.vue'
import { t } from '@/utils/i18n'

const router = useRouter()
const ws = useWorkspaceStore()
const goalsStore = useGoalsStore()
const app = useAppStore()

const showForm = ref(false)
const editingHabit = ref(null)
const pillarFilter = ref('')
const busyDayFloor = ref(false)
const form = ref({
  title: '',
  sanskritName: '',
  pillar: 'dharma',
  timeOfDay: 'Morning',
  targetPerWeek: 7,
  graceDaysPerWeek: 1,
  goalId: '',
  microVersion: '',
  stackTrigger: ''
})

const todayIso = computed(() => ws.today || ws.days[ws.days.length - 1] || new Date().toISOString().slice(0, 10))
const filteredHabits = computed(() =>
  pillarFilter.value ? ws.habits.filter((h) => h.pillar === pillarFilter.value) : ws.habits
)
const activeGoals = computed(() => goalsStore.goals.filter((g) => g.status !== 'completed'))

function shortDay(iso) {
  const d = new Date(iso + 'T00:00:00')
  return d.toLocaleDateString('en-IN', { weekday: 'short' })
}

function dayNum(iso) {
  return iso.slice(-2)
}

function weekDoneCount(habit) {
  return ws.days.filter((d) => habit.weekStatus?.[d]).length
}

function openCreate() {
  editingHabit.value = null
  form.value = { title: '', sanskritName: '', pillar: 'dharma', timeOfDay: 'Morning', targetPerWeek: 7, graceDaysPerWeek: 1, goalId: '', microVersion: '', stackTrigger: '' }
  showForm.value = true
}

function openEdit(habit) {
  editingHabit.value = habit
  form.value = {
    title: habit.title,
    sanskritName: habit.sanskritName || '',
    pillar: habit.pillar || 'dharma',
    timeOfDay: habit.timeOfDay || 'Morning',
    targetPerWeek: habit.targetPerWeek || 7,
    graceDaysPerWeek: habit.graceDaysPerWeek ?? 1,
    goalId: habit.goalId || '',
    microVersion: habit.microVersion || '',
    stackTrigger: habit.stackTrigger || ''
  }
  showForm.value = true
}

const savingHabit = ref(false)
async function saveHabit() {
  if (savingHabit.value || !form.value.title.trim()) return
  savingHabit.value = true
  const payload = {
    ...form.value,
    goalId: form.value.goalId ? Number(form.value.goalId) : null
  }
  try {
    if (editingHabit.value) {
      await ws.updateHabit(editingHabit.value.id, payload)
      app.toast('Sadhana ritual updated!', 'success')
    } else {
      await ws.createHabit(payload)
      app.toast('New Sadhana ritual added!', 'success')
    }
    editingHabit.value = null
    showForm.value = false
  } catch (err) {
    app.toast(extractError(err, 'Could not save ritual.'), 'error')
  } finally {
    savingHabit.value = false
  }
}

const todayDoneCount = computed(
  () => ws.habits.filter((h) => h.weekStatus?.[todayIso.value]).length
)
const allDoneToday = computed(
  () => ws.habits.length > 0 && todayDoneCount.value === ws.habits.length
)

async function toggle(habit, day) {
  const wasChecked = Boolean(habit.weekStatus?.[day])
  try {
    const res = await ws.toggleHabit(habit.id, day)
    if (res?.queued) {
      app.toast('Saved offline — will sync automatically when online.', 'info')
      return
    }
    if (!wasChecked) {
      if (day === todayIso.value && allDoneToday.value) {
        celebrate({ xp: 10, label: 'Purna Sadhana! All rituals done 🔥', tone: 'complete', intense: true })
      } else if (habit.goalTitle) {
        celebrate({ xp: 10, label: `→ ${habit.goalTitle}`, tone: 'tick' })
      } else {
        celebrate({ xp: 10, label: habit.title, tone: 'tick' })
      }
    }
  } catch (err) {
    app.toast(extractError(err, 'Could not update habit log.'), 'error')
  }
}

async function removeHabit(habit) {
  const ok = await app.confirm({
    title: 'Remove Sadhana Ritual?',
    message: `Remove "${habit.title}" and its streak history?`,
    confirmText: 'Remove',
    danger: true
  })
  if (!ok) return
  try {
    await ws.deleteHabit(habit.id)
    app.toast('Ritual removed.', 'info')
  } catch (err) {
    app.toast(extractError(err, 'Could not remove ritual.'), 'error')
  }
}

onMounted(async () => {
  try {
    await Promise.all([
      ws.fetchHabits(),
      ws.fetchHeatmap(),
      goalsStore.goals.length ? Promise.resolve() : goalsStore.fetchGoals().catch(() => {})
    ])
  } catch (err) {
    app.toast(extractError(err, 'Could not load Daily Sadhana.'), 'error')
  }
})
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1>{{ t('sadhana_title') }}</h1>
        <p>{{ t('sadhana_sub') }}</p>
      </div>
      <div style="display: flex; gap: 10px; align-items: center; flex-wrap: wrap">
        <div class="tabs-bar">
          <button class="tab-btn" :class="{ active: pillarFilter === '' }" @click="pillarFilter = ''">All</button>
          <button
            v-for="p in PILLARS"
            :key="p.key"
            class="tab-btn"
            :class="{ active: pillarFilter === p.key }"
            @click="pillarFilter = p.key"
          >
            {{ p.label }}
          </button>
        </div>
        <button class="btn btn-primary" @click="showForm ? (showForm = false) : openCreate()">
          <HeritageIcon :name="showForm ? 'x' : 'plus'" :size="16" /> {{ showForm ? 'Close Form' : t('btn_add_ritual') }}
        </button>
      </div>
    </div>

    <form v-if="showForm" @submit.prevent="saveHabit" class="surface-card card-pad" style="margin-bottom: 20px">
      <h3 style="margin-bottom: 12px">{{ editingHabit ? 'Refine Sadhana Ritual' : 'Add Daily Sadhana Ritual' }}</h3>
      <div class="form-grid-3">
        <div class="field">
          <label for="habit-title">Ritual Title *</label>
          <input id="habit-title" v-model="form.title" class="input" placeholder="e.g., 20 min Pranayama" required />
        </div>
        <div class="field">
          <label for="habit-sanskrit">Sanskrit Name (Optional)</label>
          <input id="habit-sanskrit" v-model="form.sanskritName" class="input" placeholder="e.g., Prana Sadhana" />
        </div>
        <div class="field">
          <label for="habit-pillar">Pillar</label>
          <select id="habit-pillar" v-model="form.pillar" class="select">
            <option v-for="p in PILLARS" :key="p.key" :value="p.key">{{ p.label }} ({{ p.devanagari }})</option>
          </select>
        </div>
      </div>
      <div style="display: flex; gap: 12px; align-items: flex-end; margin-top: 12px; flex-wrap: wrap">
        <div class="field" style="min-width: 150px">
          <label for="habit-tod">Time of Day</label>
          <select id="habit-tod" v-model="form.timeOfDay" class="select">
            <option>Morning</option>
            <option>Afternoon</option>
            <option>Evening</option>
            <option>Night</option>
          </select>
        </div>
        <div class="field" style="min-width: 150px">
          <label for="habit-target">Weekly Target</label>
          <select id="habit-target" v-model.number="form.targetPerWeek" class="select">
            <option v-for="n in 7" :key="n" :value="n">{{ n }} {{ n === 1 ? 'day' : 'days' }} / week</option>
          </select>
        </div>
        <div class="field" style="min-width: 150px">
          <label for="habit-grace">Streak Grace Days</label>
          <select id="habit-grace" v-model.number="form.graceDaysPerWeek" class="select">
            <option :value="0">Strict (0 grace)</option>
            <option :value="1">Gentle (1 grace day)</option>
            <option :value="2">Flexible (2 grace days)</option>
          </select>
        </div>
        <div class="field" style="min-width: 210px; flex: 1">
          <label for="habit-goal">Serve a Sankalp Goal (Optional)</label>
          <select id="habit-goal" v-model="form.goalId" class="select">
            <option value="">Standalone ritual</option>
            <option v-for="g in activeGoals" :key="g.id" :value="g.id">{{ g.title }}</option>
          </select>
        </div>
        <button type="submit" class="btn btn-primary" :disabled="savingHabit">
          {{ savingHabit ? 'Saving...' : editingHabit ? 'Save Changes' : 'Save Sadhana' }}
        </button>
        <button type="button" class="btn btn-outline" @click="showForm = false">Cancel</button>
      </div>
      <div class="form-grid-2" style="margin-top: 12px">
        <div class="field">
          <label for="habit-micro">2-Min Busy-Day Floor (Optional)</label>
          <input id="habit-micro" v-model="form.microVersion" class="input" placeholder="e.g., Just 3 deep breaths" maxlength="160" />
        </div>
        <div class="field">
          <label for="habit-stack">Habit Stack Cue (Optional)</label>
          <input id="habit-stack" v-model="form.stackTrigger" class="input" placeholder="e.g., After morning tea" maxlength="160" />
        </div>
      </div>
    </form>

    <div v-if="ws.habits.length && !ws.loadingHabits" class="surface-card today-strip">
      <div class="ts-left">
        <span class="badge" :class="allDoneToday ? 'badge-success' : 'badge-gold'">
          {{ allDoneToday ? 'Purna Sadhana ✓' : `${todayDoneCount}/${ws.habits.length} done today` }}
        </span>
        <span class="ts-text">
          {{ allDoneToday ? 'Every daily ritual complete — your flame burns steady.' : 'Tap today’s circles to protect your streaks (+10 XP each).' }}
        </span>
      </div>
      <div class="progress-track ts-track">
        <div class="progress-fill" :class="{ done: allDoneToday }" :style="{ width: Math.round((todayDoneCount / ws.habits.length) * 100) + '%' }"></div>
      </div>
    </div>

    <div v-if="ws.habits.length && !ws.loadingHabits" class="surface-card" style="padding: 4px 16px; margin-bottom: 16px; border-radius: 14px">
      <ToggleSwitch
        id="sadhana-busy-floor-toggle"
        v-model="busyDayFloor"
        label="2-Minute Busy-Day Floor Mode"
        description="Hectic day? Swap rituals to their gentle minimum-viable version so streaks stay warmly alive."
      />
    </div>

    <div v-if="ws.loadingHabits" class="dash-skeleton" role="status" aria-label="Loading habits">
      <div class="skeleton" style="height: 220px; border-radius: 14px"></div>
    </div>

    <EmptyState
      v-else-if="!filteredHabits.length"
      icon="flame"
      :title="ws.habits.length ? 'No Rituals In This Pillar' : 'Begin Your First Daily Ritual'"
      subtitle="Small, faithful practices performed every sunrise compound into extraordinary mastery."
    >
      <button v-if="pillarFilter" class="btn btn-outline" @click="pillarFilter = ''">Show All Pillars</button>
      <button class="btn btn-primary" @click="openCreate">Add Ritual</button>
    </EmptyState>

    <div v-else class="table-wrap">
      <table class="data-table sadhana-table">
        <thead>
          <tr>
            <th class="col-ritual">Sadhana Ritual</th>
            <th>Pillar</th>
            <th v-for="d in ws.days" :key="d" style="text-align: center; white-space: nowrap" :class="{ 'today-col': d === todayIso }">
              <div>{{ d === todayIso ? 'Today' : shortDay(d) }}</div>
              <div style="font-size: 0.7rem; opacity: 0.7; font-variant-numeric: tabular-nums">{{ dayNum(d) }}</div>
            </th>
            <th style="text-align: center">Weekly</th>
            <th style="text-align: center">Streak</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="h in filteredHabits" :key="h.id">
            <td class="col-ritual">
              <div class="ritual-title-row">
                <strong>{{ busyDayFloor && h.microVersion ? h.microVersion : (busyDayFloor ? `2 min gentle ${h.title}` : h.title) }}</strong>
                <span v-if="busyDayFloor" class="badge badge-gold" style="font-size: 0.65rem; padding: 2px 7px">2m Floor</span>
              </div>
              <div class="ritual-meta">
                <span v-if="busyDayFloor">Full: {{ h.title }}</span>
                <span v-else-if="h.sanskritName" class="sanskrit">{{ h.sanskritName }}</span>
                <span v-if="busyDayFloor || h.sanskritName" aria-hidden="true">·</span>
                <span>{{ h.timeOfDay }}</span>
                <button
                  v-if="h.goalId && h.goalTitle"
                  type="button"
                  class="linked-goal-chip"
                  @click="router.push({ path: '/app/goals', query: { goal: h.goalId } })"
                >
                  → {{ h.goalTitle }}
                </button>
              </div>
              <div v-if="h.stackTrigger || h.microVersion" class="ritual-cues">
                <span v-if="h.stackTrigger">Cue: {{ h.stackTrigger }}</span>
                <span v-if="!busyDayFloor && h.microVersion">Floor: {{ h.microVersion }}</span>
              </div>
            </td>
            <td><span class="badge" :class="`badge-${h.pillar}`">{{ h.pillar }}</span></td>
            <td v-for="d in ws.days" :key="d" style="text-align: center" :class="{ 'today-col': d === todayIso }">
              <button
                class="habit-dot"
                :class="{ checked: h.weekStatus?.[d], pending: ws.isPendingSync(h.id, d) }"
                @click="toggle(h, d)"
                :title="ws.isPendingSync(h.id, d) ? 'Pending offline sync' : ''"
                :aria-label="`Toggle ${h.title} on ${d}`"
                :aria-pressed="Boolean(h.weekStatus?.[d])"
              >
                <HeritageIcon v-if="h.weekStatus?.[d]" name="check" :size="14" />
              </button>
            </td>
            <td style="text-align: center; font-size: 0.82rem; font-weight: 700; font-variant-numeric: tabular-nums; white-space: nowrap">
              <span :style="{ color: weekDoneCount(h) >= (h.targetPerWeek || 7) ? 'var(--tulsi)' : 'var(--text-secondary)' }">
                {{ weekDoneCount(h) }}/{{ h.targetPerWeek || 7 }}
              </span>
            </td>
            <td style="text-align: center; white-space: nowrap">
              <span class="badge badge-gold" style="font-variant-numeric: tabular-nums">🔥 {{ h.streak }}d</span>
            </td>
            <td style="text-align: right">
              <div style="display: inline-flex; gap: 4px">
                <button class="icon-btn" style="width: 30px; height: 30px" title="Edit ritual" aria-label="Edit habit" @click="openEdit(h)">
                  <HeritageIcon name="edit" :size="14" />
                </button>
                <button class="icon-btn" style="width: 30px; height: 30px" title="Delete ritual" aria-label="Delete habit" @click="removeHabit(h)">
                  <HeritageIcon name="trash" :size="14" />
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <SadhanaHeatmap
      v-if="ws.heatmap.days?.length"
      :days="ws.heatmap.days"
      :max-count="ws.heatmap.maxCount"
      :total-checkins="ws.heatmap.totalCheckins"
      :active-days="ws.heatmap.activeDays"
    />
  </div>
</template>

<style scoped>
.today-strip {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 14px 18px;
  margin-bottom: 16px;
  flex-wrap: wrap;
}
.ts-left {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.ts-text {
  font-size: 0.85rem;
  color: var(--text-secondary);
}
.ts-track {
  min-width: 180px;
  flex: 0 1 260px;
  height: 8px;
}
.sadhana-table td,
.sadhana-table th {
  padding: 10px 8px;
}
.sadhana-table th:first-child,
.sadhana-table td:first-child {
  padding-left: 14px;
}
.sadhana-table th:last-child,
.sadhana-table td:last-child {
  padding-right: 12px;
}
.col-ritual {
  min-width: 245px;
  max-width: 310px;
}
.ritual-title-row {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  line-height: 1.3;
}
.ritual-meta {
  font-size: 0.77rem;
  color: var(--text-muted);
  display: flex;
  gap: 5px;
  flex-wrap: wrap;
  align-items: center;
  margin-top: 2px;
}
.ritual-cues {
  font-size: 0.72rem;
  color: var(--text-muted);
  display: flex;
  flex-direction: column;
  gap: 1px;
  margin-top: 4px;
  line-height: 1.32;
}
.today-col {
  background: rgba(182, 138, 45, 0.08);
}
.linked-goal-chip {
  padding: 1px 7px;
  border-radius: 99px;
  border: 1px solid var(--border-strong);
  background: var(--bg-inset);
  color: var(--sindoor);
  font-size: 0.72rem;
  font-weight: 600;
}
.linked-goal-chip:hover {
  border-color: var(--gold);
}
.habit-dot {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  border: 1.5px solid var(--border-strong);
  background: var(--bg-inset);
  color: #fff;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  transition: all var(--t-fast);
}
.habit-dot:hover {
  border-color: var(--saffron);
  transform: scale(1.06);
}
.habit-dot.checked {
  background: linear-gradient(135deg, var(--saffron), var(--sindoor));
  border-color: var(--gold);
  box-shadow: 0 2px 8px rgba(155, 44, 44, 0.28);
}
.habit-dot.pending {
  outline: 2px dashed #d97706;
  outline-offset: 2px;
}
</style>
