<script setup>
import { computed, onMounted } from 'vue'
import { useGoalsStore } from '@/stores/goals'
import { PILLARS } from '@/stores/app'
import Charts from '@/components/Common/Charts.vue'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'

const goalsStore = useGoalsStore()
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

onMounted(() => goalsStore.fetchAnalytics())
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1>Drishti — Insights &amp; Honors</h1>
        <p>Clear vision into your balance, discipline, and earned Sanskrit badges.</p>
      </div>
      <span v-if="data?.cached" class="badge badge-gold">Served from Cache</span>
    </div>

    <div v-if="!data" class="loading-state"><div class="spinner"></div></div>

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
            :items="(data.weeklyMomentum || []).map((d) => ({ label: d.label, value: d.completed, total: Math.max(1, d.total) }))"
          />
        </div>

        <div class="surface-card card-pad">
          <h3 style="margin-bottom: 14px">Category Spread</h3>
          <div v-if="!categoryRows.length" style="color: var(--text-muted)">Add goals to see breakdown.</div>
          <div v-else class="cat-list">
            <div v-for="[cat, cnt] in categoryRows" :key="cat" class="cat-row">
              <span style="text-transform: capitalize; font-weight: 600">{{ cat }}</span>
              <div class="progress-track" style="flex: 1">
                <div class="progress-fill" :style="{ width: Math.round((cnt / Math.max(1, summary.totalGoals)) * 100) + '%' }"></div>
              </div>
              <strong>{{ cnt }}</strong>
            </div>
          </div>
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
            <div>
              <strong>{{ b.title }}</strong>
              <p>{{ b.desc }}</p>
              <span class="badge" :class="b.unlocked ? 'badge-success' : 'badge-neutral'" style="margin-top: 6px">
                {{ b.unlocked ? 'Earned' : 'In Progress' }}
              </span>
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
