<script setup>
import { ref, onMounted, onUnmounted } from 'vue'

const deferredPrompt = ref(null)
const visible = ref(false)
const DISMISS_KEY = 'sankalp_pwa_prompt_dismissed'

function onBeforeInstall(e) {
  if (localStorage.getItem(DISMISS_KEY)) return
  e.preventDefault()
  deferredPrompt.value = e
}

function onCelebrate() {
  if (deferredPrompt.value && !localStorage.getItem(DISMISS_KEY)) {
    visible.value = true
  }
}

async function installNow() {
  if (!deferredPrompt.value) return
  deferredPrompt.value.prompt()
  try {
    await deferredPrompt.value.userChoice
  } catch {
    // ignore
  }
  deferredPrompt.value = null
  visible.value = false
}

function dismiss() {
  visible.value = false
  localStorage.setItem(DISMISS_KEY, '1')
}

onMounted(() => {
  window.addEventListener('beforeinstallprompt', onBeforeInstall)
  window.addEventListener('sankalp:celebrate', onCelebrate)
})

onUnmounted(() => {
  window.removeEventListener('beforeinstallprompt', onBeforeInstall)
  window.removeEventListener('sankalp:celebrate', onCelebrate)
})
</script>

<template>
  <transition name="pwa-slide">
    <div v-if="visible" class="pwa-banner" role="dialog" aria-label="Install Sankalp app">
      <div class="pwa-copy">
        <strong>Keep Sankalp on your home screen</strong>
        <span>Fast offline launch, Dhyana timer &amp; daily ritual reminders.</span>
      </div>
      <div class="pwa-actions">
        <button type="button" class="btn btn-primary btn-sm" @click="installNow">Install</button>
        <button type="button" class="btn btn-ghost btn-sm" @click="dismiss">Later</button>
      </div>
    </div>
  </transition>
</template>

<style scoped>
.pwa-banner {
  position: fixed;
  right: 18px;
  bottom: 82px;
  z-index: 950;
  max-width: 360px;
  padding: 14px 16px;
  border-radius: 14px;
  background: var(--bg-surface);
  border: 1px solid color-mix(in srgb, var(--gold) 55%, var(--border));
  box-shadow: var(--shadow-lg);
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.pwa-copy {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.pwa-copy strong {
  font-size: 0.92rem;
  color: var(--text-primary);
}
.pwa-copy span {
  font-size: 0.8rem;
  color: var(--text-secondary);
}
.pwa-actions {
  display: flex;
  gap: 8px;
}
.pwa-slide-enter-active,
.pwa-slide-leave-active {
  transition: opacity 0.25s ease, transform 0.25s ease;
}
.pwa-slide-enter-from,
.pwa-slide-leave-to {
  opacity: 0;
  transform: translateY(12px);
}
@media (max-width: 768px) {
  .pwa-banner {
    left: 12px;
    right: 12px;
    bottom: calc(80px + env(safe-area-inset-bottom, 0px));
    max-width: none;
  }
}
</style>
