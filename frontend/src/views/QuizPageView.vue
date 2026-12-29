<script setup>
import { useRouter } from 'vue-router'
import BrandCrest from '@/components/Common/BrandCrest.vue'
import LanguagePicker from '@/components/Common/LanguagePicker.vue'
import PurusharthaQuiz from '@/components/Common/PurusharthaQuiz.vue'
import { useAuthStore } from '@/stores/auth'
import { useAppStore } from '@/stores/app'

const router = useRouter()
const auth = useAuthStore()
const app = useAppStore()

async function startDemo() {
  try {
    await auth.demoLogin('user')
    app.toast('Swagatam! Exploring Aspirant Demo.', 'success')
    router.push('/app/dashboard')
  } catch {
    router.push('/register')
  }
}
</script>

<template>
  <div class="pub-page min-h-dvh">
    <header class="pub-nav">
      <div class="container nav-row">
        <router-link to="/"><BrandCrest :size="36" /></router-link>
        <div class="nav-right">
          <LanguagePicker compact />
          <router-link to="/guest" class="btn btn-outline btn-sm">Try Free</router-link>
          <router-link to="/register" class="btn btn-primary btn-sm">Sign Up</router-link>
        </div>
      </div>
    </header>

    <main class="container pub-main">
      <div class="pub-head">
        <span class="badge badge-gold">60-Second Self Check</span>
        <h1>Purushartha Balance Quiz</h1>
        <p>Discover which pillar — Dharma, Artha, Kama, or Moksha — is calling for gentle care today. Zero signup needed.</p>
      </div>
      <PurusharthaQuiz @start-demo="startDemo" />
      <div class="pub-links">
        <router-link to="/tools/brahma-muhurta-calculator" class="btn btn-outline btn-sm">Brahma Muhurta Calculator →</router-link>
        <router-link to="/tools/pomodoro-tanpura" class="btn btn-outline btn-sm">Pomodoro + Tanpura →</router-link>
      </div>
    </main>
  </div>
</template>

<style scoped>
.pub-nav {
  border-bottom: 1px solid var(--border);
  background: var(--bg-surface);
  padding: 12px 0;
}
.nav-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}
.nav-right {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.pub-main {
  max-width: 820px;
  padding: 40px 20px 64px;
}
.pub-head {
  text-align: center;
  margin-bottom: 24px;
}
.pub-head h1 {
  margin: 10px 0 8px;
  font-size: clamp(1.8rem, 3.6vw, 2.5rem);
}
.pub-head p {
  color: var(--text-secondary);
}
.pub-links {
  margin-top: 28px;
  display: flex;
  justify-content: center;
  gap: 10px;
  flex-wrap: wrap;
}
</style>
