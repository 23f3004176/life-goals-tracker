<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api, { extractError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useAppStore } from '@/stores/app'
import BrandCrest from '@/components/Common/BrandCrest.vue'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'
import SankalpLoader from '@/components/Common/SankalpLoader.vue'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const app = useAppStore()

const isInsideShell = computed(() => route.path.startsWith('/app/'))
const activeTab = ref('cohorts')
const loading = ref(true)
const cohorts = ref([])
const platformFeePct = ref(15)
const pillarFilter = ref('')
const searchQuery = ref('')
const enrollBusy = ref('')

// Create Cohort modal
const showCreateModal = ref(false)
const creatingCohort = ref(false)
const form = ref({
  title: '',
  description: '',
  pillar: 'dharma',
  durationDays: 21,
  priceINR: 0,
  priceUSD: 0,
  scheduleNote: 'Daily 06:00 AM IST'
})

// Organizations (B2B Campus & Workplace)
const orgs = ref([])
const orgBusy = ref(false)
const newOrgName = ref('')
const newOrgType = ref('campus')
const joinCode = ref('')
const orgAnalytics = ref(null)

async function fetchCohorts() {
  loading.value = true
  try {
    const params = {}
    if (pillarFilter.value) params.pillar = pillarFilter.value
    if (searchQuery.value.trim()) params.search = searchQuery.value.trim()
    const res = await api.get('/gurukul/cohorts', { params })
    cohorts.value = res.data.cohorts || []
    platformFeePct.value = res.data.platformFeePct ?? 15
  } catch (err) {
    app.toast(extractError(err, 'Could not load Gurukul cohorts.'), 'warning')
  } finally {
    loading.value = false
  }
}

async function fetchOrgs() {
  if (!auth.isAuthenticated) return
  try {
    const res = await api.get('/orgs/me')
    orgs.value = res.data.organizations || []
  } catch {
    // ignore
  }
}

onMounted(() => {
  fetchCohorts()
  fetchOrgs()
})

async function enrollCohort(cohort) {
  if (!auth.isAuthenticated) {
    router.push({ name: 'login', query: { next: '/gurukul' } })
    return
  }
  if (enrollBusy.value) return
  enrollBusy.value = cohort.slug
  try {
    const res = await api.post(`/gurukul/cohorts/${cohort.slug}/enroll`)
    app.toast(res.data.message || 'Enrolled!', 'success')
    await fetchCohorts()
  } catch (err) {
    const msg = err?.response?.data?.message || extractError(err, 'Could not enroll right now.')
    app.toast(msg, 'info')
  } finally {
    enrollBusy.value = ''
  }
}

async function submitCohort() {
  if (creatingCohort.value) return
  creatingCohort.value = true
  try {
    await api.post('/gurukul/cohorts', form.value)
    app.toast('Cohort published to Gurukul!', 'success')
    showCreateModal.value = false
    form.value = { title: '', description: '', pillar: 'dharma', durationDays: 21, priceINR: 0, priceUSD: 0, scheduleNote: 'Daily 06:00 AM IST' }
    await fetchCohorts()
  } catch (err) {
    app.toast(extractError(err, 'Could not create cohort.'), 'error')
  } finally {
    creatingCohort.value = false
  }
}

async function createOrg() {
  if (orgBusy.value || !newOrgName.value.trim()) return
  orgBusy.value = true
  try {
    const res = await api.post('/orgs', { name: newOrgName.value.trim(), orgType: newOrgType.value })
    app.toast(`Created '${res.data.organization.name}'!`, 'success')
    newOrgName.value = ''
    await fetchOrgs()
  } catch (err) {
    app.toast(extractError(err, 'Could not create organization.'), 'error')
  } finally {
    orgBusy.value = false
  }
}

async function joinOrg() {
  if (orgBusy.value || !joinCode.value.trim()) return
  orgBusy.value = true
  try {
    const res = await api.post('/orgs/join', { inviteCode: joinCode.value.trim() })
    app.toast(`Joined '${res.data.organization.name}'!`, 'success')
    joinCode.value = ''
    await fetchOrgs()
  } catch (err) {
    app.toast(extractError(err, 'Invalid organization invite code.'), 'error')
  } finally {
    orgBusy.value = false
  }
}

