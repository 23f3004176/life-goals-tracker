<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api, { extractError } from '@/services/api'
import { useGoalsStore } from '@/stores/goals'
import { useAppStore, PILLARS } from '@/stores/app'
import { useAuthStore } from '@/stores/auth'
import Charts from '@/components/Common/Charts.vue'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'
import { shareOrDownloadCanvas } from '@/utils/share'
import { track } from '@/utils/telemetry'
import { t } from '@/utils/i18n'

const router = useRouter()
const goalsStore = useGoalsStore()
const app = useAppStore()
const auth = useAuthStore()
const loading = ref(false)
const weekly = ref(null)
const narrative = ref(null)
const corr = ref(null)

const data = computed(() => goalsStore.analytics)
const summary = computed(() => data.value?.summary || {})
const tapasya = computed(() => data.value?.tapasya || null)
const focusStats = computed(() => data.value?.focusStats || {})
const delta = computed(() => data.value?.momentumDelta || {})
const nextBadge = computed(() => data.value?.nextBadge || null)

const pillarItems = computed(() => {
  const colors = {
    dharma: 'var(--pillar-dharma)',
    artha: 'var(--pillar-artha)',
    kama: 'var(--pillar-kama)',
    moksha: 'var(--pillar-moksha)'
  }
  const ps = data.value?.pillarStats || {}
  return PILLARS.map((p) => ({
    ...p,
    color: colors[p.key],
    count: ps[p.key]?.count || 0,
    avgProgress: ps[p.key]?.avgProgress || 0
  }))
})

const categoryRows = computed(() => {
  const map = data.value?.categoryCounts || {}
  return Object.entries(map).sort((a, b) => b[1] - a[1])
})

const priorityRows = computed(() => {
  const map = data.value?.priorityCounts || {}
  return [
    { key: 'high', label: 'High Priority', count: map.high || 0 },
    { key: 'medium', label: 'Medium Priority', count: map.medium || 0 },
    { key: 'low', label: 'Low Priority', count: map.low || 0 }
  ]
})

function formatMinutes(mins) {
  const m = Number(mins || 0)
  if (m >= 60) {
    const h = Math.floor(m / 60)
    const r = m % 60
    return r ? `${h}h ${r}m` : `${h}h`
  }
  return `${m}m`
}

async function refresh() {
  loading.value = true
  try {
    const [, wr, nr, cr] = await Promise.all([
      goalsStore.fetchAnalytics(),
      api.get('/analytics/weekly-review').catch(() => null),
      api.get('/ai/weekly-narrative').catch(() => null),
      api.get('/analytics/correlations').catch(() => null)
    ])
    if (wr?.data) weekly.value = wr.data
    if (nr?.data) narrative.value = nr.data
    if (cr?.data) corr.value = cr.data
  } catch (err) {
    app.toast(extractError(err, 'Could not load Drishti analytics.'), 'error')
  } finally {
    loading.value = false
  }
}

