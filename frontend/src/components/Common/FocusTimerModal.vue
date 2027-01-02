<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useGoalsStore } from '@/stores/goals'
import { useWorkspaceStore } from '@/stores/workspace'
import { useAppStore } from '@/stores/app'
import api, { extractError } from '@/services/api'
import { celebrate } from '@/utils/celebrate'
import { acquireWakeLock, releaseWakeLock } from '@/utils/wakeLock'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'
import SoundscapeMixer from '@/components/Common/SoundscapeMixer.vue'

const TIMER_KEY = 'sankalp_focus_timer'
const soundOpen = ref(false)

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
let endTimestamp = null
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

function persistState() {
  try {
    if (running.value && endTimestamp) {
      localStorage.setItem(
        TIMER_KEY,
        JSON.stringify({
          endTimestamp,
          totalSeconds: totalSeconds.value,
          linkType: linkType.value
        })
      )
    } else {
      localStorage.removeItem(TIMER_KEY)
    }
  } catch {
    // ignore storage quota errors
  }
}

function syncParent() {
  emit('tick', {
    running: running.value,
    remaining: remaining.value,
    formatted: formatted.value,
    completed: completed.value
  })
}

async function recordCompletedSession() {
  const mins = Math.max(1, Math.round(totalSeconds.value / 60))
  const label = linkedHabit.value?.title || linkedGoal.value?.title || `${mins}m Dhyana Focus`
  try {
    await api.post('/focus/sessions', {
      durationMinutes: mins,
      label,
      goalId: linkedGoal.value?.id || linkedHabit.value?.goalId || null,
      habitId: linkedHabit.value?.id || null
    })
    goalsStore.fetchAnalytics().catch(() => {})
  } catch {
    // keep completion UX smooth even if logging fails transiently
  }
}

function finishSession() {
  remaining.value = 0
  endTimestamp = null
  stopTimer()
  completed.value = true
  persistState()
  celebrate({ xp: 15, label: 'Dhyana Complete!', tone: 'focus', intense: true })
  app.toast('Focus session saved! Take a calm breath.', 'success', 5000)
  recordCompletedSession()
  syncParent()
}

function setPreset(mins) {
  stopTimer()
  completed.value = false
  totalSeconds.value = mins * 60
  remaining.value = mins * 60
  persistState()
  syncParent()
}

function stopTimer() {
  if (timerHandle) {
    clearInterval(timerHandle)
    timerHandle = null
  }
  running.value = false
  releaseWakeLock()
  if (typeof document !== 'undefined') document.title = baseTitle.value
  persistState()
  syncParent()
}

function startCountdownInterval() {
  if (timerHandle) clearInterval(timerHandle)
  timerHandle = setInterval(() => {
    const left = endTimestamp ? Math.max(0, Math.ceil((endTimestamp - Date.now()) / 1000)) : remaining.value - 1
    if (left <= 0) {
      finishSession()
      return
    }
    remaining.value = left
    if (typeof document !== 'undefined') {
      document.title = `${formatted.value} · ${baseTitle.value}`
    }
    syncParent()
  }, 1000)
}

function startTimer() {
  if (remaining.value <= 0) {
    remaining.value = totalSeconds.value
  }
  completed.value = false
  running.value = true
  acquireWakeLock()
  endTimestamp = Date.now() + remaining.value * 1000
  if (typeof document !== 'undefined') {
    baseTitle.value = document.title.replace(/^\d{2}:\d{2}\s·\s/, '')
  }
  persistState()
  syncParent()
  startCountdownInterval()
}

function toggleRun() {
  if (running.value) stopTimer()
  else startTimer()
}

function resetTimer() {
  stopTimer()
  endTimestamp = null
  completed.value = false
  remaining.value = totalSeconds.value
  persistState()
  syncParent()
}