async function viewAnalytics(org) {
  try {
    const res = await api.get(`/orgs/${org.id}/analytics`)
    orgAnalytics.value = res.data
  } catch (err) {
    app.toast(extractError(err, 'Only owners/admins can view aggregate analytics.'), 'warning')
  }
}
</script>

<template>
  <div class="gurukul-page">
    <header v-if="!isInsideShell" class="gk-nav">
      <router-link to="/"><BrandCrest :size="36" /></router-link>
      <div class="gk-nav-links">
        <router-link to="/pricing" class="btn btn-ghost btn-sm">Pricing</router-link>
        <router-link :to="auth.isAuthenticated ? '/app/gurukul' : '/login'" class="btn btn-primary btn-sm">
          {{ auth.isAuthenticated ? 'Open Workspace' : 'Sign In' }}
        </router-link>
      </div>
    </header>

    <div class="gk-wrap">
      <section class="gk-header">
        <div>
          <span class="gk-kicker">Mentor Marketplace &amp; Institutional Sangha</span>
          <h1>Gurukul Cohorts &amp; Workspaces</h1>
          <p class="gk-sub">
            Join calm 14–40 day guided cohorts (mentors keep {{ 100 - platformFeePct }}%), or launch a privacy-first Campus / Workplace wellness workspace.
          </p>
        </div>
        <div class="gk-tabs" role="tablist">
          <button type="button" role="tab" :aria-selected="activeTab === 'cohorts'" class="gk-tab" :class="{ active: activeTab === 'cohorts' }" @click="activeTab = 'cohorts'">
            Cohorts
          </button>
          <button type="button" role="tab" :aria-selected="activeTab === 'orgs'" class="gk-tab" :class="{ active: activeTab === 'orgs' }" @click="activeTab = 'orgs'">
            Campus &amp; Teams
          </button>
        </div>
      </section>

      <!-- COHORTS TAB -->
      <section v-if="activeTab === 'cohorts'">
        <div class="gk-toolbar">
          <input v-model="searchQuery" type="search" class="input" placeholder="Search cohorts or mentors…" aria-label="Search cohorts or mentors" @input="fetchCohorts" />
          <select v-model="pillarFilter" class="input" style="max-width: 180px" aria-label="Filter cohorts by pillar" @change="fetchCohorts">
            <option value="">All Pillars</option>
            <option value="dharma">Dharma</option>
            <option value="artha">Artha</option>
            <option value="kama">Kama</option>
            <option value="moksha">Moksha</option>
          </select>
          <button v-if="auth.isAuthenticated" type="button" class="btn btn-primary" @click="showCreateModal = !showCreateModal">
            {{ showCreateModal ? 'Cancel' : '+ Host a Cohort' }}
          </button>
        </div>

        <form v-if="showCreateModal" class="gk-create surface-card" @submit.prevent="submitCohort">
          <h3>Host a Guided Gurukul Cohort</h3>
          <div class="gk-form-grid">
            <input v-model="form.title" type="text" class="input" placeholder="Cohort title" required />
            <select v-model="form.pillar" class="input">
              <option value="dharma">Dharma</option>
              <option value="artha">Artha</option>
              <option value="kama">Kama</option>
              <option value="moksha">Moksha</option>
            </select>
            <input v-model.number="form.durationDays" type="number" min="7" max="365" class="input" placeholder="Days" />
            <input v-model.number="form.priceINR" type="number" min="0" class="input" placeholder="Price INR (0 = free)" />
            <input v-model.number="form.priceUSD" type="number" min="0" class="input" placeholder="Price USD (0 = free)" />
            <input v-model="form.scheduleNote" type="text" class="input" placeholder="Schedule note" />
          </div>
          <textarea v-model="form.description" class="input" rows="2" placeholder="What daily rhythm will learners build?" required></textarea>
          <button type="submit" class="btn btn-primary" :disabled="creatingCohort">
            {{ creatingCohort ? 'Publishing…' : 'Publish Cohort' }}
          </button>
        </form>

        <SankalpLoader
          v-if="loading"
          variant="cards"
          :count="2"
          title="Loading Gurukul cohorts…"
        />
        <div v-else class="gk-grid">
          <article v-for="c in cohorts" :key="c.slug" class="gk-card surface-card">
            <div class="gk-card-top">
              <span class="gk-pill">{{ c.pillar }}</span>
              <span class="gk-price">{{ c.priceINR > 0 ? `₹${c.priceINR}` : 'Free' }}</span>
            </div>
            <h3>{{ c.title }}</h3>
            <p class="gk-desc">{{ c.description }}</p>
            <div class="gk-meta">
              <span>{{ c.durationDays }} days</span>
              <span>·</span>
              <span>{{ c.creatorName }}</span>
              <span>·</span>
              <span>{{ c.enrolledCount }} joined</span>
            </div>
            <div class="gk-sched">{{ c.scheduleNote }}</div>
            <button
              type="button"
              class="btn"
              :class="c.enrolled ? 'btn-ghost' : 'btn-primary'"
              :disabled="c.enrolled || enrollBusy === c.slug"
              @click="enrollCohort(c)"
            >
              {{ c.enrolled ? '✓ Enrolled' : (enrollBusy === c.slug ? 'Joining…' : (c.priceINR > 0 ? 'Enroll (Preview)' : 'Join Cohort Free')) }}
            </button>
          </article>
        </div>
      </section>

      <!-- ORGS TAB -->
      <section v-else class="gk-orgs">
        <div v-if="!auth.isAuthenticated" class="surface-card gk-auth-nudge">
          <p>Sign in to create or join a private Campus or Workplace Sangha workspace.</p>
          <router-link :to="{ name: 'login', query: { next: '/gurukul' } }" class="btn btn-primary">Sign In</router-link>
        </div>
        <template v-else>
          <div class="gk-org-forms">
            <form class="surface-card gk-box" @submit.prevent="createOrg">
              <h3>Launch Organization Workspace</h3>
              <p class="gk-desc">For universities, coaching academies, and calm teams. Aggregate stats only — never private journals.</p>
              <input v-model="newOrgName" type="text" class="input" placeholder="e.g. IIT Bombay Mindfulness Club" required />
              <select v-model="newOrgType" class="input">
                <option value="campus">University / Campus</option>
                <option value="workplace">Workplace / Team</option>
                <option value="community">Community Sangha</option>
              </select>
              <button type="submit" class="btn btn-primary" :disabled="orgBusy">Create Workspace</button>
            </form>

            <form class="surface-card gk-box" @submit.prevent="joinOrg">
              <h3>Join with Invite Code</h3>
              <p class="gk-desc">Enter your mentor or team lead's <code>ORG-...</code> invite code.</p>
              <input v-model="joinCode" type="text" class="input" placeholder="ORG-A1B2C3" required />
              <button type="submit" class="btn btn-outline" :disabled="orgBusy">Join Workspace</button>
            </form>
          </div>

          <div v-if="orgs.length" class="gk-grid" style="margin-top: 20px">
            <article v-for="org in orgs" :key="org.id" class="gk-card surface-card">
              <div class="gk-card-top">
                <span class="gk-pill">{{ org.orgType }}</span>
                <span class="gk-role">{{ org.myRole }}</span>
              </div>
              <h3>{{ org.name }}</h3>
              <p class="gk-meta">Code: <code>{{ org.inviteCode }}</code> · {{ org.memberCount }} members</p>
              <button v-if="['owner', 'admin'].includes(org.myRole)" type="button" class="btn btn-outline btn-sm" @click="viewAnalytics(org)">
                View Aggregate Metrics
              </button>
            </article>
          </div>

          <div v-if="orgAnalytics" class="surface-card gk-analytics">
            <div class="gk-card-top">
              <h3>{{ orgAnalytics.organization.name }} — Aggregate Wellness</h3>
              <button type="button" class="icon-btn" aria-label="Close analytics" @click="orgAnalytics = null">
                <HeritageIcon name="x" :size="16" />
              </button>
            </div>
            <p class="gk-desc">{{ orgAnalytics.privacyGuarantee }}</p>
            <div class="gk-kpi-row">
              <div><strong>{{ orgAnalytics.metrics.memberCount }}</strong><span>Members</span></div>
              <div><strong>{{ orgAnalytics.metrics.avgGoalProgress }}%</strong><span>Avg Progress</span></div>
              <div><strong>{{ orgAnalytics.metrics.activeRituals }}</strong><span>Active Rituals</span></div>
              <div><strong>{{ orgAnalytics.metrics.totalFocusMinutes }}</strong><span>Focus Minutes</span></div>
            </div>
          </div>
        </template>
      </section>
    </div>
  </div>
