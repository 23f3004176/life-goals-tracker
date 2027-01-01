<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'

const props = defineProps({
  /** Contextual calm label explaining what is loading */
  title: { type: String, default: 'Preparing your sanctuary…' },
  subtitle: { type: String, default: '' },
  /** 'dashboard' | 'cards' | 'table' | 'split' | 'minimal' | 'wakeup' */
  variant: { type: String, default: 'cards' },
  /** Number of ghost cards for 'cards' variant */
  count: { type: Number, default: 4 },
  /** Show rotating Sanskrit Subhashita wisdom during wait */
  showWisdom: { type: Boolean, default: true }
})

const WISDOM = [
  {
    sk: 'शनैः शनैः चरेद् धर्मम्',
    en: 'Walk steadily, step by gentle step — consistency outlasts urgency.'
  },
  {
    sk: 'समत्वं योग उच्यते',
    en: 'Evenness of mind in every season is the true art of living.'
  },
  {
    sk: 'उद्यमेन हि सिध्यन्ति कार्याणि',
    en: 'Small sincere efforts accomplish what rushing never can.'
  },
  {
    sk: 'प्रशान्तमनसं ह्येनं योगिनं सुखमुत्तमम्',
    en: 'Quiet clarity arrives naturally to a calm, unhurried mind.'
  }
]

const BREATH_PHASES = [
  { label: 'Inhale gently', hint: '4s', scale: 1.18 },
  { label: 'Hold softly', hint: '4s', scale: 1.18 },
  { label: 'Exhale slowly', hint: '4s', scale: 0.9 },
  { label: 'Rest in stillness', hint: '4s', scale: 0.9 }
]

const wisdomIdx = ref(Math.floor(Math.random() * WISDOM.length))
const elapsedSec = ref(0)
const minimized = ref(false)
let wisdomTimer = null
let elapsedTimer = null

const currentWisdom = computed(() => WISDOM[wisdomIdx.value])
const breathPhase = computed(() => BREATH_PHASES[Math.floor(elapsedSec.value / 4) % 4])

const wakeupStage = computed(() => {
  if (elapsedSec.value < 8) return 'Opening your quiet sanctuary…'
  if (elapsedSec.value < 22) return 'Waking the server from rest — take one slow breath.'
  if (elapsedSec.value < 40) return 'Almost ready. Thank you for your calm patience.'
  return 'Finishing startup — your space will appear any moment.'
})

const wakeupProgress = computed(() => {
  // Smooth asymptotic curve so the bar keeps gently moving without hitting 100% prematurely
  const p = 1 - Math.exp(-elapsedSec.value / 22)
  return Math.min(94, Math.max(8, Math.round(p * 100)))
})

onMounted(() => {
  if (props.showWisdom || props.variant === 'wakeup') {
    wisdomTimer = setInterval(() => {
      wisdomIdx.value = (wisdomIdx.value + 1) % WISDOM.length
    }, 5200)
  }
  if (props.variant === 'wakeup') {
    elapsedTimer = setInterval(() => {
      elapsedSec.value += 1
    }, 1000)
  }
})

onUnmounted(() => {
  clearInterval(wisdomTimer)
  clearInterval(elapsedTimer)
})
</script>