async function downloadYearPixelsCard() {
  const pixels = corr.value?.yearPixels || []
  if (!pixels.length) return
  const canvas = document.createElement('canvas')
  canvas.width = 1080
  canvas.height = 1350
  const ctx = canvas.getContext('2d')
  if (!ctx) return

  ctx.fillStyle = '#FBF5E8'
  ctx.fillRect(0, 0, 1080, 1350)
  ctx.strokeStyle = '#C9963B'
  ctx.lineWidth = 6
  ctx.strokeRect(36, 36, 1008, 1278)

  ctx.textAlign = 'center'
  ctx.fillStyle = '#9C4221'
  ctx.font = 'bold 30px Georgia, serif'
  ctx.fillText('वर्ष चित्र · YEAR IN PIXELS', 540, 118)
  ctx.fillStyle = '#143B40'
  ctx.font = 'bold 48px Georgia, serif'
  ctx.fillText(auth.user?.name || 'Aspirant', 540, 180)
  ctx.fillStyle = '#6B5B4A'
  ctx.font = '22px sans-serif'
  ctx.fillText(`${corr.value.totalTrackedDays || 0} active days · ${corr.value.periodStart} → ${corr.value.periodEnd}`, 540, 224)

  const palette = ['#EAE0CC', '#E6C280', '#D99152', '#3FA796', '#143B40']
  const cols = 19
  const cell = 38
  const gap = 8
  const gridW = cols * cell + (cols - 1) * gap
  const startX = Math.round((1080 - gridW) / 2)
  const startY = 275

  pixels.forEach((p, idx) => {
    const col = idx % cols
    const row = Math.floor(idx / cols)
    ctx.fillStyle = palette[p.level] || palette[0]
    ctx.fillRect(startX + col * (cell + gap), startY + row * (cell + gap), cell, cell)
  })

  ctx.fillStyle = '#143B40'
  ctx.font = 'italic 26px Georgia, serif'
  ctx.fillText('Every single colored tile is a promise kept.', 540, 1245)
  ctx.fillStyle = '#8B7968'
  ctx.font = '20px sans-serif'
  ctx.fillText('sankalp · Calm Life OS', 540, 1285)

  const result = await shareOrDownloadCanvas(canvas, 'sankalp-year-in-pixels.png', 'My Sankalp Year in Pixels', 'Every tile is a promise kept.')
  track('story_shared', { kind: 'year_in_pixels', result })
  if (result === 'downloaded') app.toast('Downloaded Year in Pixels poster!', 'success')
}

async function downloadWrappedStoryCard() {
  const canvas = document.createElement('canvas')
  canvas.width = 1080
  canvas.height = 1920
  const ctx = canvas.getContext('2d')
  if (!ctx) return

  const grad = ctx.createLinearGradient(0, 0, 0, 1920)
  grad.addColorStop(0, '#143B40')
  grad.addColorStop(0.55, '#0F2A2E')
  grad.addColorStop(1, '#091A1D')
  ctx.fillStyle = grad
  ctx.fillRect(0, 0, 1080, 1920)

  ctx.strokeStyle = '#D9AA4E'
  ctx.lineWidth = 8
  ctx.strokeRect(56, 56, 968, 1808)

  ctx.textAlign = 'center'
  ctx.fillStyle = '#F0CA72'
  ctx.font = 'bold 34px Georgia, serif'
  ctx.fillText('संकल्प यात्रा · SANKALP WRAPPED', 540, 200)

  ctx.fillStyle = '#FFF6E5'
  ctx.font = 'bold 62px Georgia, serif'
  ctx.fillText(auth.user?.name || 'Aspirant', 540, 290)

  ctx.fillStyle = '#D9AA4E'
  ctx.font = 'bold 52px Georgia, serif'
  ctx.fillText(
    tapasya.value ? `Lv ${tapasya.value.level} ${tapasya.value.title}` : 'Sadhaka',
    540,
    400
  )
  ctx.fillStyle = '#E6D7BE'
  ctx.font = '32px sans-serif'
  ctx.fillText(`${tapasya.value?.xp || 0} Tapasya XP`, 540, 455)

  const tiles = [
    ['GOALS COMPLETED', String(summary.value.completedGoals || 0)],
    ['BEST STREAK', `${summary.value.bestStreak || 0} Days`],
    ['DEEP FOCUS', formatMinutes(focusStats.value.totalMinutes)],
    ['PERFECT DAYS (30D)', String(delta.value.perfectDaysLast30 || 0)]
  ]
  tiles.forEach(([label, val], idx) => {
    const col = idx % 2
    const row = Math.floor(idx / 2)
    const x = 120 + col * 440
    const y = 550 + row * 220
    ctx.fillStyle = 'rgba(255, 246, 229, 0.08)'
    ctx.fillRect(x, y, 400, 175)
    ctx.strokeStyle = 'rgba(217, 170, 78, 0.4)'
    ctx.lineWidth = 2
    ctx.strokeRect(x, y, 400, 175)
    ctx.textAlign = 'center'
    ctx.fillStyle = '#FFF6E5'
    ctx.font = 'bold 56px Georgia, serif'
    ctx.fillText(val, x + 200, y + 92)
    ctx.fillStyle = '#F0CA72'
    ctx.font = '22px sans-serif'
    ctx.fillText(label, x + 200, y + 140)
  })

  let by = 1090
  const barColors = { dharma: '#D97B4F', artha: '#E6B84C', kama: '#3FA796', moksha: '#6C91C2' }
  for (const p of pillarItems.value) {
    ctx.textAlign = 'left'
    ctx.fillStyle = '#FFF6E5'
    ctx.font = 'bold 34px Georgia, serif'
    ctx.fillText(`${p.label} (${p.devanagari})`, 130, by)
    ctx.textAlign = 'right'
    ctx.fillStyle = '#F0CA72'
    ctx.fillText(`${p.avgProgress}%`, 950, by)
    ctx.fillStyle = 'rgba(255, 246, 229, 0.14)'
    ctx.fillRect(130, by + 22, 820, 28)
    ctx.fillStyle = barColors[p.key] || '#D9AA4E'
    ctx.fillRect(130, by + 22, Math.round(820 * (p.avgProgress / 100)), 28)
    by += 135
  }

  ctx.textAlign = 'center'
  ctx.fillStyle = '#CBBDA6'
  ctx.font = 'italic 30px Georgia, serif'
  ctx.fillText('Steady effort turns intention into reality.', 540, 1705)
  ctx.font = '26px sans-serif'
  ctx.fillText('sankalp · Calm Life OS', 540, 1775)

  const result = await shareOrDownloadCanvas(canvas, 'sankalp-wrapped-story.png', 'My Sankalp Wrapped', 'My calm progress on Sankalp.')
  track('story_shared', { kind: 'wrapped', result })
  if (result === 'downloaded') app.toast('Downloaded your 9:16 Sankalp Wrapped story card!', 'success')
}

