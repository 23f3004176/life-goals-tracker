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
  <section class="surface-card card-pad" style="margin-bottom: 18px">
    <div class="card-head" style="margin-bottom: 12px">
      <div>
        <h3>{{ t('dinacharya_title') }}</h3>
        <p class="head-sub">{{ t('dinacharya_sub') }}</p>
      </div>
      <router-link to="/app/sadhana" class="card-link">Edit →</router-link>
    </div>
    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(195px, 1fr)); gap: 10px">
      <div
        v-for="block in blocks"
        :key="block.slot"
        style="padding: 10px 12px; border-radius: 12px; background: var(--bg-inset)"
        :style="block.isNow ? 'border: 1.5px solid var(--gold); box-shadow: 0 0 0 2px color-mix(in srgb, var(--gold) 16%, transparent)' : 'border: 1px solid var(--border)'"
      >
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px">
          <strong style="font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--sindoor)">
            {{ block.slot }}
            <span v-if="block.isNow" class="badge badge-gold" style="margin-left: 4px; font-size: 0.62rem; padding: 1px 6px">Now</span>
          </strong>
          <span style="font-size: 0.72rem; color: var(--text-muted)">
            {{ block.items.filter((h) => h.weekStatus?.[todayIso]).length }}/{{ block.items.length }}
          </span>
        </div>
        <div v-if="!block.items.length" style="font-size: 0.76rem; color: var(--text-muted)">Open space</div>
        <div v-else style="display: flex; flex-direction: column; gap: 6px">
          <div
            v-for="h in block.items"
            :key="h.id"
            style="font-size: 0.8rem; display: flex; align-items: center; justify-content: space-between; gap: 6px"
          >
            <span :style="h.weekStatus?.[todayIso] ? 'opacity: 0.65; text-decoration: line-through' : ''">
              {{ h.weekStatus?.[todayIso] ? '✓' : '○' }} {{ h.title }}
            </span>
            <span style="display: inline-flex; gap: 2px; flex-shrink: 0">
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
.slot-move-btn {
  border: 1px solid var(--border);
  background: var(--bg-surface);
  color: var(--text-secondary);
  border-radius: 5px;
  font-size: 0.68rem;
  line-height: 1;
  padding: 2px 5px;
}
.slot-move-btn:hover:not(:disabled) {
  border-color: var(--gold);
  color: var(--sindoor);
}
</style>
