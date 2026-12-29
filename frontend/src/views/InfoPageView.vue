<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import api from '@/services/api'
import BrandCrest from '@/components/Common/BrandCrest.vue'
import LanguagePicker from '@/components/Common/LanguagePicker.vue'

const route = useRoute()
const key = computed(() => route.meta?.pageKey || 'privacy')
const statusData = ref(null)
const statusLatency = ref(null)
const statusError = ref('')
const checking = ref(false)

async function checkStatus() {
  checking.value = true
  statusError.value = ''
  const t0 = performance.now()
  try {
    const res = await api.get('/health')
    statusLatency.value = Math.round(performance.now() - t0)
    statusData.value = res.data
  } catch {
    statusError.value = 'API is waking up or temporarily unreachable.'
  } finally {
    checking.value = false
  }
}

watch(key, (val) => {
  if (val === 'status') checkStatus()
}, { immediate: true })

const PAGES = {
  privacy: {
    badge: 'Trust & Privacy',
    title: 'Privacy Policy',
    updated: 'December 2026',
    sections: [
      { h: 'What We Collect', p: 'Only the details you voluntarily enter: name, email, hashed password, goals, habits, reflections, and focus sessions. Private journals and goal notes are never exposed publicly or to Sangha circles.' },
      { h: 'Privacy-Safe Sharing', p: 'Public profile pages (/u/:id) and Sangha circles display only your name, Tapasya rank, XP, best streak, focus minutes, and blueprints you explicitly publish.' },
      { h: 'Export & Deletion Rights', p: 'Export your complete personal archive as JSON or Obsidian-ready Markdown (.md) anytime, or permanently delete your account with one confirmation.' },
      { h: 'Zero Ads & No Dark Patterns', p: 'Sankalp never sells personal data, embeds third-party ad trackers, or shows manipulative urgency popups.' }
    ]
  },
  terms: {
    badge: 'Community & Use',
    title: 'Terms of Use',
    updated: 'December 2026',
    sections: [
      { h: 'Respectful Practice', p: 'Sankalp is a calm personal growth and reflection tool. Please use Sangha circles, Dhyana Sabha rooms, and public blueprints respectfully and lawfully.' },
      { h: 'Your Content Stays Yours', p: 'You retain full ownership of every Sankalp goal, reflection, and custom blueprint you create.' },
      { h: 'Best-Effort Availability', p: 'Core features are provided freely under the MIT License. Optional integrations (email, push, Telegram, Google Sign-In) run only when configured by the host.' }
    ]
  },
  security: {
    badge: 'Security Practices',
    title: 'Security',
    updated: 'December 2026',
    sections: [
      { h: 'Authentication & Sessions', p: 'Passwords are hashed via Werkzeug, JWT access/refresh tokens support server-side revocation on logout, and password changes invalidate prior sessions via token_version.' },
      { h: 'Data & API Protection', p: 'Every user query is scoped by user_id (IDOR-safe), CSV exports neutralize spreadsheet formulas, security headers are enforced on Vercel/Nginx, and CI runs pip-audit + npm audit on every push.' },
      { h: 'Responsible Disclosure', p: 'Please report security vulnerabilities privately as documented in SECURITY.md in the GitHub repository.' }
    ]
  },
  roadmap: {
    badge: 'What Comes Next',
    title: 'Public Roadmap',
    updated: 'v3.3.0 · December 2026',
    sections: [
      { h: 'Shipped (v3.0–v3.3)', p: '9 Indian languages, mobile 5-tab bar, Akhand Diya, Dinacharya flow, habit 2-min floor & stack cues, silent co-focus rooms with reactions, Nada soundscapes, dynamic SVG OG & README badges, Markdown journal export, Brahma Muhurta + Panchang tool, GDPR archive, and trust/status pages.' },
      { h: 'Planned (External Infra / Paid Tier)', p: 'Always-on backend + custom domain, live VAPID Web Push, Google Sign-In UI + Passkeys, 3-turn AI memory coach, WebSocket Sabha sprints, WhatsApp Cloud bot, Play Store TWA / App Store Capacitor widgets, photo journals (R2/S3), and optional Razorpay/Stripe Supporter tier.' }
    ]
  },
  status: {
    badge: 'Live System Check',
    title: 'System Status',
    updated: 'Real-time',
    sections: []
  },
  changelog: {
    badge: 'Release Notes',
    title: 'Changelog',
    updated: 'v3.3.0 · December 2026',
    sections: [
      { h: 'v3.3.0 — Complete Repo Polish, Dynamic OG Cards & Full Workspace i18n', p: 'Fixed Vercel microphone policy for Voice-to-Swadhyaya, added skeleton loaders across all remaining views, expanded 9-language i18n across workspace views, added Dinacharya daily flow, silent Dhyana Sabha reactions, Panchang Tithi & Vedic Ritu indicator, Obsidian Markdown journal export, dynamic 1200x630 SVG OG cards, /security, /roadmap, /status pages, and multi-viewport E2E checks (mobile, tablet, laptop, TV).' },
      { h: 'v3.2.0 — 9 Indian Languages, Speed & Universal Polish', p: 'Added prominent LanguagePicker, RouteProgress bar, gzip compression, immutable asset caching, Akhand Diya, habit 2-min floors & stack cues, GDPR full archive export, live README streak SVG badge, public profiles (/u/:id), Brahma Muhurta calculator, Pomodoro + Tanpura studio, standalone /quiz, PWA shortcuts/share_target, and mobile bottom bar.' },
      { h: 'v3.1.0 — Dhyana Sabha, Soundscapes & Guest Mode', p: 'Added silent co-focus rooms, procedural Web Audio Nada soundscape mixer, zero-login Guest Workspace, Creator Blueprints (/b/:slug), Web Push scaffolding, Swadhyaya coach prompts, correlations, palette skins, and seasonal Vrata challenges.' },
      { h: 'v3.0.0 — Consumer Launch Edition', p: 'Added Purushartha Balance Quiz, Smart Sankalp Decomposer, Vrata Challenges with PNG certificates, private Sangha circles, Voice-to-Swadhyaya, 9:16 Wrapped card, .ics calendar export, Telegram bot webhook, and MV3 new-tab extension.' }
    ]
  }
}

