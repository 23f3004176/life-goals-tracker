<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api, { extractError } from '@/services/api'
import { useWorkspaceStore } from '@/stores/workspace'
import { useGoalsStore } from '@/stores/goals'
import { useAppStore } from '@/stores/app'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'
import EmptyState from '@/components/Common/EmptyState.vue'
import PaginationBar from '@/components/Common/PaginationBar.vue'
import { t } from '@/utils/i18n'

const route = useRoute()
const router = useRouter()
const ws = useWorkspaceStore()
const goalsStore = useGoalsStore()
const app = useAppStore()
const coach = ref(null)
const chatOpen = ref(false)
const chatMessages = ref([])
const chatInput = ref('')
const chatBusy = ref(false)

async function sendCoachMessage() {
  const text = chatInput.value.trim()
  if (!text || chatBusy.value) return
  chatMessages.value.push({ role: 'user', content: text })
  chatInput.value = ''
  chatBusy.value = true
  try {
    const res = await api.post('/ai/coach-chat', { messages: chatMessages.value.slice(-6) })
    chatMessages.value.push({
      role: 'assistant',
      content: res.data?.reply || 'Take one calm breath — what small step feels kind today?'
    })
  } catch (err) {
    app.toast(extractError(err, 'Coach could not respond right now.'), 'error')
  } finally {
    chatBusy.value = false
  }
}

async function exportMarkdown() {
  try {
    await goalsStore.downloadBlob('/journal/export/markdown', 'swadhyaya_journal.md')
    app.toast('Downloaded swadhyaya_journal.md (Obsidian/Notion ready)!', 'success')
  } catch (err) {
    app.toast(extractError(err, 'Could not export Markdown.'), 'error')
  }
}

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
  goalId: '',
  gratitude: '',
  wins: '',
  lessons: ''
})

// Voice-to-Swadhyaya (browser Web Speech API — gracefully hidden if unsupported)
const SpeechRec =
  typeof window !== 'undefined' ? window.SpeechRecognition || window.webkitSpeechRecognition : null
const voiceSupported = Boolean(SpeechRec)
const listening = ref(false)
let recognition = null

function applyVoiceTranscript(raw) {
  const text = (raw || '').trim()
  if (!text) return
  if (!form.value.title.trim()) {
    form.value.title = text.split(/[.!?]/)[0].slice(0, 72) || 'Voice Reflection'
  }
  const sentences = text
    .split(/(?<=[.!?])\s+/)
    .map((s) => s.trim())
    .filter(Boolean)
  for (const s of sentences) {
    const low = s.toLowerCase()
    if (/grate|thank|bless|appreciat/.test(low)) {
      form.value.gratitude = `${form.value.gratitude} ${s}`.trim()
    } else if (/lesson|learn|tomorrow|next time|realized|need to/.test(low)) {
      form.value.lessons = `${form.value.lessons} ${s}`.trim()
    } else {
      form.value.wins = `${form.value.wins} ${s}`.trim()
    }
  }
}

function toggleVoice() {
  if (!SpeechRec) return
  if (listening.value && recognition) {
    recognition.stop()
    listening.value = false
    return
  }
  recognition = new SpeechRec()
  recognition.lang = 'en-IN'
  recognition.interimResults = false
  recognition.maxAlternatives = 1
  recognition.onresult = (e) => {
    const transcript = e.results?.[0]?.[0]?.transcript || ''
    applyVoiceTranscript(transcript)
    app.toast('Voice reflection transcribed into Swadhyaya fields.', 'success')
  }
  recognition.onerror = () => {
    listening.value = false
    app.toast('Could not capture voice right now. Please try typing.', 'warning')
  }
  recognition.onend = () => {
    listening.value = false
  }
  listening.value = true
  recognition.start()
}

function useCoachPrompt() {
  if (!coach.value) return
  editing.value = null
  form.value = {
    title: coach.value.prompt.slice(0, 120),
    entryDate: new Date().toISOString().slice(0, 10),
    mood: coach.value.suggestedMood || 'reflective',
    goalId: '',
    gratitude: '',
    wins: '',
    lessons: ''
  }
  showForm.value = true
}

function openNew() {
  editing.value = null
  form.value = {
    title: '',
    entryDate: new Date().toISOString().slice(0, 10),
    mood: 'grateful',
    goalId: '',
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
    goalId: entry.goalId || '',
    gratitude: entry.gratitude,
    wins: entry.wins,
    lessons: entry.lessons
  }
  showForm.value = true
}

const savingEntry = ref(false)
const removingEntryId = ref(null)

async function save() {
  if (savingEntry.value || !form.value.title.trim()) return
  savingEntry.value = true
  const payload = {
    ...form.value,
    goalId: form.value.goalId ? Number(form.value.goalId) : null
  }
  try {
    if (editing.value) {
      await ws.updateEntry(editing.value.id, payload)
      app.toast('Reflection updated.', 'success')
    } else {
      await ws.createEntry(payload)
      app.toast('Swadhyaya entry recorded.', 'success')
    }
    showForm.value = false
    api.get('/journal/coach-prompt').then((r) => { coach.value = r.data }).catch(() => {})
  } catch (err) {
    app.toast(extractError(err, 'Could not save reflection.'), 'error')
  } finally {
    savingEntry.value = false
  }
}

