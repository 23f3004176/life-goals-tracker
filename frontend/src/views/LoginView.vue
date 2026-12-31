<script setup>
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import api, { extractError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useAppStore } from '@/stores/app'
import { migrateGuestDataToAccount } from '@/utils/migration'
import BrandCrest from '@/components/Common/BrandCrest.vue'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'
import LotusDivider from '@/components/Common/LotusDivider.vue'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()
const app = useAppStore()

const email = ref('')
const password = ref('')
const totpCode = ref('')
const requiresTotp = ref(false)
const showPw = ref(false)
const error = ref('')
const magicBusy = ref(false)
const googleClientId = ref('')
const googleBtnEl = ref(null)

async function initGoogleButton(clientId) {
  if (!clientId || typeof window === 'undefined') return
  if (!document.getElementById('gsi-client-script')) {
    const s = document.createElement('script')
    s.id = 'gsi-client-script'
    s.src = 'https://accounts.google.com/gsi/client'
    s.async = true
    s.defer = true
    document.head.appendChild(s)
    await new Promise((resolve) => {
      s.onload = resolve
      s.onerror = resolve
    })
  }
  if (!window.google?.accounts?.id || !googleBtnEl.value) return
  window.google.accounts.id.initialize({
    client_id: clientId,
    callback: async (response) => {
      try {
        const res = await api.post('/auth/google', { credential: response.credential })
        auth._setSession(res.data)
        migrateGuestDataToAccount().catch(() => {})
        app.toast(`Namaste, ${res.data.user.name}!`, 'success')
        router.replace(res.data.user.role === 'admin' ? '/app/admin' : '/app/dashboard')
      } catch (err) {
        error.value = extractError(err, 'Google Sign-In failed.')
      }
    }
  })
  window.google.accounts.id.renderButton(googleBtnEl.value, {
    theme: app.theme === 'dark' ? 'filled_black' : 'outline',
    size: 'large',
    width: '320'
  })
}

onMounted(async () => {
  const token = typeof route.query.magic === 'string' ? route.query.magic : ''
  if (token) {
    try {
      const res = await api.post('/auth/magic-link/confirm', { token })
      auth._setSession(res.data)
      migrateGuestDataToAccount().catch(() => {})
      app.toast(`Namaste, ${res.data.user.name}!`, 'success')
      router.replace(res.data.user.role === 'admin' ? '/app/admin' : '/app/dashboard')
      return
    } catch (err) {
      error.value = extractError(err, 'That sign-in link is invalid or expired.')
      router.replace({ path: '/login', query: {} })
    }
  }
  try {
    const pRes = await api.get('/auth/providers')
    if (pRes.data?.googleEnabled && pRes.data?.googleClientId) {
      googleClientId.value = pRes.data.googleClientId
      setTimeout(() => initGoogleButton(googleClientId.value), 50)
    }
  } catch {
    // ignore providers fetch errors
  }
})

async function requestMagicLink() {
  if (magicBusy.value) return
  if (!email.value.trim()) {
    error.value = 'Enter your email above to receive a one-time sign-in link.'
    return
  }
  error.value = ''
  magicBusy.value = true
  try {
    const res = await api.post('/auth/magic-link/request', { email: email.value.trim() })
    app.toast(res.data.message || 'Check your inbox for your sign-in link.', 'success')
  } catch (err) {
    error.value = extractError(err, 'Could not request sign-in link.')
  } finally {
    magicBusy.value = false
  }
}

function safeNextPath(val) {
  if (typeof val !== 'string') return ''
  const trimmed = val.trim()
  if (!trimmed.startsWith('/') || trimmed.startsWith('//') || trimmed.includes('\\')) return ''
  return trimmed
}

async function handleLogin() {
  if (auth.loading) return
  error.value = ''
  try {
    const result = await auth.login(email.value, password.value, requiresTotp.value ? totpCode.value.trim() : '')
    if (result?.requiresTotp) {
      requiresTotp.value = true
      app.toast(result.message || 'Enter your 6-digit authenticator code.', 'info')
      return
    }
    app.toast(`Namaste, ${result.name}!`, 'success')
    const next = safeNextPath(route.query.next)
    if (next) return router.push(next)
    router.push(result.role === 'admin' ? '/app/admin' : '/app/dashboard')
  } catch (err) {
    error.value = err.message
  }
}

async function handleDemo(role) {
  if (auth.loading) return
  error.value = ''
  try {
    const user = await auth.demoLogin(role)
    app.toast(`Entered ${role === 'admin' ? 'Admin Sabha' : 'Aspirant'} Demo as ${user.name}`, 'success')
    router.push(role === 'admin' ? '/app/admin' : '/app/dashboard')
  } catch (err) {
    error.value = err.message
  }
}
</script>

