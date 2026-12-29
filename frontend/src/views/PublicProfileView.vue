<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import api from '@/services/api'
import BrandCrest from '@/components/Common/BrandCrest.vue'
import LanguagePicker from '@/components/Common/LanguagePicker.vue'
import { shareText } from '@/utils/share'
import { useAppStore } from '@/stores/app'

const route = useRoute()
const app = useAppStore()
const loading = ref(true)
const error = ref('')
const profile = ref(null)
const appOrigin = typeof window !== 'undefined' ? window.location.origin : ''

const badgeUrl = computed(() => {
  const apiBase = import.meta.env.VITE_API_BASE_URL || '/api'
  const fullBase = apiBase.startsWith('http') ? apiBase : `${appOrigin}${apiBase}`
  return `${fullBase}/analytics/badge/${route.params.id}.svg`
})

async function shareProfile() {
  if (!profile.value) return
  const res = await shareText({
    title: `${profile.value.name} on Sankalp`,
    text: `Check out ${profile.value.name}'s Tapasya streak & public blueprints on Sankalp!`,
    url: typeof window !== 'undefined' ? window.location.href : ''
  })
  if (res === 'copied') app.toast('Profile link copied!', 'success')
}

onMounted(async () => {
  loading.value = true
  error.value = ''
  try {
    const res = await api.get(`/public/users/${route.params.id}`)
    profile.value = res.data.profile
  } catch (err) {
    error.value = err?.response?.data?.error || 'Could not find this aspirant profile.'
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="up-page min-h-dvh">
    <header class="up-nav">
      <div class="container nav-row">
        <router-link to="/"><BrandCrest :size="36" /></router-link>
        <div class="nav-right">
          <LanguagePicker compact />
          <router-link to="/register" class="btn btn-primary btn-sm">Start Free</router-link>
        </div>
      </div>
    </header>

    <main class="container up-main">
      <div v-if="loading" class="skeleton" style="height: 240px; border-radius: 18px"></div>
      <div v-else-if="error" class="surface-card card-pad" style="text-align: center">
        <h2>{{ error }}</h2>
        <p style="color: var(--text-muted); margin: 8px 0 16px">Only non-private showcase stats are shared on public profiles.</p>
        <router-link to="/" class="btn btn-primary">Return Home</router-link>
      </div>
      <template v-else-if="profile">
        <section class="manuscript-panel up-hero">
          <div class="up-avatar">{{ (profile.name || 'A').slice(0, 1).toUpperCase() }}</div>
          <h1>{{ profile.name }}</h1>
          <p class="up-title">{{ profile.title || 'Sankalp Aspirant' }}</p>
          <p v-if="profile.motto" class="editorial-serif up-motto">“{{ profile.motto }}”</p>
          <div style="margin: 10px 0">
            <img :src="badgeUrl" :alt="`${profile.name} Sankalp streak badge`" height="24" />
          </div>
          <div class="up-stats">
            <div><strong>Lv {{ profile.rankLevel }}</strong><span>{{ profile.rankTitle }}</span></div>
            <div><strong>{{ profile.xp }}</strong><span>Total XP</span></div>
            <div><strong>{{ profile.bestStreak }}d</strong><span>Best Streak</span></div>
            <div><strong>{{ profile.totalFocusMinutes ?? profile.focusMinutes ?? 0 }}m</strong><span>Deep Focus</span></div>
            <div><strong>{{ profile.completedGoals }}</strong><span>Goals Siddha</span></div>
          </div>
          <button type="button" class="btn btn-peacock btn-sm" style="margin-top: 14px" @click="shareProfile">
            Share Profile
          </button>
        </section>

        <section v-if="profile.blueprints?.length" style="margin-top: 24px">
          <h2 style="margin-bottom: 12px">Published Blueprints</h2>
          <div class="bp-grid">
            <article v-for="bp in profile.blueprints" :key="bp.slug" class="surface-card card-pad">
              <span class="badge" :class="`badge-${bp.pillar}`">{{ bp.pillar }}</span>
              <h3 style="margin: 8px 0 6px">{{ bp.title }}</h3>
              <p style="font-size: 0.86rem; color: var(--text-secondary); margin-bottom: 12px">{{ bp.description }}</p>
              <router-link :to="`/b/${bp.slug}`" class="btn btn-outline btn-sm">View &amp; Adopt →</router-link>
            </article>
          </div>
        </section>
      </template>
    </main>
  </div>
</template>

<style scoped>
.up-nav {
  border-bottom: 1px solid var(--border);
  background: var(--bg-surface);
  padding: 12px 0;
}
.nav-row,
.nav-right {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
}
.up-main {
  max-width: 820px;
  padding: 40px 20px 64px;
}
.up-hero {
  text-align: center;
  padding: 32px 24px;
}
.up-avatar {
  width: 68px;
  height: 68px;
  margin: 0 auto 12px;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--gold), var(--sindoor));
  color: #fff8ed;
  font-family: var(--font-display);
  font-size: 1.7rem;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
}
.up-title {
  color: var(--text-muted);
  font-size: 0.9rem;
  margin-top: 4px;
}
.up-motto {
  font-size: 1.1rem;
  color: var(--text-secondary);
  margin: 10px auto 6px;
  max-width: 520px;
}
.up-stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(110px, 1fr));
  gap: 10px;
  margin-top: 16px;
}
.up-stats > div {
  padding: 10px;
  border-radius: 12px;
  background: var(--bg-inset);
  border: 1px solid var(--border);
}
.up-stats strong {
  display: block;
  font-size: 1.15rem;
}
.up-stats span {
  font-size: 0.72rem;
  color: var(--text-muted);
}
.bp-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 14px;
}
</style>
