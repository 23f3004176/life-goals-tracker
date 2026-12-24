<script setup>
import { watch, onUnmounted } from 'vue'
import { useAppStore } from '@/stores/app'

const app = useAppStore()

function onKeydown(e) {
  if (e.key === 'Escape' && app.confirmState.open) {
    app.resolveConfirm(false)
  }
}

watch(
  () => app.confirmState.open,
  (isOpen) => {
    if (isOpen) window.addEventListener('keydown', onKeydown)
    else window.removeEventListener('keydown', onKeydown)
  }
)

onUnmounted(() => {
  window.removeEventListener('keydown', onKeydown)
})
</script>

<template>
  <div
    v-if="app.confirmState.open"
    class="modal-backdrop"
    @click.self="app.resolveConfirm(false)"
  >
    <div class="modal-card" style="max-width: 440px" role="dialog" aria-modal="true" :aria-label="app.confirmState.title">
      <div class="modal-header">
        <h3>{{ app.confirmState.title }}</h3>
      </div>
      <div class="modal-body">
        <p style="color: var(--text-secondary); line-height: 1.55">
          {{ app.confirmState.message }}
        </p>
      </div>
      <div class="modal-footer">
        <button class="btn btn-outline" @click="app.resolveConfirm(false)">Cancel</button>
        <button
          class="btn"
          :class="app.confirmState.danger ? 'btn-danger' : 'btn-primary'"
          @click="app.resolveConfirm(true)"
        >
          {{ app.confirmState.confirmText }}
        </button>
      </div>
    </div>
  </div>
</template>