<template>
  <!-- Serene Cold-Start / Slow-Request Prana Pause Card -->
  <div v-if="variant === 'wakeup'" class="wakeup-shell" role="status" aria-live="polite">
    <button
      v-if="minimized"
      type="button"
      class="wakeup-pill"
      @click="minimized = false"
    >
      <span class="mini-pulse" aria-hidden="true"></span>
      <span>Waking sanctuary · {{ elapsedSec }}s</span>
    </button>

    <div v-else class="wakeup-card surface-card">
      <div class="wk-top">
        <div class="wk-halo-wrap" aria-hidden="true">
          <div class="wk-halo" :style="{ transform: `scale(${breathPhase.scale})` }"></div>
          <svg viewBox="0 0 64 64" width="38" height="38" class="wk-lotus">
            <path d="M32 10 C38 20 39 31 32 42 C25 31 26 20 32 10Z" fill="#e6903f" opacity="0.92" />
            <path d="M32 42 C21 38 14 29 14 19 C22 22 28 31 32 42Z" fill="#d9aa4e" opacity="0.85" />
            <path d="M32 42 C43 38 50 29 50 19 C42 22 36 31 32 42Z" fill="#d9aa4e" opacity="0.85" />
            <path d="M12 46 Q32 54 52 46" stroke="#b68a2d" stroke-width="2.5" stroke-linecap="round" fill="none" />
          </svg>
        </div>

        <div class="wk-copy">
          <strong>{{ wakeupStage }}</strong>
          <span class="wk-breath">{{ breathPhase.label }} · {{ breathPhase.hint }}</span>
        </div>

        <button
          type="button"
          class="wk-min-btn"
          title="Minimize while waiting"
          aria-label="Minimize waiting card"
          @click="minimized = true"
        >
          Hide
        </button>
      </div>

      <div class="wk-progress-track" aria-hidden="true">
        <div class="wk-progress-fill" :style="{ width: wakeupProgress + '%' }"></div>
      </div>

      <div class="wk-wisdom">
        <span class="sanskrit wk-sk">{{ currentWisdom.sk }}</span>
        <span class="wk-en">“{{ currentWisdom.en }}”</span>
      </div>
    </div>
  </div>

  <!-- Calm Page / Section Skeleton with Purposeful Crest & Wisdom -->
  <div v-else class="sl-wrap" role="status" aria-live="polite" :aria-label="title">
    <div class="sl-banner">
      <div class="sl-crest" aria-hidden="true">
        <span class="sl-ring"></span>
        <svg viewBox="0 0 36 36" width="22" height="22">
          <path d="M18 6 C21.5 11.5 22 17.5 18 24 C14 17.5 14.5 11.5 18 6Z" fill="var(--saffron)" />
          <path d="M18 24 C12 22 8 17 8 11.5 C12.5 13 15.5 18 18 24Z" fill="var(--gold)" opacity="0.85" />
          <path d="M18 24 C24 22 28 17 28 11.5 C23.5 13 20.5 18 18 24Z" fill="var(--gold)" opacity="0.85" />
          <path d="M8 27 Q18 31 28 27" stroke="var(--gold)" stroke-width="1.8" stroke-linecap="round" fill="none" />
        </svg>
      </div>
      <div class="sl-text">
        <strong>{{ title }}</strong>
        <span v-if="subtitle" class="sl-sub">{{ subtitle }}</span>
        <span v-else-if="showWisdom" class="sl-sub sl-quote">
          <em class="editorial-serif">“{{ currentWisdom.en }}”</em>
        </span>
      </div>
    </div>

    <!-- Layout-matched skeletons prevent CLS jolts -->
    <div v-if="variant === 'dashboard'" class="sl-dashboard">
      <div class="sl-ghost-hero surface-card">
        <div class="skeleton sl-circle"></div>
        <div class="sl-lines">
          <div class="skeleton sl-line w-40"></div>
          <div class="skeleton sl-line w-70"></div>
          <div class="skeleton sl-bar"></div>
        </div>
        <div class="skeleton sl-pill-box"></div>
      </div>
      <div class="sl-grid-2">
        <div class="sl-ghost-card surface-card">
          <div class="skeleton sl-line w-50"></div>
          <div v-for="n in 3" :key="n" class="sl-ghost-row">
            <div class="skeleton sl-dot"></div>
            <div class="skeleton sl-line w-80"></div>
          </div>
        </div>
        <div class="sl-ghost-card surface-card">
          <div class="skeleton sl-line w-45"></div>
          <div class="skeleton sl-line w-90"></div>
          <div class="skeleton sl-bar"></div>
          <div class="sl-btn-row">
            <div class="skeleton sl-btn"></div>
            <div class="skeleton sl-btn"></div>
          </div>
        </div>
      </div>
    </div>

    <div v-else-if="variant === 'table'" class="sl-ghost-card surface-card">
      <div class="skeleton sl-line w-35" style="margin-bottom: 10px"></div>
      <div v-for="n in 4" :key="n" class="sl-table-row">
        <div class="sl-lines" style="flex: 2">
          <div class="skeleton sl-line w-70"></div>
          <div class="skeleton sl-line w-45 sm"></div>
        </div>
        <div class="sl-dots">
          <div v-for="d in 7" :key="d" class="skeleton sl-dot sm"></div>
        </div>
      </div>
    </div>

    <div v-else-if="variant === 'split'" class="sl-grid-2">
      <div class="sl-ghost-card surface-card">
        <div class="skeleton sl-line w-50"></div>
        <div class="skeleton sl-line w-90"></div>
        <div class="skeleton sl-line w-70"></div>
        <div class="skeleton sl-bar" style="height: 40px; border-radius: 10px; margin-top: 8px"></div>
      </div>
      <div class="sl-ghost-card surface-card">
        <div class="skeleton sl-line w-40"></div>
        <div class="skeleton sl-line w-85"></div>
        <div class="skeleton sl-line w-60"></div>
      </div>
    </div>

    <div v-else-if="variant === 'cards'" class="sl-grid-cards">
      <div v-for="n in count" :key="n" class="sl-ghost-card surface-card">
        <div class="sl-btn-row" style="justify-content: space-between">
          <div class="skeleton sl-badge"></div>
          <div class="skeleton sl-badge short"></div>
        </div>
        <div class="skeleton sl-line w-80" style="margin-top: 4px"></div>
        <div class="skeleton sl-line w-95 sm"></div>
        <div class="skeleton sl-bar" style="margin-top: auto"></div>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* === Inline Page Loader === */
