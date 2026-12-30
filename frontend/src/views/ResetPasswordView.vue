<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api, { extractError } from '@/services/api'
import { useAppStore } from '@/stores/app'
import BrandCrest from '@/components/Common/BrandCrest.vue'

const route = useRoute()
const router = useRouter()
const app = useAppStore()

const token = ref(typeof route.query.token === 'string' ? route.query.token : '')
const newPassword = ref('')
const confirmPassword = ref('')
const loading = ref(false)
const error = ref('')

async function submit() {
  if (loading.value) return
  error.value = ''
  if (!token.value.trim()) {
    error.value = 'Missing reset token. Open the link from your email again.'
    return
  }
  if (newPassword.value !== confirmPassword.value) {
    error.value = 'Passwords do not match.'
    return
  }
  loading.value = true
  try {
    const res = await api.post('/auth/reset-password', {
      token: token.value.trim(),
      newPassword: newPassword.value
    })
    app.toast(res.data.message || 'Password reset!', 'success')
    router.push('/login')
  } catch (err) {
    error.value = extractError(err, 'Could not reset password.')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="rp-page">
    <div class="rp-card surface-card">
      <div class="rp-top">
        <router-link to="/login" class="btn btn-ghost btn-sm">← Sign In</router-link>
        <BrandCrest :size="36" />
      </div>
      <h1>Set New Password</h1>
      <p class="rp-sub">Choose a strong new password (at least 6 characters). All previous sessions will be signed out.</p>

      <form @submit.prevent="submit" class="rp-form">
        <div v-if="error" class="form-error">{{ error }}</div>
        <div class="field">
          <label for="rp-pw">New Password</label>
          <input id="rp-pw" v-model="newPassword" type="password" class="input" minlength="6" required autocomplete="new-password" />
        </div>
        <div class="field">
          <label for="rp-pw2">Confirm Password</label>
          <input id="rp-pw2" v-model="confirmPassword" type="password" class="input" minlength="6" required autocomplete="new-password" />
        </div>
        <button type="submit" class="btn btn-primary" :disabled="loading" style="width: 100%">
          {{ loading ? 'Updating...' : 'Update Password' }}
        </button>
      </form>
    </div>
  </div>
</template>

<style scoped>
.rp-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  background: var(--bg-page);
}
.rp-card {
  width: 100%;
  max-width: 440px;
  padding: 32px;
}
.rp-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 18px;
}
.rp-sub {
  color: var(--text-secondary);
  font-size: 0.9rem;
  margin: 6px 0 20px;
}
.rp-form {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
</style>