function downloadAchievementCard(badge) {
  const canvas = document.createElement('canvas')
  canvas.width = 960
  canvas.height = 520
  const ctx = canvas.getContext('2d')
  if (!ctx) return

  const grad = ctx.createLinearGradient(0, 0, 960, 520)
  grad.addColorStop(0, '#143B40')
  grad.addColorStop(1, '#0F262A')
  ctx.fillStyle = grad
  ctx.fillRect(0, 0, 960, 520)

  ctx.strokeStyle = '#D9AA4E'
  ctx.lineWidth = 6
  ctx.strokeRect(24, 24, 912, 472)

  ctx.fillStyle = '#F0CA72'
  ctx.font = 'bold 22px Georgia, serif'
  ctx.textAlign = 'center'
  ctx.fillText(
    tapasya.value
      ? `SANKALP · LV ${tapasya.value.level} ${tapasya.value.title.toUpperCase()} (${tapasya.value.xp} XP)`
      : 'SANKALP · ACHIEVEMENT HONOR',
    480,
    105
  )

  ctx.fillStyle = '#FFF6E5'
  ctx.font = 'bold 54px Georgia, serif'
  ctx.fillText(badge.title, 480, 220)

  ctx.fillStyle = '#E6D7BE'
  ctx.font = '24px sans-serif'
  ctx.fillText(badge.desc, 480, 285)

  ctx.fillStyle = '#D9AA4E'
  ctx.font = 'italic 22px Georgia, serif'
  ctx.fillText(
    `${summary.value.completedGoals || 0} Goals · ${summary.value.bestStreak || 0}d Streak · ${formatMinutes(focusStats.value.totalMinutes)} Focused · ${summary.value.avgProgress || 0}% Avg`,
    480,
    385
  )

  ctx.fillStyle = '#CBBDA6'
  ctx.font = '18px sans-serif'
  ctx.fillText('sankalp · Purushartha Life Goals Tracker', 480, 448)

  const link = document.createElement('a')
  link.download = `sankalp-badge-${badge.id}.png`
  link.href = canvas.toDataURL('image/png')
  link.click()
  app.toast(`Downloaded "${badge.title}" share card!`, 'success')
}

