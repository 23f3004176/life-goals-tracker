<script setup>
import { onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAppStore } from '@/stores/app'
import { useAuthStore } from '@/stores/auth'
import ToastStack from '@/components/Common/ToastStack.vue'
import ConfirmModal from '@/components/Common/ConfirmModal.vue'

const router = useRouter()
const app = useAppStore()
const auth = useAuthStore()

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

onMounted(() => {
  app.applyTheme(app.theme)
  app.fetchQuotes()
  app.fetchTemplates()
  app.fetchHealth()
  window.addEventListener('sankalp:token-refreshed', onTokenRefreshed)
  window.addEventListener('sankalp:auth-expired', onAuthExpired)
})

onUnmounted(() => {
  window.removeEventListener('sankalp:token-refreshed', onTokenRefreshed)
  window.removeEventListener('sankalp:auth-expired', onAuthExpired)
})
</script>

<template>
  <router-view />
  <ToastStack />
  <ConfirmModal />
</template>