.sl-wrap {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.sl-banner {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 12px 16px;
  border-radius: 14px;
  background: color-mix(in srgb, var(--gold) 8%, var(--bg-surface));
  border: 1px solid var(--border);
}
.sl-crest {
  position: relative;
  width: 40px;
  height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.sl-ring {
  position: absolute;
  inset: 0;
  border-radius: 50%;
  border: 2px solid color-mix(in srgb, var(--gold) 30%, transparent);
  border-top-color: var(--saffron);
  animation: sl-spin 1.8s cubic-bezier(0.4, 0, 0.2, 1) infinite;
}
.sl-text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}
.sl-text strong {
  font-size: 0.9rem;
  color: var(--text-primary);
}
.sl-sub {
  font-size: 0.8rem;
  color: var(--text-muted);
}
.sl-quote em {
  font-size: 0.88rem;
  color: var(--text-secondary);
}

.sl-dashboard {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.sl-ghost-hero {
  padding: 20px 22px;
  display: flex;
  align-items: center;
  gap: 18px;
  flex-wrap: wrap;
}
.sl-circle {
  width: 62px;
  height: 62px;
  border-radius: 50%;
  flex-shrink: 0;
}
.sl-lines {
  flex: 1;
  min-width: 180px;
  display: flex;
  flex-direction: column;
  gap: 9px;
}
.sl-pill-box {
  width: 190px;
  height: 64px;
  border-radius: 14px;
  flex-shrink: 0;
}
.sl-grid-2 {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}
.sl-grid-cards {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 16px;
}
.sl-ghost-card {
  padding: 18px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 156px;
}
.sl-ghost-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 0;
  border-bottom: 1px solid var(--border);
}
.sl-ghost-row:last-child {
  border-bottom: none;
}
.sl-table-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 12px 0;
  border-bottom: 1px solid var(--border);
  flex-wrap: wrap;
}
.sl-table-row:last-child {
  border-bottom: none;
}
.sl-dots {
  display: flex;
  gap: 8px;
}
.sl-dot {
  width: 26px;
  height: 26px;
  border-radius: 50%;
  flex-shrink: 0;
}
.sl-dot.sm {
  width: 28px;
  height: 28px;
}
.sl-line {
  height: 12px;
  border-radius: 99px;
}
.sl-line.sm {
  height: 9px;
}
.sl-bar {
  height: 8px;
  border-radius: 99px;
  width: 100%;
}
.sl-badge {
  width: 72px;
  height: 22px;
  border-radius: 99px;
}
.sl-badge.short {
  width: 48px;
}
.sl-btn-row {
  display: flex;
  gap: 8px;
  align-items: center;
}
.sl-btn {
  width: 96px;
  height: 32px;
  border-radius: 9px;
}
.w-35 { width: 35%; }
.w-40 { width: 40%; }
.w-45 { width: 45%; }
.w-50 { width: 50%; }
.w-60 { width: 60%; }
.w-70 { width: 70%; }
.w-80 { width: 80%; }
.w-85 { width: 85%; }
.w-90 { width: 90%; }
.w-95 { width: 95%; }

