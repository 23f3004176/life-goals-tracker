<script setup>
import { computed } from 'vue'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'

const props = defineProps({
  goal: { type: Object, required: true }
})
const emit = defineEmits(['open', 'edit', 'delete', 'duplicate', 'complete'])

const msDone = computed(() => (props.goal.milestones || []).filter((m) => m.completed).length)
const msTotal = computed(() => (props.goal.milestones || []).length)
</script>

<template>
  <article
    class="goal-card surface-card interactive"
    tabindex="0"
    role="button"
    :aria-label="`Open goal: ${goal.title}`"
    @click="emit('open', goal)"
    @keydown.enter="emit('open', goal)"
    @keydown.space.prevent="emit('open', goal)"
  >
    <div class="gc-head">
      <div class="gc-badges">
        <span class="badge" :class="`badge-${goal.pillar}`">{{ goal.pillar }}</span>
        <span class="badge" :class="`badge-${goal.priority}`">{{ goal.priority }}</span>
        <span v-if="goal.isOverdue" class="badge badge-high">Overdue</span>
      </div>
      <div class="gc-actions" @click.stop @keydown.stop>
        <button class="act-btn" title="Edit" @click="emit('edit', goal)" aria-label="Edit goal">
          <HeritageIcon name="edit" :size="14" />
        </button>
        <button class="act-btn" title="Duplicate" @click="emit('duplicate', goal)" aria-label="Duplicate goal">
          <HeritageIcon name="copy" :size="14" />
        </button>
        <button class="act-btn danger" title="Delete" @click="emit('delete', goal)" aria-label="Delete goal">
          <HeritageIcon name="trash" :size="14" />
        </button>
      </div>
    </div>

    <h3 class="gc-title" :class="{ completed: goal.status === 'completed' }">{{ goal.title }}</h3>
    <p v-if="goal.intention" class="gc-intention editorial-serif">"{{ goal.intention }}"</p>
    <p v-else-if="goal.description" class="gc-desc">{{ goal.description }}</p>

    <div class="gc-progress">
      <div class="gc-prog-row">
        <span class="gc-status">{{ goal.status.replace('_', ' ') }}</span>
        <strong>{{ goal.progress }}%</strong>
      </div>
      <div class="progress-track">
        <div
          class="progress-fill"
          :class="{ done: goal.status === 'completed' }"
          :style="{ width: goal.progress + '%' }"
        ></div>
      </div>
    </div>

    <div class="gc-footer">
      <span class="gc-meta">
        <HeritageIcon name="calendar" :size="13" />
        {{ goal.targetDate || 'No deadline' }}
      </span>
      <span v-if="msTotal" class="gc-meta">
        <HeritageIcon name="check" :size="13" />
        {{ msDone }}/{{ msTotal }} milestones
      </span>
      <button
        v-if="goal.status !== 'completed'"
        class="btn-mark"
        @click.stop="emit('complete', goal)"
        @keydown.stop
      >
        Mark Complete
      </button>
      <span v-else class="badge badge-success">Siddha ✓</span>
    </div>
  </article>
</template>

<style scoped>
.goal-card {
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  cursor: pointer;
}
.gc-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 8px;
}
.gc-badges {
  display: flex;
  gap: 5px;
  flex-wrap: wrap;
  min-width: 0;
}
.gc-badges :deep(.badge),
.gc-badges .badge {
  padding: 3px 8px;
  font-size: 0.71rem;
  white-space: nowrap;
}
.gc-actions {
  display: flex;
  gap: 2px;
  flex-shrink: 0;
}
.act-btn {
  width: 28px;
  height: 28px;
  border-radius: 7px;
  border: 1px solid transparent;
  background: transparent;
  color: var(--text-muted);
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.act-btn:hover {
  background: var(--bg-inset);
  color: var(--text-primary);
  border-color: var(--border);
}
.act-btn.danger:hover {
  background: var(--danger-soft);
  color: var(--danger);
}
.gc-title {
  font-size: 1.06rem;
  line-height: 1.32;
}
.gc-title.completed {
  text-decoration: line-through;
  color: var(--text-muted);
}
.gc-intention {
  font-style: italic;
  font-size: 0.98rem;
  color: var(--text-secondary);
  display: -webkit-box;
  line-clamp: 2;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.gc-desc {
  font-size: 0.87rem;
  color: var(--text-secondary);
  display: -webkit-box;
  line-clamp: 2;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.gc-progress {
  margin-top: auto;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.gc-prog-row {
  display: flex;
  justify-content: space-between;
  font-size: 0.8rem;
}
.gc-status {
  text-transform: capitalize;
  color: var(--text-muted);
  font-weight: 600;
}
.gc-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
  padding-top: 10px;
  border-top: 1px solid var(--border);
  font-size: 0.78rem;
  color: var(--text-muted);
}
.gc-meta {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}
.btn-mark {
  border: 1px solid var(--border-strong);
  background: var(--bg-inset);
  color: var(--tulsi);
  padding: 4px 10px;
  border-radius: 99px;
  font-size: 0.74rem;
  font-weight: 700;
  transition: all var(--t-fast);
}
.btn-mark:hover {
  background: var(--tulsi);
  color: #fff;
  border-color: var(--tulsi);
}
</style>