async function removeEntry(entry) {
  if (removingEntryId.value !== null) return
  const ok = await app.confirm({
    title: 'Delete Reflection?',
    message: `Remove "${entry.title}" from your Swadhyaya journal?`,
    confirmText: 'Delete',
    danger: true
  })
  if (!ok) return
  removingEntryId.value = entry.id
  try {
    await ws.deleteEntry(entry.id)
    app.toast('Reflection removed.', 'info')
  } catch (err) {
    app.toast(extractError(err, 'Could not remove reflection.'), 'error')
  } finally {
    removingEntryId.value = null
  }
}

async function load(page = 1) {
  try {
    await ws.fetchJournal({
      page,
      per_page: 12,
      ...(moodFilter.value ? { mood: moodFilter.value } : {}),
      ...(search.value ? { search: search.value } : {})
    })
  } catch (err) {
    app.toast(extractError(err, 'Could not load journal entries.'), 'error')
  }
}

let searchTimer = null
function onSearchInput() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => load(1), 220)
}

onMounted(async () => {
  const sharedTitle = typeof route.query.shared_title === 'string' ? route.query.shared_title : ''
  const sharedText = typeof route.query.shared_text === 'string' ? route.query.shared_text : ''
  if (sharedTitle || sharedText) {
    openNew()
    form.value.title = (sharedTitle || sharedText.slice(0, 72)).trim()
    form.value.gratitude = sharedText.trim()
    router.replace({ path: '/app/journal', query: {} })
  }
  await Promise.all([
    load(),
    goalsStore.goals.length ? Promise.resolve() : goalsStore.fetchGoals().catch(() => {}),
    api.get('/journal/coach-prompt').then((r) => { coach.value = r.data }).catch(() => {})
  ])
})
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1>{{ t('journal_title') }}</h1>
        <p>{{ t('journal_sub') }}</p>
      </div>
      <div style="display: flex; gap: 8px; flex-wrap: wrap">
        <button type="button" class="btn btn-outline btn-sm" @click="exportMarkdown">
          <HeritageIcon name="download" :size="14" /> {{ t('btn_export_md') }}
        </button>
        <button class="btn btn-primary" @click="openNew">
          <HeritageIcon name="plus" :size="16" /> {{ t('btn_new_reflection') }}
        </button>
      </div>
    </div>

    <div v-if="coach?.prompt && !showForm" class="manuscript-panel" style="padding: 16px 20px; margin-bottom: 16px; display: flex; justify-content: space-between; align-items: center; gap: 14px; flex-wrap: wrap">
      <div style="flex: 1; min-width: 240px">
        <span class="badge badge-gold">Swadhyaya Coach · {{ coach.context }}</span>
        <p class="editorial-serif" style="font-size: 1.06rem; margin-top: 6px; color: var(--text-primary)">“{{ coach.prompt }}”</p>
        <p style="font-size: 0.8rem; color: var(--text-muted); margin-top: 2px">{{ coach.followUp }}</p>
      </div>
      <div style="display: flex; gap: 8px; flex-wrap: wrap">
        <button type="button" class="btn btn-outline btn-sm" @click="chatOpen = !chatOpen">
          {{ chatOpen ? 'Hide Coach Chat' : 'Talk to Coach (3-Turn)' }}
        </button>
        <button type="button" class="btn btn-peacock btn-sm" @click="useCoachPrompt">Reflect On This</button>
      </div>
    </div>

    <div v-if="chatOpen" class="surface-card card-pad" style="margin-bottom: 16px; display: flex; flex-direction: column; gap: 10px">
      <div style="display: flex; justify-content: space-between; align-items: center">
        <strong>Swadhyaya Coach · 30-Day Memory</strong>
        <button type="button" class="btn btn-ghost btn-sm" @click="chatMessages = []">Clear</button>
      </div>
      <div v-if="!chatMessages.length" style="font-size: 0.84rem; color: var(--text-muted)">
        Ask anything about your energy, streaks, or focus — your coach reflects on the last 30 days of habits, Dhyana, and moods.
      </div>
      <div v-else style="display: flex; flex-direction: column; gap: 8px; max-height: 220px; overflow-y: auto">
        <div
          v-for="(m, idx) in chatMessages"
          :key="idx"
          style="padding: 9px 12px; border-radius: 12px; font-size: 0.86rem; line-height: 1.45"
          :style="m.role === 'user' ? 'background: var(--bg-inset); align-self: flex-end; max-width: 85%' : 'background: color-mix(in srgb, var(--gold) 12%, var(--bg-surface)); border: 1px solid var(--border); max-width: 90%'"
        >
          {{ m.content }}
        </div>
      </div>
      <form @submit.prevent="sendCoachMessage" style="display: flex; gap: 8px; flex-wrap: wrap">
        <input
          v-model="chatInput"
          class="input"
          placeholder="e.g., I felt scattered this week — how do I reset gently?"
          style="flex: 1; min-width: 200px"
          :disabled="chatBusy"
        />
        <button type="submit" class="btn btn-primary btn-sm" :disabled="chatBusy || !chatInput.trim()">
          {{ chatBusy ? 'Thinking...' : 'Reflect' }}
        </button>
      </form>
    </div>

    <div class="surface-card j-toolbar">
      <input
        v-model="search"
        class="input"
        placeholder="Search reflections..."
        aria-label="Search reflections"
        style="max-width: 280px"
        @input="onSearchInput"
      />
      <select v-model="moodFilter" class="select" style="max-width: 170px" aria-label="Filter by mood" @change="load(1)">
        <option value="">All Moods</option>
        <option v-for="m in moods" :key="m.key" :value="m.key">{{ m.label }}</option>
      </select>
    </div>

    <form v-if="showForm" @submit.prevent="save" class="manuscript-panel j-form">
      <div style="display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap">
        <h3>{{ editing ? 'Edit Reflection' : 'Record Today’s Swadhyaya' }}</h3>
        <button
          v-if="voiceSupported"
          type="button"
          class="btn btn-sm"
          :class="listening ? 'btn-danger' : 'btn-peacock'"
          @click="toggleVoice"
        >
          <HeritageIcon name="sparkles" :size="14" />
          {{ listening ? 'Stop Listening…' : 'Dictate Entry' }}
        </button>
      </div>
      <div class="form-grid-3" style="margin-top: 12px">
        <div class="field">
          <label for="j-title">Title *</label>
          <input id="j-title" v-model="form.title" class="input" placeholder="Theme of your reflection" required />
        </div>
        <div class="field">
          <label for="j-date">Date</label>
          <input id="j-date" v-model="form.entryDate" type="date" class="input" />
        </div>
        <div class="field">
          <label for="j-mood">Inner State (Bhava)</label>
          <select id="j-mood" v-model="form.mood" class="select">
            <option v-for="m in moods" :key="m.key" :value="m.key">{{ m.label }}</option>
          </select>
        </div>
      </div>
      <div class="field" style="margin-top: 12px">
        <label for="j-goal">Linked Sankalp Goal (Optional)</label>
        <select id="j-goal" v-model="form.goalId" class="select">
          <option value="">None (General reflection)</option>
          <option v-for="g in goalsStore.goals" :key="g.id" :value="g.id">{{ g.title }}</option>
        </select>
      </div>
      <div class="field" style="margin-top: 12px">
        <label for="j-grat">Gratitude (Kritajnata)</label>
        <textarea id="j-grat" v-model="form.gratitude" class="textarea" rows="2" placeholder="What filled your heart with gratitude today?"></textarea>
      </div>
      <div class="form-grid-2" style="margin-top: 12px">
        <div class="field">
          <label for="j-wins">Wins &amp; Progress</label>
          <textarea id="j-wins" v-model="form.wins" class="textarea" rows="2" placeholder="What steps moved forward?"></textarea>
        </div>
        <div class="field">
          <label for="j-lessons">Lessons Learned</label>
          <textarea id="j-lessons" v-model="form.lessons" class="textarea" rows="2" placeholder="What insight will guide tomorrow?"></textarea>
        </div>
      </div>
      <div style="display: flex; justify-content: flex-end; gap: 10px; margin-top: 14px">
        <button type="button" class="btn btn-outline" @click="showForm = false">Cancel</button>
        <button type="submit" class="btn btn-primary" :disabled="savingEntry">
          {{ savingEntry ? 'Saving...' : 'Save Entry' }}
        </button>
      </div>
    </form>

    <div v-if="ws.loadingJournal" class="entries-grid" role="status" aria-label="Loading reflections">
      <div class="skeleton" style="height: 170px; border-radius: 16px"></div>
      <div class="skeleton" style="height: 170px; border-radius: 16px"></div>
    </div>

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
          <div style="display: flex; gap: 8px; align-items: center; flex-wrap: wrap">
            <span class="badge badge-gold">{{ e.mood }}</span>
            <span style="font-size: 0.8rem; color: var(--text-muted)">{{ e.entryDate }}</span>
          </div>
          <div style="display: flex; gap: 4px">
            <button class="icon-btn" style="width: 28px; height: 28px" title="Edit reflection" aria-label="Edit reflection" @click="openEdit(e)"><HeritageIcon name="edit" :size="13" /></button>
            <button class="icon-btn" style="width: 28px; height: 28px" title="Delete reflection" aria-label="Delete reflection" @click="removeEntry(e)"><HeritageIcon name="trash" :size="13" /></button>
          </div>
        </div>
        <h3 style="margin: 10px 0 8px">{{ e.title }}</h3>
        <button
          v-if="e.goalTitle && e.goalId"
          type="button"
          class="badge badge-neutral"
          style="margin-bottom: 10px; cursor: pointer"
          @click="router.push({ path: '/app/goals', query: { goal: e.goalId } })"
        >
          <HeritageIcon name="target" :size="12" /> {{ e.goalTitle }}
        </button>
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

    <PaginationBar
      v-if="ws.entries.length"
      :pagination="ws.journalPagination"
      label="journal entries"
      @change="load"
    />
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
