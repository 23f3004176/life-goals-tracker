<script setup>
import { ref, watch, onUnmounted } from 'vue'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'
import LotusDivider from '@/components/Common/LotusDivider.vue'

const props = defineProps({
  goal: { type: Object, default: null }
})
const emit = defineEmits(['close', 'edit', 'delete', 'toggle-milestone', 'add-milestone', 'delete-milestone', 'status-change', 'enable-share', 'disable-share'])

const newMs = ref('')
const copied = ref(false)
let copiedTimer = null

function submitMs(goalId) {
  const t = newMs.value.trim()
  if (!t) return
  emit('add-milestone', goalId, t)
  newMs.value = ''
}

function shareUrl(token) {
  return `${window.location.origin}/share/${token}`
}

async function copyShareLink(token) {
  try {
    await navigator.clipboard.writeText(shareUrl(token))
    copied.value = true
    clearTimeout(copiedTimer)
    copiedTimer = setTimeout(() => {
      copied.value = false
    }, 2000)
  } catch {
    // ignore clipboard restrictions
  }
}

function onKeydown(e) {
  if (e.key === 'Escape' && props.goal) {
    emit('close')
  }
}

watch(
  () => props.goal,
  (val) => {
    newMs.value = ''
    if (val) window.addEventListener('keydown', onKeydown)
    else window.removeEventListener('keydown', onKeydown)
  }
)

onUnmounted(() => {
  window.removeEventListener('keydown', onKeydown)
  clearTimeout(copiedTimer)
})
</script>

