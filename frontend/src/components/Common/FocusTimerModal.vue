<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useGoalsStore } from '@/stores/goals'
import { useWorkspaceStore } from '@/stores/workspace'
import { useAppStore } from '@/stores/app'
import { extractError } from '@/services/api'
import { celebrate } from '@/utils/celebrate'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'

const props = defineProps({
  open: { type: Boolean, default: false }
})
const emit = defineEmits(['close', 'tick'])

const goalsStore = useGoalsStore()
const ws = useWorkspaceStore()
const app = useAppStore()

const PRESETS = [
  { label: '5m Breath', mins: 5 },
  { label: '15m Quick', mins: 15 },
  { label: '25m Dhyana', mins: 25 },
  { label: '50m Deep', mins: 50 }
]

const totalSeconds = ref(25 * 60)
const remaining = ref(25 * 60)
const running = ref(false)
const completed = ref(false)
const linkType = ref('') // '' | 'habit:<id>' | 'goal:<id>'
let timerHandle = null
const baseTitle = ref(typeof document !== 'undefined' ? document.title : 'Sankalp')

const radius = 84
const circumference = 2 * Math.PI * radius
const progressRatio = computed(() =>
  totalSeconds.value > 0 ? Math.min(1, Math.max(0, 1 - remaining.value / totalSeconds.value)) : 0
)
const dashOffset = computed(() => circumference * (1 - progressRatio.value))

