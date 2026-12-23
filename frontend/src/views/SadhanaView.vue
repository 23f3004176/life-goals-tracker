<script setup>
import { ref, onMounted } from 'vue'
import { useWorkspaceStore } from '@/stores/workspace'
import { useAppStore, PILLARS } from '@/stores/app'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'
import EmptyState from '@/components/Common/EmptyState.vue'

const ws = useWorkspaceStore()
const app = useAppStore()

const showAdd = ref(false)
const form = ref({
  title: '',
  sanskritName: '',
  pillar: 'dharma',
  timeOfDay: 'Morning',
  targetPerWeek: 7
})

function shortDay(iso) {
  const d = new Date(iso + 'T00:00:00')
  return d.toLocaleDateString('en-IN', { weekday: 'short' })
}

function dayNum(iso) {
  return iso.slice(-2)
}

async function addHabit() {
  if (!form.value.title.trim()) return
  try {
    await ws.createHabit(form.value)
    form.value = { title: '', sanskritName: '', pillar: 'dharma', timeOfDay: 'Morning', targetPerWeek: 7 }
    showAdd.value = false
    app.toast('New Sadhana ritual added!', 'success')
  } catch {
    app.toast('Could not add ritual.', 'error')
  }
}

async function toggle(habit, day) {
  try {
    await ws.toggleHabit(habit.id, day)
  } catch {
    app.toast('Could not update habit log.', 'error')
  }
}

async function removeHabit(habit) {
  const ok = await app.confirm({
    title: 'Remove Sadhana Ritual?',
    message: `Remove "${habit.title}" and its streak history?`,
    confirmText: 'Remove',
    danger: true
  })
  if (!ok) return
  await ws.deleteHabit(habit.id)
  app.toast('Ritual removed.', 'info')
}

onMounted(() => ws.fetchHabits())
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1>Daily Sadhana</h1>
        <p>Keep the sacred flame steady — track daily rituals and unbroken streaks.</p>
      </div>
      <button class="btn btn-primary" @click="showAdd = !showAdd">
        <HeritageIcon name="plus" :size="16" /> {{ showAdd ? 'Close Form' : 'Add Ritual' }}
      </button>
    </div>

    <form v-if="showAdd" @submit.prevent="addHabit" class="surface-card card-pad" style="margin-bottom: 20px">
      <div class="form-grid-3">
        <div class="field">
          <label>Ritual Title *</label>
          <input v-model="form.title" class="input" placeholder="e.g., 20 min Pranayama" required />
        </div>
        <div class="field">
          <label>Sanskrit Name (Optional)</label>
          <input v-model="form.sanskritName" class="input" placeholder="e.g., Prana Sadhana" />
        </div>
        <div class="field">
          <label>Pillar</label>
          <select v-model="form.pillar" class="select">
            <option v-for="p in PILLARS" :key="p.key" :value="p.key">{{ p.label }} ({{ p.devanagari }})</option>
          </select>
        </div>
      </div>
      <div style="display: flex; gap: 12px; align-items: flex-end; margin-top: 12px; flex-wrap: wrap">
        <div class="field" style="min-width: 160px">
          <label>Time of Day</label>
          <select v-model="form.timeOfDay" class="select">
            <option>Morning</option>
            <option>Afternoon</option>
            <option>Evening</option>
            <option>Night</option>
          </select>
        </div>
        <button type="submit" class="btn btn-primary">Save Sadhana</button>
      </div>
    </form>

    <div v-if="ws.loadingHabits" class="loading-state">
      <div class="spinner"></div>
    </div>

    <EmptyState
      v-else-if="!ws.habits.length"
      icon="flame"
      title="Begin Your First Daily Ritual"
      subtitle="Small, faithful practices practiced every sunrise compound into extraordinary mastery."
    >
      <button class="btn btn-primary" @click="showAdd = true">Add First Ritual</button>
    </EmptyState>

    <div v-else class="table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th>Sadhana Ritual</th>
            <th>Pillar</th>
            <th v-for="d in ws.days" :key="d" style="text-align: center">
              <div>{{ shortDay(d) }}</div>
              <div style="font-size: 0.7rem; opacity: 0.7">{{ dayNum(d) }}</div>
            </th>
            <th style="text-align: center">Streak</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="h in ws.habits" :key="h.id">
            <td>
              <strong>{{ h.title }}</strong>
              <div style="font-size: 0.78rem; color: var(--text-muted)">
                <span v-if="h.sanskritName" class="sanskrit">{{ h.sanskritName }} · </span>
                {{ h.timeOfDay }}
              </div>
            </td>
            <td><span class="badge" :class="`badge-${h.pillar}`">{{ h.pillar }}</span></td>
            <td v-for="d in ws.days" :key="d" style="text-align: center">
              <button
                class="habit-dot"
                :class="{ checked: h.weekStatus?.[d] }"
                @click="toggle(h, d)"
                :aria-label="`Toggle ${h.title} on ${d}`"
              >
                <HeritageIcon v-if="h.weekStatus?.[d]" name="check" :size="14" />
              </button>
            </td>
            <td style="text-align: center">
              <span class="badge badge-gold">🔥 {{ h.streak }}d</span>
            </td>
            <td style="text-align: right">
              <button class="icon-btn" style="width: 30px; height: 30px" @click="removeHabit(h)" aria-label="Delete habit">
                <HeritageIcon name="trash" :size="14" />
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<style scoped>
.habit-dot {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  border: 1.5px solid var(--border-strong);
  background: var(--bg-inset);
  color: #fff;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  transition: all var(--t-fast);
}
.habit-dot:hover {
  border-color: var(--saffron);
  transform: scale(1.06);
}
.habit-dot.checked {
  background: linear-gradient(135deg, var(--saffron), var(--sindoor));
  border-color: var(--gold);
  box-shadow: 0 2px 8px rgba(155, 44, 44, 0.28);
}
</style>
