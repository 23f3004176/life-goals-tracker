<script setup>
import { ref, computed } from 'vue'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'

const props = defineProps({
  days: { type: Array, default: () => [] },
  maxCount: { type: Number, default: 0 },
  totalCheckins: { type: Number, default: 0 },
  activeDays: { type: Number, default: 0 }
})

const viewMode = ref('month')

const dayMap = computed(() => {
  const m = new Map()
  for (const d of props.days) {
    m.set(d.date, Number(d.count || 0))
  }
  return m
})

const latestDateObj = computed(() => {
  if (!props.days.length) return new Date()
  return new Date(props.days[props.days.length - 1].date + 'T00:00:00')
})

const monthCursor = ref(null)
const activeMonth = computed(() => {
  if (monthCursor.value) return monthCursor.value
  const d = latestDateObj.value
  return { year: d.getFullYear(), month: d.getMonth() }
})

const selectedDate = ref('')

const WEEKDAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
const MONTHS_SHORT = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
const MONTHS_LONG = [
  'January', 'February', 'March', 'April', 'May', 'June',
  'July', 'August', 'September', 'October', 'November', 'December'
]

function isoOf(year, month, day) {
  return `${year}-${String(month + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`
}

const todayIso = computed(() => {
  const d = latestDateObj.value
  return isoOf(d.getFullYear(), d.getMonth(), d.getDate())
})

const minMonthKey = computed(() => {
  if (!props.days.length) return activeMonth.value.year * 12 + activeMonth.value.month
  const d = new Date(props.days[0].date + 'T00:00:00')
  return d.getFullYear() * 12 + d.getMonth()
})

const maxMonthKey = computed(() => {
  const d = latestDateObj.value
  return d.getFullYear() * 12 + d.getMonth()
})

const canPrevMonth = computed(() => activeMonth.value.year * 12 + activeMonth.value.month > minMonthKey.value)
const canNextMonth = computed(() => activeMonth.value.year * 12 + activeMonth.value.month < maxMonthKey.value)

function shiftMonth(delta) {
  const next = activeMonth.value.year * 12 + activeMonth.value.month + delta
  if (next < minMonthKey.value || next > maxMonthKey.value) return
  monthCursor.value = { year: Math.floor(next / 12), month: next % 12 }
}

function goToday() {
  const d = latestDateObj.value
  monthCursor.value = { year: d.getFullYear(), month: d.getMonth() }
  selectedDate.value = todayIso.value
}

const monthCells = computed(() => {
  const { year, month } = activeMonth.value
  const firstDow = new Date(year, month, 1).getDay()
  const daysInMonth = new Date(year, month + 1, 0).getDate()
  const cells = []
  for (let i = 0; i < firstDow; i += 1) {
    cells.push({ empty: true, key: `pre-${i}` })
  }
  for (let d = 1; d <= daysInMonth; d += 1) {
    const iso = isoOf(year, month, d)
    const count = dayMap.value.get(iso) || 0
    cells.push({
      empty: false,
      key: iso,
      date: iso,
      day: d,
      count,
      isToday: iso === todayIso.value,
      inRange: dayMap.value.has(iso)
    })
  }
  while (cells.length % 7 !== 0) {
    cells.push({ empty: true, key: `post-${cells.length}` })
  }
  return cells
})

const monthStats = computed(() => {
  let checkins = 0
  let active = 0
  for (const c of monthCells.value) {
    if (!c.empty && c.count > 0) {
      checkins += c.count
      active += 1
    }
  }
  return { checkins, active }
})

const bestStreak = computed(() => {
  let best = 0
  let cur = 0
  for (const d of props.days) {
    if ((d.count || 0) > 0) {
      cur += 1
      if (cur > best) best = cur
    } else {
      cur = 0
    }
  }
  return best
})

const weeks = computed(() => {
  if (!props.days.length) return []
  const result = []
  const firstDow = new Date(props.days[0].date + 'T00:00:00').getDay()
  const padded = Array.from({ length: firstDow }, () => null).concat(props.days)
  while (padded.length % 7 !== 0) padded.push(null)
  for (let i = 0; i < padded.length; i += 7) {
    result.push(padded.slice(i, i + 7))
  }
  return result
})

