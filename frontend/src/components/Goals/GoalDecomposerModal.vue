<script setup>
import { ref, watch, onUnmounted } from 'vue'
import api, { extractError } from '@/services/api'
import { useGoalsStore } from '@/stores/goals'
import { useWorkspaceStore } from '@/stores/workspace'
import { useAppStore, PILLARS } from '@/stores/app'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'

const props = defineProps({
  open: { type: Boolean, default: false }
})
const emit = defineEmits(['close', 'adopted'])

function onKeydown(e) {
  if (e.key === 'Escape' && props.open && !adopting.value) {
    resetAndClose()
  }
}

watch(
  () => props.open,
  (isOpen) => {
    if (isOpen) window.addEventListener('keydown', onKeydown)
    else window.removeEventListener('keydown', onKeydown)
  },
  { immediate: true }
)

onUnmounted(() => {
  window.removeEventListener('keydown', onKeydown)
})

const goalsStore = useGoalsStore()
const ws = useWorkspaceStore()
const app = useAppStore()

const prompt = ref('')
const durationDays = ref(90)
const loading = ref(false)
const adopting = ref(false)
const plan = ref(null)
const source = ref('local')

const examples = [
  'Run my first half marathon calmly',
  'Learn Python & ship a real web app',
  'Save a 6-month emergency fund',
  'Build a peaceful 15-minute morning meditation habit'
]

async function generatePlan(preset) {
  if (typeof preset === 'string') prompt.value = preset
  if (prompt.value.trim().length < 3) {
    app.toast('Describe your goal in a few words first.', 'warning')
    return
  }
  loading.value = true
  try {
    const res = await api.post('/ai/decompose', {
      prompt: prompt.value.trim(),
      durationDays: Number(durationDays.value) || 90
    })
    plan.value = res.data.plan
    source.value = res.data.source || 'local'
  } catch (err) {
    app.toast(extractError(err, 'Could not decompose goal.'), 'error')
  } finally {
    loading.value = false
  }
}

async function adoptPlan() {
  if (!plan.value) return
  adopting.value = true
  try {
    const targetDate = new Date(Date.now() + (Number(plan.value.durationDays) || 90) * 86400000)
      .toISOString()
      .slice(0, 10)
    const createdGoal = await goalsStore.createGoal({
      title: plan.value.title,
      description: `Decomposed with Sankalp Smart Plan (${plan.value.durationDays} days).`,
      intention: plan.value.intention,
      pillar: plan.value.pillar,
      category: plan.value.category,
      priority: plan.value.priority || 'high',
      status: 'active',
      targetDate,
      milestones: (plan.value.milestones || []).filter((m) => String(m).trim())
    })
    for (const h of plan.value.habits || []) {
      if (h.title && h.title.trim()) {
        await ws.createHabit({
          title: h.title.trim(),
          sanskritName: h.sanskritName || '',
          pillar: plan.value.pillar,
          timeOfDay: h.timeOfDay || 'Morning',
          targetPerWeek: 7,
          graceDaysPerWeek: 1,
          goalId: createdGoal?.id || null
        })
      }
    }
    app.toast('Adopted your Sankalp plan with milestones & daily rituals!', 'success')
    emit('adopted', createdGoal)
    resetAndClose()
  } catch (err) {
    app.toast(extractError(err, 'Could not adopt Sankalp plan.'), 'error')
  } finally {
    adopting.value = false
  }
}

function resetAndClose() {
  plan.value = null
  prompt.value = ''
  emit('close')
}
</script>