</template>

<style scoped>
.gurukul-page {
  min-height: 100%;
}
.gk-nav {
  max-width: 1180px;
  margin: 0 auto;
  padding: 18px 20px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}
.gk-nav-links {
  display: flex;
  gap: 8px;
}
.gk-wrap {
  max-width: 1180px;
  margin: 0 auto;
  padding: 16px 20px 56px;
}
.gk-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  flex-wrap: wrap;
  gap: 16px;
  margin-bottom: 24px;
}
.gk-kicker {
  font-size: 0.76rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--gold);
}
.gk-sub {
  color: var(--text-secondary);
  margin-top: 6px;
  max-width: 660px;
  font-size: 0.92rem;
}
.gk-tabs {
  display: inline-flex;
  padding: 4px;
  border-radius: 999px;
  background: var(--bg-inset);
  border: 1px solid var(--border);
}
.gk-tab {
  padding: 7px 16px;
  border: none;
  border-radius: 999px;
  background: transparent;
  font-size: 0.85rem;
  font-weight: 600;
  color: var(--text-secondary);
}
.gk-tab.active {
  background: var(--sindoor);
  color: #fff;
}
.gk-toolbar {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 18px;
}
.gk-toolbar .input {
  flex: 1;
  min-width: 180px;
}
.gk-create {
  padding: 18px;
  border-radius: 16px;
  margin-bottom: 20px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.gk-form-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}
