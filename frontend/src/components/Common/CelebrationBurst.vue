<script setup>
import { ref, onMounted, onUnmounted } from 'vue'

const bursts = ref([])
let seq = 1

function makeParticles(intense) {
  const count = intense ? 24 : 14
  const palette = ['#d9aa4e', '#e68a2e', '#a8332c', '#2e7d5f', '#f4d382']
  return Array.from({ length: count }, (_, idx) => {
    const angle = (360 / count) * idx + (Math.random() * 14 - 7)
    const dist = (intense ? 95 : 62) + Math.random() * 48
    return {
      id: idx,
      angle,
      dist: Math.round(dist),
      color: palette[idx % palette.length],
      size: intense ? 7 + (idx % 3) * 2 : 5 + (idx % 2) * 2
    }
  })
}

function handleCelebrate(e) {
  const detail = e?.detail || {}
  const id = seq++
  const intense = Boolean(detail.intense)
  const item = {
    id,
    xp: detail.xp || 0,
    label: detail.label || '',
    intense,
    particles: makeParticles(intense)
  }
  bursts.value.push(item)
  setTimeout(() => {
    bursts.value = bursts.value.filter((b) => b.id !== id)
  }, intense ? 1650 : 1250)
}

onMounted(() => {
  window.addEventListener('sankalp:celebrate', handleCelebrate)
})

onUnmounted(() => {
  window.removeEventListener('sankalp:celebrate', handleCelebrate)
})
</script>

<template>
  <div class="burst-layer" aria-hidden="true">
    <div
      v-for="b in bursts"
      :key="b.id"
      class="burst-group"
      :class="{ intense: b.intense }"
    >
      <div
        v-for="p in b.particles"
        :key="p.id"
        class="burst-dot"
        :style="{
          '--angle': `${p.angle}deg`,
          '--dist': `${p.dist}px`,
          background: p.color,
          width: `${p.size}px`,
          height: `${p.size}px`
        }"
      ></div>
      <div v-if="b.xp || b.label" class="burst-pill">
        <span v-if="b.xp" class="burst-xp">+{{ b.xp }} XP</span>
        <span v-if="b.label" class="burst-lbl">{{ b.label }}</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.burst-layer {
  position: fixed;
  inset: 0;
  pointer-events: none;
  z-index: 1200;
  overflow: hidden;
}
.burst-group {
  position: fixed;
  top: 22%;
  left: 50%;
  transform: translate(-50%, -50%);
  display: flex;
  align-items: center;
  justify-content: center;
}
.burst-dot {
  position: absolute;
  border-radius: 99px;
  opacity: 0;
  animation: spark-out 0.95s cubic-bezier(0.16, 1, 0.3, 1) forwards;
}
.burst-group.intense .burst-dot {
  animation-duration: 1.25s;
}
.burst-pill {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 9px 18px;
  border-radius: 99px;
  background: linear-gradient(135deg, #1b4346 0%, #102a2c 100%);
  color: #fff6e5;
  border: 1px solid rgba(217, 170, 78, 0.72);
  box-shadow: 0 10px 30px rgba(16, 42, 44, 0.34);
  font-size: 0.92rem;
  font-weight: 700;
  white-space: nowrap;
  animation: pill-float 1.2s cubic-bezier(0.16, 1, 0.3, 1) forwards;
}
.burst-group.intense .burst-pill {
  animation-duration: 1.55s;
  font-size: 1rem;
  padding: 11px 22px;
}
.burst-xp {
  color: #f4d382;
  letter-spacing: 0.02em;
}
@keyframes spark-out {
  0% {
    opacity: 1;
    transform: rotate(var(--angle)) translateX(0) scale(1);
  }
  100% {
    opacity: 0;
    transform: rotate(var(--angle)) translateX(var(--dist)) scale(0.25);
  }
}
@keyframes pill-float {
  0% {
    opacity: 0;
    transform: translateY(12px) scale(0.86);
  }
  20% {
    opacity: 1;
    transform: translateY(0) scale(1.04);
  }
  75% {
    opacity: 1;
    transform: translateY(-16px) scale(1);
  }
  100% {
    opacity: 0;
    transform: translateY(-34px) scale(0.96);
  }
}
@media (prefers-reduced-motion: reduce) {
  .burst-dot {
    display: none;
  }
  .burst-pill {
    animation: none;
  }
}
</style>
