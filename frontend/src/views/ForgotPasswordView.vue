<script setup>
import { ref } from 'vue'
import api, { extractError } from '@/services/api'
import BrandCrest from '@/components/Common/BrandCrest.vue'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'

const email = ref('')
const loading = ref(false)
const message = ref('')
const error = ref('')
const emailConfigured = ref(true)

async function submit() {
  if (loading.value) return
  loading.value = true
  error.value = ''
  message.value = ''
  try {
    const res = await api.post('/auth/forgot-password', { email: email.value })
    message.value = res.data.message
    emailConfigured.value = res.data.emailConfigured !== false
  } catch (err) {
    error.value = extractError(err, 'Could not process reset request.')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="fp-page">
    <div class="fp-card surface-card">
      <div class="fp-top">
        <router-link to="/login" class="btn btn-ghost btn-sm">← Back to Sign In</router-link>
        <BrandCrest :size="36" />
      </div>
      <h1>Reset Password</h1>
      <p class="fp-sub">Enter your email address and we'll send a single-use reset link valid for 30 minutes.</p>

      <form @submit.prevent="submit" class="fp-form">
        <div v-if="error" class="form-error">{{ error }}</div>
        <div v-if="message" class="fp-ok">
          <HeritageIcon name="check" :size="16" />
          <span>{{ message }}</span>
        </div>
        <p v-if="message && !emailConfigured" class="fp-hint">
          Note: email delivery requires <code>RESEND_API_KEY</code> and <code>EMAIL_FROM</code> on the backend server.
        </p>
        <div class="field">
          <label for="fp-email">Email Address</label>
          <input id="fp-email" v-model="email" type="email" class="input" required placeholder="you@example.com" autocomplete="email" />
        </div>
        <button type="submit" class="btn btn-primary" :disabled="loading" style="width: 100%">
          {{ loading ? 'Sending...' : 'Send Reset Link' }}
        </button>
      </form>
    </div>
  </div>
</template>

<style scoped>
.fp-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  background: var(--bg-page);
}
.fp-card {
  width: 100%;
  max-width: 440px;
  padding: 32px;
}
.fp-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 18px;
}
.fp-sub {
  color: var(--text-secondary);
  font-size: 0.9rem;
  margin: 6px 0 20px;
}
.fp-form {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.fp-ok {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 10px 12px;
  border-radius: 10px;
  background: rgba(35, 107, 78, 0.12);
  color: var(--tulsi);
  font-size: 0.86rem;
}
.fp-hint {
  font-size: 0.78rem;
  color: var(--text-muted);
}
</style>