<template>
  <div class="auth-page">
    <div class="auth-art">
      <img src="/images/auth-courtyard.webp" alt="Classical Indian gurukul library courtyard bathed in warm brass lanterns" />
      <div class="auth-art-overlay">
        <router-link to="/"><BrandCrest :size="42" light /></router-link>
        <div class="auth-quote">
          <p class="sanskrit quote-sk">उत्तिष्ठत जाग्रत प्राप्य वरान्निबोधत</p>
          <p class="editorial-serif quote-en">“Arise, awake, and stop not until the highest goal is realized.”</p>
          <span>— Katha Upanishad</span>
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

        <h1>Welcome Back</h1>
        <p class="auth-sub">Sign in to continue your Sankalp, Sadhana &amp; Swadhyaya.</p>

        <form @submit.prevent="handleLogin" class="auth-form">
          <div v-if="error" class="form-error">{{ error }}</div>

          <div class="field">
            <label for="login-email">Email Address</label>
            <input
              id="login-email"
              v-model="email"
              type="email"
              class="input"
              placeholder="aarav@sankalp.in"
              required
              autocomplete="email"
              :disabled="requiresTotp"
            />
          </div>

          <div class="field">
            <div style="display: flex; justify-content: space-between; align-items: center">
              <label for="login-password">Password</label>
              <router-link to="/forgot-password" style="font-size: 0.78rem; color: var(--sindoor); font-weight: 600">
                Forgot password?
              </router-link>
            </div>
            <div class="pw-wrap">
              <input
                id="login-password"
                v-model="password"
                :type="showPw ? 'text' : 'password'"
                class="input"
                placeholder="Enter your password"
                required
                autocomplete="current-password"
                :disabled="requiresTotp"
              />
              <button type="button" class="pw-toggle" @click="showPw = !showPw">
                {{ showPw ? 'Hide' : 'Show' }}
              </button>
            </div>
          </div>

          <div v-if="requiresTotp" class="field">
            <label for="login-totp">6-Digit Authenticator Code (2FA)</label>
            <input
              id="login-totp"
              v-model="totpCode"
              type="text"
              inputmode="numeric"
              pattern="[0-9]{6}"
              maxlength="6"
              class="input"
              placeholder="123456"
              autocomplete="one-time-code"
              required
            />
            <button
              type="button"
              class="btn btn-ghost btn-sm"
              style="align-self: flex-start; padding-left: 0"
              @click="requiresTotp = false; totpCode = ''; error = ''"
            >
              ← Use a different account
            </button>
          </div>

          <button type="submit" class="btn btn-primary btn-lg" :disabled="auth.loading" style="width: 100%">
            {{ auth.loading ? 'Signing In...' : (requiresTotp ? 'Verify & Sign In' : 'Sign In') }}
          </button>
          <button type="button" class="btn btn-ghost btn-sm" :disabled="magicBusy" @click="requestMagicLink" style="width: 100%">
            {{ magicBusy ? 'Sending link...' : 'Send passwordless magic link instead' }}
          </button>
        </form>

        <div v-if="googleClientId" style="display: flex; justify-content: center; margin-top: 14px">
          <div ref="googleBtnEl"></div>
        </div>

        <template v-if="app.demoEnabled">
          <LotusDivider label="Quick Demo Access" />

          <div class="demo-grid">
            <button class="btn btn-outline" @click="handleDemo('user')" :disabled="auth.loading">
              <HeritageIcon name="sparkles" :size="16" /> Aspirant Demo
            </button>
            <button class="btn btn-peacock" @click="handleDemo('admin')" :disabled="auth.loading">
              <HeritageIcon name="shield" :size="16" /> Admin Sabha Demo
            </button>
          </div>

          <p class="auth-cred-hint">
            Demo credentials: <code>aarav@sankalp.in</code> / <code>Aspirant@123</code> ·
            <code>admin@sankalp.in</code> / <code>Admin@123</code>
          </p>
        </template>

        <p class="auth-switch">
          New to Sankalp? <router-link to="/register">Begin your journey →</router-link> ·
          <router-link to="/guest">Try as guest</router-link>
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
  background: linear-gradient(180deg, rgba(14, 36, 39, 0.72) 0%, rgba(14, 36, 39, 0.18) 45%, rgba(14, 36, 39, 0.88) 100%);
  color: #fff6e5;
}
.quote-sk {
  font-size: 1.25rem;
  color: #f0ca72;
  margin-bottom: 6px;
}
.quote-en {
  font-size: 1.55rem;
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
  background: var(--bg-page);
}
.auth-card {
  width: 100%;
  max-width: 440px;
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
  font-size: 0.94rem;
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
.demo-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}
.auth-cred-hint {
  margin-top: 14px;
  font-size: 0.76rem;
  color: var(--text-muted);
  text-align: center;
  line-height: 1.6;
}
.auth-cred-hint code {
  background: var(--bg-inset);
  padding: 1px 5px;
  border-radius: 4px;
}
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
    min-height: 220px;
  }
  .auth-art-overlay {
    padding: 20px;
  }
  .quote-en {
    font-size: 1.15rem;
  }
  .demo-grid {
    grid-template-columns: 1fr;
  }
}
</style>