onMounted(refresh)
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1>{{ t('analytics_title') }}</h1>
        <p>{{ t('analytics_sub') }}</p>
      </div>
      <div style="display: flex; align-items: center; gap: 10px; flex-wrap: wrap">
        <span v-if="data?.timezone" class="badge badge-neutral">{{ data.timezone }}</span>
        <span v-if="auth.isAdmin && data?.cached" class="badge badge-gold">
          {{ app.health?.services?.redis === 'connected' ? 'Redis Cached' : 'Cached' }}
        </span>
        <button class="btn btn-outline btn-sm" :disabled="!corr?.yearPixels?.length" @click="downloadYearPixelsCard">
          <HeritageIcon name="grid" :size="14" /> Year in Pixels
        </button>
        <button class="btn btn-peacock btn-sm" :disabled="!data" @click="downloadWrappedStoryCard">
          <HeritageIcon name="download" :size="14" /> 9:16 Story Card
        </button>
        <button class="btn btn-outline btn-sm" :disabled="loading" @click="refresh">
          <HeritageIcon name="refresh" :size="14" /> {{ t('btn_refresh') }}
        </button>
      </div>
    </div>

    <div v-if="!data || loading" role="status" aria-label="Loading analytics" style="display: flex; flex-direction: column; gap: 16px">
      <div class="skeleton" style="height: 132px; border-radius: 18px"></div>
      <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 16px">
        <div class="skeleton" style="height: 220px; border-radius: 16px"></div>
        <div class="skeleton" style="height: 220px; border-radius: 16px"></div>
      </div>
    </div>

    <template v-else>
      <!-- Tapasya Rank Journey & Deep Focus Stats -->
      <section v-if="tapasya" class="manuscript-panel rank-panel">
        <div class="rank-head">
          <div>
            <span class="badge badge-gold">Tapasya Rank · Level {{ tapasya.level }}</span>
            <h2 style="margin-top: 6px">{{ tapasya.title }} <span style="font-weight: 400; opacity: 0.7">({{ tapasya.subtitle }})</span></h2>
            <p class="rank-sub">
              <strong>{{ tapasya.xp }} XP</strong>
              <span v-if="tapasya.nextTitle"> · {{ tapasya.xpToNext }} XP to <strong>{{ tapasya.nextTitle }}</strong></span>
              <span v-else> · Pinnacle reached</span>
              <span v-if="delta.deltaPct > 0"> · ↑ +{{ delta.deltaPct }}% vs last week</span>
              <span> · {{ delta.perfectDaysLast30 || 0 }} perfect days (30d)</span>
            </p>
          </div>
          <div class="focus-pills">
            <div><strong>{{ formatMinutes(focusStats.todayMinutes) }}</strong><span>Today</span></div>
            <div><strong>{{ formatMinutes(focusStats.weekMinutes) }}</strong><span>7 Days</span></div>
            <div><strong>{{ formatMinutes(focusStats.monthMinutes) }}</strong><span>30 Days</span></div>
            <div><strong>{{ formatMinutes(focusStats.totalMinutes) }}</strong><span>All-Time</span></div>
          </div>
        </div>
        <div v-if="tapasya.tiers?.length" class="tier-ladder">
          <div
            v-for="t in tapasya.tiers"
            :key="t.level"
            class="tier-step"
            :class="{ reached: t.reached, current: t.level === tapasya.level }"
          >
            <span class="tier-lv">Lv {{ t.level }}</span>
            <strong>{{ t.title }}</strong>
            <span class="tier-xp">{{ t.minXp }} XP</span>
          </div>
        </div>
      </section>

      <!-- Guided Weekly Samiksha (Sunday Review) -->
      <section v-if="weekly" class="surface-card card-pad samiksha-card" style="margin-top: 18px">
        <div class="card-head">
          <div>
            <h3>Weekly Samiksha (Last 7 Days)</h3>
            <p class="head-sub">{{ weekly.periodStart }} → {{ weekly.periodEnd }} · Guided reflection &amp; next week focus</p>
          </div>
          <span v-if="weekly.deltaPct !== 0" class="badge" :class="weekly.deltaPct > 0 ? 'badge-success' : 'badge-medium'">
            {{ weekly.deltaPct > 0 ? `↑ +${weekly.deltaPct}%` : `↓ ${weekly.deltaPct}%` }} rituals vs prior week
          </span>
        </div>
        <div class="wk-stats">
          <div><strong>{{ weekly.milestonesCompleted }}</strong><span>Milestones Done</span></div>
          <div><strong>{{ weekly.goalsCompleted }}</strong><span>Goals Completed</span></div>
          <div><strong>{{ weekly.habitCheckins }}</strong><span>Sadhana Check-ins</span></div>
          <div><strong>{{ weekly.perfectDays }}/7</strong><span>Perfect Days</span></div>
          <div><strong>{{ formatMinutes(weekly.focusMinutes) }}</strong><span>Deep Focus</span></div>
          <div><strong>{{ weekly.journalEntries }}</strong><span>Reflections</span></div>
        </div>
        <div v-if="narrative?.narrative" class="wk-narrative">
          <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 6px">
            <span class="badge badge-gold">Weekly Samiksha Narrative</span>
            <span style="font-size: 0.72rem; color: var(--text-muted)">
              {{ narrative.source === 'gemini' ? 'Gemini Synthesis' : 'Grounded Summary' }}
            </span>
          </div>
          <p class="editorial-serif" style="font-size: 0.96rem; line-height: 1.55; color: var(--text-primary)">
            {{ narrative.narrative }}
          </p>
        </div>
        <div class="wk-bottom">
          <div class="wk-col">
            <strong>Next Week’s Top 3 Sankalps</strong>
            <div v-if="!weekly.topFocusGoals?.length" style="color: var(--text-muted); font-size: 0.85rem; margin-top: 6px">
              Add active goals to plan your weekly focus.
            </div>
            <button
              v-for="g in weekly.topFocusGoals"
              :key="g.id"
              type="button"
              class="wk-goal-row"
              @click="router.push({ path: '/app/goals', query: { goal: g.id } })"
            >
              <span class="badge" :class="`badge-${g.pillar}`">{{ g.pillar }}</span>
              <span style="flex: 1; text-align: left">{{ g.title }}</span>
              <strong>{{ g.progress }}%</strong>
            </button>
          </div>
          <div class="wk-col wk-callout">
            <div v-if="weekly.topStreakHabit" class="wk-note">
              <span class="badge badge-gold">Strongest Flame</span>
              <p><strong>{{ weekly.topStreakHabit.title }}</strong> — {{ weekly.topStreakHabit.streak }}-day streak running.</p>
            </div>
            <div class="wk-note">
              <span class="badge badge-neutral">Rebalance Pillar</span>
              <p>
                <strong style="text-transform: capitalize">{{ weekly.neglectedPillar }}</strong> needs the most attention this coming week.
              </p>
            </div>
            <router-link to="/app/journal" class="btn btn-outline btn-sm" style="align-self: flex-start">
              <HeritageIcon name="book" :size="14" /> Write Weekly Reflection
            </router-link>
          </div>
        </div>
      </section>

      <!-- Habit x Mood Correlations -->
      <section v-if="corr && (corr.correlations?.length || corr.bestDayOfWeek)" class="surface-card card-pad" style="margin-top: 18px">
        <div class="card-head">
          <div>
            <h3>Habit × Mood Insights</h3>
            <p class="head-sub">Patterns spotted from your real Sadhana check-ins and Swadhyaya reflections</p>
          </div>
          <span v-if="corr.bestDayOfWeek" class="badge badge-gold">Best Day: {{ corr.bestDayOfWeek }}</span>
        </div>
        <div v-if="corr.correlations?.length" style="display: grid; gap: 10px; margin-top: 10px">
          <div
            v-for="c in corr.correlations"
            :key="c.habitId"
            style="display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 12px 14px; border-radius: 12px; background: var(--bg-inset); flex-wrap: wrap"
          >
            <div style="flex: 1; min-width: 220px">
              <strong style="display: block; font-size: 0.92rem">{{ c.habitTitle }}</strong>
              <span style="font-size: 0.82rem; color: var(--text-secondary)">{{ c.summary }}</span>
            </div>
            <span class="badge badge-success">{{ c.lift }}× calmer</span>
          </div>
        </div>
        <p v-else style="font-size: 0.86rem; color: var(--text-secondary); margin-top: 8px">
          Log a few more days of Sadhana and Swadhyaya reflections to unlock personal lift multipliers.
        </p>
      </section>

      <div class="an-top" style="margin-top: 18px">
        <div class="surface-card card-pad donut-card">
          <Charts
            type="donut"
            :value="summary.avgProgress || 0"
            label="Avg Progress"
            :sublabel="`${summary.completedGoals || 0}/${summary.totalGoals || 0} completed`"
            :size="184"
          />
          <div class="an-mini-stats">
            <div><strong>{{ summary.completedMilestones }}</strong><span>Milestones Done</span></div>
            <div><strong>{{ summary.bestStreak }}d</strong><span>Best Streak</span></div>
            <div><strong>{{ summary.journalCount }}</strong><span>Reflections</span></div>
          </div>
        </div>

        <div class="surface-card card-pad">
          <h3 style="margin-bottom: 16px">Purushartha Harmony</h3>
          <Charts type="pillars" :items="pillarItems" />
        </div>
      </div>

      <div class="an-mid">
        <div class="surface-card card-pad">
          <h3 style="margin-bottom: 16px">7-Day Sadhana Momentum</h3>
          <Charts
            type="bars"
            :items="(data.weeklyMomentum || []).map((d) => ({ date: d.date, label: d.label, value: d.completed, total: Math.max(1, d.total) }))"
          />
        </div>

        <div class="surface-card card-pad">
          <h3 style="margin-bottom: 14px">Category &amp; Priority Spread</h3>
          <div v-if="!categoryRows.length" style="color: var(--text-muted)">Add goals to see breakdown.</div>
          <template v-else>
            <div class="cat-list">
              <div v-for="[cat, cnt] in categoryRows" :key="cat" class="cat-row">
                <span style="text-transform: capitalize; font-weight: 600; min-width: 96px">{{ cat }}</span>
                <div class="progress-track" style="flex: 1">
                  <div class="progress-fill" :style="{ width: Math.round((cnt / Math.max(1, summary.totalGoals)) * 100) + '%' }"></div>
                </div>
                <strong>{{ cnt }}</strong>
              </div>
            </div>
            <div style="display: flex; gap: 8px; flex-wrap: wrap; margin-top: 16px; padding-top: 12px; border-top: 1px dashed var(--border)">
              <span v-for="pr in priorityRows" :key="pr.key" class="badge" :class="`badge-${pr.key}`">
                {{ pr.label }}: {{ pr.count }}
              </span>
            </div>
          </template>
        </div>
      </div>

      <div class="surface-card card-pad" style="margin-top: 20px">
        <div class="card-head" style="margin-bottom: 16px">
          <h3>Achievements &amp; Sankalp Badges</h3>
          <span v-if="nextBadge" class="badge badge-gold">
            Next: {{ nextBadge.title }} ({{ nextBadge.current }}/{{ nextBadge.target }})
          </span>
        </div>
        <div class="badges-grid">
          <div
            v-for="b in data.badges"
            :key="b.id"
            class="honor-card"
            :class="{ unlocked: b.unlocked }"
          >
            <div class="honor-ico">
              <HeritageIcon :name="b.unlocked ? 'award' : 'shield'" :size="22" />
            </div>
            <div style="flex: 1">
              <strong>{{ b.title }}</strong>
              <p>{{ b.desc }}</p>
              <div v-if="!b.unlocked && b.target" style="margin-top: 8px">
                <div class="progress-track" style="height: 5px">
                  <div class="progress-fill" :style="{ width: Math.round((b.current / b.target) * 100) + '%' }"></div>
                </div>
              </div>
              <div style="display: flex; gap: 8px; align-items: center; margin-top: 8px; flex-wrap: wrap">
                <span class="badge" :class="b.unlocked ? 'badge-success' : 'badge-neutral'">
                  {{ b.unlocked ? 'Earned' : `${b.current || 0}/${b.target || 1}` }}
                </span>
                <button
                  v-if="b.unlocked"
                  type="button"
                  class="btn btn-outline btn-sm"
                  style="padding: 3px 8px; font-size: 0.72rem"
                  @click="downloadAchievementCard(b)"
                >
                  <HeritageIcon name="download" :size="12" /> Share Card
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<style scoped>
.rank-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 18px;
  flex-wrap: wrap;
}
.rank-sub {
  font-size: 0.85rem;
  color: var(--text-secondary);
  margin-top: 4px;
}
.focus-pills {
  display: grid;
  grid-template-columns: repeat(4, minmax(66px, 1fr));
  gap: 10px;
  text-align: center;
}
.focus-pills > div {
  padding: 10px 12px;
  border-radius: 12px;
  border: 1px solid var(--border);
  background: var(--bg-surface);
}
.focus-pills strong {
  display: block;
  font-family: var(--font-display);
  font-size: 1.15rem;
  color: var(--sindoor);
}
.focus-pills span {
  font-size: 0.7rem;
  color: var(--text-muted);
}
.tier-ladder {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 8px;
  margin-top: 16px;
}
.tier-step {
  padding: 10px 8px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: var(--bg-inset);
  text-align: center;
  opacity: 0.55;
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.tier-step.reached {
  opacity: 1;
  background: var(--bg-surface);
  border-color: var(--border-strong);
}
.tier-step.current {
  border-color: var(--gold);
  box-shadow: 0 0 0 2px rgba(182, 138, 45, 0.22);
}
.tier-lv,
.tier-xp {
  font-size: 0.7rem;
  color: var(--text-muted);
}
.tier-step strong {
  font-size: 0.84rem;
  color: var(--text-primary);
}
.card-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 14px;
}
.head-sub {
  font-size: 0.8rem;
  color: var(--text-muted);
  margin-top: 2px;
}
.wk-stats {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 10px;
  text-align: center;
  margin-bottom: 16px;
}
.wk-stats > div {
  padding: 12px 8px;
  border-radius: 12px;
  border: 1px solid var(--border);
  background: var(--bg-inset);
}
.wk-stats strong {
  display: block;
  font-family: var(--font-display);
  font-size: 1.25rem;
  color: var(--sindoor);
}
.wk-stats span {
  font-size: 0.72rem;
  color: var(--text-muted);
}
.wk-bottom {
  display: grid;
  grid-template-columns: 1.2fr 0.8fr;
  gap: 16px;
  padding-top: 14px;
  border-top: 1px dashed var(--border);
}
.wk-col {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.wk-goal-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 12px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: var(--bg-inset);
  font-size: 0.86rem;
  color: var(--text-primary);
}
.wk-goal-row:hover {
  border-color: var(--gold);
}
.wk-note p {
  font-size: 0.84rem;
  color: var(--text-secondary);
  margin-top: 4px;
}
.an-top {
  display: grid;
  grid-template-columns: 0.9fr 1.1fr;
  gap: 18px;
}
.donut-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 18px;
}
.an-mini-stats {
  width: 100%;
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
  text-align: center;
  padding-top: 14px;
  border-top: 1px solid var(--border);
}
.an-mini-stats strong {
  display: block;
  font-family: var(--font-display);
  font-size: 1.35rem;
  color: var(--sindoor);
}
.an-mini-stats span {
  font-size: 0.74rem;
  color: var(--text-muted);
}
.an-mid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
  margin-top: 18px;
}
.cat-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.cat-row {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 0.88rem;
}
.badges-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
}
.honor-card {
  display: flex;
  gap: 12px;
  padding: 16px;
  border-radius: 14px;
  border: 1px solid var(--border);
  background: var(--bg-inset);
  opacity: 0.72;
}
.honor-card.unlocked {
  opacity: 1;
  background: linear-gradient(155deg, var(--bg-surface), var(--gold-soft));
  border-color: var(--border-strong);
}
.honor-ico {
  width: 44px;
  height: 44px;
  border-radius: 12px;
  background: var(--gold-soft);
  color: var(--gold);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.honor-card p {
  font-size: 0.8rem;
  color: var(--text-secondary);
  margin-top: 3px;
}
@media (max-width: 1020px) {
  .tier-ladder,
  .wk-stats {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
  .wk-bottom,
  .an-top,
  .an-mid,
  .badges-grid {
    grid-template-columns: 1fr;
  }
}
@media (max-width: 560px) {
  .focus-pills,
  .tier-ladder,
  .wk-stats {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
.wk-narrative {
  margin: 14px 0 6px;
  padding: 14px 16px;
  border-radius: 12px;
  background: color-mix(in srgb, var(--gold) 10%, var(--bg-surface-muted));
  border-left: 3px solid var(--gold);
}
</style>
