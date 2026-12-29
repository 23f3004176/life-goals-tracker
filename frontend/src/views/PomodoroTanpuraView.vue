<script setup>
import { ref, computed, onUnmounted } from 'vue'
import BrandCrest from '@/components/Common/BrandCrest.vue'
import LanguagePicker from '@/components/Common/LanguagePicker.vue'
import SoundscapeMixer from '@/components/Common/SoundscapeMixer.vue'
import { playTempleBell } from '@/utils/soundscape'

const PRESETS = [
  { label: '5m Breath', seconds: 300 },
  { label: '25m Focus', seconds: 1500 },
  { label: '50m Deep', seconds: 3000 },
  { label: '10m Rest', seconds: 600 }
]

const totalSeconds = ref(1500)
const left = ref(1500)
const running = ref(false)
const intention = ref('')
let handle = null

const formatted = computed(() => {
  const m = Math.floor(left.value / 60)
  const s = left.value % 60
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
})

const progressPct = computed(() => {
  if (!totalSeconds.value) return 0
  return Math.round(((totalSeconds.value - left.value) / totalSeconds.value) * 100)
})

function pickPreset(sec) {
  clearInterval(handle)
  running.value = false
  totalSeconds.value = sec
  left.value = sec
}

function toggleTimer() {
  if (running.value) {
    clearInterval(handle)
    running.value = false
    return
  }
  running.value = true
  handle = setInterval(() => {
    if (left.value <= 1) {
      clearInterval(handle)
      running.value = false
      left.value = totalSeconds.value
      try { playTempleBell() } catch { /* audio optional */ }
    } else {
      left.value -= 1
    }
  }, 1000)
}

function resetTimer() {
  clearInterval(handle)
  running.value = false
  left.value = totalSeconds.value
}

onUnmounted(() => clearInterval(handle))
</script>

<template>
  <div class="pt-page min-h-dvh">
    <header class="pt-nav">
      <div class="container nav-row">
        <router-link to="/"><BrandCrest :size="36" /></router-link>
        <div class="nav-right">
          <LanguagePicker compact />
          <router-link to="/tools/brahma-muhurta-calculator" class="btn btn-outline btn-sm">Brahma Muhurta</router-link>
          <router-link to="/register" class="btn btn-primary btn-sm">Save Streaks</router-link>
        </div>
      </div>
    </header>

    <main class="container pt-main">
      <div class="pt-head">
        <span class="badge badge-gold">Free Web Audio Focus Tool</span>
        <h1>Pomodoro + Tanpura Studio</h1>
        <p>Zero login, zero ads. Blend Tanpura, Brown Noise, and Night Rain with a serene singing-bowl timer.</p>
      </div>

      <section class="manuscript-panel pt-card">
        <div class="pt-presets">
          <button
            v-for="p in PRESETS"
            :key="p.label"
            type="button"
            class="btn btn-sm"
            :class="totalSeconds === p.seconds ? 'btn-primary' : 'btn-outline'"
            @click="pickPreset(p.seconds)"
          >
            {{ p.label }}
          </button>
        </div>

        <div class="pt-clock">
          <strong aria-live="polite">{{ formatted }}</strong>
          <div class="progress-track" style="height: 8px; max-width: 320px; margin: 12px auto 0">
            <div class="progress-fill" :class="{ done: progressPct >= 100 }" :style="{ width: progressPct + '%' }"></div>
          </div>
        </div>

        <div class="field" style="max-width: 420px; margin: 0 auto 16px">
          <label for="pt-intent">Single Intention (Optional)</label>
          <input id="pt-intent" v-model="intention" class="input" placeholder="e.g., Revise Chapter 4 calmly" />
        </div>

        <div class="pt-actions">
          <button type="button" class="btn btn-primary btn-lg" @click="toggleTimer">
            {{ running ? 'Pause' : 'Start Focus' }}
          </button>
          <button type="button" class="btn btn-outline btn-lg" @click="resetTimer">Reset</button>
        </div>

        <div style="margin-top: 22px">
          <SoundscapeMixer />
        </div>
      </section>
    </main>
  </div>
</template>

<style scoped>
.pt-nav {
  border-bottom: 1px solid var(--border);
  background: var(--bg-surface);
  padding: 12px 0;
}
.nav-row,
.nav-right {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
}
.pt-main {
  max-width: 720px;
  padding: 40px 20px 64px;
}
.pt-head {
  text-align: center;
  margin-bottom: 24px;
}
.pt-head h1 {
  margin: 10px 0 8px;
  font-size: clamp(1.8rem, 3.8vw, 2.5rem);
}
.pt-head p {
  color: var(--text-secondary);
}
.pt-card {
  padding: 26px 22px;
}
.pt-presets {
  display: flex;
  gap: 8px;
  justify-content: center;
  flex-wrap: wrap;
}
.pt-clock {
  text-align: center;
  margin: 26px 0 18px;
}
.pt-clock strong {
  font-family: var(--font-display);
  font-size: clamp(3rem, 11vw, 5rem);
  font-variant-numeric: tabular-nums;
  letter-spacing: 0.04em;
  color: var(--text-primary);
}
.pt-actions {
  display: flex;
  gap: 10px;
  justify-content: center;
  flex-wrap: wrap;
}
</style>
