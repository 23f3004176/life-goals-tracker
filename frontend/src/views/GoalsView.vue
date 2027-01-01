<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { extractError } from '@/services/api'
import { celebrate } from '@/utils/celebrate'
import { useGoalsStore } from '@/stores/goals'
import { useAppStore, PILLARS, CATEGORIES } from '@/stores/app'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'
import EmptyState from '@/components/Common/EmptyState.vue'
import GoalCard from '@/components/Goals/GoalCard.vue'
import GoalFormModal from '@/components/Goals/GoalFormModal.vue'
import GoalDetailDrawer from '@/components/Goals/GoalDetailDrawer.vue'
import GoalDecomposerModal from '@/components/Goals/GoalDecomposerModal.vue'
import PaginationBar from '@/components/Common/PaginationBar.vue'
import SankalpLoader from '@/components/Common/SankalpLoader.vue'
import { t } from '@/utils/i18n'

const route = useRoute()
const router = useRouter()
const goalsStore = useGoalsStore()
const app = useAppStore()

const viewMode = ref('grid') // 'grid' | 'list' | 'kanban'
const showForm = ref(false)
const showDecomposer = ref(false)
const editingGoal = ref(null)
const selectedGoalId = ref(null)
const showExports = ref(false)
const exportMenuOpen = ref(false)
const exportMenuRef = ref(null)
const draggingGoalId = ref(null)
const dragOverCol = ref(null)

function onExportDocClick(e) {
  if (exportMenuOpen.value && exportMenuRef.value && !exportMenuRef.value.contains(e.target)) {
    exportMenuOpen.value = false
  }
}
function runExport(fn) {
  exportMenuOpen.value = false
  fn()
}

const selectedGoal = computed(() =>
  goalsStore.goals.find((g) => g.id === selectedGoalId.value) || null
)

const hasActiveFilters = computed(() => {
  const f = goalsStore.filters
  return Boolean(f.search || f.pillar || f.category || f.priority || f.status || f.overdue)
})

const kanbanColumns = computed(() => [
  { key: 'active', label: 'Active Pledge', items: goalsStore.goals.filter((g) => g.status === 'active' || g.status === 'paused') },
  { key: 'in_progress', label: 'In Sadhana', items: goalsStore.goals.filter((g) => g.status === 'in_progress') },
  { key: 'completed', label: 'Siddha (Completed)', items: goalsStore.goals.filter((g) => g.status === 'completed') }
])

function openCreate() {
  editingGoal.value = null
  showForm.value = true
}

function openEdit(goal) {
  editingGoal.value = goal
  showForm.value = true
}

async function handleSave(payload, done) {
  try {
    if (editingGoal.value) {
      await goalsStore.updateGoal(editingGoal.value.id, payload)
      app.toast('Sankalp updated.', 'success')
    } else {
      await goalsStore.createGoal(payload)
      app.toast('New Sankalp pledged!', 'success')
    }
    showForm.value = false
    editingGoal.value = null
  } catch (err) {
    app.toast(extractError(err, 'Could not save goal.'), 'error')
  } finally {
    done()
  }
}

async function handleDelete(goal) {
  const ok = await app.confirm({
    title: 'Delete Sankalp?',
    message: `Are you sure you want to permanently remove "${goal.title}" and its milestones?`,
    confirmText: 'Delete',
    danger: true
  })
  if (!ok) return
  try {
    await goalsStore.deleteGoal(goal.id)
    if (selectedGoalId.value === goal.id) selectedGoalId.value = null
    app.toast('Sankalp removed.', 'info')
  } catch (err) {
    app.toast(extractError(err, 'Failed to delete goal.'), 'error')
  }
}

async function handleDuplicate(goal) {
  try {
    await goalsStore.duplicateGoal(goal.id)
    app.toast('Sankalp duplicated.', 'success')
  } catch (err) {
    app.toast(extractError(err, 'Failed to duplicate goal.'), 'error')
  }
}

