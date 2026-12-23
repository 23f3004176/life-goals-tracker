<script setup>
import { useAppStore } from '@/stores/app'
const app = useAppStore()
</script>

<template>
  <div
    v-if="app.confirmState.open"
    class="modal-backdrop"
    @click.self="app.resolveConfirm(false)"
    @keydown.esc="app.resolveConfirm(false)"
  >
    <div class="modal-card" style="max-width: 440px" role="dialog" aria-modal="true">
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
