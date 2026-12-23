<script setup>
import { onMounted } from 'vue'
import { useAppStore } from '@/stores/app'
import ToastStack from '@/components/Common/ToastStack.vue'
import ConfirmModal from '@/components/Common/ConfirmModal.vue'

const app = useAppStore()
onMounted(() => {
  app.applyTheme(app.theme)
  app.fetchQuotes()
  app.fetchTemplates()
})
</script>

<template>
  <router-view />
  <ToastStack />
  <ConfirmModal />
</template>
