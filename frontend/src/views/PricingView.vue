<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api, { extractError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useAppStore } from '@/stores/app'
import { track } from '@/utils/telemetry'
import BrandCrest from '@/components/Common/BrandCrest.vue'
import ToggleSwitch from '@/components/Common/ToggleSwitch.vue'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'

const router = useRouter()
const auth = useAuthStore()
const app = useAppStore()

const isGlobal = ref(false)
const isAnnual = ref(true)
const loading = ref(true)
const plansData = ref({
  plans: [],
  scholarshipsFunded: 0,
  razorpayConfigured: false,
  stripeConfigured: false
})
const checkoutBusy = ref('')
const checkoutNotice = ref('')

const showScholarForm = ref(false)
const scholarInstitution = ref('')
const scholarReason = ref('')
const scholarBusy = ref(false)

onMounted(async () => {
  try {
    const res = await api.get('/billing/plans')
    plansData.value = res.data
  } catch (err) {
    app.toast(extractError(err, 'Could not load pricing catalog.'), 'warning')
  } finally {
    loading.value = false
  }
})

const freePlan = computed(() => plansData.value.plans.find((p) => p.code === 'free') || null)
const campusPlan = computed(() => plansData.value.plans.find((p) => p.code === 'campus') || null)

const supporterPlan = computed(() => {
  const code = isGlobal.value
    ? (isAnnual.value ? 'global_annual' : 'global_monthly')
    : (isAnnual.value ? 'india_annual' : 'india_monthly')
  return plansData.value.plans.find((p) => p.code === code) || null
})

const studentPlan = computed(() => plansData.value.plans.find((p) => p.code === 'student_annual') || null)

const providerLive = computed(() => (isGlobal.value ? plansData.value.stripeConfigured : plansData.value.razorpayConfigured))

function loadRazorpaySdk() {
  if (typeof window === 'undefined') return Promise.resolve(false)
  if (window.Razorpay) return Promise.resolve(true)
  return new Promise((resolve) => {
    const existing = document.getElementById('razorpay-checkout-sdk')
    if (existing) {
      existing.addEventListener('load', () => resolve(Boolean(window.Razorpay)))
      existing.addEventListener('error', () => resolve(false))
      return
    }
    const script = document.createElement('script')
    script.id = 'razorpay-checkout-sdk'
    script.src = 'https://checkout.razorpay.com/v1/checkout.js'
    script.async = true
    script.onload = () => resolve(Boolean(window.Razorpay))
    script.onerror = () => resolve(false)
    document.head.appendChild(script)
  })
}

async function startCheckout(planCode) {
  if (!planCode || checkoutBusy.value) return
  track('upgrade_clicked', { plan: planCode })
  if (!auth.isAuthenticated) {
    router.push({ name: 'login', query: { next: '/pricing' } })
    return
  }
  checkoutBusy.value = planCode
  checkoutNotice.value = ''
  try {
    const res = await api.post('/billing/checkout', { planCode })
    if (res.data?.checkoutUrl) {
      window.location.href = res.data.checkoutUrl
    } else if (res.data?.provider === 'razorpay') {
      const sdkReady = await loadRazorpaySdk()
      if (sdkReady && window.Razorpay) {
        const rzp = new window.Razorpay({
          key: res.data.keyId,
          amount: res.data.amount,
          currency: res.data.currency || 'INR',
          name: 'Sankalp',
          description: res.data.plan?.name || 'Sankalp Plus',
          order_id: res.data.orderId,
          prefill: { name: auth.user?.name || '', email: auth.user?.email || '' },
          theme: { color: '#9b2c2c' },
          handler: () => {
            app.toast('Payment received! Activating your Supporter badge…', 'success')
            checkoutNotice.value = 'Payment received — your plan updates automatically once Razorpay confirms the webhook.'
          }
        })
        rzp.open()
      } else {
        checkoutNotice.value = `Razorpay order ${res.data.orderId} created. Please allow checkout.razorpay.com to complete payment.`
      }
    }
  } catch (err) {
    const msg = err?.response?.data?.message || extractError(err, 'Checkout is currently in preview mode.')
    checkoutNotice.value = msg
    app.toast(msg, 'info')
  } finally {
    checkoutBusy.value = ''
  }
}

async function submitScholarship() {
  if (scholarBusy.value) return
  if (!auth.isAuthenticated) {
    router.push({ name: 'login', query: { next: '/pricing' } })
    return
  }
  scholarBusy.value = true
  try {
    const res = await api.post('/billing/scholarship/apply', {
      institution: scholarInstitution.value.trim(),
      reason: scholarReason.value.trim()
    })
    app.toast(res.data.message || 'Scholarship application received.', 'success')
    showScholarForm.value = false
    scholarInstitution.value = ''
    scholarReason.value = ''
  } catch (err) {
    app.toast(extractError(err, 'Could not submit scholarship request.'), 'error')
  } finally {
    scholarBusy.value = false
  }
}
</script>

