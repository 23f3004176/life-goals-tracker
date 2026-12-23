<script setup>
import HeritageIcon from './HeritageIcon.vue'
defineProps({
  icon: { type: String, default: 'lotus' },
  title: { type: String, required: true },
  subtitle: { type: String, default: '' }
})
</script>

<template>
  <div class="empty-state surface-card">
    <div class="empty-icon">
      <HeritageIcon :name="icon" :size="28" />
    </div>
    <h3>{{ title }}</h3>
    <p v-if="subtitle">{{ subtitle }}</p>
    <div class="empty-actions">
      <slot />
    </div>
  </div>
</template>

<style scoped>
.empty-state {
  text-align: center;
  padding: 52px 24px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
}
.empty-icon {
  width: 60px;
  height: 60px;
  border-radius: 50%;
  background: var(--gold-soft);
  color: var(--gold);
  border: 1px solid var(--border-strong);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 4px;
}
.empty-state h3 {
  font-size: 1.2rem;
}
.empty-state p {
  max-width: 420px;
  color: var(--text-secondary);
  font-size: 0.92rem;
}
.empty-actions {
  margin-top: 8px;
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  justify-content: center;
}
</style>
