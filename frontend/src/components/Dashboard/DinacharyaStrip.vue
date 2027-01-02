<script setup>
import { t } from '@/utils/i18n'

defineProps({
  blocks: { type: Array, default: () => [] },
  todayIso: { type: String, required: true },
  movingHabitId: { type: [Number, String], default: null }
})

const emit = defineEmits(['move'])
</script>

<template>
  <section class="surface-card card-pad ds-card">
    <div class="ds-head">
      <div class="ds-head-copy">
        <h3>{{ t('dinacharya_title') }}</h3>
        <p class="head-sub">{{ t('dinacharya_sub') }}</p>
      </div>
      <router-link to="/app/sadhana" class="card-link ds-edit">Edit →</router-link>
    </div>
    <div class="ds-grid">
      <div
        v-for="block in blocks"
        :key="block.slot"
        class="ds-slot"
        :class="{ now: block.isNow }"
      >
        <div class="ds-slot-head">
          <strong class="ds-slot-label">
            {{ block.slot }}
            <span v-if="block.isNow" class="badge badge-gold ds-now-badge">Now</span>
          </strong>
          <span class="ds-slot-count">
            {{ block.items.filter((h) => h.weekStatus?.[todayIso]).length }}/{{ block.items.length }}
          </span>
        </div>
        <div v-if="!block.items.length" class="ds-empty">Open space</div>
        <div v-else class="ds-items">
          <div
            v-for="h in block.items"
            :key="h.id"
            class="ds-item"
          >
            <span class="ds-item-title" :class="{ done: h.weekStatus?.[todayIso] }">
              {{ h.weekStatus?.[todayIso] ? '✓' : '○' }} {{ h.title }}
            </span>
            <span class="ds-item-btns">
              <button
                type="button"
                class="slot-move-btn"
                title="Move to earlier slot"
                :aria-label="`Move ${h.title} earlier`"
                :disabled="movingHabitId === h.id"
                @click="emit('move', h, -1)"
              >←</button>
              <button
                type="button"
                class="slot-move-btn"
                title="Move to later slot"
                :aria-label="`Move ${h.title} later`"
                :disabled="movingHabitId === h.id"
                @click="emit('move', h, 1)"
              >→</button>
            </span>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.ds-card {
  margin-bottom: 20px;
}
.ds-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 12px;
}
.ds-head-copy {
  flex: 1;
  min-width: 0;
}
.ds-edit {
  flex-shrink: 0;
  white-space: nowrap;
}
.ds-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
}
.ds-slot {
  padding: 11px 12px;
  border-radius: 12px;
  background: var(--bg-inset);
  border: 1px solid var(--border);
  min-width: 0;
}
.ds-slot.now {
  border: 1.5px solid var(--gold);
  box-shadow: 0 0 0 2px color-mix(in srgb, var(--gold) 16%, transparent);
}
.ds-slot-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
  gap: 6px;
}
.ds-slot-label {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 0.74rem;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--sindoor);
}
.ds-now-badge {
  font-size: 0.6rem;
  padding: 1px 6px;
}
.ds-slot-count {
  font-size: 0.72rem;
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
}
.ds-empty {
  font-size: 0.76rem;
  color: var(--text-muted);
}
.ds-items {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.ds-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding-bottom: 6px;
  border-bottom: 1px dashed var(--border);
}
.ds-item:last-child {
  padding-bottom: 0;
  border-bottom: 0;
}
.ds-item-title {
  font-size: 0.79rem;
  line-height: 1.35;
  color: var(--text-primary);
}
.ds-item-title.done {
  opacity: 0.65;
  text-decoration: line-through;
}
.ds-item-btns {
  display: inline-flex;
  gap: 4px;
  align-self: flex-end;
}
.slot-move-btn {
  border: 1px solid var(--border);
  background: var(--bg-surface);
  color: var(--text-secondary);
  border-radius: 6px;
  font-size: 0.68rem;
  line-height: 1;
  padding: 3px 6px;
}
.slot-move-btn:hover:not(:disabled) {
  border-color: var(--gold);
  color: var(--sindoor);
}
@media (max-width: 960px) {
  .ds-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
@media (max-width: 520px) {
  .ds-grid {
    grid-template-columns: 1fr;
  }
}
</style>
