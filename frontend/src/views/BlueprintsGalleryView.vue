<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api, { extractError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useAppStore } from '@/stores/app'
import BrandCrest from '@/components/Common/BrandCrest.vue'
import SankalpLoader from '@/components/Common/SankalpLoader.vue'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const app = useAppStore()

const blueprints = ref([])
const loading = ref(true)
const search = ref('')
const pillar = ref('all')
const category = ref(typeof route.params.category === 'string' ? route.params.category : 'all')
const sort = ref('trending')
const reportingSlug = ref('')
const adoptingId = ref(null)

const CATEGORIES = ['all', 'personal', 'career', 'health', 'finance', 'learning', 'mindfulness', 'relationships']
const PILLARS = ['all', 'dharma', 'artha', 'kama', 'moksha']

async function loadBlueprints() {
  loading.value = true
  try {
    const params = { sort: sort.value }
    if (pillar.value !== 'all') params.pillar = pillar.value
    if (category.value !== 'all') params.category = category.value
    if (search.value.trim()) params.search = search.value.trim()
    const res = await api.get('/templates', { params })
    blueprints.value = res.data?.templates || []
  } catch (err) {
    app.toast(extractError(err, 'Could not load blueprints gallery.'), 'error')
  } finally {
    loading.value = false
  }
}

const headingLabel = computed(() =>
  category.value !== 'all'
    ? `${category.value.charAt(0).toUpperCase() + category.value.slice(1)} Blueprints`
    : 'Community Sankalp Blueprints'
)

async function adoptBlueprint(bp) {
  if (adoptingId.value !== null) return
  if (!auth.isAuthenticated) {
    router.push({ name: 'login', query: { next: bp.slug ? `/b/${bp.slug}` : '/blueprints' } })
    return
  }
  adoptingId.value = bp.id
  try {
    await api.post(`/templates/${bp.id}/adopt`)
    bp.adoptCount = (bp.adoptCount || 0) + 1
    app.toast(`Adopted “${bp.title}” into your Goals!`, 'success')
  } catch (err) {
    app.toast(extractError(err, 'Could not adopt blueprint.'), 'error')
  } finally {
    adoptingId.value = null
  }
}

async function reportBlueprint(bp) {
  if (!bp.slug || reportingSlug.value) return
  reportingSlug.value = bp.slug
  try {
    await api.post(`/blueprints/${bp.slug}/report`, { reason: 'Needs moderation review from gallery' })
    app.toast('Thank you — flagged for Sabha moderation review.', 'info')
  } catch (err) {
    app.toast(extractError(err, 'Could not submit report.'), 'error')
  } finally {
    reportingSlug.value = ''
  }
}

watch(
  () => route.params.category,
  (val) => {
    category.value = typeof val === 'string' && val ? val : 'all'
    loadBlueprints()
  }
)

onMounted(loadBlueprints)
</script>

