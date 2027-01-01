<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import BrandCrest from '@/components/Common/BrandCrest.vue'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'
import { celebrate } from '@/utils/celebrate'
import { track } from '@/utils/telemetry'

const STORAGE_KEY = 'sankalp_guest_workspace_v1'
const today = new Date().toISOString().slice(0, 10)

const state = ref({
  habits: [
    { id: 1, title: '20 min morning breath or walk', pillar: 'kama', doneDates: [] },
    { id: 2, title: '45 min distraction-free focus', pillar: 'artha', doneDates: [] },
    { id: 3, title: 'Evening 3-line gratitude note', pillar: 'moksha', doneDates: [] }
  ],
  goals: [
    { id: 1, title: 'Build a calm morning routine', pillar: 'dharma', progress: 25 }
  ]
})

const newHabit = ref('')
const newGoal = ref('')

onMounted(() => {
  track('guest_mode_started')
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (raw) {
      const parsed = JSON.parse(raw)
      if (parsed && Array.isArray(parsed.habits) && Array.isArray(parsed.goals)) {
        state.value = parsed
      }
    }
  } catch {
    // ignore storage errors
  }
})

watch(
  state,
  (val) => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(val))
    } catch {
      // ignore
    }
  },
  { deep: true }
)

const doneCount = computed(
  () => state.value.habits.filter((h) => h.doneDates.includes(today)).length
)

function toggleHabit(h) {
  if (h.doneDates.includes(today)) {
    h.doneDates = h.doneDates.filter((d) => d !== today)
  } else {
    h.doneDates.push(today)
    celebrate({ xp: 10, label: h.title, tone: 'tick' })
  }
}

function addHabit() {
  const title = newHabit.value.trim()
  if (!title || state.value.habits.length >= 8) return
  state.value.habits.push({ id: Date.now(), title, pillar: 'dharma', doneDates: [] })
  newHabit.value = ''
}

function addGoal() {
  const title = newGoal.value.trim()
  if (!title || state.value.goals.length >= 5) return
  state.value.goals.push({ id: Date.now(), title, pillar: 'artha', progress: 0 })
  newGoal.value = ''
}

function bumpGoal(g) {
  g.progress = Math.min(100, g.progress + 25)
  if (g.progress === 100) celebrate({ xp: 100, label: g.title, tone: 'complete', intense: true })
}
</script>

<template>
  <div class="guest-page">
    <header class="guest-nav">
      <div class="container guest-nav-inner">
        <router-link to="/"><BrandCrest :size="34" :show-sub="false" /></router-link>
        <div class="guest-nav-actions">
          <span class="badge badge-gold guest-mode-pill">Guest Mode</span>
          <router-link to="/register" class="btn btn-primary btn-sm">Sync Free</router-link>
        </div>
      </div>
    </header>

    <main class="container guest-body">
      <div class="manuscript-panel guest-banner">
        <div>
          <h2>Try Sankalp Instantly — Zero Signup</h2>
          <p>Everything below is saved right inside this browser. Create a free account anytime to sync across devices, join Vrata challenges, and unlock Sangha circles.</p>
        </div>
        <router-link to="/register" class="btn btn-peacock btn-sm">Save &amp; Sync Free →</router-link>
      </div>

      <div class="guest-grid">
        <section class="surface-card card-pad">
          <div class="g-head">
            <h3>Today’s Sadhana</h3>
            <span class="badge badge-gold">{{ doneCount }} / {{ state.habits.length }} done</span>
          </div>
          <ul class="g-list">
            <li v-for="h in state.habits" :key="h.id" class="g-row" @click="toggleHabit(h)">
              <input
                type="checkbox"
                :aria-label="`Mark ${h.title} complete`"
                :checked="h.doneDates.includes(today)"
                @change.stop="toggleHabit(h)"
              />
              <span :class="{ done: h.doneDates.includes(today) }">{{ h.title }}</span>
              <span class="badge" :class="`badge-${h.pillar}`">{{ h.pillar }}</span>
            </li>
          </ul>
          <form class="g-add" @submit.prevent="addHabit">
            <input
              v-model="newHabit"
              class="input"
              placeholder="Add a daily ritual..."
              aria-label="Add a daily ritual"
              maxlength="80"
            />
            <button class="btn btn-primary btn-sm" type="submit" aria-label="Add daily ritual">
              <HeritageIcon name="plus" :size="14" />
            </button>
          </form>
        </section>

        <section class="surface-card card-pad">
          <div class="g-head">
            <h3>Active Sankalps</h3>
            <span class="badge badge-neutral">{{ state.goals.length }} / 5 guest slots</span>
          </div>
          <div class="g-goals">
            <div v-for="g in state.goals" :key="g.id" class="g-goal-card">
              <div class="g-goal-top">
                <strong>{{ g.title }}</strong>
                <span>{{ g.progress }}%</span>
              </div>
              <div class="progress-track" style="height: 8px; margin: 8px 0">
                <div class="progress-fill" :class="{ done: g.progress === 100 }" :style="{ width: g.progress + '%' }"></div>
              </div>
              <button v-if="g.progress < 100" class="btn btn-outline btn-sm" @click="bumpGoal(g)">+25% Progress</button>
              <span v-else class="badge badge-success">Completed!</span>
            </div>
          </div>
          <form class="g-add" @submit.prevent="addGoal">
            <input
              v-model="newGoal"
              class="input"
              placeholder="Add a personal goal..."
              aria-label="Add a personal goal"
              maxlength="100"
            />
            <button class="btn btn-peacock btn-sm" type="submit" aria-label="Add personal goal">
              <HeritageIcon name="plus" :size="14" />
            </button>
          </form>
        </section>
      </div>
    </main>
  </div>
</template>

<style scoped>
.guest-nav {
  background: var(--bg-surface);
  border-bottom: 1px solid var(--border);
}
.guest-nav-inner {
  min-height: 64px;
  padding-top: 8px;
  padding-bottom: 8px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px 12px;
}
.guest-nav-actions {
  display: flex;
  gap: 8px;
  align-items: center;
  flex-shrink: 0;
}
.guest-body {
  padding: 28px 20px 48px;
}
.guest-banner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
  padding: 20px 24px;
  margin-bottom: 20px;
}
.guest-banner p {
  font-size: 0.9rem;
  color: var(--text-secondary);
  margin-top: 4px;
}
.guest-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
}
.g-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}
.g-list {
  list-style: none;
  padding: 0;
  margin: 0 0 14px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.g-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 10px;
  background: var(--bg-surface-muted);
  cursor: pointer;
}
.g-row span.done {
  text-decoration: line-through;
  opacity: 0.55;
}
.g-row .badge {
  margin-left: auto;
}
.g-goals {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-bottom: 14px;
}
.g-goal-card {
  padding: 12px;
  border-radius: 10px;
  background: var(--bg-surface-muted);
}
.g-goal-top {
  display: flex;
  justify-content: space-between;
  font-size: 0.92rem;
}
.g-add {
  display: flex;
  gap: 8px;
}
@media (max-width: 760px) {
  .guest-grid {
    grid-template-columns: 1fr;
  }
}
</style>