/* === Floating Slow-Server Prana Pause Card === */
.wakeup-shell {
  position: fixed;
  right: 20px;
  bottom: 20px;
  z-index: 950;
  max-width: min(390px, calc(100vw - 24px));
}
.wakeup-card {
  padding: 15px 16px;
  border-radius: 16px;
  border: 1px solid color-mix(in srgb, var(--gold) 52%, var(--border-strong));
  box-shadow: var(--shadow-lg);
  background: var(--bg-surface);
  display: flex;
  flex-direction: column;
  gap: 11px;
}
.wk-top {
  display: flex;
  align-items: center;
  gap: 12px;
}
.wk-halo-wrap {
  position: relative;
  width: 46px;
  height: 46px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.wk-halo {
  position: absolute;
  inset: 2px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(230, 144, 63, 0.34), rgba(217, 170, 78, 0.08) 70%, transparent);
  transition: transform 3.8s cubic-bezier(0.37, 0, 0.63, 1);
}
.wk-lotus {
  position: relative;
  z-index: 1;
}
.wk-copy {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.wk-copy strong {
  font-size: 0.85rem;
  color: var(--text-primary);
  line-height: 1.25;
}
.wk-breath {
  font-size: 0.74rem;
  font-weight: 600;
  color: var(--saffron);
}
.wk-min-btn {
  border: 1px solid var(--border);
  background: var(--bg-inset);
  color: var(--text-secondary);
  border-radius: 8px;
  padding: 4px 8px;
  font-size: 0.72rem;
  font-weight: 600;
  flex-shrink: 0;
}
.wk-min-btn:hover {
  border-color: var(--gold);
  color: var(--sindoor);
}
.wk-progress-track {
  height: 4px;
  border-radius: 99px;
  background: var(--bg-inset);
  overflow: hidden;
}
.wk-progress-fill {
  height: 100%;
  border-radius: 99px;
  background: linear-gradient(90deg, var(--gold), var(--saffron), var(--sindoor));
  transition: width 950ms linear;
}
.wk-wisdom {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding-top: 2px;
  border-top: 1px dashed var(--border);
}
.wk-sk {
  font-size: 0.8rem;
  color: var(--sindoor);
}
.wk-en {
  font-size: 0.76rem;
  font-style: italic;
  color: var(--text-secondary);
  line-height: 1.35;
}
.wakeup-pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 14px;
  border-radius: 99px;
  border: 1px solid var(--border-strong);
  background: var(--bg-surface);
  color: var(--text-primary);
  font-size: 0.78rem;
  font-weight: 600;
  box-shadow: var(--shadow-md);
}
.mini-pulse {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--saffron);
  animation: wk-pulse 1.8s ease-in-out infinite;
}

@keyframes sl-spin {
  to { transform: rotate(360deg); }
}
@keyframes wk-pulse {
  0%, 100% { transform: scale(0.9); opacity: 0.65; }
  50% { transform: scale(1.25); opacity: 1; }
}
@media (max-width: 768px) {
  .sl-grid-2 {
    grid-template-columns: 1fr;
  }
  .sl-pill-box {
    width: 100%;
  }
  .wakeup-shell {
    left: 12px;
    right: 12px;
    bottom: calc(80px + env(safe-area-inset-bottom, 0px));
    max-width: none;
  }
}
@media (prefers-reduced-motion: reduce) {
  .sl-ring,
  .mini-pulse {
    animation: none;
  }
  .wk-halo {
    transition: none;
    transform: none !important;
  }
}
</style>
