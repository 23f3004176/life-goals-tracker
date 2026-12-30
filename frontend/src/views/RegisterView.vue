<script setup>
import { ref, computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useAppStore } from '@/stores/app'
import BrandCrest from '@/components/Common/BrandCrest.vue'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()
const app = useAppStore()

const name = ref('')
const title = ref('')
const email = ref('')
const password = ref('')
const referralCode = ref(typeof route.query.ref === 'string' ? route.query.ref.trim().toUpperCase() : '')
const showPw = ref(false)
const error = ref('')

const pwStrength = computed(() => {
  const p = password.value
  if (!p) return null
  if (p.length < 6) return { label: 'Too short (min 6 chars)', cls: 'weak' }
  const score = [/[A-Z]/.test(p), /[0-9]/.test(p), /[^A-Za-z0-9]/.test(p), p.length >= 10].filter(Boolean).length
  if (score >= 3) return { label: 'Strong password', cls: 'strong' }
  if (score >= 1) return { label: 'Good password', cls: 'good' }
  return { label: 'Fair — add numbers or symbols', cls: 'fair' }
})

async function handleRegister() {
  error.value = ''
  if (password.value.length < 6) {
    error.value = 'Password must be at least 6 characters.'
    return
  }
  try {
    const user = await auth.register({
      name: name.value,
      title: title.value || 'Aspirant',
      email: email.value,
      password: password.value,
      ...(referralCode.value ? { referralCode: referralCode.value } : {})
    })
    app.toast(`Swagatam, ${user.name}! Your Sankalp begins today.`, 'success')
    router.push('/app/dashboard')
  } catch (err) {
    error.value = err.message
  }
}
</script>

<template>
  <div class="auth-page">
    <div class="auth-art">
      <img src="/images/auth-courtyard.webp" alt="Classical Indian gurukul library courtyard" />
      <div class="auth-art-overlay">
        <router-link to="/"><BrandCrest :size="42" light /></router-link>
        <div class="auth-quote">
          <p class="sanskrit quote-sk">क्षणशः कणशश्चैव विद्यामर्थं च साधयेत्</p>
          <p class="editorial-serif quote-en">“Moment by moment, gain wisdom; grain by grain, build prosperity.”</p>
          <span>— Chanakya Niti</span>
        </div>
      </div>
    </div>

    <div class="auth-form-side">
      <div class="auth-card">
        <div class="auth-head-row">
          <router-link to="/" class="btn btn-ghost btn-sm">← Back Home</router-link>
          <button class="icon-btn" @click="app.toggleTheme()" aria-label="Toggle theme">
            <HeritageIcon :name="app.theme === 'dark' ? 'sun' : 'moon'" :size="17" />
          </button>
        </div>

        <h1>Begin Your Sankalp</h1>
        <p class="auth-sub">Create your free personal sanctuary for purposeful living.</p>

        <form @submit.prevent="handleRegister" class="auth-form">
          <div v-if="error" class="form-error">{{ error }}</div>

          <div class="form-grid-2">
            <div class="field">
              <label for="reg-name">Full Name *</label>
              <input id="reg-name" v-model="name" class="input" placeholder="e.g., Priya Sharma" required autocomplete="name" />
            </div>
            <div class="field">
              <label for="reg-title">Calling / Role</label>
              <input id="reg-title" v-model="title" class="input" placeholder="Student, Founder..." />
            </div>
          </div>

          <div class="field">
            <label for="reg-email">Email Address *</label>
            <input id="reg-email" v-model="email" type="email" class="input" placeholder="you@example.com" required autocomplete="email" />
          </div>

          <div class="field">
            <label for="reg-password">Password (min 6 chars) *</label>
            <div class="pw-wrap">
              <input
                id="reg-password"
                v-model="password"
                :type="showPw ? 'text' : 'password'"
                class="input"
                placeholder="Create a strong password"
                required
                minlength="6"
                autocomplete="new-password"
              />
              <button type="button" class="pw-toggle" @click="showPw = !showPw">
                {{ showPw ? 'Hide' : 'Show' }}
              </button>
            </div>
            <span v-if="pwStrength" class="pw-hint" :class="pwStrength.cls">{{ pwStrength.label }}</span>
          </div>

          <button type="submit" class="btn btn-primary btn-lg" :disabled="auth.loading" style="width: 100%">
            {{ auth.loading ? 'Creating Sanctuary...' : 'Create Free Account' }}
          </button>
        </form>

        <p class="auth-switch">
          Already have an account? <router-link to="/login">Sign in →</router-link>
        </p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.auth-page {
  min-height: 100vh;
  display: grid;
  grid-template-columns: 1.05fr 0.95fr;
}
.auth-art {
  position: relative;
  overflow: hidden;
  background: #143b40;
}
.auth-art img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}
.auth-art-overlay {
  position: absolute;
  inset: 0;
  padding: 36px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  background: linear-gradient(180deg, rgba(14, 36, 39, 0.72) 0%, rgba(14, 36, 39, 0.2) 45%, rgba(14, 36, 39, 0.88) 100%);
  color: #fff6e5;
}
.quote-sk {
  font-size: 1.25rem;
  color: #f0ca72;
  margin-bottom: 6px;
}
.quote-en {
  font-size: 1.5rem;
  font-style: italic;
  line-height: 1.3;
  max-width: 460px;
}
.auth-quote span {
  display: block;
  margin-top: 8px;
  font-size: 0.85rem;
  color: #d6c5a7;
}
.auth-form-side {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 36px 24px;
}
.auth-card {
  width: 100%;
  max-width: 460px;
}
.auth-head-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 22px;
}
.auth-card h1 {
  font-size: 2rem;
}
.auth-sub {
  color: var(--text-secondary);
  margin: 6px 0 24px;
}
.auth-form {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.pw-wrap {
  position: relative;
}
.pw-toggle {
  position: absolute;
  right: 10px;
  top: 50%;
  transform: translateY(-50%);
  border: none;
  background: transparent;
  font-size: 0.78rem;
  font-weight: 700;
  color: var(--gold);
}
.pw-hint {
  font-size: 0.76rem;
  font-weight: 600;
}
.pw-hint.weak { color: var(--danger); }
.pw-hint.fair { color: var(--saffron); }
.pw-hint.good { color: var(--peacock); }
.pw-hint.strong { color: var(--tulsi); }
.auth-switch {
  margin-top: 22px;
  text-align: center;
  font-size: 0.9rem;
  color: var(--text-secondary);
}
.auth-switch a {
  color: var(--sindoor);
  font-weight: 700;
}
@media (max-width: 900px) {
  .auth-page {
    grid-template-columns: 1fr;
  }
  .auth-art {
    min-height: 200px;
  }
}
</style>