.gk-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
}
.gk-card {
  padding: 20px;
  border-radius: 16px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.gk-card-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
}
.gk-pill, .gk-role {
  font-size: 0.74rem;
  font-weight: 700;
  text-transform: capitalize;
  padding: 3px 10px;
  border-radius: 999px;
  background: var(--gold-soft);
  color: var(--sindoor);
}
.gk-price {
  font-weight: 700;
  color: var(--peacock);
}
.gk-desc {
  font-size: 0.88rem;
  color: var(--text-secondary);
  line-height: 1.5;
  flex: 1;
}
.gk-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  font-size: 0.8rem;
  color: var(--text-muted);
}
.gk-sched {
  font-size: 0.8rem;
  color: var(--peacock);
  font-weight: 600;
}
.gk-org-forms {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
}
.gk-box {
  padding: 20px;
  border-radius: 16px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.gk-auth-nudge {
  padding: 24px;
  border-radius: 16px;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}
.gk-analytics {
  margin-top: 20px;
  padding: 20px;
  border-radius: 16px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.gk-kpi-row {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
}
.gk-kpi-row > div {
  padding: 12px;
  border-radius: 12px;
  background: var(--bg-inset);
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.gk-kpi-row strong {
  font-size: 1.4rem;
  color: var(--sindoor);
}
.gk-kpi-row span {
  font-size: 0.78rem;
  color: var(--text-muted);
}
@media (max-width: 780px) {
  .gk-grid, .gk-org-forms, .gk-form-grid {
    grid-template-columns: 1fr;
  }
  .gk-kpi-row {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
