<script setup>
import { ref, onMounted } from 'vue'
import { useWorkspaceStore } from '@/stores/workspace'
import { useAppStore } from '@/stores/app'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'
import EmptyState from '@/components/Common/EmptyState.vue'

const ws = useWorkspaceStore()
const app = useAppStore()

const moods = [
  { key: 'calm', label: 'Calm' },
  { key: 'determined', label: 'Determined' },
  { key: 'grateful', label: 'Grateful' },
  { key: 'reflective', label: 'Reflective' },
  { key: 'challenged', label: 'Challenged' }
]

const showForm = ref(false)
const moodFilter = ref('')
const search = ref('')
const editing = ref(null)
const form = ref({
  title: '',
  entryDate: new Date().toISOString().slice(0, 10),
  mood: 'grateful',
  gratitude: '',
  wins: '',
  lessons: ''
})

function openNew() {
  editing.value = null
  form.value = {
    title: '',
    entryDate: new Date().toISOString().slice(0, 10),
    mood: 'grateful',
    gratitude: '',
    wins: '',
    lessons: ''
  }
  showForm.value = true
}

function openEdit(entry) {
  editing.value = entry
  form.value = {
    title: entry.title,
    entryDate: entry.entryDate,
    mood: entry.mood,
    gratitude: entry.gratitude,
    wins: entry.wins,
    lessons: entry.lessons
  }
  showForm.value = true
}

async function save() {
  if (!form.value.title.trim()) return
  try {
    if (editing.value) {
      await ws.updateEntry(editing.value.id, form.value)
      app.toast('Reflection updated.', 'success')
    } else {
      await ws.createEntry(form.value)
      app.toast('Swadhyaya entry recorded.', 'success')
    }
    showForm.value = false
  } catch {
    app.toast('Could not save reflection.', 'error')
  }
}

async function removeEntry(entry) {
  const ok = await app.confirm({
    title: 'Delete Reflection?',
    message: `Remove "${entry.title}" from your Swadhyaya journal?`,
    confirmText: 'Delete',
    danger: true
  })
  if (!ok) return
  await ws.deleteEntry(entry.id)
  app.toast('Reflection removed.', 'info')
}

async function load() {
  await ws.fetchJournal({
    ...(moodFilter.value ? { mood: moodFilter.value } : {}),
    ...(search.value ? { search: search.value } : {})
  })
}

onMounted(load)
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1>Swadhyaya Journal</h1>
        <p>Self-study and quiet reflection — notice gratitude, small victories, and enduring lessons.</p>
      </div>
      <button class="btn btn-primary" @click="openNew">
        <HeritageIcon name="plus" :size="16" /> New Reflection
      </button>
    </div>

    <div class="surface-card j-toolbar">
      <input
        v-model="search"
        class="input"
        placeholder="Search reflections..."
        style="max-width: 280px"
        @input="load"
      />
      <select v-model="moodFilter" class="select" style="max-width: 170px" @change="load">
        <option value="">All Moods</option>
        <option v-for="m in moods" :key="m.key" :value="m.key">{{ m.label }}</option>
      </select>
    </div>

    <form v-if="showForm" @submit.prevent="save" class="manuscript-panel j-form">
      <h3>{{ editing ? 'Edit Reflection' : 'Record Today’s Swadhyaya' }}</h3>
      <div class="form-grid-3" style="margin-top: 12px">
        <div class="field">
          <label>Title *</label>
          <input v-model="form.title" class="input" placeholder="Theme of your reflection" required />
        </div>
        <div class="field">
          <label>Date</label>
          <input v-model="form.entryDate" type="date" class="input" />
        </div>
        <div class="field">
          <label>Inner State (Bhava)</label>
          <select v-model="form.mood" class="select">
            <option v-for="m in moods" :key="m.key" :value="m.key">{{ m.label }}</option>
          </select>
        </div>
      </div>
      <div class="field" style="margin-top: 12px">
        <label>Gratitude (Kritajnata)</label>
        <textarea v-model="form.gratitude" class="textarea" rows="2" placeholder="What filled your heart with gratitude today?"></textarea>
      </div>
      <div class="form-grid-2" style="margin-top: 12px">
        <div class="field">
          <label>Wins &amp; Progress</label>
          <textarea v-model="form.wins" class="textarea" rows="2" placeholder="What steps moved forward?"></textarea>
        </div>
        <div class="field">
          <label>Lessons Learned</label>
          <textarea v-model="form.lessons" class="textarea" rows="2" placeholder="What insight will guide tomorrow?"></textarea>
        </div>
      </div>
      <div style="display: flex; justify-content: flex-end; gap: 10px; margin-top: 14px">
        <button type="button" class="btn btn-outline" @click="showForm = false">Cancel</button>
        <button type="submit" class="btn btn-primary">Save Entry</button>
      </div>
    </form>

    <div v-if="ws.loadingJournal" class="loading-state"><div class="spinner"></div></div>

    <EmptyState
      v-else-if="!ws.entries.length"
      icon="book"
      title="Your Journal Awaits"
      subtitle="A few honest lines each evening turn ordinary days into wisdom."
    >
      <button class="btn btn-primary" @click="openNew">Write First Reflection</button>
    </EmptyState>

    <div v-else class="entries-grid">
      <article v-for="e in ws.entries" :key="e.id" class="surface-card card-pad entry-card">
        <div class="entry-head">
          <div style="display: flex; gap: 8px; align-items: center">
            <span class="badge badge-gold">{{ e.mood }}</span>
            <span style="font-size: 0.8rem; color: var(--text-muted)">{{ e.entryDate }}</span>
          </div>
          <div style="display: flex; gap: 4px">
            <button class="icon-btn" style="width: 28px; height: 28px" @click="openEdit(e)"><HeritageIcon name="edit" :size="13" /></button>
            <button class="icon-btn" style="width: 28px; height: 28px" @click="removeEntry(e)"><HeritageIcon name="trash" :size="13" /></button>
          </div>
        </div>
        <h3 style="margin: 10px 0 12px">{{ e.title }}</h3>
        <div v-if="e.gratitude" class="entry-block">
          <strong>Gratitude</strong>
          <p>{{ e.gratitude }}</p>
        </div>
        <div v-if="e.wins" class="entry-block">
          <strong>Wins</strong>
          <p>{{ e.wins }}</p>
        </div>
        <div v-if="e.lessons" class="entry-block">
          <strong>Lessons</strong>
          <p>{{ e.lessons }}</p>
        </div>
      </article>
    </div>
  </div>
</template>

<style scoped>
.j-toolbar {
  display: flex;
  gap: 12px;
  padding: 14px 16px;
  margin-bottom: 18px;
  flex-wrap: wrap;
}
.j-form {
  margin-bottom: 22px;
}
.entries-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
}
.entry-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.entry-block {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px dashed var(--border);
  font-size: 0.88rem;
}
.entry-block strong {
  display: block;
  font-size: 0.74rem;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--sindoor);
  margin-bottom: 3px;
}
.entry-block p {
  color: var(--text-secondary);
}
@media (max-width: 820px) {
  .entries-grid {
    grid-template-columns: 1fr;
  }
}
</style>
