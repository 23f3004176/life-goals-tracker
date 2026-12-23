<script setup>
import { useAppStore } from '@/stores/app'
import HeritageIcon from './HeritageIcon.vue'

const app = useAppStore()
</script>

<template>
  <div class="toast-stack" role="status" aria-live="polite">
    <div
      v-for="t in app.toasts"
      :key="t.id"
      class="toast-item"
      :class="t.type"
    >
      <span class="toast-msg">{{ t.message }}</span>
      <button class="toast-close" @click="app.removeToast(t.id)" aria-label="Dismiss">
        <HeritageIcon name="x" :size="14" />
      </button>
    </div>
  </div>
</template>

<style scoped>
.toast-msg {
  flex: 1;
  line-height: 1.4;
}
.toast-close {
  border: none;
  background: transparent;
  color: var(--text-muted);
  padding: 2px;
  display: inline-flex;
}
.toast-close:hover {
  color: var(--text-primary);
}
</style>