async function handleComplete(goal) {
  try {
    await goalsStore.updateGoal(goal.id, { status: 'completed', progress: 100 })
    celebrate({ xp: 100, label: 'Sankalp Siddha!', tone: 'complete', intense: true })
    app.toast(`Sankalp Siddha! "${goal.title}" completed.`, 'success')
  } catch (err) {
    app.toast(extractError(err, 'Could not update status.'), 'error')
  }
}

async function handleStatusChange(goal, status) {
  try {
    await goalsStore.updateGoal(goal.id, { status })
    if (status === 'completed' && goal.status !== 'completed') {
      celebrate({ xp: 100, label: 'Sankalp Siddha!', tone: 'complete', intense: true })
    }
    app.toast(`Moved to ${status.replace('_', ' ')}.`, 'info')
  } catch (err) {
    app.toast(extractError(err, 'Could not change status.'), 'error')
  }
}

function onDragStart(goal, e) {
  draggingGoalId.value = goal.id
  if (e?.dataTransfer) {
    e.dataTransfer.effectAllowed = 'move'
    e.dataTransfer.setData('text/plain', String(goal.id))
  }
}

function onDragEnd() {
  draggingGoalId.value = null
  dragOverCol.value = null
}

function onDragOver(colKey, e) {
  e.preventDefault()
  dragOverCol.value = colKey
}

async function onDrop(colKey, e) {
  e.preventDefault()
  const rawId = Number(e?.dataTransfer?.getData('text/plain')) || draggingGoalId.value
  dragOverCol.value = null
  draggingGoalId.value = null
  if (!rawId) return
  const goal = goalsStore.goals.find((g) => g.id === rawId)
  if (!goal) return
  if (goal.status === colKey || (colKey === 'active' && goal.status === 'paused')) return
  await handleStatusChange(goal, colKey)
}

// Touch drag-and-drop fallback for phones & tablets where HTML5 drag events don't fire
let touchGoalId = null
let touchStartX = 0
let touchStartY = 0
let touchDragging = false

function onTouchStart(goal, e) {
  if (e.target?.closest('.kanban-move')) return
  const touch = e.touches?.[0]
  if (!touch) return
  touchGoalId = goal.id
  touchStartX = touch.clientX
  touchStartY = touch.clientY
  touchDragging = false
}

function onTouchMove(e) {
  if (!touchGoalId) return
  const touch = e.touches?.[0]
  if (!touch) return
  const dist = Math.hypot(touch.clientX - touchStartX, touch.clientY - touchStartY)
  if (!touchDragging && dist > 12) {
    touchDragging = true
    draggingGoalId.value = touchGoalId
  }
  if (!touchDragging) return
  const el = document.elementFromPoint(touch.clientX, touch.clientY)
  const colEl = el?.closest?.('.kanban-col[data-col]')
  dragOverCol.value = colEl?.dataset?.col || null
}

async function onTouchEnd() {
  const goalId = touchGoalId
  const targetCol = dragOverCol.value
  const wasDragging = touchDragging
  touchGoalId = null
  touchDragging = false
  draggingGoalId.value = null
  dragOverCol.value = null
  if (!wasDragging || !goalId || !targetCol) return
  const goal = goalsStore.goals.find((g) => g.id === goalId)
  if (!goal) return
  if (goal.status === targetCol || (targetCol === 'active' && goal.status === 'paused')) return
  await handleStatusChange(goal, targetCol)
}

async function handleEnableShare(goal) {
  try {
    await goalsStore.enableShare(goal.id)
    app.toast('Sangha read-only share link enabled.', 'success')
  } catch (err) {
    app.toast(extractError(err, 'Could not enable share link.'), 'error')
  }
}

async function handleDisableShare(goal) {
  try {
    await goalsStore.disableShare(goal.id)
    app.toast('Share link revoked.', 'info')
  } catch (err) {
    app.toast(extractError(err, 'Could not revoke share link.'), 'error')
  }
}

