<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import BrandCrest from '@/components/Common/BrandCrest.vue'
import LanguagePicker from '@/components/Common/LanguagePicker.vue'

const route = useRoute()
const key = computed(() => route.meta?.pageKey || 'privacy')

const PAGES = {
  privacy: {
    badge: 'Trust & Privacy',
    title: 'Privacy Policy',
    updated: 'December 2026',
    sections: [
      {
        h: 'What We Collect',
        p: 'Only the details you voluntarily enter: name, email, hashed password, goals, habits, reflections, and focus sessions. Private journals and goal notes are never exposed publicly or to Sangha circles.'
      },
      {
        h: 'Privacy-Safe Sharing',
        p: 'Public profile pages (/u/:id) and Sangha circles display only your name, Tapasya rank, XP, best streak, focus minutes, and blueprints you explicitly choose to publish.'
      },
      {
        h: 'Export & Deletion Rights',
        p: 'You may export your complete personal archive as JSON at any time from Settings, or permanently delete your account and all associated rows with one confirmation.'
      },
      {
        h: 'Zero Ads & No Dark Patterns',
        p: 'Sankalp never sells personal data, embeds third-party ad trackers, or shows manipulative urgency popups.'
      }
    ]
  },
  terms: {
    badge: 'Community & Use',
    title: 'Terms of Use',
    updated: 'December 2026',
    sections: [
      {
        h: 'Respectful Practice',
        p: 'Sankalp is a calm personal growth and reflection tool. Please use shared Sangha circles, Dhyana Sabha rooms, and public blueprints respectfully and lawfully.'
      },
      {
        h: 'Your Content Stays Yours',
        p: 'You retain full ownership of every Sankalp goal, reflection, and custom blueprint you create.'
      },
      {
        h: 'Best-Effort Availability',
        p: 'Core features are provided freely as-is under the repository license. Optional integrations (email, push, Telegram, Google Sign-In) operate only when configured by the host.'
      }
    ]
  },
  changelog: {
    badge: 'Release Notes',
    title: 'Changelog',
    updated: 'v3.2.0 · December 2026',
    sections: [
      {
        h: 'v3.2.0 — Speed, Universal Access & 9 Indian Languages',
        p: 'Added prominent LanguagePicker across 9 languages (English, हिन्दी, Hinglish, मराठी, தமிழ், తెలుగు, বাংলা, ಕನ್ನಡ, ગુજરાતી), mobile 5-tab bottom navigation, RouteProgress bar, skeleton loaders, gzip response compression, Akhand Diya companion, Habit 2-minute floors & stacking cues, GDPR full archive export, live GitHub README SVG streak badges, public creator profiles (/u/:id), Brahma Muhurta calculator, Pomodoro + Tanpura tool, standalone Quiz page, and cross-browser/TV accessibility polish.'
      },
      {
        h: 'v3.1.0 — Dhyana Sabha, Soundscapes & Guest Mode',
        p: 'Added silent co-focus rooms, procedural Web Audio Nada soundscape mixer, zero-login Guest Workspace, Creator Blueprints (/b/:slug), Web Push scaffolding, Swadhyaya coach prompts, correlation insights, palette skins, and seasonal Vrata challenges.'
      },
      {
        h: 'v3.0.0 — Consumer Launch Edition',
        p: 'Added Purushartha Balance Quiz, Smart Sankalp Decomposer, 21/30/40/108-day Vrata challenges with PNG certificates, private Sangha circles, Voice-to-Swadhyaya, 9:16 story cards, .ics calendar export, Telegram quick-log webhook, and Chrome/Edge MV3 new-tab extension.'
      }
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

      <div class="info-sections">
        <section v-for="s in page.sections" :key="s.h" class="surface-card card-pad">
          <h2 style="font-size: 1.15rem; margin-bottom: 6px">{{ s.h }}</h2>
          <p style="color: var(--text-secondary); line-height: 1.65">{{ s.p }}</p>
        </section>
      </div>

      <div style="display: flex; gap: 10px; flex-wrap: wrap; margin-top: 24px">
        <router-link to="/privacy" class="btn btn-ghost btn-sm">Privacy</router-link>
        <router-link to="/terms" class="btn btn-ghost btn-sm">Terms</router-link>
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
</style>
