<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api, { extractError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useAppStore } from '@/stores/app'
import BrandCrest from '@/components/Common/BrandCrest.vue'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'
import SankalpLoader from '@/components/Common/SankalpLoader.vue'
import { openWhatsAppShare } from '@/utils/share'
import { track } from '@/utils/telemetry'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const app = useAppStore()

const blueprint = ref(null)
const loading = ref(true)
const error = ref('')
const adopting = ref(false)

async function load() {
  loading.value = true
  error.value = ''
  try {
    const res = await api.get(`/blueprints/${route.params.slug}`)
    blueprint.value = res.data.blueprint
  } catch (err) {
    error.value = extractError(err, 'Blueprint not found.')
  } finally {
    loading.value = false
  }
}

async function cloneBlueprint() {
  if (adopting.value) return
  if (!auth.isAuthenticated) {
    router.push({ name: 'register', query: { next: route.fullPath } })
    return
  }
  adopting.value = true
  try {
    const res = await api.post(`/blueprints/${route.params.slug}/adopt`)
    blueprint.value = res.data.blueprint || blueprint.value
    track('blueprint_adopted', { slug: route.params.slug })
    app.toast('Cloned blueprint into your Sankalp Patra!', 'success')
    router.push('/app/goals')
  } catch (err) {
    app.toast(extractError(err, 'Could not adopt blueprint.'), 'error')
  } finally {
    adopting.value = false
  }
}

function shareWhatsApp() {
  if (!blueprint.value) return
  openWhatsAppShare(
    `Check out this Sankalp Blueprint: "${blueprint.value.title}" (${blueprint.value.durationDays} days) — ${window.location.href}`
  )
}

onMounted(load)
</script>

<template>
  <div class="bp-page">
    <header class="bp-nav">
      <div class="container bp-nav-inner">
        <router-link to="/"><BrandCrest :size="36" /></router-link>
        <router-link :to="auth.isAuthenticated ? '/app/templates' : '/register'" class="btn btn-primary btn-sm">
          {{ auth.isAuthenticated ? 'Browse All' : 'Start Free' }}
        </router-link>
      </div>
    </header>

    <main class="container bp-body">
      <SankalpLoader
        v-if="loading"
        variant="split"
        title="Opening blueprint…"
      />
      <div v-else-if="error" class="surface-card card-pad" style="text-align: center">
        <h2>Blueprint Unavailable</h2>
        <p style="color: var(--text-secondary); margin: 8px 0 16px">{{ error }}</p>
        <router-link to="/" class="btn btn-outline btn-sm">Return Home</router-link>
      </div>
      <article v-else class="manuscript-panel bp-card">
        <div class="bp-top">
          <span class="badge" :class="`badge-${blueprint.pillar}`">{{ blueprint.pillar }}</span>
          <span class="badge badge-gold">{{ blueprint.durationDays }} Days</span>
          <span class="badge badge-neutral">{{ blueprint.adoptCount || 0 }} adopted</span>
        </div>
        <h1 style="margin-top: 12px">{{ blueprint.title }}</h1>
        <p class="bp-author">Crafted by <strong>{{ blueprint.authorName }}</strong></p>
        <p v-if="blueprint.intention" class="editorial-serif bp-intent">“{{ blueprint.intention }}”</p>
        <p v-if="blueprint.description" class="bp-desc">{{ blueprint.description }}</p>

        <h3 style="margin: 18px 0 10px">Included Milestones</h3>
        <ul class="bp-ms">
          <li v-for="(m, idx) in blueprint.milestones" :key="idx">
            <span class="bp-idx">{{ idx + 1 }}</span>
            <span>{{ m }}</span>
          </li>
        </ul>

        <div class="bp-actions">
          <button class="btn btn-primary" :disabled="adopting" @click="cloneBlueprint">
            <HeritageIcon name="sparkles" :size="16" />
            {{ adopting ? 'Cloning...' : auth.isAuthenticated ? 'Clone to My Sankalp' : 'Sign Up & Clone Free' }}
          </button>
          <button class="btn btn-outline" @click="shareWhatsApp">
            Share on WhatsApp
          </button>
        </div>
      </article>
    </main>
  </div>
</template>

<style scoped>
.bp-nav {
  background: var(--bg-surface);
  border-bottom: 1px solid var(--border);
}
.bp-nav-inner {
  height: 66px;
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.bp-body {
  max-width: 760px;
  padding: 36px 16px 64px;
}
.bp-card {
  padding: 28px;
}
.bp-top {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.bp-author {
  color: var(--text-muted);
  font-size: 0.86rem;
  margin-top: 6px;
}
.bp-intent {
  font-size: 1.1rem;
  color: var(--sindoor);
  margin: 14px 0 8px;
}
.bp-desc {
  color: var(--text-secondary);
  line-height: 1.55;
}
.bp-ms {
  list-style: none;
  padding: 0;
  margin: 0 0 22px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.bp-ms li {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 10px;
  background: var(--bg-surface);
  border: 1px solid var(--border);
}
.bp-idx {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: var(--gold-soft);
  color: var(--sindoor);
  font-weight: 700;
  font-size: 0.78rem;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.bp-actions {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}
</style>
