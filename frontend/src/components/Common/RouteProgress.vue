<script setup>
defineProps({
  active: { type: Boolean, default: false }
})
</script>

<template>
  <div class="route-progress" :class="{ active }" role="progressbar" :aria-hidden="!active" aria-label="Loading page">
    <div class="route-bar"></div>
  </div>
</template>

<style scoped>
.route-progress {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  height: 3px;
  z-index: 9999;
  pointer-events: none;
  opacity: 0;
  transition: opacity 180ms ease;
}
.route-progress.active {
  opacity: 1;
}
.route-bar {
  height: 100%;
  width: 60%;
  background: linear-gradient(90deg, var(--gold), var(--saffron), var(--sindoor));
  animation: route-slide 1.1s ease-in-out infinite;
}
@keyframes route-slide {
  0% { transform: translateX(-100%); }
  100% { transform: translateX(220%); }
}
@media (prefers-reduced-motion: reduce) {
  .route-bar {
    animation: none;
    width: 100%;
  }
}
</style>