const monthMarkers = computed(() => {
  const markers = []
  let lastMonth = -1
  weeks.value.forEach((week, idx) => {
    const realDay = week.find(Boolean)
    if (!realDay) {
      markers.push('')
      return
    }
    const m = new Date(realDay.date + 'T00:00:00').getMonth()
    if (m !== lastMonth && (idx === 0 || markers[idx - 1] === '')) {
      markers.push(MONTHS_SHORT[m])
      lastMonth = m
    } else if (m !== lastMonth) {
      markers.push(MONTHS_SHORT[m])
      lastMonth = m
    } else {
      markers.push('')
    }
  })
  return markers
})

const selectedInfo = computed(() => {
  const iso = selectedDate.value || todayIso.value
  if (!iso) return null
  const dt = new Date(iso + 'T00:00:00')
  const count = dayMap.value.get(iso) || 0
  const label = dt.toLocaleDateString(undefined, { weekday: 'long', month: 'long', day: 'numeric', year: 'numeric' })
  return { iso, label, count }
})

function selectDay(iso) {
  selectedDate.value = iso
}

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
  <section class="surface-card card-pad hm-card">
    <div class="hm-head">
      <div>
        <h3>365-Day Sadhana Consistency</h3>
        <p>{{ totalCheckins }} check-ins across {{ activeDays }} active days in the past year</p>
      </div>
      <div class="hm-head-right">
        <div class="hm-stats" aria-label="Consistency highlights">
          <span class="hm-stat"><strong>{{ totalCheckins }}</strong> total</span>
          <span class="hm-stat"><strong>{{ activeDays }}</strong> active days</span>
          <span class="hm-stat"><strong>{{ bestStreak }}d</strong> best run</span>
        </div>
        <div class="hm-switch" role="tablist" aria-label="Calendar display mode">
          <button
            type="button"
            role="tab"
            :aria-selected="viewMode === 'month'"
            class="hm-switch-btn"
            :class="{ active: viewMode === 'month' }"
            @click="viewMode = 'month'"
          >
            Calendar
          </button>
          <button
            type="button"
            role="tab"
            :aria-selected="viewMode === 'year'"
            class="hm-switch-btn"
            :class="{ active: viewMode === 'year' }"
            @click="viewMode = 'year'"
          >
            Year Grid
          </button>
        </div>
      </div>
    </div>

    <!-- Monthly Calendar View (Default — clean, serene, zero overwhelm) -->
    <div v-if="viewMode === 'month'" class="cal-view">
      <div class="cal-toolbar">
        <div class="cal-nav">
          <button
            type="button"
            class="icon-btn cal-arrow"
            :disabled="!canPrevMonth"
            aria-label="Previous month"
            @click="shiftMonth(-1)"
          >
            <HeritageIcon name="chevron-left" :size="15" />
          </button>
          <strong class="cal-month-title">{{ MONTHS_LONG[activeMonth.month] }} {{ activeMonth.year }}</strong>
          <button
            type="button"
            class="icon-btn cal-arrow"
            :disabled="!canNextMonth"
            aria-label="Next month"
            @click="shiftMonth(1)"
          >
            <HeritageIcon name="chevron-right" :size="15" />
          </button>
        </div>
        <div class="cal-meta">
          <span class="cal-month-stat">{{ monthStats.checkins }} check-ins · {{ monthStats.active }} active day{{ monthStats.active === 1 ? '' : 's' }}</span>
          <button type="button" class="btn btn-outline btn-sm" @click="goToday">Today</button>
        </div>
      </div>

      <div class="cal-weekdays" aria-hidden="true">
        <span v-for="w in WEEKDAYS" :key="w">{{ w }}</span>
      </div>
      <div class="cal-grid" role="grid" :aria-label="`${MONTHS_LONG[activeMonth.month]} ${activeMonth.year} Sadhana calendar`">
        <template v-for="cell in monthCells" :key="cell.key">
          <div v-if="cell.empty" class="cal-cell empty" aria-hidden="true"></div>
          <button
            v-else
            type="button"
            class="cal-cell"
            :class="[
              levelClass(cell.count),
              {
                today: cell.isToday,
                selected: selectedDate === cell.date,
                outside: !cell.inRange
              }
            ]"
            :title="`${cell.date}: ${cell.count} ritual${cell.count === 1 ? '' : 's'}`"
            @click="selectDay(cell.date)"
          >
            <span class="cal-day-num">{{ cell.day }}</span>
            <span v-if="cell.count > 0" class="cal-count">{{ cell.count }}</span>
          </button>
        </template>
      </div>
    </div>

    <!-- Year Grid View (Aligned 53-week matrix with Month & Weekday labels) -->
    <div
      v-else
      class="hm-scroll"
      role="img"
      :aria-label="`Sadhana heatmap showing ${totalCheckins} check-ins over ${activeDays} active days`"
    >
      <div class="hm-matrix">
        <div class="hm-dow-col" aria-hidden="true">
          <span></span>
          <span>Mon</span>
          <span></span>
          <span>Wed</span>
          <span></span>
          <span>Fri</span>
          <span></span>
        </div>
        <div class="hm-main">
          <div class="hm-months" aria-hidden="true">
            <span v-for="(label, idx) in monthMarkers" :key="`m-${idx}`">{{ label }}</span>
          </div>
          <div class="hm-grid">
            <div v-for="(week, wIdx) in weeks" :key="wIdx" class="hm-col">
              <button
                v-for="(cell, dIdx) in week"
                :key="cell ? cell.date : `pad-${wIdx}-${dIdx}`"
                type="button"
                class="hm-cell"
                :class="[cell ? levelClass(cell.count) : 'pad', { selected: cell && selectedDate === cell.date }]"
                :disabled="!cell"
                :title="cell ? `${cell.date}: ${cell.count} ritual${cell.count === 1 ? '' : 's'}` : ''"
                @click="cell && selectDay(cell.date)"
              ></button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Bottom Legend + Selected Day Readout -->
    <div class="hm-foot">
      <div v-if="selectedInfo" class="hm-detail">
        <strong>{{ selectedInfo.label }}</strong>
        <span>
          <template v-if="selectedInfo.count > 0">
            · {{ selectedInfo.count }} ritual{{ selectedInfo.count === 1 ? '' : 's' }} completed
          </template>
          <template v-else>· Rest day — gentle continuity awaits</template>
        </span>
      </div>
      <div class="hm-legend" aria-hidden="true">
        <span>Less</span>
        <i class="hm-leg lv-0"></i>
        <i class="hm-leg lv-1"></i>
        <i class="hm-leg lv-2"></i>
        <i class="hm-leg lv-3"></i>
        <i class="hm-leg lv-4"></i>
        <span>More</span>
      </div>
    </div>
  </section>