<template>
  <div class="pricing-page">
    <header class="pr-nav">
      <router-link to="/"><BrandCrest :size="36" /></router-link>
      <div class="pr-nav-links">
        <router-link to="/gurukul" class="btn btn-ghost btn-sm">Gurukul Cohorts</router-link>
        <router-link to="/blueprints" class="btn btn-ghost btn-sm">Blueprints</router-link>
        <router-link :to="auth.isAuthenticated ? '/app/dashboard' : '/login'" class="btn btn-primary btn-sm">
          {{ auth.isAuthenticated ? 'Open Workspace' : 'Sign In' }}
        </router-link>
      </div>
    </header>

    <main class="pr-main">
      <section class="pr-hero">
        <span class="pr-kicker">Ethical Dakshina · Zero Ads Forever</span>
        <h1>Calm Pricing Built for Lifelong Discipline</h1>
        <p class="pr-sub">
          The core Sankalp Life OS is forever free — no ads, no dark patterns, no paywall on your journal or exports.
          Optional Supporter plans fund independent craft and free student scholarships.
        </p>

        <div class="pr-toggles surface-card">
          <ToggleSwitch
            id="pricing-currency-toggle"
            v-model="isGlobal"
            :label="isGlobal ? 'Global Pricing (USD $)' : 'India Pricing (INR ₹ / UPI)'"
            description="Switch between purchasing-power parity INR pricing and global USD pricing."
          />
          <div class="pr-divider"></div>
          <ToggleSwitch
            id="pricing-interval-toggle"
            v-model="isAnnual"
            :label="isAnnual ? 'Annual Billing (Save up to 49%)' : 'Monthly Billing'"
            description="Annual supporters automatically fund one free student scholarship seat."
          />
        </div>

        <div v-if="checkoutNotice" class="pr-notice" role="status">
          <HeritageIcon name="info" :size="16" />
          <span>{{ checkoutNotice }}</span>
        </div>
        <div v-if="!loading && !providerLive" class="pr-preview-pill">
          Preview Mode — Live {{ isGlobal ? 'Stripe' : 'Razorpay/UPI' }} merchant keys are not connected yet; all core features remain free.
        </div>
      </section>

      <section v-if="loading" class="pr-grid">
        <div class="skeleton" style="height: 360px"></div>
        <div class="skeleton" style="height: 360px"></div>
        <div class="skeleton" style="height: 360px"></div>
      </section>

      <section v-else class="pr-grid">
        <!-- Free Forever -->
        <article v-if="freePlan" class="pr-card surface-card">
          <span class="pr-badge">{{ freePlan.badge }}</span>
          <h2>{{ freePlan.name }}</h2>
          <div class="pr-price">
            <span class="pr-amount">{{ isGlobal ? '$0' : '₹0' }}</span>
            <span class="pr-term">/ forever</span>
          </div>
          <p class="pr-desc">{{ freePlan.description }}</p>
          <ul class="pr-list">
            <li v-for="f in freePlan.features" :key="f">✓ {{ f }}</li>
          </ul>
          <router-link :to="auth.isAuthenticated ? '/app/dashboard' : '/register'" class="btn btn-outline" style="width: 100%">
            {{ auth.isAuthenticated ? 'Continue Free' : 'Start Free Today' }}
          </router-link>
        </article>

        <!-- Supporter Plus -->
        <article v-if="supporterPlan" class="pr-card pr-card-featured surface-card">
          <span class="pr-badge pr-badge-gold">{{ supporterPlan.badge }}</span>
          <h2>{{ supporterPlan.name }}</h2>
          <div class="pr-price">
            <span class="pr-amount">
              {{ isGlobal ? `$${supporterPlan.priceUSD}` : `₹${supporterPlan.priceINR}` }}
            </span>
            <span class="pr-term">/ {{ supporterPlan.interval }}</span>
          </div>
          <p class="pr-desc">{{ supporterPlan.description }}</p>
          <ul class="pr-list">
            <li v-for="f in supporterPlan.features" :key="f">✓ {{ f }}</li>
          </ul>
          <button
            type="button"
            class="btn btn-primary"
            style="width: 100%"
            :disabled="checkoutBusy === supporterPlan.code"
            @click="startCheckout(supporterPlan.code)"
          >
            {{ checkoutBusy === supporterPlan.code ? 'Preparing checkout…' : (providerLive ? 'Become a Supporter' : 'Preview Supporter Plan') }}
          </button>
        </article>

        <!-- Campus & Workplace B2B -->
        <article v-if="campusPlan" class="pr-card surface-card">
          <span class="pr-badge">{{ campusPlan.badge }}</span>
          <h2>{{ campusPlan.name }}</h2>
          <div class="pr-price">
            <span class="pr-amount">Custom</span>
            <span class="pr-term">/ cohort or team</span>
          </div>
          <p class="pr-desc">{{ campusPlan.description }}</p>
          <ul class="pr-list">
            <li v-for="f in campusPlan.features" :key="f">✓ {{ f }}</li>
          </ul>
          <router-link to="/gurukul" class="btn btn-peacock" style="width: 100%">
            Open Organization Console
          </router-link>
        </article>
      </section>

      <!-- Vidyarthi Student Scholarship Banner -->
      <section class="pr-scholar surface-card">
        <div class="pr-scholar-copy">
          <span class="pr-badge pr-badge-gold">Vidyarthi Access · {{ plansData.scholarshipsFunded }} Sponsored Seats Active</span>
          <h2>Student or Preparing for Competitive Exams?</h2>
          <p>
            {{ studentPlan?.description || 'Get 50% off with our ₹499/year Vidyarthi rate — or apply for a 100% free sponsored seat.' }}
          </p>
        </div>
        <div class="pr-scholar-actions">
          <button type="button" class="btn btn-outline" @click="startCheckout('student_annual')">
            ₹499/yr Student Rate
          </button>
          <button type="button" class="btn btn-primary" @click="showScholarForm = !showScholarForm">
            {{ showScholarForm ? 'Close Application' : 'Apply for Scholarship' }}
          </button>
        </div>
        <form v-if="showScholarForm" class="pr-scholar-form" @submit.prevent="submitScholarship">
          <input v-model="scholarInstitution" type="text" class="input" placeholder="School, college, or exam goal (e.g. UPSC, IIT, Self-study)" />
          <textarea v-model="scholarReason" class="input" rows="3" placeholder="Tell us briefly how Sankalp helps your daily routine..." required></textarea>
          <button type="submit" class="btn btn-primary" :disabled="scholarBusy">
            {{ scholarBusy ? 'Submitting…' : 'Submit Scholarship Request' }}
          </button>
        </form>
      </section>
    </main>
  </div>
