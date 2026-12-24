<script setup>
import { ref, computed, onMounted } from 'vue'
import { extractError } from '@/services/api'
import { useGoalsStore } from '@/stores/goals'
import { useAppStore, PILLARS } from '@/stores/app'
import Charts from '@/components/Common/Charts.vue'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'

const goalsStore = useGoalsStore()
const app = useAppStore()
const loading = ref(false)

const data = computed(() => goalsStore.analytics)
const summary = computed(() => data.value?.summary || {})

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

async function refresh() {
  loading.value = true
  try {
    await goalsStore.fetchAnalytics()
  } catch (err) {
    app.toast(extractError(err, 'Could not load Drishti analytics.'), 'error')
  } finally {
    loading.value = false
  }
}

function downloadAchievementCard(badge) {
  const canvas = document.createElement('canvas')
  canvas.width = 960
  canvas.height = 500
  const ctx = canvas.getContext('2d')
  if (!ctx) return

  const grad = ctx.createLinearGradient(0, 0, 960, 500)
  grad.addColorStop(0, '#143B40')
  grad.addColorStop(1, '#0F262A')
  ctx.fillStyle = grad
  ctx.fillRect(0, 0, 960, 500)

  ctx.strokeStyle = '#D9AA4E'
  ctx.lineWidth = 6
  ctx.strokeRect(24, 24, 912, 452)

  ctx.fillStyle = '#F0CA72'
  ctx.font = 'bold 24px Georgia, serif'
  ctx.textAlign = 'center'
  ctx.fillText('SANKALP · ACHIEVEMENT HONOR', 480, 110)

  ctx.fillStyle = '#FFF6E5'
  ctx.font = 'bold 54px Georgia, serif'
  ctx.fillText(badge.title, 480, 225)

  ctx.fillStyle = '#E6D7BE'
  ctx.font = '24px sans-serif'
  ctx.fillText(badge.desc, 480, 290)

  ctx.fillStyle = '#D9AA4E'
  ctx.font = 'italic 22px Georgia, serif'
  ctx.fillText(
    `${summary.value.completedGoals || 0} Goals Completed · ${summary.value.bestStreak || 0}d Best Streak · ${summary.value.avgProgress || 0}% Avg Progress`,
    480,
    380
  )

  ctx.fillStyle = '#CBBDA6'
  ctx.font = '18px sans-serif'
  ctx.fillText('sankalp · Purushartha Life Goals Tracker', 480, 435)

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
        <h1>Drishti — Insights &amp; Honors</h1>
        <p>Clear vision into your balance, discipline, and earned Sanskrit badges.</p>
      </div>
      <div style="display: flex; align-items: center; gap: 10px">
        <span v-if="data?.cached" class="badge badge-gold">
          {{ app.health?.services?.redis === 'connected' ? 'Redis Cached' : 'Cached' }}
        </span>
        <button class="btn btn-outline btn-sm" :disabled="loading" @click="refresh">
          <HeritageIcon name="refresh" :size="14" /> Refresh
        </button>
      </div>
    </div>

    <div v-if="!data || loading" class="loading-state"><div class="spinner"></div></div>

    <template v-else>
      <div class="an-top">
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
        <h3 style="margin-bottom: 16px">Achievements &amp; Sankalp Badges</h3>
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
              <div style="display: flex; gap: 8px; align-items: center; margin-top: 8px; flex-wrap: wrap">
                <span class="badge" :class="b.unlocked ? 'badge-success' : 'badge-neutral'">
                  {{ b.unlocked ? 'Earned' : 'In Progress' }}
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
  opacity: 0.6;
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
@media (max-width: 960px) {
  .an-top,
  .an-mid,
  .badges-grid {
    grid-template-columns: 1fr;
  }
}
</style>
