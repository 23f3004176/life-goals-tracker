<script setup>
import { ref, watch, onUnmounted } from 'vue'
import { PILLARS, CATEGORIES } from '@/stores/app'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'

const props = defineProps({
  open: { type: Boolean, default: false },
  goal: { type: Object, default: null }
})
const emit = defineEmits(['close', 'save'])

const form = ref({
  title: '',
  description: '',
  intention: '',
  pillar: 'dharma',
  category: 'personal',
  priority: 'medium',
  status: 'active',
  progress: 0,
  targetDate: '',
  tags: '',
  notes: '',
  milestones: []
})
const newMilestone = ref('')
const error = ref('')
const saving = ref(false)

function onKeydown(e) {
  if (e.key === 'Escape' && props.open && !saving.value) {
    emit('close')
  }
}

watch(
  () => [props.open, props.goal],
  () => {
    error.value = ''
    saving.value = false
    if (props.open) window.addEventListener('keydown', onKeydown)
    else window.removeEventListener('keydown', onKeydown)

    if (props.goal) {
      form.value = {
        title: props.goal.title || '',
        description: props.goal.description || '',
        intention: props.goal.intention || '',
        pillar: props.goal.pillar || 'dharma',
        category: props.goal.category || 'personal',
        priority: props.goal.priority || 'medium',
        status: props.goal.status || 'active',
        progress: props.goal.progress ?? 0,
        targetDate: props.goal.targetDate || '',
        tags: Array.isArray(props.goal.tags) ? props.goal.tags.join(', ') : '',
        notes: props.goal.notes || '',
        milestones: (props.goal.milestones || []).map((m) => ({
          title: m.title,
          completed: m.completed
        }))
      }
    } else {
      form.value = {
        title: '',
        description: '',
        intention: '',
        pillar: 'dharma',
        category: 'personal',
        priority: 'medium',
        status: 'active',
        progress: 0,
        targetDate: '',
        tags: '',
        notes: '',
        milestones: []
      }
    }
    newMilestone.value = ''
  },
  { immediate: true }
)

watch(
  () => form.value.milestones,
  (ms) => {
    if (ms && ms.length > 0) {
      const done = ms.filter((m) => m.completed).length
      form.value.progress = Math.round((done / ms.length) * 100)
    }
  },
  { deep: true }
)

onUnmounted(() => {
  window.removeEventListener('keydown', onKeydown)
})

function addMilestone() {
  const t = newMilestone.value.trim()
  if (!t) return
  form.value.milestones.push({ title: t, completed: false })
  newMilestone.value = ''
}

function removeMilestone(idx) {
  form.value.milestones.splice(idx, 1)
}

function submit() {
  if (!form.value.title.trim()) {
    error.value = 'Please enter a noble Sankalp title.'
    return
  }
  error.value = ''
  saving.value = true
  emit('save', { ...form.value }, () => {
    saving.value = false
  })
}
</script>

