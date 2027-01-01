<script setup>
import { ref, onMounted, onUnmounted, onErrorCaptured } from 'vue'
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
import PwaInstallPrompt from '@/components/Common/PwaInstallPrompt.vue'
import SankalpLoader from '@/components/Common/SankalpLoader.vue'

const router = useRouter()
const app = useAppStore()
const auth = useAuthStore()
const wakingServer = ref(false)
const routeLoading = ref(false)
const capturedError = ref(null)
let routeTimer = null
let removeBeforeHook = null
let removeAfterHook = null
let removeErrorHook = null

onErrorCaptured((err) => {
  capturedError.value = err?.message || 'An unexpected interface error occurred.'
  return false
})

function reloadApp() {
  capturedError.value = null
  window.location.reload()
}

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
  try {
    if (localStorage.getItem('sankalp_high_contrast') === 'true') {
      document.documentElement.setAttribute('data-contrast', 'high')
    }
    if (localStorage.getItem('sankalp_reduced_motion') === 'true') {
      document.documentElement.setAttribute('data-motion', 'reduced')
    }
  } catch {
    // ignore storage errors
  }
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
  removeBeforeHook = router.beforeEach((to, from) => {
    if (to.path === from.path) return
    clearTimeout(routeTimer)
    routeLoading.value = true
  })
  const stopProgress = () => {
    clearTimeout(routeTimer)
    routeTimer = setTimeout(() => { routeLoading.value = false }, 180)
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
  <div v-if="capturedError" class="error-boundary" role="alert">
    <div class="eb-card">
      <h2>Something went gently off-track</h2>
      <p>{{ capturedError }}</p>
      <button type="button" class="btn btn-primary" @click="reloadApp">Reload Sankalp</button>
    </div>
  </div>
  <template v-else>
    <transition name="wakeup-fade">
      <SankalpLoader v-if="wakingServer" variant="wakeup" />
    </transition>
    <router-view />
    <ToastStack />
    <ConfirmModal />
    <CelebrationBurst />
    <PwaInstallPrompt />
  </template>
</template>

<style scoped>
.wakeup-fade-enter-active,
.wakeup-fade-leave-active {
  transition: opacity 0.25s ease, transform 0.25s ease;
}
.wakeup-fade-enter-from,
.wakeup-fade-leave-to {
  opacity: 0;
  transform: translateY(10px);
}
.error-boundary {
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: 24px;
  background: var(--bg-page);
}
.eb-card {
  max-width: 440px;
  width: 100%;
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 28px;
  text-align: center;
  display: flex;
  flex-direction: column;
  gap: 12px;
  align-items: center;
  box-shadow: var(--shadow-md);
}
.eb-card p {
  color: var(--text-secondary);
  font-size: 0.9rem;
}
</style>