async function markLinkedHabitDone() {
  if (!linkedHabit.value) return
  const today = ws.today || new Date().toISOString().slice(0, 10)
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
      entryDate: ws.today || new Date().toISOString().slice(0, 10),
      mood: 'determined',
      goalId: linkedGoal.value?.id || linkedHabit.value?.goalId || null,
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

function restoreTimerFromStorage() {
  try {
    const raw = localStorage.getItem(TIMER_KEY)
    if (!raw) return
    const saved = JSON.parse(raw)
    if (!saved?.endTimestamp || !saved?.totalSeconds) return
    totalSeconds.value = Number(saved.totalSeconds)
    linkType.value = saved.linkType || ''
    const left = Math.ceil((Number(saved.endTimestamp) - Date.now()) / 1000)
    if (left > 0) {
      remaining.value = left
      endTimestamp = Number(saved.endTimestamp)
      running.value = true
      syncParent()
      startCountdownInterval()
    } else {
      localStorage.removeItem(TIMER_KEY)
      finishSession()
    }
  } catch {
    // ignore invalid persisted data
  }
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

watch(linkType, () => {
  if (running.value) persistState()
})

onMounted(() => {
  window.addEventListener('sankalp:open-focus', onOpenFocus)
  restoreTimerFromStorage()
})

onUnmounted(() => {
  if (timerHandle) {
    clearInterval(timerHandle)
    timerHandle = null
  }
  window.removeEventListener('sankalp:open-focus', onOpenFocus)
})
</script>

<template>
  <div v-if="open" class="ft-backdrop" @click.self="emit('close')">
    <div class="ft-modal manuscript-panel" role="dialog" aria-modal="true" aria-label="Dhyana Focus Timer">
      <div class="ft-head">
        <div>
          <span class="badge badge-gold">Dhyana Mode</span>
          <h3 style="margin-top: 5px">Deep Focus Session</h3>
        </div>
        <button type="button" class="icon-btn" aria-label="Minimize timer" title="Minimize to topbar" @click="emit('close')">
          <HeritageIcon name="x" :size="17" />
        </button>
      </div>

      <div class="ft-body">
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
              {{ completed ? 'Siddha! Saved (+15 XP)' : running ? 'Stay present…' : 'Ready when you are' }}
            </div>
          </div>
        </div>

        <div class="field ft-anchor-field">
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

        <div class="ft-sound-accordion">
          <button
            type="button"
            class="ft-sound-toggle"
            :aria-expanded="soundOpen"
            @click="soundOpen = !soundOpen"
          >
            <span class="ft-sound-title">
              <HeritageIcon name="volume" :size="15" />
              <span>Nada Ambient Soundscape</span>
            </span>
            <HeritageIcon
              name="chevron-down"
              :size="15"
              class="ft-sound-chev"
              :class="{ open: soundOpen }"
            />
          </button>
          <div v-if="soundOpen" class="ft-sound-panel">
            <SoundscapeMixer compact />
          </div>
        </div>
      </div>

      <div class="ft-foot">
        <div v-if="completed" class="ft-complete">
          <p><strong>Session Saved (+15 XP).</strong> Lock in your momentum:</p>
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
  </div>
</template>

<style scoped>
.ft-backdrop {
  position: fixed;
  inset: 0;
  z-index: 1050;
  background: rgba(15, 22, 23, 0.6);
  -webkit-backdrop-filter: blur(5px);
  backdrop-filter: blur(5px);
  display: flex;
  align-items: safe center;
  justify-content: center;
  padding: 14px;
  overflow-y: auto;
}
.ft-modal {
  width: 100%;
  max-width: 440px;
  max-height: calc(100dvh - 28px);
  padding: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.ft-modal::before {
  inset: 5px;
}
.ft-head {
  position: relative;
  z-index: 1;
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  padding: 16px 20px 12px;
  border-bottom: 1px solid var(--border);
  flex-shrink: 0;
}
.ft-body {
  position: relative;
  z-index: 1;
  padding: 14px 20px;
  overflow-y: auto;
  flex: 1 1 auto;
  min-height: 0;
}
.ft-foot {
  position: relative;
  z-index: 1;
  padding: 12px 20px 16px;
  border-top: 1px solid var(--border);
  background: var(--bg-inset);
  flex-shrink: 0;
}
.ft-presets {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 6px;
  margin-bottom: 14px;
}
.ft-preset {
  padding: 7px 4px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: var(--bg-inset);
  color: var(--text-secondary);
  font-size: 0.75rem;
  font-weight: 700;
  transition: all var(--t-fast);
  white-space: nowrap;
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
  width: 172px;
  height: 172px;
  margin: 0 auto 14px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.ft-ring {
  width: 172px;
  height: 172px;
  transform: rotate(-90deg);
}
.ft-track {
  fill: none;
  stroke: var(--border-strong);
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
  font-size: 2.2rem;
  font-weight: 800;
  font-variant-numeric: tabular-nums;
  letter-spacing: -0.02em;
  color: var(--text-primary);
  line-height: 1;
}
.ft-sub {
  margin-top: 5px;
  font-size: 0.76rem;
  color: var(--text-muted);
  font-weight: 600;
}
.ft-anchor-field {
  margin-bottom: 12px;
}
.ft-sound-accordion {
  border: 1px solid var(--border);
  border-radius: 12px;
  background: var(--bg-inset);
  overflow: hidden;
}
.ft-sound-toggle {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 10px 13px;
  border: 0;
  background: transparent;
  color: var(--text-primary);
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
}
.ft-sound-toggle:hover {
  color: var(--sindoor);
}
.ft-sound-title {
  display: inline-flex;
  align-items: center;
  gap: 7px;
}
.ft-sound-chev {
  transition: transform var(--t-fast);
  color: var(--text-muted);
}
.ft-sound-chev.open {
  transform: rotate(180deg);
}
.ft-sound-panel {
  padding: 6px 10px 10px;
  border-top: 1px solid var(--border);
}
.ft-sound-panel :deep(.nada-box) {
  border: 0;
  background: transparent;
  padding: 0;
}
.ft-sound-panel :deep(.nada-head strong) {
  display: none;
}
.ft-sound-panel :deep(.nada-head) {
  justify-content: flex-end;
  margin-bottom: 6px;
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
  margin-bottom: 10px;
}
@media (max-width: 480px) {
  .ft-head {
    padding: 14px 16px 10px;
  }
  .ft-body {
    padding: 12px 16px;
  }
  .ft-foot {
    padding: 10px 16px 14px;
  }
  .ft-presets {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .ft-ring-wrap,
  .ft-ring {
    width: 152px;
    height: 152px;
  }
  .ft-time {
    font-size: 1.9rem;
  }
  .ft-sub {
    font-size: 0.68rem;
    max-width: 104px;
    line-height: 1.25;
  }
}
</style>