</template>

<style scoped>
.hm-card {
  margin-top: 20px;
}
.hm-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 14px;
  flex-wrap: wrap;
  margin-bottom: 16px;
}
.hm-head p {
  font-size: 0.82rem;
  color: var(--text-muted);
  margin-top: 2px;
}
.hm-head-right {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.hm-stats {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}
.hm-stat {
  font-size: 0.75rem;
  color: var(--text-muted);
  padding: 4px 10px;
  border-radius: 99px;
  border: 1px solid var(--border);
  background: var(--bg-inset);
  white-space: nowrap;
}
.hm-stat strong {
  color: var(--text-primary);
  font-variant-numeric: tabular-nums;
}
.hm-switch {
  display: inline-flex;
  padding: 3px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: var(--bg-inset);
  gap: 2px;
}
.hm-switch-btn {
  border: 0;
  background: transparent;
  color: var(--text-secondary);
  font-size: 0.78rem;
  font-weight: 600;
  padding: 5px 12px;
  border-radius: 7px;
  transition: all var(--t-fast);
  white-space: nowrap;
}
.hm-switch-btn.active {
  background: var(--bg-surface);
  color: var(--sindoor);
  box-shadow: var(--shadow-sm);
}

/* Monthly Calendar View */
.cal-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 12px;
}
.cal-nav {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
.cal-arrow {
  width: 32px;
  height: 32px;
}
.cal-arrow:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}
.cal-month-title {
  font-size: 1rem;
  font-weight: 700;
  color: var(--text-primary);
  min-width: 136px;
  text-align: center;
}
.cal-meta {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.cal-month-stat {
  font-size: 0.78rem;
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
}
.cal-weekdays {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 6px;
  margin-bottom: 6px;
}
.cal-weekdays span {
  text-align: center;
  font-size: 0.71rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--text-muted);
}
.cal-grid {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 6px;
}
.cal-cell {
  position: relative;
  min-height: 54px;
  padding: 6px 8px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: var(--bg-inset);
  color: var(--text-primary);
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  justify-content: space-between;
  text-align: left;
  transition: transform var(--t-fast), border-color var(--t-fast), box-shadow var(--t-fast);
}
.cal-cell:hover:not(.empty) {
  transform: translateY(-1px);
  border-color: var(--gold);
}
.cal-cell.empty {
  border-color: transparent;
  background: transparent;
  pointer-events: none;
}
.cal-cell.outside {
  opacity: 0.4;
}
.cal-cell.today {
  border: 1.5px solid var(--gold);
  box-shadow: 0 0 0 2px color-mix(in srgb, var(--gold) 22%, transparent);
}
.cal-cell.selected {
  outline: 2px solid var(--sindoor);
  outline-offset: 1px;
}
.cal-day-num {
  font-size: 0.8rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}
