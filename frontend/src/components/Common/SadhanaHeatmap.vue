<script setup>
import { computed } from 'vue'

const props = defineProps({
  days: { type: Array, default: () => [] },
  maxCount: { type: Number, default: 0 },
  totalCheckins: { type: Number, default: 0 },
  activeDays: { type: Number, default: 0 }
})

const weeks = computed(() => {
  if (!props.days.length) return []
  const result = []
  const firstDow = new Date(props.days[0].date + 'T00:00:00').getDay()
  const padded = Array.from({ length: firstDow }, () => null).concat(props.days)
  for (let i = 0; i < padded.length; i += 7) {
    result.push(padded.slice(i, i + 7))
  }
  return result
})

function levelClass(count) {
  if (!count) return 'lv-0'
  const max = Math.max(1, props.maxCount)
  const ratio = count / max
  if (ratio <= 0.25) return 'lv-1'
  if (ratio <= 0.55) return 'lv-2'
  if (ratio <= 0.8) return 'lv-3'
  return 'lv-4'
}
</script>

<template>
  <div class="surface-card card-pad hm-card">
    <div class="hm-head">
      <div>
        <h3>365-Day Sadhana Consistency</h3>
        <p>{{ totalCheckins }} check-ins across {{ activeDays }} active days in the past year</p>
      </div>
      <div class="hm-legend" aria-hidden="true">
        <span>Less</span>
        <i class="hm-cell lv-0"></i>
        <i class="hm-cell lv-1"></i>
        <i class="hm-cell lv-2"></i>
        <i class="hm-cell lv-3"></i>
        <i class="hm-cell lv-4"></i>
        <span>More</span>
      </div>
    </div>

    <div class="hm-scroll" role="img" :aria-label="`Sadhana heatmap showing ${totalCheckins} check-ins over ${activeDays} active days`">
      <div class="hm-grid">
        <div v-for="(week, wIdx) in weeks" :key="wIdx" class="hm-col">
          <div
            v-for="(cell, dIdx) in week"
            :key="cell ? cell.date : `pad-${wIdx}-${dIdx}`"
            class="hm-cell"
            :class="cell ? levelClass(cell.count) : 'pad'"
            :title="cell ? `${cell.date}: ${cell.count} ritual${cell.count === 1 ? '' : 's'}` : ''"
          ></div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.hm-card {
  margin-top: 20px;
}
.hm-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 14px;
}
.hm-head p {
  font-size: 0.82rem;
  color: var(--text-muted);
  margin-top: 2px;
}
.hm-legend {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 0.72rem;
  color: var(--text-muted);
}
.hm-scroll {
  overflow-x: auto;
  padding-bottom: 4px;
}
.hm-grid {
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: minmax(11px, 1fr);
  gap: 4px;
  min-width: 720px;
}
.hm-col {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.hm-cell {
  width: 100%;
  aspect-ratio: 1 / 1;
  border-radius: 3px;
  display: block;
}
.hm-legend .hm-cell {
  width: 11px;
  height: 11px;
  display: inline-block;
}
.hm-cell.pad {
  background: transparent;
}
.hm-cell.lv-0 {
  background: var(--bg-inset);
  border: 1px solid var(--border);
}
.hm-cell.lv-1 {
  background: rgba(217, 170, 78, 0.35);
}
.hm-cell.lv-2 {
  background: rgba(217, 170, 78, 0.7);
}
.hm-cell.lv-3 {
  background: rgba(181, 59, 47, 0.72);
}
.hm-cell.lv-4 {
  background: var(--tulsi);
}
</style>