const page = computed(() => PAGES[key.value] || PAGES.privacy)
</script>

<template>
  <div class="info-page min-h-dvh">
    <header class="info-nav">
      <div class="container nav-row">
        <router-link to="/"><BrandCrest :size="36" /></router-link>
        <div class="nav-right">
          <LanguagePicker compact />
          <router-link to="/" class="btn btn-outline btn-sm">Home</router-link>
        </div>
      </div>
    </header>

    <main class="container info-main">
      <span class="badge badge-gold">{{ page.badge }}</span>
      <h1 style="margin: 10px 0 6px">{{ page.title }}</h1>
      <p style="color: var(--text-muted); font-size: 0.86rem; margin-bottom: 24px">Last updated: {{ page.updated }}</p>

      <div v-if="key === 'status'" class="surface-card card-pad" style="margin-bottom: 16px">
        <div style="display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap">
          <strong>Backend API Health</strong>
          <button type="button" class="btn btn-outline btn-sm" :disabled="checking" @click="checkStatus">
            {{ checking ? 'Checking…' : 'Re-check' }}
          </button>
        </div>
        <div v-if="checking && !statusData" class="skeleton" style="height: 54px; margin-top: 12px"></div>
        <p v-else-if="statusError" style="color: var(--danger); margin-top: 10px">{{ statusError }}</p>
        <div v-else-if="statusData" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 10px; margin-top: 12px">
          <div class="st-box"><span>Status</span><strong style="color: var(--tulsi)">{{ statusData.status }}</strong></div>
          <div class="st-box"><span>Database</span><strong>{{ statusData.services?.database }}</strong></div>
          <div class="st-box"><span>Latency</span><strong>{{ statusLatency }} ms</strong></div>
          <div class="st-box"><span>Frontend</span><strong style="color: var(--tulsi)">ok</strong></div>
        </div>
      </div>

      <div v-if="page.sections.length" class="info-sections">
        <section v-for="s in page.sections" :key="s.h" class="surface-card card-pad">
          <h2 style="font-size: 1.15rem; margin-bottom: 6px">{{ s.h }}</h2>
          <p style="color: var(--text-secondary); line-height: 1.65">{{ s.p }}</p>
        </section>
      </div>

      <div style="display: flex; gap: 8px; flex-wrap: wrap; margin-top: 24px">
        <router-link to="/privacy" class="btn btn-ghost btn-sm">Privacy</router-link>
        <router-link to="/terms" class="btn btn-ghost btn-sm">Terms</router-link>
        <router-link to="/security" class="btn btn-ghost btn-sm">Security</router-link>
        <router-link to="/roadmap" class="btn btn-ghost btn-sm">Roadmap</router-link>
        <router-link to="/status" class="btn btn-ghost btn-sm">Status</router-link>
        <router-link to="/changelog" class="btn btn-ghost btn-sm">Changelog</router-link>
      </div>
    </main>
  </div>
</template>

<style scoped>
.info-nav {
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
.info-main {
  max-width: 780px;
  padding: 40px 20px 64px;
}
.info-sections {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.st-box {
  padding: 10px 12px;
  border-radius: 10px;
  background: var(--bg-inset);
  border: 1px solid var(--border);
}
.st-box span {
  display: block;
  font-size: 0.72rem;
  color: var(--text-muted);
  text-transform: uppercase;
}
</style>