</template>

<style scoped>
.pricing-page {
  min-height: 100vh;
  background: var(--bg-page);
}
.pr-nav {
  max-width: 1180px;
  margin: 0 auto;
  padding: 18px 20px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
}
.pr-nav-links {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.pr-main {
  max-width: 1180px;
  margin: 0 auto;
  padding: 20px 20px 64px;
}
.pr-hero {
  text-align: center;
  max-width: 760px;
  margin: 0 auto 32px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 14px;
}
.pr-kicker {
  font-size: 0.78rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--gold);
}
.pr-hero h1 {
  font-size: clamp(1.8rem, 4vw, 2.7rem);
}
.pr-sub {
  color: var(--text-secondary);
  line-height: 1.6;
}
.pr-toggles {
  width: 100%;
  max-width: 620px;
  padding: 12px 18px;
  text-align: left;
  border-radius: 16px;
}
.pr-divider {
  height: 1px;
  background: var(--border);
  margin: 2px 0;
}
.pr-preview-pill {
  font-size: 0.8rem;
  padding: 8px 14px;
  border-radius: 999px;
  background: var(--gold-soft);
  border: 1px solid var(--border-strong);
  color: var(--text-primary);
}
.pr-notice {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 10px 16px;
  border-radius: 12px;
  background: var(--peacock-soft);
  border: 1px solid var(--border-strong);
  font-size: 0.86rem;
  text-align: left;
}
.pr-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 20px;
  margin-bottom: 28px;
}
.pr-card {
  padding: 24px;
  border-radius: 18px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.pr-card-featured {
  border: 2px solid var(--gold);
  box-shadow: var(--shadow-gold);
}
.pr-badge {
  align-self: flex-start;
  font-size: 0.72rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  padding: 4px 10px;
  border-radius: 999px;
  background: var(--bg-inset);
  color: var(--text-secondary);
}
.pr-badge-gold {
  background: var(--gold-soft);
  color: var(--sindoor);
}
.pr-price {
  display: flex;
  align-items: baseline;
  gap: 6px;
}
.pr-amount {
  font-family: var(--font-display);
  font-size: 2rem;
  font-weight: 700;
  color: var(--text-primary);
}
.pr-term {
  color: var(--text-muted);
  font-size: 0.88rem;
}
.pr-desc {
  font-size: 0.88rem;
  color: var(--text-secondary);
}
.pr-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
  font-size: 0.86rem;
  color: var(--text-secondary);
  flex: 1;
}
.pr-scholar {
  padding: 24px;
  border-radius: 18px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.pr-scholar-copy h2 {
  margin: 8px 0 6px;
  font-size: 1.35rem;
}
.pr-scholar-copy p {
  color: var(--text-secondary);
  font-size: 0.92rem;
}
.pr-scholar-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}
.pr-scholar-form {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding-top: 10px;
  border-top: 1px solid var(--border);
}
@media (max-width: 900px) {
  .pr-grid {
    grid-template-columns: 1fr;
  }
}
</style>