<template>
  <div class="gallery-page">
    <header class="gallery-nav">
      <router-link to="/"><BrandCrest :size="34" /></router-link>
      <div class="nav-links">
        <router-link to="/quiz" class="btn btn-ghost btn-sm">Quiz</router-link>
        <router-link to="/tools/brahma-muhurta-calculator" class="btn btn-ghost btn-sm">Brahma Muhurta</router-link>
        <router-link :to="auth.isAuthenticated ? '/app/dashboard' : '/login'" class="btn btn-primary btn-sm">
          {{ auth.isAuthenticated ? 'Open Workspace' : 'Sign In' }}
        </router-link>
      </div>
    </header>

    <main class="gallery-main">
      <section class="gallery-hero">
        <span class="eyebrow">Curated &amp; Community Roadmaps</span>
        <h1>{{ headingLabel }}</h1>
        <p>Browse proven 30-to-180-day roadmaps across Dharma, Artha, Kama, and Moksha. Adopt any blueprint into your sanctuary in one click.</p>
      </section>

      <section class="filters-bar">
        <input
          v-model="search"
          class="input"
          placeholder="Search blueprints (UPSC, fitness, coding, mindfulness...)"
          aria-label="Search blueprints"
          @keyup.enter="loadBlueprints"
        />
        <select v-model="pillar" class="input" @change="loadBlueprints" aria-label="Filter by pillar">
          <option v-for="p in PILLARS" :key="p" :value="p">{{ p === 'all' ? 'All Pillars' : p.charAt(0).toUpperCase() + p.slice(1) }}</option>
        </select>
        <select v-model="category" class="input" @change="loadBlueprints" aria-label="Filter by category">
          <option v-for="c in CATEGORIES" :key="c" :value="c">{{ c === 'all' ? 'All Categories' : c.charAt(0).toUpperCase() + c.slice(1) }}</option>
        </select>
        <select v-model="sort" class="input" @change="loadBlueprints" aria-label="Sort blueprints">
          <option value="trending">Trending</option>
          <option value="newest">Newest</option>
        </select>
        <button type="button" class="btn btn-outline" @click="loadBlueprints">Search</button>
      </section>

      <SankalpLoader
        v-if="loading"
        variant="cards"
        :count="6"
        title="Curating community blueprints…"
      />

      <div v-else-if="!blueprints.length" class="empty-card">
        <h3>No blueprints matched your filters</h3>
        <p>Try clearing your search or switching to All Categories.</p>
        <button type="button" class="btn btn-outline btn-sm" @click="search = ''; pillar = 'all'; category = 'all'; loadBlueprints()">
          Reset Filters
        </button>
      </div>

      <div v-else class="bp-grid">
        <article v-for="bp in blueprints" :key="bp.id" class="bp-card">
          <div class="bp-head">
            <span class="bp-pill">{{ bp.pillar }}</span>
            <span class="bp-meta">{{ bp.durationDays || 90 }} days · {{ bp.adoptCount || 0 }} adopted</span>
          </div>
          <h3>
            <router-link v-if="bp.slug" :to="`/b/${bp.slug}`">{{ bp.title }}</router-link>
            <span v-else>{{ bp.title }}</span>
          </h3>
          <p class="bp-desc">{{ bp.description || bp.intention }}</p>
          <div class="bp-foot">
            <span class="bp-author">By {{ bp.authorName || 'Sankalp Curated' }}</span>
            <div class="bp-actions">
              <button
                type="button"
                class="btn btn-primary btn-sm"
                :disabled="adoptingId === bp.id"
                @click="adoptBlueprint(bp)"
              >
                {{ adoptingId === bp.id ? 'Adding...' : 'Adopt' }}
              </button>
              <button
                v-if="bp.slug"
                type="button"
                class="btn btn-ghost btn-sm"
                :disabled="reportingSlug === bp.slug"
                @click="reportBlueprint(bp)"
                title="Flag inappropriate content"
              >
                Report
              </button>
            </div>
          </div>
        </article>
      </div>
    </main>
  </div>
</template>

<style scoped>
.gallery-page {
  min-height: 100vh;
  background: var(--bg-page);
}
.gallery-nav {
  max-width: 1180px;
  margin: 0 auto;
  padding: 16px 20px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}
.nav-links {
  display: flex;
  gap: 8px;
  align-items: center;
  flex-wrap: wrap;
}
.gallery-main {
  max-width: 1180px;
  margin: 0 auto;
  padding: 12px 20px 64px;
}
.gallery-hero {
  text-align: center;
  max-width: 680px;
  margin: 12px auto 28px;
}
.eyebrow {
  display: inline-block;
  font-size: 0.76rem;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--sindoor);
  font-weight: 700;
  margin-bottom: 8px;
}
.gallery-hero h1 {
  font-size: clamp(1.7rem, 3.2vw, 2.4rem);
  margin-bottom: 8px;
}
.gallery-hero p {
  color: var(--text-secondary);
}
.filters-bar {
  display: grid;
  grid-template-columns: 2fr repeat(3, minmax(0, 1fr)) auto;
  gap: 10px;
  margin-bottom: 24px;
}
.bp-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(290px, 1fr));
  gap: 16px;
}
.bp-card {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 18px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  box-shadow: var(--shadow-sm);
}
.bp-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  font-size: 0.76rem;
}
.bp-pill {
  text-transform: capitalize;
  padding: 2px 9px;
  border-radius: 99px;
  background: color-mix(in srgb, var(--gold) 22%, transparent);
  color: var(--sindoor);
  font-weight: 700;
}
.bp-meta {
  color: var(--text-muted);
}
.bp-card h3 {
  font-size: 1.08rem;
}
.bp-card h3 a:hover {
  color: var(--sindoor);
}
.bp-desc {
  color: var(--text-secondary);
  font-size: 0.88rem;
  flex: 1;
}
.bp-foot {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  padding-top: 10px;
  border-top: 1px solid var(--border);
  flex-wrap: wrap;
}
.bp-author {
  font-size: 0.76rem;
  color: var(--text-muted);
}
.bp-actions {
  display: flex;
  gap: 6px;
}
.empty-card {
  text-align: center;
  padding: 40px 20px;
  background: var(--bg-surface);
  border: 1px dashed var(--border-strong);
  border-radius: 16px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
}
@media (max-width: 820px) {
  .filters-bar {
    grid-template-columns: 1fr 1fr;
  }
}
@media (max-width: 480px) {
  .filters-bar {
    grid-template-columns: 1fr;
  }
}
</style>
