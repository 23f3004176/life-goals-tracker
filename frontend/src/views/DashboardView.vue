<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useAppStore, PILLARS } from '@/stores/app'
import { useGoalsStore } from '@/stores/goals'
import { extractError } from '@/services/api'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'
import Charts from '@/components/Common/Charts.vue'
import GoalFormModal from '@/components/Goals/GoalFormModal.vue'

const router = useRouter()
const auth = useAuthStore()
const app = useAppStore()
const goalsStore = useGoalsStore()

const loading = ref(true)
const showCreateModal = ref(false)

const greeting = computed(() => {
  const hr = new Date().getHours()
  if (hr < 12) return 'Suprabhat'
  if (hr < 17) return 'Namaste'
  return 'Shubh Sandhya'
})

const summary = computed(() => goalsStore.analytics?.summary || {})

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
    await goalsStore.fetchAnalytics()
    if (!app.quotes.length) await app.fetchQuotes()
  } catch (err) {
    app.toast(extractError(err, 'Could not load dashboard metrics.'), 'error')
  } finally {
    loading.value = false
  }
}

async function handleCreate(payload, done) {
  try {
    await goalsStore.createGoal(payload)
    showCreateModal.value = false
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
      <div style="display: flex; gap: 10px; flex-wrap: wrap">
        <button class="btn btn-outline" @click="router.push('/app/templates')">
          <HeritageIcon name="scroll" :size="16" /> Browse Blueprints
        </button>
        <button class="btn btn-primary" @click="showCreateModal = true">
          <HeritageIcon name="plus" :size="16" /> New Sankalp
        </button>
      </div>
    </div>

    <!-- Daily Subhashita Banner -->
    <section v-if="app.currentQuote" class="manuscript-panel dash-quote">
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

    <div v-if="loading" class="loading-state">
      <div class="spinner"></div>
      <span>Gathering your Samiksha...</span>
    </div>

    <template v-else>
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
            <div class="kpi-sub">{{ summary.overdueGoals || 0 }} needing timeline review</div>
          </div>
          <div class="kpi-icon badge-artha"><HeritageIcon name="chart" :size="20" /></div>
        </div>
        <div class="surface-card kpi-card">
          <div>
            <div class="kpi-label">Best Sadhana Streak</div>
            <div class="kpi-value">{{ summary.bestStreak || 0 }}d</div>
            <div class="kpi-sub">{{ summary.journalCount || 0 }} Swadhyaya reflections</div>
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
            <span class="badge badge-gold" v-if="goalsStore.analytics?.cached">{{ cacheLabel }}</span>
          </div>
          <div class="quick-grid">
            <button class="quick-tile" @click="showCreateModal = true">
              <HeritageIcon name="plus" :size="20" />
              <strong>New Sankalp</strong>
              <span>Create a goal with milestones</span>
            </button>
            <button class="quick-tile" @click="router.push('/app/sadhana')">
              <HeritageIcon name="flame" :size="20" />
              <strong>Log Sadhana</strong>
              <span>Check off today's habits</span>
            </button>
            <button class="quick-tile" @click="router.push('/app/journal')">
              <HeritageIcon name="book" :size="20" />
              <strong>Swadhyaya</strong>
              <span>Record gratitude &amp; lessons</span>
            </button>
            <button class="quick-tile" @click="router.push('/app/analytics')">
              <HeritageIcon name="award" :size="20" />
              <strong>Drishti &amp; Badges</strong>
              <span>Review growth &amp; honors</span>
            </button>
          </div>
        </div>
      </div>
    </template>

    <GoalFormModal :open="showCreateModal" @close="showCreateModal = false" @save="handleCreate" />
  </div>
</template>

<style scoped>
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
  align-items: center;
  margin-bottom: 16px;
}
.card-head h3 {
  font-size: 1.06rem;
}
.card-link {
  font-size: 0.82rem;
  font-weight: 700;
  color: var(--sindoor);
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
  padding: 20px 0;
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
@media (max-width: 960px) {
  .dash-grid {
    grid-template-columns: 1fr;
  }
}
@media (max-width: 560px) {
  .quick-grid {
    grid-template-columns: 1fr;
  }
}
</style>