async function handleToggleMs(goalId, ms) {
  const wasCompleted = Boolean(ms.completed)
  try {
    const updatedGoal = await goalsStore.toggleMilestone(goalId, ms.id, { completed: !wasCompleted })
    if (!wasCompleted) {
      if (updatedGoal?.status === 'completed') {
        celebrate({ xp: 100, label: 'Sankalp Siddha!', tone: 'complete', intense: true })
      } else {
        celebrate({ xp: 25, label: 'Milestone Completed', tone: 'milestone' })
      }
    }
  } catch (err) {
    app.toast(extractError(err, 'Could not update milestone.'), 'error')
  }
}

async function handleAddMs(goalId, title) {
  try {
    await goalsStore.addMilestone(goalId, title)
    app.toast('Milestone added.', 'success')
  } catch (err) {
    app.toast(extractError(err, 'Could not add milestone.'), 'error')
  }
}

async function handleDeleteMs(goalId, msId) {
  try {
    await goalsStore.deleteMilestone(goalId, msId)
    app.toast('Milestone removed.', 'info')
  } catch (err) {
    app.toast(extractError(err, 'Could not remove milestone.'), 'error')
  }
}

async function exportInstant(fmt) {
  try {
    await goalsStore.downloadBlob(`/goals/export/${fmt}`, `sankalp_goals.${fmt}`)
    app.toast(`Downloaded sankalp_goals.${fmt}`, 'success')
  } catch (err) {
    app.toast(extractError(err, 'Export failed.'), 'error')
  }
}

async function queueAsyncExport() {
  try {
    const job = await goalsStore.requestAsyncExport()
    app.toast(
      job.status === 'completed'
        ? 'Your CSV export is ready to download!'
        : 'Preparing your CSV export in the background…',
      'success'
    )
    showExports.value = true
  } catch (err) {
    app.toast(extractError(err, 'Could not queue background export.'), 'error')
  }
}

function clearFilters() {
  goalsStore.filters = {
    search: '',
    pillar: '',
    category: '',
    priority: '',
    status: '',
    overdue: false,
    sort: 'newest'
  }
}

function printPage() {
  window.print()
}

let searchTimer = null
watch(
  () => ({ ...goalsStore.filters }),
  () => {
    clearTimeout(searchTimer)
    searchTimer = setTimeout(() => {
      goalsStore.fetchGoals().catch(() => app.toast('Could not refresh goals.', 'error'))
    }, 180)
  }
)

watch(
  () => route.query.new,
  (val) => {
    if (val === '1') {
      openCreate()
      router.replace({ path: '/app/goals', query: {} })
    }
  }
)

watch(
  () => route.query.decompose,
  (val) => {
    if (val === '1') {
      showDecomposer.value = true
      router.replace({ path: '/app/goals', query: {} })
    }
  }
)

async function exportCalendar() {
  try {
    await goalsStore.downloadBlob('/calendar/sankalp.ics', 'sankalp.ics')
    app.toast('Downloaded sankalp.ics — import into Google or Apple Calendar!', 'success')
  } catch (err) {
    app.toast(extractError(err, 'Could not export calendar.'), 'error')
  }
}

function onExportKeydown(e) {
  if (e.key === 'Escape' && exportMenuOpen.value) {
    exportMenuOpen.value = false
  }
}

onMounted(async () => {
  document.addEventListener('click', onExportDocClick)
  window.addEventListener('keydown', onExportKeydown)
  try {
    await goalsStore.fetchGoals()
    await goalsStore.fetchExportJobs()
    if (route.query.decompose === '1') {
      showDecomposer.value = true
      router.replace({ path: '/app/goals', query: {} })
      return
    }
    if (route.query.new === '1') {
      openCreate()
      router.replace({ path: '/app/goals', query: {} })
      return
    }
    const targetId = Number(route.query.goal)
    if (targetId && goalsStore.goals.some((g) => g.id === targetId)) {
      selectedGoalId.value = targetId
      router.replace({ path: '/app/goals', query: {} })
    }
  } catch (err) {
    app.toast(extractError(err, 'Could not load goals.'), 'error')
  }
})

