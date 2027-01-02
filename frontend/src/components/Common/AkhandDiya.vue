<script setup>
import { computed } from 'vue'

const props = defineProps({
  pct: { type: Number, default: 0 },
  label: { type: String, default: 'Akhand Diya' }
})

const safePct = computed(() => Math.min(100, Math.max(0, Math.round(props.pct || 0))))
const flameScale = computed(() => (0.45 + (safePct.value / 100) * 0.7).toFixed(2))
const glowOpacity = computed(() => (0.14 + (safePct.value / 100) * 0.55).toFixed(2))
const message = computed(() => {
  if (safePct.value >= 100) return 'Purna Jyoti — Every ritual lit today!'
  if (safePct.value >= 50) return 'Flame growing steady and luminous.'
  if (safePct.value > 0) return 'Kindled softly — keep moving gently.'
  return 'Resting peacefully — ready for your first step.'
})
</script>

<template>
  <div class="diya-widget" :title="message">
    <svg viewBox="0 0 80 80" width="58" height="58" class="diya-svg" aria-hidden="true">
      <circle cx="40" cy="30" r="24" fill="#f0ca72" :opacity="glowOpacity" />
      <g :transform="`translate(40,42) scale(${flameScale}) translate(-40,-42)`">
        <g class="diya-flame">
          <path d="M40 16 C49 28 50 38 40 44 C30 38 31 28 40 16Z" fill="#e6903f" />
          <path d="M40 24 C45 31 45 38 40 42 C35 38 35 31 40 24Z" fill="#fff2b2" />
        </g>
      </g>
      <path d="M16 46 Q40 62 64 46 L56 61 Q40 69 24 61 Z" fill="#b68a2d" />
      <path d="M16 46 Q40 53 64 46 Q40 40 16 46 Z" fill="#8b5a14" />
    </svg>
    <div class="diya-copy">
      <strong>{{ label }} · {{ safePct }}%</strong>
      <span>{{ message }}</span>
    </div>
  </div>
</template>

<style scoped>
.diya-widget {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  height: 100%;
  padding: 10px 15px;
  border-radius: 14px;
  background: var(--gold-soft);
  background: color-mix(in srgb, var(--gold) 12%, var(--bg-surface));
  border: 1px solid var(--border-strong);
}
.diya-flame {
  transform-box: fill-box;
  transform-origin: 50% 92%;
  animation: flame-sway 2.8s ease-in-out infinite;
}
.diya-copy {
  display: flex;
  flex-direction: column;
  font-size: 0.8rem;
  line-height: 1.3;
}
.diya-copy strong {
  color: var(--text-primary);
}
.diya-copy span {
  color: var(--text-muted);
  font-size: 0.74rem;
}
@keyframes flame-sway {
  0%, 100% { transform: rotate(-2.5deg) scaleY(1); }
  50% { transform: rotate(2.5deg) scaleY(1.04); }
}
@media (prefers-reduced-motion: reduce) {
  .diya-flame {
    animation: none;
  }
}
</style>
