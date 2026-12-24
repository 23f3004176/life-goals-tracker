<script setup>
import { computed, useId } from 'vue'

const props = defineProps({
  type: { type: String, required: true }, // 'donut' | 'bars' | 'pillars'
  value: { type: Number, default: 0 },
  label: { type: String, default: '' },
  sublabel: { type: String, default: '' },
  items: { type: Array, default: () => [] }, // for bars / pillars
  size: { type: Number, default: 148 }
})

const gradId = `sankalpDonutGrad-${useId()}`
const r = 52
const circumference = 2 * Math.PI * r
const dashOffset = computed(() => {
  const clamped = Math.max(0, Math.min(100, props.value))
  return circumference * (1 - clamped / 100)
})

const maxBar = computed(() => Math.max(1, ...props.items.map((i) => i.total || i.value || 0)))
</script>

<template>
  <!-- Circular Progress Donut -->
  <div v-if="type === 'donut'" class="donut-wrap" :style="{ width: size + 'px', height: size + 'px' }">
    <svg :width="size" :height="size" viewBox="0 0 128 128" role="img" :aria-label="`${label || 'Progress'}: ${Math.round(value)}%`">
      <defs>
        <linearGradient :id="gradId" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stop-color="#D9AA4E" />
          <stop offset="55%" stop-color="#C86D1F" />
          <stop offset="100%" stop-color="#9B2C2C" />
        </linearGradient>
      </defs>
      <circle cx="64" cy="64" :r="r" fill="none" stroke="var(--bg-inset)" stroke-width="11" />
      <circle
        cx="64"
        cy="64"
        :r="r"
        fill="none"
        :stroke="`url(#${gradId})`"
        stroke-width="11"
        stroke-linecap="round"
        :stroke-dasharray="circumference"
        :stroke-dashoffset="dashOffset"
        transform="rotate(-90 64 64)"
        style="transition: stroke-dashoffset 550ms var(--ease)"
      />
    </svg>
    <div class="donut-center">
      <span class="donut-val">{{ Math.round(value) }}%</span>
      <span v-if="label" class="donut-lbl">{{ label }}</span>
      <span v-if="sublabel" class="donut-sub">{{ sublabel }}</span>
    </div>
  </div>

  <!-- 7-day Vertical Momentum Bar Chart -->
  <div v-else-if="type === 'bars'" class="bars-wrap">
    <div v-for="(item, idx) in items" :key="item.date || `${item.label}-${idx}`" class="bar-col">
      <div class="bar-track" :title="`${item.label}: ${item.value}/${item.total || maxBar}`">
        <div
          class="bar-fill"
          :class="{ empty: !item.value }"
          :style="{
            height: `${Math.round(((item.value || 0) / (item.total || maxBar || 1)) * 100)}%`
          }"
        ></div>
      </div>
      <span class="bar-count">{{ item.value }}</span>
      <span class="bar-lbl">{{ item.label }}</span>
    </div>
  </div>

  <!-- Purushartha Horizontal Progress Bars -->
  <div v-else-if="type === 'pillars'" class="pillars-wrap">
    <div v-for="p in items" :key="p.key" class="pillar-row">
      <div class="pillar-row-head">
        <div class="pillar-name">
          <span class="pillar-dot" :style="{ background: p.color }"></span>
          <strong>{{ p.label }}</strong>
          <span class="sanskrit pillar-dev">{{ p.devanagari }}</span>
        </div>
        <span class="pillar-meta">{{ p.metaText || `${p.count} ${p.count === 1 ? 'goal' : 'goals'} · ${p.avgProgress}%` }}</span>
      </div>
      <div class="progress-track">
        <div
          class="progress-fill"
          :style="{ width: `${p.avgProgress}%`, background: p.color }"
        ></div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.donut-wrap {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.donut-center {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
}
.donut-val {
  font-family: var(--font-display);
  font-size: 1.7rem;
  font-weight: 700;
  line-height: 1;
}
.donut-lbl {
  font-size: 0.72rem;
  font-weight: 600;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.08em;
  margin-top: 4px;
}
.donut-sub {
  font-size: 0.7rem;
  color: var(--text-secondary);
}

.bars-wrap {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 10px;
  align-items: end;
  height: 164px;
  padding-top: 10px;
}
.bar-col {
  display: flex;
  flex-direction: column;
  align-items: center;
  height: 100%;
  gap: 5px;
}
.bar-track {
  flex: 1;
  width: 100%;
  max-width: 34px;
  background: var(--bg-inset);
  border: 1px solid var(--border);
  border-radius: 99px;
  display: flex;
  align-items: flex-end;
  overflow: hidden;
}
.bar-fill {
  width: 100%;
  background: linear-gradient(180deg, var(--gold-bright) 0%, var(--saffron) 55%, var(--sindoor) 100%);
  border-radius: 99px;
  transition: height 480ms var(--ease);
  min-height: 4px;
}
.bar-fill.empty {
  min-height: 0;
}
.bar-count {
  font-size: 0.72rem;
  font-weight: 700;
  color: var(--text-primary);
}
.bar-lbl {
  font-size: 0.72rem;
  color: var(--text-muted);
  font-weight: 600;
}

.pillars-wrap {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.pillar-row-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
  font-size: 0.88rem;
}
.pillar-name {
  display: inline-flex;
  align-items: center;
  gap: 7px;
}
.pillar-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
}
.pillar-dev {
  font-size: 0.82rem;
  color: var(--text-muted);
}
.pillar-meta {
  font-size: 0.8rem;
  color: var(--text-secondary);
  font-weight: 600;
}
</style>
