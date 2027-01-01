<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import api, { extractError } from '@/services/api'
import { useAppStore, PILLARS } from '@/stores/app'
import { useGoalsStore } from '@/stores/goals'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'
import EmptyState from '@/components/Common/EmptyState.vue'
import { copyShareText, openWhatsAppShare } from '@/utils/share'
import { t } from '@/utils/i18n'

const router = useRouter()
const app = useAppStore()
const goalsStore = useGoalsStore()

const pillarFilter = ref('')
const search = ref('')
const adoptingId = ref(null)
const showPublish = ref(false)
const publishing = ref(false)
const pubForm = ref({
  title: '',
  subtitle: '',
  intention: '',
  pillar: 'dharma',
  category: 'personal',
  durationDays: 30,
  milestonesText: ''
})

const filtered = computed(() => {
  const q = search.value.trim().toLowerCase()
  return app.templates.filter((t) => {
    if (pillarFilter.value && t.pillar !== pillarFilter.value) return false
    if (q) {
      return (
        t.title.toLowerCase().includes(q) ||
        (t.subtitle || '').toLowerCase().includes(q) ||
        (t.category || '').toLowerCase().includes(q)
      )
    }
    return true
  })
})

async function adopt(tpl) {
  if (adoptingId.value !== null) return
  adoptingId.value = tpl.id
  try {
    const goal = await goalsStore.adoptTemplate(tpl.id)
    app.toast(`Adopted "${tpl.title}" into your Sankalp Patra!`, 'success')
    router.push({ path: '/app/goals', query: { goal: goal.id } })
  } catch (err) {
    app.toast(extractError(err, 'Could not adopt blueprint.'), 'error')
  } finally {
    adoptingId.value = null
  }
}

async function publishBlueprint() {
  if (publishing.value || pubForm.value.title.trim().length < 3) return
  publishing.value = true
  try {
    const res = await api.post('/blueprints', {
      title: pubForm.value.title.trim(),
      subtitle: pubForm.value.subtitle.trim(),
      intention: pubForm.value.intention.trim(),
      pillar: pubForm.value.pillar,
      category: pubForm.value.category,
      durationDays: Number(pubForm.value.durationDays) || 30,
      milestones: pubForm.value.milestonesText
    })
    const bp = res.data.blueprint
    showPublish.value = false
    pubForm.value = { title: '', subtitle: '', intention: '', pillar: 'dharma', category: 'personal', durationDays: 30, milestonesText: '' }
    app.templates.unshift(bp)
    const link = `${window.location.origin}/b/${bp.slug}`
    await copyShareText(link)
    app.toast('Published public blueprint & copied share link!', 'success')
  } catch (err) {
    app.toast(extractError(err, 'Could not publish blueprint.'), 'error')
  } finally {
    publishing.value = false
  }
}

function shareBlueprint(tpl) {
  const url = tpl.slug ? `${window.location.origin}/b/${tpl.slug}` : `${window.location.origin}/app/templates`
  openWhatsAppShare(`Try this Sankalp Blueprint: "${tpl.title}" (${tpl.durationDays} days) — ${url}`)
}

function onPublishKeydown(e) {
  if (e.key === 'Escape' && showPublish.value && !publishing.value) {
    showPublish.value = false
  }
}

onMounted(() => {
  app.fetchTemplates()
  window.addEventListener('keydown', onPublishKeydown)
})