onUnmounted(() => {
  document.removeEventListener('click', onExportDocClick)
  window.removeEventListener('keydown', onExportKeydown)
})
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1>{{ t('goals_title') }}</h1>
        <p>{{ t('goals_sub') }}</p>
      </div>
      <div class="goals-head-actions no-print">
        <div ref="exportMenuRef" class="export-dropdown-wrap">
          <button
            type="button"
            class="btn btn-outline btn-sm"
            aria-haspopup="menu"
            :aria-expanded="exportMenuOpen"
            @click="exportMenuOpen = !exportMenuOpen"
          >
            <HeritageIcon name="download" :size="15" /> Export ▾
          </button>
          <div v-if="exportMenuOpen" class="export-menu surface-card" role="menu">
            <button type="button" role="menuitem" class="export-menu-item" @click="runExport(() => exportInstant('csv'))">
              <HeritageIcon name="download" :size="14" /> Download CSV
            </button>
            <button type="button" role="menuitem" class="export-menu-item" @click="runExport(() => exportInstant('json'))">
              <HeritageIcon name="download" :size="14" /> Download JSON
            </button>
            <button type="button" role="menuitem" class="export-menu-item" @click="runExport(exportCalendar)">
              <HeritageIcon name="calendar" :size="14" /> Calendar (.ics)
            </button>
            <button type="button" role="menuitem" class="export-menu-item" @click="runExport(queueAsyncExport)">
              <HeritageIcon name="server" :size="14" /> Background CSV Job
            </button>
            <button type="button" role="menuitem" class="export-menu-item" @click="runExport(printPage)">
              <HeritageIcon name="print" :size="14" /> Print Report
            </button>
          </div>
        </div>
        <button class="btn btn-peacock btn-sm" @click="showDecomposer = true">
          <HeritageIcon name="sparkles" :size="15" /> Smart Plan
        </button>
        <button class="btn btn-primary btn-sm" @click="openCreate">
          <HeritageIcon name="plus" :size="15" /> {{ t('btn_new_sankalp') }}
        </button>
      </div>
    </div>

    <!-- Async Export Jobs Bar -->
    <div v-if="showExports && goalsStore.exportJobs.length" class="surface-card card-pad export-panel no-print">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px">
        <strong>Background Export Jobs</strong>
        <button class="btn btn-ghost btn-sm" @click="showExports = false">Hide</button>
      </div>
      <div class="export-list">
        <div v-for="j in goalsStore.exportJobs.slice(0, 4)" :key="j.id" class="export-row">
          <div>
            <strong>Job #{{ j.id }}</strong> · <span class="badge badge-success" style="text-transform: capitalize">{{ j.status }}</span>
            <span style="margin-left: 8px; font-size: 0.82rem; color: var(--text-secondary)">{{ j.message }}</span>
          </div>
          <button
            v-if="j.downloadReady"
            class="btn btn-outline btn-sm"
            @click="goalsStore.downloadBlob(`/goals/export/jobs/${j.id}/download`, `sankalp_export_${j.id}.csv`)"
          >
            <HeritageIcon name="download" :size="14" /> Download
          </button>
        </div>
      </div>
    </div>

    <!-- Organized 2-Row Toolbar: Primary Search + View Switcher / Secondary Filters -->
    <div class="surface-card filter-bar no-print">
      <div class="filter-row-top">
        <div class="search-wrap">
          <HeritageIcon name="search" :size="16" />
          <input
            v-model="goalsStore.filters.search"
            class="search-input"
            placeholder="Search titles, intentions, or tags..."
            aria-label="Search goals"
          />
        </div>
        <button v-if="hasActiveFilters" class="btn btn-ghost btn-sm" @click="clearFilters">
          Reset
        </button>
        <div class="view-switch">
          <button :class="{ active: viewMode === 'grid' }" @click="viewMode = 'grid'" title="Grid View" aria-label="Grid View">
            <HeritageIcon name="grid" :size="15" />
          </button>
          <button :class="{ active: viewMode === 'list' }" @click="viewMode = 'list'" title="List View" aria-label="List View">
            <HeritageIcon name="list" :size="15" />
          </button>
          <button :class="{ active: viewMode === 'kanban' }" @click="viewMode = 'kanban'" title="Kanban Board" aria-label="Kanban Board">
            <HeritageIcon name="kanban" :size="15" />
          </button>
        </div>
      </div>

      <div class="filter-row-chips">
        <select v-model="goalsStore.filters.pillar" class="select f-sel" aria-label="Filter by pillar">
          <option value="">All Pillars</option>
          <option v-for="p in PILLARS" :key="p.key" :value="p.key">{{ p.label }}</option>
        </select>

        <select v-model="goalsStore.filters.status" class="select f-sel" aria-label="Filter by status">
          <option value="">All Statuses</option>
          <option value="active">Active</option>
          <option value="in_progress">In Progress</option>
          <option value="paused">Paused</option>
          <option value="completed">Completed</option>
        </select>

        <select v-model="goalsStore.filters.priority" class="select f-sel" aria-label="Filter by priority">
          <option value="">All Priorities</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
        </select>

        <select v-model="goalsStore.filters.category" class="select f-sel" aria-label="Filter by category">
          <option value="">All Categories</option>
          <option v-for="c in CATEGORIES" :key="c" :value="c">{{ c.charAt(0).toUpperCase() + c.slice(1) }}</option>
        </select>

        <select v-model="goalsStore.filters.sort" class="select f-sel" aria-label="Sort goals">
          <option value="newest">Recently Updated</option>
          <option value="deadline">Nearest Deadline</option>
          <option value="priority">Highest Priority</option>
          <option value="progress_desc">Progress: High → Low</option>
          <option value="progress_asc">Progress: Low → High</option>
        </select>

        <button
          class="btn btn-sm"
          :class="goalsStore.filters.overdue ? 'btn-danger' : 'btn-outline'"
          @click="goalsStore.filters.overdue = !goalsStore.filters.overdue"
        >
          Overdue
        </button>
      </div>
    </div>

    <SankalpLoader
      v-if="goalsStore.loading"
      variant="cards"
      :count="6"
      title="Arranging your Sankalp Patra…"
    />

    <EmptyState
      v-else-if="!goalsStore.goals.length"
      icon="target"
      title="No Sankalps Match"
      subtitle="Begin a fresh intention or adjust your filters to reveal your goals."
    >
      <button class="btn btn-primary" @click="openCreate">Create First Sankalp</button>
      <button v-if="hasActiveFilters" class="btn btn-outline" @click="clearFilters">Clear Filters</button>
    </EmptyState>

    <!-- Grid View -->
    <div v-else-if="viewMode === 'grid'" class="goals-grid">
      <GoalCard
        v-for="g in goalsStore.goals"
        :key="g.id"
        :goal="g"
        @open="selectedGoalId = $event.id"
        @edit="openEdit"
        @delete="handleDelete"
        @duplicate="handleDuplicate"
        @complete="handleComplete"
      />
    </div>

    <!-- Table List View -->
    <div v-else-if="viewMode === 'list'" class="table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th>Sankalp</th>
            <th>Pillar</th>
            <th>Priority</th>
            <th>Status</th>
            <th>Progress</th>
            <th>Deadline</th>
            <th class="no-print">Actions</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="g in goalsStore.goals" :key="g.id">
            <td>
              <strong style="cursor: pointer" @click="selectedGoalId = g.id">{{ g.title }}</strong>
              <div style="font-size: 0.78rem; color: var(--text-muted)">{{ g.category }}</div>
            </td>
            <td><span class="badge" :class="`badge-${g.pillar}`">{{ g.pillar }}</span></td>
            <td><span class="badge" :class="`badge-${g.priority}`">{{ g.priority }}</span></td>
            <td style="text-transform: capitalize; white-space: nowrap">{{ g.status.replace('_', ' ') }}</td>
            <td style="min-width: 120px">
              <div style="display: flex; align-items: center; gap: 8px">
                <div class="progress-track" style="flex: 1"><div class="progress-fill" :class="{ done: g.status === 'completed' }" :style="{ width: g.progress + '%' }"></div></div>
                <span style="font-size: 0.8rem; font-weight: 700">{{ g.progress }}%</span>
              </div>
            </td>
            <td style="white-space: nowrap">
              <span>{{ g.targetDate || '—' }}</span>
              <span v-if="g.isOverdue" class="badge badge-high" style="margin-left: 6px">Overdue</span>
            </td>
            <td class="no-print">
              <div style="display: flex; gap: 4px">
                <button
                  v-if="g.status !== 'completed'"
                  class="icon-btn"
                  style="width: 30px; height: 30px"
                  title="Mark Complete"
                  aria-label="Mark goal complete"
                  @click="handleComplete(g)"
                >
                  <HeritageIcon name="check" :size="14" />
                </button>
                <button
                  class="icon-btn"
                  style="width: 30px; height: 30px"
                  title="Edit"
                  aria-label="Edit goal"
                  @click="openEdit(g)"
                >
                  <HeritageIcon name="edit" :size="14" />
                </button>
                <button
                  class="icon-btn"
                  style="width: 30px; height: 30px"
                  title="Duplicate"
                  aria-label="Duplicate goal"
                  @click="handleDuplicate(g)"
                >
                  <HeritageIcon name="copy" :size="14" />
                </button>
                <button
                  class="icon-btn"
                  style="width: 30px; height: 30px"
                  title="Delete"
                  aria-label="Delete goal"
                  @click="handleDelete(g)"
                >
                  <HeritageIcon name="trash" :size="14" />
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Kanban Board View (Drag & Drop + Quick Buttons) -->
    <div v-else class="kanban-grid">
      <div
        v-for="col in kanbanColumns"
        :key="col.key"
        :data-col="col.key"
        class="kanban-col"
        :class="{ 'drag-over': dragOverCol === col.key }"
        @dragover="onDragOver(col.key, $event)"
        @dragleave="dragOverCol === col.key && (dragOverCol = null)"
        @drop="onDrop(col.key, $event)"
      >
        <div class="kanban-head">
          <strong>{{ col.label }}</strong>
          <span class="badge badge-neutral">{{ col.items.length }}</span>
        </div>
        <div
          v-for="g in col.items"
          :key="g.id"
          class="kanban-card surface-card"
          :class="{ dragging: draggingGoalId === g.id }"
          draggable="true"
          @dragstart="onDragStart(g, $event)"
          @dragend="onDragEnd"
          @touchstart.passive="onTouchStart(g, $event)"
          @touchmove.passive="onTouchMove($event)"
          @touchend="onTouchEnd"
          @touchcancel="onTouchEnd"
          @click="selectedGoalId = g.id"
        >
          <div style="display: flex; justify-content: space-between; gap: 6px; margin-bottom: 6px; flex-wrap: wrap">
            <div style="display: flex; gap: 5px; flex-wrap: wrap">
              <span class="badge" :class="`badge-${g.pillar}`">{{ g.pillar }}</span>
              <span v-if="g.status === 'paused'" class="badge badge-neutral">Paused</span>
            </div>
            <span class="badge" :class="`badge-${g.priority}`">{{ g.priority }}</span>
          </div>
          <strong style="font-size: 0.92rem; display: block; margin-bottom: 8px">{{ g.title }}</strong>
          <div class="progress-track" style="height: 6px; margin-bottom: 10px">
            <div class="progress-fill" :class="{ done: g.status === 'completed' }" :style="{ width: g.progress + '%' }"></div>
          </div>
          <div class="kanban-move" @click.stop>
            <button v-if="col.key !== 'active'" @click="handleStatusChange(g, 'active')">← Active</button>
            <button v-if="col.key !== 'in_progress'" @click="handleStatusChange(g, 'in_progress')">In Sadhana</button>
            <button v-if="g.status !== 'paused' && col.key !== 'completed'" @click="handleStatusChange(g, 'paused')">Pause</button>
            <button v-if="col.key !== 'completed'" @click="handleStatusChange(g, 'completed')">Done ✓</button>
          </div>
        </div>
      </div>
    </div>

    <PaginationBar
      :pagination="goalsStore.pagination"
      label="goals"
      @change="(page) => goalsStore.fetchGoals({ page })"
    />

    <GoalFormModal :open="showForm" :goal="editingGoal" @close="showForm = false" @save="handleSave" />

    <GoalDecomposerModal
      :open="showDecomposer"
      @close="showDecomposer = false"
      @adopted="() => goalsStore.fetchGoals()"
    />

    <GoalDetailDrawer
      :goal="selectedGoal"
      @close="selectedGoalId = null"
      @edit="openEdit"
      @delete="handleDelete"
      @toggle-milestone="handleToggleMs"
      @add-milestone="handleAddMs"
      @delete-milestone="handleDeleteMs"
      @status-change="handleStatusChange"
      @enable-share="handleEnableShare"
      @disable-share="handleDisableShare"
    />
  </div>
