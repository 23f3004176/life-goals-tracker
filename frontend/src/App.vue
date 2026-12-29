<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAppStore } from '@/stores/app'
import { useAuthStore } from '@/stores/auth'
import { useWorkspaceStore } from '@/stores/workspace'
import api from '@/services/api'
import { flushOfflineQueue } from '@/services/offlineQueue'
import ToastStack from '@/components/Common/ToastStack.vue'
import ConfirmModal from '@/components/Common/ConfirmModal.vue'
import CelebrationBurst from '@/components/Common/CelebrationBurst.vue'
import RouteProgress from '@/components/Common/RouteProgress.vue'

const router = useRouter()
const app = useAppStore()
const auth = useAuthStore()
const wakingServer = ref(false)
const routeLoading = ref(false)
let routeTimer = null
let removeBeforeHook = null
let removeAfterHook = null
let removeErrorHook = null

function onTokenRefreshed(e) {
  if (e?.detail) auth.accessToken = e.detail
}

function onAuthExpired() {
  auth.logout()
  app.toast('Your session expired. Please sign in again.', 'warning')
  if (router.currentRoute.value.meta?.requiresAuth) {
    router.push({ name: 'login', query: { next: router.currentRoute.value.fullPath } })
  }
}

function onSlowRequest() {
  wakingServer.value = true
}

function onRequestSettled() {
  wakingServer.value = false
}

async function syncOfflineMutations() {
  if (!auth.accessToken) return
  const { flushed } = await flushOfflineQueue(api)
  if (flushed > 0) {
    const ws = useWorkspaceStore()
    ws.clearPendingSync()
    ws.fetchHabits().catch(() => {})
    app.toast(`Synced ${flushed} offline change${flushed === 1 ? '' : 's'}.`, 'success')
    window.dispatchEvent(new CustomEvent('sankalp:offline-synced', { detail: { flushed } }))
  }
}

function onSwMessage(event) {
  if (event?.data?.type === 'sankalp:flush-offline-queue') {
    syncOfflineMutations()
  }
}

onMounted(() => {
  app.applyTheme(app.theme)
  app.fetchQuotes()
  app.fetchTemplates()
  app.fetchHealth()
  window.addEventListener('sankalp:token-refreshed', onTokenRefreshed)
  window.addEventListener('sankalp:auth-expired', onAuthExpired)
  window.addEventListener('sankalp:slow-request', onSlowRequest)
  window.addEventListener('sankalp:request-settled', onRequestSettled)
  window.addEventListener('online', syncOfflineMutations)
  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.addEventListener('message', onSwMessage)
  }
  if (navigator.onLine) {
    syncOfflineMutations()
  }
  removeBeforeHook = router.beforeEach(() => {
    clearTimeout(routeTimer)
    routeTimer = setTimeout(() => { routeLoading.value = true }, 80)
  })
  const stopProgress = () => {
    clearTimeout(routeTimer)
    routeLoading.value = false
  }
  removeAfterHook = router.afterEach(stopProgress)
  removeErrorHook = router.onError(stopProgress)
})

onUnmounted(() => {
  clearTimeout(routeTimer)
  removeBeforeHook?.()
  removeAfterHook?.()
  removeErrorHook?.()
  window.removeEventListener('sankalp:token-refreshed', onTokenRefreshed)
  window.removeEventListener('sankalp:auth-expired', onAuthExpired)
  window.removeEventListener('sankalp:slow-request', onSlowRequest)
  window.removeEventListener('sankalp:request-settled', onRequestSettled)
  window.removeEventListener('online', syncOfflineMutations)
  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.removeEventListener('message', onSwMessage)
  }
})
</script>

<template>
  <RouteProgress :active="routeLoading" />
  <transition name="wakeup-fade">
    <div v-if="wakingServer" class="wakeup-banner" role="status" aria-live="polite">
      <span class="wakeup-spinner"></span>
      <span>Waking up Sankalp server… first load after rest can take up to 50s.</span>
    </div>
  </transition>
  <router-view />
  <ToastStack />
  <ConfirmModal />
  <CelebrationBurst />
</template>

<style scoped>
.wakeup-banner {
  position: fixed;
  bottom: calc(20px + env(safe-area-inset-bottom, 0px));
  left: 50%;
  transform: translateX(-50%);
  z-index: 950;
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: 10px 18px;
  border-radius: 99px;
  background: var(--bg-hero-deep);
  color: #fff6e5;
  border: 1px solid rgba(217, 170, 78, 0.55);
  box-shadow: var(--shadow-lg);
  font-size: 0.84rem;
  font-weight: 600;
  max-width: calc(100vw - 32px);
}
@media (max-width: 768px) {
  .wakeup-banner {
    bottom: calc(76px + env(safe-area-inset-bottom, 0px));
  }
}
.wakeup-spinner {
  width: 14px;
  height: 14px;
  border: 2px solid rgba(240, 202, 114, 0.35);
  border-top-color: #f0ca72;
  border-radius: 50%;
  flex-shrink: 0;
  animation: wkspin 0.8s linear infinite;
}
@keyframes wkspin {
  to {
    transform: rotate(360deg);
  }
}
.wakeup-fade-enter-active,
.wakeup-fade-leave-active {
  transition: opacity 0.25s ease, transform 0.25s ease;
}
.wakeup-fade-enter-from,
.wakeup-fade-leave-to {
  opacity: 0;
  transform: translate(-50%, 10px);
}
</style>