onUnmounted(() => {
  window.removeEventListener('keydown', onPublishKeydown)
})
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1>{{ t('templates_title') }}</h1>
        <p>{{ t('templates_sub') }}</p>
      </div>
      <button class="btn btn-primary btn-sm" style="flex-shrink: 0" @click="showPublish = true">
        <HeritageIcon name="plus" :size="15" /> Publish Blueprint
      </button>
    </div>

    <div style="display: flex; gap: 10px; align-items: center; flex-wrap: wrap; margin-bottom: 18px">
      <input
        v-model="search"
        class="input"
        placeholder="Search blueprints..."
        aria-label="Search blueprints"
        style="flex: 1; min-width: 200px"
      />
      <div class="tabs-bar">
        <button class="tab-btn" :class="{ active: pillarFilter === '' }" @click="pillarFilter = ''">All</button>
        <button
          v-for="p in PILLARS"
          :key="p.key"
          class="tab-btn"
          :class="{ active: pillarFilter === p.key }"
          @click="pillarFilter = p.key"
        >
          {{ p.label }}
        </button>
      </div>
    </div>

    <div v-if="showPublish" class="modal-backdrop" @click.self="showPublish = false">
      <form class="modal-card" role="dialog" aria-modal="true" aria-label="Publish a Creator Blueprint" style="max-width: 540px" @submit.prevent="publishBlueprint">
        <div class="modal-header">
          <h3>Publish a Creator Blueprint</h3>
          <button type="button" class="icon-btn" aria-label="Close modal" @click="showPublish = false"><HeritageIcon name="x" :size="16" /></button>
        </div>
        <div class="modal-body" style="display: flex; flex-direction: column; gap: 10px">
          <div class="field">
            <label for="bp-title">Blueprint Title *</label>
            <input id="bp-title" v-model="pubForm.title" class="input" required placeholder="e.g., 90-Day UPSC Prelims System" />
          </div>
          <div class="form-grid-2">
            <div class="field">
              <label for="bp-pillar">Pillar</label>
              <select id="bp-pillar" v-model="pubForm.pillar" class="select" style="height: 42px">
                <option v-for="p in PILLARS" :key="p.key" :value="p.key">{{ p.label }}</option>
              </select>
            </div>
            <div class="field">
              <label for="bp-days">Duration (days)</label>
              <input id="bp-days" v-model.number="pubForm.durationDays" type="number" min="7" max="365" class="input" style="height: 42px" />
            </div>
          </div>
          <div class="field">
            <label for="bp-int">Intention ("Why")</label>
            <input id="bp-int" v-model="pubForm.intention" class="input" placeholder="A calm sentence explaining why this works" />
          </div>
          <div class="field">
            <label for="bp-ms">Milestones (one per line)</label>
            <textarea id="bp-ms" v-model="pubForm.milestonesText" class="textarea" rows="4" placeholder="Map syllabus&#10;Daily revision block&#10;Complete 5 mocks"></textarea>
          </div>
          <div style="display: flex; justify-content: flex-end; gap: 8px; margin-top: 6px">
            <button type="button" class="btn btn-outline" @click="showPublish = false">Cancel</button>
            <button type="submit" class="btn btn-primary" :disabled="publishing">
              {{ publishing ? 'Publishing...' : 'Publish & Copy Link' }}
            </button>
          </div>
        </div>
      </form>
    </div>

    <EmptyState
      v-if="!filtered.length"
      icon="scroll"
      title="No Blueprints Match"
      subtitle="Try clearing your search or choosing another Purushartha pillar."
    >
      <button class="btn btn-outline" @click="pillarFilter = ''; search = ''">Show All Blueprints</button>
    </EmptyState>

    <div v-else class="tpl-grid">
      <article v-for="t in filtered" :key="t.id" class="surface-card interactive tpl-card">
        <div class="tpl-head">
          <div style="display: flex; gap: 6px; flex-wrap: wrap">
            <span class="badge" :class="`badge-${t.pillar}`">{{ t.pillar }}</span>
            <span class="badge badge-neutral" style="text-transform: capitalize">{{ t.category }}</span>
          </div>
          <span class="badge badge-gold">{{ t.durationDays }} days</span>
        </div>
        <h3>{{ t.title }}</h3>
        <p style="font-size: 0.78rem; color: var(--text-muted)">
          By {{ t.authorName || 'Sankalp Curated' }}
          <span v-if="t.adoptCount > 0"> · {{ t.adoptCount }} adopted</span>
        </p>
        <p class="tpl-sub">{{ t.subtitle }}</p>
        <p v-if="t.intention" class="tpl-why editorial-serif">“{{ t.intention }}”</p>
        <ul class="tpl-ms">
          <li v-for="(m, idx) in t.milestones.slice(0, 4)" :key="idx">
            <HeritageIcon name="check" :size="13" /> {{ m }}
          </li>
          <li v-if="t.milestones.length > 4" style="color: var(--text-muted); font-style: italic">
            +{{ t.milestones.length - 4 }} more milestones
          </li>
        </ul>
        <div style="margin-top: auto; display: flex; gap: 8px">
          <button
            class="btn btn-primary"
            :disabled="adoptingId === t.id"
            @click="adopt(t)"
            style="flex: 1"
          >
            <HeritageIcon name="plus" :size="15" />
            {{ adoptingId === t.id ? 'Adopting...' : 'Adopt Sankalp' }}
          </button>
          <button type="button" class="btn btn-outline btn-sm" @click="shareBlueprint(t)" title="Share on WhatsApp">
            WhatsApp
          </button>
        </div>
      </article>
    </div>
  </div>
</template>

<style scoped>
.tpl-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
}
.tpl-card {
  padding: 22px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.tpl-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.tpl-card h3 {
  font-size: 1.08rem;
}
.tpl-sub {
  font-size: 0.88rem;
  color: var(--text-secondary);
}
.tpl-why {
  font-style: italic;
  font-size: 0.96rem;
  color: var(--sindoor);
}
.tpl-ms {
  list-style: none;
  margin: 4px 0 12px;
  padding: 12px;
  border-radius: 10px;
  background: var(--bg-inset);
  border: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 0.82rem;
  color: var(--text-secondary);
}
.tpl-ms li {
  display: flex;
  align-items: flex-start;
  gap: 7px;
}
@media (max-width: 1120px) {
  .tpl-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
@media (max-width: 680px) {
  .tpl-grid {
    grid-template-columns: 1fr;
  }
}
</style>
