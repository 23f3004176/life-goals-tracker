<script setup>
defineProps({
  pagination: {
    type: Object,
    required: true
  },
  label: {
    type: String,
    default: 'items'
  }
})

const emit = defineEmits(['change'])
</script>

<template>
  <nav v-if="pagination && pagination.totalPages > 1" class="pagination-bar no-print" :aria-label="`Pagination for ${label}`">
    <button
      type="button"
      class="btn btn-outline btn-sm"
      :disabled="!pagination.hasPrev"
      @click="emit('change', pagination.page - 1)"
    >
      ← Previous
    </button>
    <span class="pagination-info">
      Page {{ pagination.page }} of {{ pagination.totalPages }}
      ({{ pagination.total }} total)
    </span>
    <button
      type="button"
      class="btn btn-outline btn-sm"
      :disabled="!pagination.hasNext"
      @click="emit('change', pagination.page + 1)"
    >
      Next →
    </button>
  </nav>
</template>

<style scoped>
.pagination-bar {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 14px;
  margin-top: 20px;
  flex-wrap: wrap;
}
.pagination-info {
  font-size: 0.85rem;
  color: var(--text-muted);
}
</style>