.cal-count {
  align-self: flex-end;
  font-size: 0.68rem;
  font-weight: 700;
  line-height: 1;
  padding: 3px 6px;
  border-radius: 99px;
  background: rgba(255, 255, 255, 0.24);
  font-variant-numeric: tabular-nums;
}
.cal-cell.lv-1 {
  background: color-mix(in srgb, var(--gold) 26%, var(--bg-surface));
  border-color: color-mix(in srgb, var(--gold) 45%, var(--border));
}
.cal-cell.lv-2 {
  background: color-mix(in srgb, var(--gold) 52%, var(--bg-surface));
  border-color: color-mix(in srgb, var(--gold) 65%, var(--border));
}
.cal-cell.lv-3 {
  background: color-mix(in srgb, var(--sindoor) 72%, var(--bg-surface));
  border-color: var(--sindoor);
  color: #fff8ed;
}
.cal-cell.lv-4 {
  background: var(--tulsi);
  border-color: var(--tulsi);
  color: #fffdf8;
}

/* Year Grid View */
.hm-scroll {
  overflow-x: auto;
  padding-bottom: 6px;
}
.hm-matrix {
  display: grid;
  grid-template-columns: 30px minmax(0, 1fr);
  gap: 8px;
  min-width: 760px;
}
.hm-dow-col {
  display: grid;
  grid-template-rows: repeat(7, 1fr);
  gap: 4px;
  padding-top: 20px;
  font-size: 0.64rem;
  font-weight: 600;
  color: var(--text-muted);
  text-align: right;
  align-items: center;
}
.hm-main {
  min-width: 0;
}
.hm-months {
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: minmax(11px, 1fr);
  gap: 4px;
  height: 16px;
  margin-bottom: 4px;
  font-size: 0.64rem;
  font-weight: 700;
  color: var(--text-muted);
  white-space: nowrap;
}
.hm-grid {
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: minmax(11px, 1fr);
  gap: 4px;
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
  border: 0;
  padding: 0;
  display: block;
  cursor: pointer;
}
.hm-cell.pad {
  background: transparent;
  cursor: default;
}
.hm-cell.selected {
  outline: 1.5px solid var(--sindoor);
  outline-offset: 1px;
}
.hm-cell.lv-0,
.hm-leg.lv-0 {
  background: var(--bg-inset);
  border: 1px solid var(--border);
}
.hm-cell.lv-1,
.hm-leg.lv-1 {
  background: color-mix(in srgb, var(--gold) 36%, transparent);
}
.hm-cell.lv-2,
.hm-leg.lv-2 {
  background: color-mix(in srgb, var(--gold) 74%, transparent);
}
.hm-cell.lv-3,
.hm-leg.lv-3 {
  background: color-mix(in srgb, var(--sindoor) 78%, transparent);
}
.hm-cell.lv-4,
.hm-leg.lv-4 {
  background: var(--tulsi);
}

/* Footer */
.hm-foot {
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px solid var(--border);
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}
.hm-detail {
  font-size: 0.8rem;
  color: var(--text-secondary);
}
.hm-detail strong {
  color: var(--text-primary);
  margin-right: 4px;
}
.hm-legend {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 0.72rem;
  color: var(--text-muted);
}
.hm-leg {
  width: 11px;
  height: 11px;
  border-radius: 3px;
  display: inline-block;
}

@media (max-width: 600px) {
  .cal-cell {
    min-height: 44px;
    padding: 4px 5px;
    border-radius: 8px;
  }
  .cal-day-num {
    font-size: 0.74rem;
  }
  .cal-count {
    font-size: 0.62rem;
    padding: 2px 4px;
  }
  .cal-month-title {
    min-width: 120px;
    font-size: 0.94rem;
  }
}
</style>