const formatted = computed(() => {
  const mins = Math.floor(remaining.value / 60)
  const secs = remaining.value % 60
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`
})

const linkedHabit = computed(() => {
  if (!linkType.value.startsWith('habit:')) return null
  const id = Number(linkType.value.split(':')[1])
  return ws.habits.find((h) => h.id === id) || null
})

const linkedGoal = computed(() => {
  if (!linkType.value.startsWith('goal:')) return null
  const id = Number(linkType.value.split(':')[1])
  return goalsStore.goals.find((g) => g.id === id) || null
})

function syncParent() {
  emit('tick', {
    running: running.value,
    remaining: remaining.value,
    formatted: formatted.value,
    completed: completed.value
  })
}

function setPreset(mins) {
  stopTimer()
  completed.value = false
  totalSeconds.value = mins * 60
  remaining.value = mins * 60
  syncParent()
}

function stopTimer() {
  if (timerHandle) {
    clearInterval(timerHandle)
    timerHandle = null
  }
  running.value = false
  if (typeof document !== 'undefined') document.title = baseTitle.value
  syncParent()
}

function startTimer() {
  if (remaining.value <= 0) {
    remaining.value = totalSeconds.value
  }
  completed.value = false
  running.value = true
  baseTitle.value = document.title.replace(/^\d{2}:\d{2}\s·\s/, '')
  syncParent()
  timerHandle = setInterval(() => {
    if (remaining.value <= 1) {
      remaining.value = 0
      stopTimer()
      completed.value = true
      celebrate({ xp: 15, label: 'Dhyana Complete!', tone: 'focus', intense: true })
      app.toast('Focus session complete! Take a calm breath.', 'success', 5000)
      syncParent()
      return
    }
    remaining.value -= 1
    document.title = `${formatted.value} · ${baseTitle.value}`
    syncParent()
  }, 1000)
}

function toggleRun() {
  if (running.value) stopTimer()
  else startTimer()
}

function resetTimer() {
  stopTimer()
  completed.value = false
  remaining.value = totalSeconds.value
  syncParent()
}

async function markLinkedHabitDone() {
  if (!linkedHabit.value) return
  const today = new Date().toISOString().slice(0, 10)
  try {
    if (!linkedHabit.value.weekStatus?.[today]) {
      await ws.toggleHabit(linkedHabit.value.id, today)
      celebrate({ xp: 10, label: `${linkedHabit.value.title} ✓`, tone: 'milestone' })
    } else {
      app.toast('Already checked off for today!', 'info')
    }
    goalsStore.fetchAnalytics().catch(() => {})
    completed.value = false
    emit('close')
  } catch (err) {
    app.toast(extractError(err, 'Could not mark habit complete.'), 'error')
  }
}

async function logFocusWin() {
  const focusName = linkedHabit.value?.title || linkedGoal.value?.title || 'Deep Focus Session'
  try {
    await ws.createEntry({
      title: `Completed ${Math.round(totalSeconds.value / 60)}m focus: ${focusName}`,
      entryDate: new Date().toISOString().slice(0, 10),
      mood: 'determined',
      goalId: linkedGoal.value?.id || null,
      wins: `Finished a dedicated ${Math.round(totalSeconds.value / 60)}-minute Dhyana focus block.`
    })
    celebrate({ xp: 20, label: 'Swadhyaya logged!', tone: 'milestone' })
    app.toast('Focus win recorded in Swadhyaya journal.', 'success')
    goalsStore.fetchAnalytics().catch(() => {})
    completed.value = false
    emit('close')
  } catch (err) {
    app.toast(extractError(err, 'Could not log reflection.'), 'error')
  }
}

function onOpenFocus(e) {
  const d = e?.detail || {}
  if (d.minutes && !running.value) setPreset(Number(d.minutes))
  if (d.habitId) linkType.value = `habit:${d.habitId}`
  else if (d.goalId) linkType.value = `goal:${d.goalId}`
}

watch(
  () => props.open,
  async (val) => {
    if (val) {
      if (!ws.habits.length) ws.fetchHabits().catch(() => {})
      if (!goalsStore.goals.length) goalsStore.fetchGoals().catch(() => {})
    }
  }
)

onMounted(() => {
  window.addEventListener('sankalp:open-focus', onOpenFocus)
})

onUnmounted(() => {
  stopTimer()
  window.removeEventListener('sankalp:open-focus', onOpenFocus)
})
</script>

<template>
  <div v-if="open" class="ft-backdrop" @click.self="emit('close')">
    <div class="ft-modal manuscript-panel" role="dialog" aria-modal="true" aria-label="Dhyana Focus Timer">
      <div class="ft-head">
        <div>
          <span class="badge badge-gold">Dhyana Mode</span>
          <h3 style="margin-top: 6px">Deep Focus Session</h3>
        </div>
        <button type="button" class="icon-btn" aria-label="Minimize timer" title="Minimize to topbar" @click="emit('close')">
          <HeritageIcon name="x" :size="17" />
        </button>
      </div>

      <div class="ft-presets">
        <button
          v-for="p in PRESETS"
          :key="p.mins"
          type="button"
          class="ft-preset"
          :class="{ active: totalSeconds === p.mins * 60 && !running }"
          :disabled="running"
          @click="setPreset(p.mins)"
        >
          {{ p.label }}
        </button>
      </div>

      <div class="ft-ring-wrap">
        <svg class="ft-ring" viewBox="0 0 200 200">
          <circle cx="100" cy="100" :r="radius" class="ft-track" />
          <circle
            cx="100"
            cy="100"
            :r="radius"
            class="ft-progress"
            :stroke-dasharray="circumference"
            :stroke-dashoffset="dashOffset"
          />
        </svg>
        <div class="ft-center">
          <div class="ft-time">{{ formatted }}</div>
          <div class="ft-sub">
            {{ completed ? 'Siddha!' : running ? 'Stay present…' : 'Ready when you are' }}
          </div>
        </div>
      </div>

      <div class="field" style="margin-bottom: 14px">
        <label for="ft-link">Anchor to a Sankalp or Sadhana (optional)</label>
        <select id="ft-link" v-model="linkType" class="select">
          <option value="">Open-ended focus</option>
          <optgroup v-if="ws.habits.length" label="Daily Sadhana">
            <option v-for="h in ws.habits" :key="`h-${h.id}`" :value="`habit:${h.id}`">
              🔥 {{ h.title }}
            </option>
          </optgroup>
          <optgroup v-if="goalsStore.goals.length" label="Sankalp Goals">
            <option v-for="g in goalsStore.goals.filter((x) => x.status !== 'completed')" :key="`g-${g.id}`" :value="`goal:${g.id}`">
              🎯 {{ g.title }}
            </option>
          </optgroup>
        </select>
      </div>

      <div v-if="completed" class="ft-complete">
        <p><strong>Session Complete.</strong> Lock your progress in while the momentum is warm:</p>
        <div class="ft-actions">
          <button v-if="linkedHabit" type="button" class="btn btn-primary" @click="markLinkedHabitDone">
            <HeritageIcon name="check" :size="15" /> Mark Ritual Done
          </button>
          <button type="button" class="btn btn-gold" @click="logFocusWin">
            <HeritageIcon name="book" :size="15" /> Log Win (+20 XP)
          </button>
          <button type="button" class="btn btn-outline" @click="resetTimer">Again</button>
        </div>
      </div>

      <div v-else class="ft-actions">
        <button type="button" class="btn btn-primary" style="min-width: 150px" @click="toggleRun">
          <HeritageIcon :name="running ? 'clock' : 'flame'" :size="16" />
          {{ running ? 'Pause' : remaining < totalSeconds ? 'Resume' : 'Begin Focus' }}
        </button>
        <button type="button" class="btn btn-outline" @click="resetTimer">Reset</button>
        <button type="button" class="btn btn-ghost btn-sm" @click="emit('close')">
          {{ running ? 'Keep in Background' : 'Close' }}
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.ft-backdrop {
  position: fixed;
  inset: 0;
  z-index: 960;
  background: rgba(15, 22, 23, 0.58);
  backdrop-filter: blur(5px);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 16px;
}
.ft-modal {
  width: 100%;
  max-width: 440px;
}
.ft-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 14px;
}
.ft-presets {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 6px;
  margin-bottom: 18px;
}
.ft-preset {
  padding: 7px 6px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: var(--bg-inset);
  color: var(--text-secondary);
  font-size: 0.76rem;
  font-weight: 700;
  transition: all var(--t-fast);
}
.ft-preset:hover:not(:disabled) {
  border-color: var(--gold);
  color: var(--sindoor);
}
.ft-preset.active {
  background: var(--bg-surface);
  border-color: var(--gold);
  color: var(--sindoor);
  box-shadow: var(--shadow-sm);
}
.ft-ring-wrap {
  position: relative;
  width: 210px;
  height: 210px;
  margin: 0 auto 18px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.ft-ring {
  width: 210px;
  height: 210px;
  transform: rotate(-90deg);
}
.ft-track {
  fill: none;
  stroke: var(--border);
  stroke-width: 10;
}
.ft-progress {
  fill: none;
  stroke: var(--saffron);
  stroke-width: 10;
  stroke-linecap: round;
  transition: stroke-dashoffset 0.5s ease;
}
.ft-center {
  position: absolute;
  text-align: center;
}
.ft-time {
  font-size: 2.55rem;
  font-weight: 800;
  font-variant-numeric: tabular-nums;
  letter-spacing: -0.02em;
  color: var(--text-primary);
  line-height: 1;
}
.ft-sub {
  margin-top: 6px;
  font-size: 0.8rem;
  color: var(--text-muted);
  font-weight: 600;
}
.ft-actions {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.ft-complete p {
  font-size: 0.86rem;
  color: var(--text-secondary);
  text-align: center;
  margin-bottom: 12px;
}
@media (max-width: 480px) {
  .ft-presets {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