<template>
  <div v-if="goal" class="drawer-backdrop" @click.self="emit('close')">
    <div class="drawer-panel" role="dialog" aria-modal="true" :aria-label="goal.title">
      <div class="modal-header">
        <div style="display: flex; gap: 7px; flex-wrap: wrap">
          <span class="badge" :class="`badge-${goal.pillar}`">{{ goal.pillar }}</span>
          <span class="badge" :class="`badge-${goal.priority}`">{{ goal.priority }}</span>
          <span class="badge badge-neutral" style="text-transform: capitalize">{{ goal.category }}</span>
        </div>
        <button class="icon-btn" @click="emit('close')" aria-label="Close drawer">
          <HeritageIcon name="x" :size="17" />
        </button>
      </div>

      <div class="modal-body" style="flex: 1">
        <h2 style="font-size: 1.45rem; line-height: 1.28">{{ goal.title }}</h2>
        <p v-if="goal.intention" class="intention-callout editorial-serif">
          “{{ goal.intention }}”
        </p>
        <p v-if="goal.description" style="color: var(--text-secondary); font-size: 0.94rem">
          {{ goal.description }}
        </p>

        <div class="detail-meta-grid">
          <div class="meta-box">
            <label for="drawer-goal-status">Status</label>
            <select
              id="drawer-goal-status"
              class="select"
              :value="goal.status"
              @change="emit('status-change', goal, $event.target.value)"
            >
              <option value="active">Active</option>
              <option value="in_progress">In Progress</option>
              <option value="paused">Paused</option>
              <option value="completed">Completed</option>
            </select>
          </div>
          <div class="meta-box">
            <span>Target Date</span>
            <strong>{{ goal.targetDate || 'Open timeline' }}</strong>
          </div>
          <div class="meta-box">
            <span>Progress</span>
            <strong>{{ goal.progress }}%</strong>
          </div>
        </div>

        <div class="progress-track" style="height: 10px">
          <div
            class="progress-fill"
            :class="{ done: goal.status === 'completed' }"
            :style="{ width: goal.progress + '%' }"
          ></div>
        </div>

        <LotusDivider label="Milestones" compact />

        <div style="display: flex; gap: 8px">
          <input
            v-model="newMs"
            class="input"
            placeholder="Add a new milestone..."
            @keydown.enter.prevent="submitMs(goal.id)"
          />
          <button class="btn btn-primary btn-sm" @click="submitMs(goal.id)">
            <HeritageIcon name="plus" :size="15" /> Add
          </button>
        </div>

        <div v-if="!goal.milestones?.length" style="color: var(--text-muted); font-size: 0.88rem">
          No milestones yet. Break your Sankalp into peaceful stepping stones.
        </div>
        <ul v-else class="drawer-ms-list">
          <li v-for="m in goal.milestones" :key="m.id" :class="{ done: m.completed }">
            <label class="ms-toggle">
              <input
                type="checkbox"
                :checked="m.completed"
                @change="emit('toggle-milestone', goal.id, m)"
              />
              <span>{{ m.title }}</span>
            </label>
            <button
              class="ms-remove"
              @click="emit('delete-milestone', goal.id, m.id)"
              aria-label="Delete milestone"
            >
              <HeritageIcon name="trash" :size="14" />
            </button>
          </li>
        </ul>

        <div v-if="goal.notes" class="notes-card">
          <strong>Notes & Reflections</strong>
          <p>{{ goal.notes }}</p>
        </div>

        <div v-if="goal.tags?.length" style="display: flex; gap: 6px; flex-wrap: wrap">
          <span v-for="t in goal.tags" :key="t" class="badge badge-gold">#{{ t }}</span>
        </div>

        <div class="notes-card">
          <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap">
            <strong>Sangha Share Link (Read-Only)</strong>
            <button
              v-if="!goal.shareToken"
              type="button"
              class="btn btn-outline btn-sm"
              @click="emit('enable-share', goal)"
            >
              Enable Share Link
            </button>
            <button
              v-else
              type="button"
              class="btn btn-ghost btn-sm"
              @click="emit('disable-share', goal)"
            >
              Revoke Link
            </button>
          </div>
          <div v-if="goal.shareToken" style="display: flex; gap: 8px; margin-top: 8px; align-items: center">
            <input class="input" :value="shareUrl(goal.shareToken)" readonly style="font-size: 0.78rem; padding: 6px 8px" />
            <button type="button" class="btn btn-outline btn-sm" @click="copyShareLink(goal.shareToken)">
              {{ copied ? 'Copied!' : 'Copy' }}
            </button>
            <a :href="shareUrl(goal.shareToken)" target="_blank" rel="noopener" class="btn btn-ghost btn-sm">Open</a>
          </div>
          <p v-else style="margin-top: 4px; font-size: 0.8rem">
            Share progress safely without exposing your email or private notes.
          </p>
        </div>
      </div>

      <div class="modal-footer" style="justify-content: space-between">
        <button class="btn btn-danger btn-sm" @click="emit('delete', goal)">
          <HeritageIcon name="trash" :size="15" /> Delete
        </button>
        <div style="display: flex; gap: 8px">
          <button class="btn btn-outline btn-sm" @click="emit('edit', goal)">
            <HeritageIcon name="edit" :size="15" /> Edit Details
          </button>
          <button class="btn btn-primary btn-sm" @click="emit('close')">Done</button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.intention-callout {
  font-size: 1.12rem;
  font-style: italic;
  color: var(--sindoor);
  padding: 12px 16px;
  border-radius: 10px;
  background: var(--sindoor-soft);
  border-left: 3px solid var(--gold);
}
.detail-meta-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}
.meta-box {
  background: var(--bg-inset);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 10px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.meta-box span,
.meta-box label {
  font-size: 0.72rem;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--text-muted);
  font-weight: 700;
}
.meta-box .select {
  padding: 5px 8px;
  font-size: 0.84rem;
}
.drawer-ms-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.drawer-ms-list li {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 10px 12px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: var(--bg-inset);
  font-size: 0.9rem;
}
.drawer-ms-list li.done {
  opacity: 0.72;
}
.drawer-ms-list li.done span {
  text-decoration: line-through;
}
.ms-toggle {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 1;
  cursor: pointer;
}
.ms-remove {
  border: none;
  background: transparent;
  color: var(--text-muted);
  display: inline-flex;
  padding: 4px;
}
.ms-remove:hover {
  color: var(--danger);
}
.notes-card {
  background: var(--bg-inset);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 14px;
  font-size: 0.88rem;
}
.notes-card strong {
  display: block;
  margin-bottom: 4px;
}
.notes-card p {
  color: var(--text-secondary);
}
</style>