<template>
  <div v-if="open" class="modal-backdrop" @click.self="resetAndClose">
    <div class="modal-card decomposer-modal" role="dialog" aria-modal="true" aria-label="Smart Sankalp Decomposer">
      <div class="modal-header">
        <div>
          <span class="badge badge-gold">Smart Plan Decomposer</span>
          <h3 style="margin-top: 6px">Turn a Fuzzy Goal Into Action</h3>
        </div>
        <button class="icon-btn" @click="resetAndClose" aria-label="Close decomposer">
          <HeritageIcon name="x" :size="16" />
        </button>
      </div>

      <div class="modal-body">
        <div class="field">
          <label for="dec-prompt">What would you like to achieve?</label>
          <textarea
            id="dec-prompt"
            v-model="prompt"
            class="textarea"
            rows="2"
            placeholder="e.g., Prepare calmly for UPSC Prelims while staying healthy..."
            @keydown.meta.enter.prevent="generatePlan()"
            @keydown.ctrl.enter.prevent="generatePlan()"
          ></textarea>
        </div>

        <div class="dec-controls">
          <div class="field" style="max-width: 170px">
            <label for="dec-dur">Time Horizon</label>
            <select id="dec-dur" v-model.number="durationDays" class="select" style="height: 40px">
              <option :value="21">21 days</option>
              <option :value="40">40 days</option>
              <option :value="90">90 days</option>
              <option :value="108">108 days</option>
              <option :value="180">6 months</option>
            </select>
          </div>
          <button type="button" class="btn btn-primary" :disabled="loading" @click="generatePlan()">
            <HeritageIcon name="sparkles" :size="15" />
            {{ loading ? 'Crafting Plan...' : plan ? 'Regenerate' : 'Build Plan' }}
          </button>
        </div>

        <div v-if="!plan" class="dec-examples">
          <span style="font-size: 0.78rem; color: var(--text-muted)">Try an example:</span>
          <button
            v-for="ex in examples"
            :key="ex"
            type="button"
            class="chip-btn"
            @click="generatePlan(ex)"
          >
            {{ ex }}
          </button>
        </div>

        <div v-else class="plan-preview manuscript-panel">
          <div class="plan-top">
            <span class="badge" :class="`badge-${plan.pillar}`">{{ plan.pillar }}</span>
            <span class="badge badge-neutral">{{ source === 'gemini' ? 'Gemini Assisted' : 'Smart Blueprint' }}</span>
          </div>
          <div class="form-grid-2" style="margin-top: 10px">
            <div class="field">
              <label>Goal Title</label>
              <input v-model="plan.title" class="input" />
            </div>
            <div class="field">
              <label>Pillar (Purushartha)</label>
              <select v-model="plan.pillar" class="select">
                <option v-for="p in PILLARS" :key="p.key" :value="p.key">{{ p.label }} ({{ p.devanagari }})</option>
              </select>
            </div>
          </div>
          <div class="field" style="margin-top: 10px">
            <label>Core Intention ("Why")</label>
            <input v-model="plan.intention" class="input" />
          </div>

          <div class="plan-list">
            <strong>5 Milestones</strong>
            <ul>
              <li v-for="(m, idx) in plan.milestones" :key="idx">
                <input v-model="plan.milestones[idx]" class="input" style="padding: 7px 10px; font-size: 0.86rem" />
              </li>
            </ul>
          </div>

          <div class="plan-list">
            <strong>2 Linked Daily Sadhana Rituals</strong>
            <ul>
              <li v-for="(h, idx) in plan.habits" :key="idx" class="habit-preview-row">
                <input v-model="h.title" class="input" style="padding: 7px 10px; font-size: 0.86rem" />
                <span class="badge badge-gold">{{ h.timeOfDay }}</span>
              </li>
            </ul>
          </div>

          <div class="plan-actions">
            <button type="button" class="btn btn-outline btn-sm" @click="plan = null">Start Over</button>
            <button type="button" class="btn btn-primary" :disabled="adopting" @click="adoptPlan">
              <HeritageIcon name="check" :size="15" />
              {{ adopting ? 'Adopting...' : 'Adopt Sankalp Plan' }}
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.decomposer-modal {
  max-width: 660px;
}
.dec-controls {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 12px;
  margin-top: 12px;
  flex-wrap: wrap;
}
.dec-examples {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  margin-top: 14px;
}
.chip-btn {
  border: 1px solid var(--border);
  background: var(--bg-surface-muted);
  color: var(--text-secondary);
  border-radius: 99px;
  padding: 5px 12px;
  font-size: 0.78rem;
  cursor: pointer;
}
.chip-btn:hover {
  border-color: var(--sindoor);
  color: var(--text-primary);
}
.plan-preview {
  margin-top: 16px;
  padding: 16px;
}
.plan-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
}
.plan-list {
  margin-top: 12px;
}
.plan-list strong {
  display: block;
  font-size: 0.82rem;
  color: var(--text-secondary);
  margin-bottom: 6px;
}
.plan-list ul {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.habit-preview-row {
  display: flex;
  gap: 8px;
  align-items: center;
}
.plan-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 16px;
}
</style>