</template>

<style scoped>
.goals-head-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.export-dropdown-wrap {
  position: relative;
}
.export-menu {
  position: absolute;
  right: 0;
  top: calc(100% + 6px);
  min-width: 205px;
  padding: 6px;
  border-radius: 12px;
  border: 1px solid var(--border-strong);
  box-shadow: var(--shadow-lg);
  z-index: 80;
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.export-menu-item {
  width: 100%;
  border: 0;
  background: transparent;
  color: var(--text-primary);
  font-size: 0.84rem;
  font-weight: 600;
  padding: 8px 10px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  gap: 9px;
  text-align: left;
  transition: background var(--t-fast), color var(--t-fast);
}
.export-menu-item:hover {
  background: var(--bg-inset);
  color: var(--sindoor);
}
.export-panel {
  margin-bottom: 16px;
}
.export-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.export-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 9px 12px;
  background: var(--bg-inset);
  border-radius: 10px;
  font-size: 0.86rem;
}
.filter-bar {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 12px 14px;
  margin-bottom: 18px;
}
.filter-row-top {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.filter-row-chips {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  padding-top: 8px;
  border-top: 1px dashed var(--border);
}
.search-wrap {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1 1 220px;
  min-width: 180px;
  padding: 0 11px;
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm);
  background: var(--bg-surface-elevated);
  color: var(--text-muted);
}
.search-input {
  border: none;
  background: transparent;
  padding: 7px 0;
  width: 100%;
  outline: none;
  color: var(--text-primary);
  font-size: 0.85rem;
}
.f-sel {
  width: auto;
  min-width: 104px;
  padding: 6px 26px 6px 9px;
  font-size: 0.8rem;
}
.view-switch {
  display: inline-flex;
  margin-left: auto;
  border: 1px solid var(--border-strong);
  border-radius: 9px;
  overflow: hidden;
  background: var(--bg-inset);
}
.view-switch button {
  border: none;
  background: transparent;
  padding: 8px 11px;
  color: var(--text-muted);
  display: inline-flex;
}
.view-switch button.active {
  background: var(--sindoor);
  color: #fff;
}
.goals-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
}
.kanban-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  align-items: start;
}
.kanban-col {
  background: var(--bg-inset);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 14px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 260px;
  transition: border-color var(--t-fast), background var(--t-fast);
}
.kanban-col.drag-over {
  border-color: var(--gold);
  background: var(--gold-soft);
}
.kanban-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 2px 4px;
}
.kanban-card {
  padding: 14px;
  cursor: grab;
  transition: opacity var(--t-fast), transform var(--t-fast);
}
.kanban-card.dragging {
  opacity: 0.45;
  transform: scale(0.98);
  cursor: grabbing;
}
.kanban-move {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}
.kanban-move button {
  border: 1px solid var(--border);
  background: var(--bg-inset);
  color: var(--text-secondary);
  padding: 3px 8px;
  border-radius: 99px;
  font-size: 0.72rem;
  font-weight: 600;
}
.kanban-move button:hover {
  border-color: var(--gold);
  color: var(--sindoor);
}
@media (max-width: 1120px) {
  .goals-grid,
  .kanban-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
@media (max-width: 720px) {
  .goals-grid,
  .kanban-grid {
    grid-template-columns: 1fr;
  }
}
</style>
