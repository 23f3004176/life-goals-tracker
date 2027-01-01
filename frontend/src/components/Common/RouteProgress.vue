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
  background: rgba(182, 138, 45, 0.16);
  transition: opacity 160ms ease;
}
.route-progress.active {
  opacity: 1;
}
.route-bar {
  height: 100%;
  width: 52%;
  border-radius: 99px;
  background: linear-gradient(90deg, transparent, var(--gold), var(--saffron), var(--sindoor), transparent);
  box-shadow: 0 0 12px rgba(217, 170, 78, 0.65);
  animation: route-slide 1.05s cubic-bezier(0.4, 0, 0.2, 1) infinite;
}
@keyframes route-slide {
  0% { transform: translateX(-110%); }
  100% { transform: translateX(220%); }
}
@media (prefers-reduced-motion: reduce) {
  .route-bar {
    animation: none;
    width: 100%;
    background: var(--gold);
  }
}
</style>