<template>
  <div v-if="open" class="modal-backdrop" @click.self="!saving && emit('close')">
    <div class="modal-card" role="dialog" aria-modal="true" :aria-label="goal ? 'Edit Goal' : 'Create Goal'">
      <div class="modal-header">
        <div>
          <h3>{{ goal ? 'Refine Your Sankalp' : 'Pledge a New Sankalp' }}</h3>
          <p style="font-size: 0.82rem; color: var(--text-muted); margin-top: 2px">
            Anchor your goal in one of the four timeless Purusharthas
          </p>
        </div>
        <button class="icon-btn" @click="emit('close')" aria-label="Close modal">
          <HeritageIcon name="x" :size="17" />
        </button>
      </div>

      <form @submit.prevent="submit">
        <div class="modal-body">
          <div v-if="error" class="form-error">{{ error }}</div>

          <div class="field">
            <label for="goal-title">Sankalp Title *</label>
            <input
              id="goal-title"
              v-model="form.title"
              class="input"
              placeholder="e.g., Master Python & Vue Architecture"
              required
            />
          </div>

          <div class="field">
            <label for="goal-intention">Your Deeper Intention ("Why")</label>
            <input
              id="goal-intention"
              v-model="form.intention"
              class="input"
              placeholder="Why does this goal matter to your life & values?"
            />
          </div>

          <div class="field">
            <label for="goal-desc">Description</label>
            <textarea
              id="goal-desc"
              v-model="form.description"
              class="textarea"
              placeholder="Outline the clarity, scope, and approach..."
              rows="3"
            ></textarea>
          </div>

          <div class="form-grid-3">
            <div class="field">
              <label for="goal-pillar">Purushartha Pillar</label>
              <select id="goal-pillar" v-model="form.pillar" class="select">
                <option v-for="p in PILLARS" :key="p.key" :value="p.key">
                  {{ p.label }} ({{ p.devanagari }})
                </option>
              </select>
            </div>
            <div class="field">
              <label for="goal-category">Category</label>
              <select id="goal-category" v-model="form.category" class="select">
                <option v-for="c in CATEGORIES" :key="c" :value="c">
                  {{ c.charAt(0).toUpperCase() + c.slice(1) }}
                </option>
              </select>
            </div>
            <div class="field">
              <label for="goal-priority">Priority</label>
              <select id="goal-priority" v-model="form.priority" class="select">
                <option value="high">High</option>
                <option value="medium">Medium</option>
                <option value="low">Low</option>
              </select>
            </div>
          </div>

          <div class="form-grid-3">
            <div class="field">
              <label for="goal-status">Status</label>
              <select id="goal-status" v-model="form.status" class="select">
                <option value="active">Active</option>
                <option value="in_progress">In Progress</option>
                <option value="paused">Paused</option>
                <option value="completed">Completed</option>
              </select>
            </div>
            <div class="field">
              <label for="goal-date">Target Date</label>
              <input id="goal-date" v-model="form.targetDate" type="date" class="input" />
            </div>
            <div class="field">
              <label for="goal-progress">Progress ({{ form.progress }}%)</label>
              <input
                id="goal-progress"
                v-model.number="form.progress"
                type="range"
                min="0"
                max="100"
                :disabled="form.milestones.length > 0"
                style="accent-color: var(--sindoor); margin-top: 12px"
              />
            </div>
          </div>

          <!-- Milestones Builder -->
          <div class="ms-box">
            <label style="font-size: 0.84rem; font-weight: 600; color: var(--text-secondary)">
              Milestones (Auto-calculates progress %)
            </label>
            <div class="ms-add-row">
              <input
                v-model="newMilestone"
                class="input"
                placeholder="Add a stepping stone and press Enter..."
                @keydown.enter.prevent="addMilestone"
              />
              <button type="button" class="btn btn-outline btn-sm" @click="addMilestone">
                <HeritageIcon name="plus" :size="15" /> Add
              </button>
            </div>
            <ul v-if="form.milestones.length" class="ms-list">
              <li v-for="(m, idx) in form.milestones" :key="idx">
                <label class="ms-check">
                  <input type="checkbox" v-model="m.completed" />
                  <span :class="{ done: m.completed }">{{ m.title }}</span>
                </label>
                <button type="button" class="ms-del" @click="removeMilestone(idx)" aria-label="Remove milestone">
                  <HeritageIcon name="x" :size="14" />
                </button>
              </li>
            </ul>
          </div>

          <div class="form-grid-2">
            <div class="field">
              <label for="goal-tags">Tags (comma-separated)</label>
              <input id="goal-tags" v-model="form.tags" class="input" placeholder="focus, health, 2026" />
            </div>
            <div class="field">
              <label for="goal-notes">Personal Notes</label>
              <input id="goal-notes" v-model="form.notes" class="input" placeholder="Key reminders or resources" />
            </div>
          </div>
        </div>

        <div class="modal-footer">
          <button type="button" class="btn btn-outline" @click="emit('close')">Cancel</button>
          <button type="submit" class="btn btn-primary" :disabled="saving">
            <HeritageIcon name="check" :size="16" />
            {{ goal ? 'Save Changes' : 'Create Sankalp' }}
          </button>
        </div>
      </form>
    </div>
  </div>
</template>

<style scoped>
.ms-box {
  background: var(--bg-inset);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 14px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.ms-add-row {
  display: flex;
  gap: 8px;
}
.ms-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.ms-list li {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  background: var(--bg-surface);
  border: 1px solid var(--border);
  padding: 7px 10px;
  border-radius: 8px;
  font-size: 0.86rem;
}
.ms-check {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  flex: 1;
}
.ms-check span.done {
  text-decoration: line-through;
  color: var(--text-muted);
}
.ms-del {
  border: none;
  background: transparent;
  color: var(--text-muted);
  display: inline-flex;
  padding: 3px;
}
.ms-del:hover {
  color: var(--danger);
}
</style>
