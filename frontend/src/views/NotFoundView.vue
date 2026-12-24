<script setup>
import BrandCrest from '@/components/Common/BrandCrest.vue'
import LotusDivider from '@/components/Common/LotusDivider.vue'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
</script>

<template>
  <div class="nf-page">
    <div class="nf-card surface-card">
      <BrandCrest :size="52" />
      <p class="nf-code">404</p>
      <h1>Path Not Found</h1>
      <p class="nf-sk sanskrit">पन्था न दृश्यते</p>
      <p class="nf-sub">
        This page wandered off the courtyard path. Return gently to your Sankalp journey.
      </p>
      <LotusDivider compact />
      <div class="nf-actions">
        <router-link :to="auth.isAuthenticated ? '/app/dashboard' : '/'" class="btn btn-primary">
          {{ auth.isAuthenticated ? 'Back to Dashboard' : 'Return Home' }}
        </router-link>
        <router-link v-if="auth.isAuthenticated" to="/app/goals" class="btn btn-outline">
          My Goals
        </router-link>
        <router-link v-else to="/login" class="btn btn-outline">Sign In</router-link>
      </div>
    </div>
  </div>
</template>

<style scoped>
.nf-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  background: var(--bg-page);
}
.nf-card {
  max-width: 460px;
  width: 100%;
  padding: 42px 32px;
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
}
.nf-code {
  font-family: var(--font-display);
  font-size: 3.4rem;
  font-weight: 800;
  color: var(--sindoor);
  line-height: 1;
  margin-top: 8px;
}
.nf-sk {
  color: var(--gold);
  font-size: 1.05rem;
}
.nf-sub {
  color: var(--text-secondary);
  font-size: 0.94rem;
  max-width: 340px;
}
.nf-actions {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  justify-content: center;
  margin-top: 8px;
}
</style>
