<script setup>
import { ref, onMounted } from 'vue'
import api, { extractError } from '@/services/api'
import { useAppStore, PILLARS, CATEGORIES } from '@/stores/app'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'
import Charts from '@/components/Common/Charts.vue'
import PaginationBar from '@/components/Common/PaginationBar.vue'
import SankalpLoader from '@/components/Common/SankalpLoader.vue'

const app = useAppStore()
const tab = ref('overview') // overview | users | goals | content | moderation | cohorts | logs | system

const emptyPage = (perPage = 20) => ({ page: 1, perPage, total: 0, totalPages: 1, hasNext: false, hasPrev: false })
const overview = ref(null)
const cohorts = ref(null)
const reports = ref([])
const users = ref([])
const usersPagination = ref(emptyPage(20))
const allGoals = ref([])
const goalsPagination = ref(emptyPage(20))
const quotes = ref([])
const templates = ref([])
const logs = ref([])
const logsPagination = ref(emptyPage(25))
const userSearch = ref('')
const goalSearch = ref('')
const goalPillar = ref('')
const goalFlaggedOnly = ref(false)
const logLevel = ref('')
const loading = ref(true)

const newQuote = ref({ sanskrit: '', transliteration: '', meaning: '', source: '', pillar: 'dharma' })
const newTpl = ref({
  title: '',
  subtitle: '',
  description: '',
  intention: '',
  pillar: 'dharma',
  category: 'personal',
  priority: 'medium',
  durationDays: 90,
  milestones: ''
})

async function fetchOverview() {
  const res = await api.get('/admin/overview')
  overview.value = res.data
}

async function fetchCohorts() {
  try {
    const res = await api.get('/admin/cohorts')
    cohorts.value = res.data
  } catch {
    // non-fatal
  }
}

async function fetchModeration() {
  try {
    const res = await api.get('/admin/moderation')
    reports.value = res.data?.reports || []
  } catch {
    // non-fatal
  }
}

const busyAdminAction = ref('')

async function moderateReport(reportId, action) {
  const key = `mod:${reportId}`
  if (busyAdminAction.value) return
  busyAdminAction.value = key
  try {
    await api.patch(`/admin/moderation/${reportId}`, { action })
    app.toast(`Moderation action applied: ${action}`, 'success')
    await Promise.all([fetchModeration(), fetchTemplates(), fetchLogs()])
  } catch (err) {
    app.toast(extractError(err, 'Could not apply moderation action.'), 'error')
  } finally {
    busyAdminAction.value = ''
  }
}

async function fetchUsers(page = 1) {
  try {
    const params = { page, per_page: 20 }
    if (userSearch.value) params.search = userSearch.value
    const res = await api.get('/admin/users', { params })
    users.value = res.data.users || []
    if (res.data.pagination) usersPagination.value = res.data.pagination
  } catch (err) {
    app.toast(extractError(err, 'Could not fetch users.'), 'error')
  }
}

async function fetchGoals(page = 1) {
  try {
    const params = { page, per_page: 20 }
    if (goalSearch.value) params.search = goalSearch.value
    if (goalPillar.value) params.pillar = goalPillar.value
    if (goalFlaggedOnly.value) params.flagged = 'true'
    const res = await api.get('/admin/goals', { params })
    allGoals.value = res.data.goals || []
    if (res.data.pagination) goalsPagination.value = res.data.pagination
  } catch (err) {
    app.toast(extractError(err, 'Could not fetch goals.'), 'error')
  }
}

async function fetchQuotes() {
  const res = await api.get('/admin/quotes')
  quotes.value = res.data.quotes || []
}

async function fetchTemplates() {
  const res = await api.get('/admin/templates')
  templates.value = res.data.templates || []
}

async function fetchLogs(page = 1) {
  try {
    const params = { page, per_page: 25 }
    if (logLevel.value) params.level = logLevel.value
    const res = await api.get('/admin/logs', { params })
    logs.value = res.data.logs || []
    if (res.data.pagination) logsPagination.value = res.data.pagination
  } catch (err) {
    app.toast(extractError(err, 'Could not fetch logs.'), 'error')
  }
}

async function loadAll() {
  loading.value = true
  try {
    await Promise.all([
      fetchOverview(),
      fetchCohorts(),
      fetchModeration(),
      fetchUsers(usersPagination.value.page),
      fetchGoals(goalsPagination.value.page),
      fetchQuotes(),
      fetchTemplates(),
      fetchLogs(logsPagination.value.page),
      app.fetchTemplates()
    ])
  } catch (err) {
    app.toast(extractError(err, 'Failed to load Sabha data.'), 'error')
  } finally {
    loading.value = false
  }
}

let userTimer = null
function onUserSearch() {
  clearTimeout(userTimer)
  userTimer = setTimeout(() => fetchUsers(1), 200)
}

let goalTimer = null
function onGoalSearch() {
  clearTimeout(goalTimer)
  goalTimer = setTimeout(() => fetchGoals(1), 200)
}

async function toggleRole(u) {
  const nextRole = u.role === 'admin' ? 'user' : 'admin'
  try {
    await api.patch(`/admin/users/${u.id}`, { role: nextRole })
    app.toast(`${u.email} role updated to ${nextRole}.`, 'success')
    await Promise.all([fetchUsers(), fetchOverview(), fetchLogs()])
  } catch (err) {
    app.toast(extractError(err), 'error')
  }
}

async function toggleSuspend(u) {
  const nextStatus = u.status === 'active' ? 'suspended' : 'active'
  try {
    await api.patch(`/admin/users/${u.id}`, { status: nextStatus })
    app.toast(`${u.email} marked ${nextStatus}.`, 'info')
    await Promise.all([fetchUsers(), fetchOverview(), fetchLogs()])
  } catch (err) {
    app.toast(extractError(err), 'error')
  }
}

async function removeUser(u) {
  const ok = await app.confirm({
    title: 'Remove User Account?',
    message: `Permanently delete ${u.email} and all associated goals?`,
    confirmText: 'Delete User',
    danger: true
  })
  if (!ok) return
  try {
    await api.delete(`/admin/users/${u.id}`)
    app.toast(`Removed ${u.email}.`, 'info')
    await Promise.all([fetchUsers(), fetchOverview(), fetchLogs()])
  } catch (err) {
    app.toast(extractError(err), 'error')
  }
}

async function toggleFlagGoal(g) {
  try {
    await api.patch(`/admin/goals/${g.id}/flag`)
    await Promise.all([fetchGoals(), fetchOverview(), fetchLogs()])
    app.toast(g.flagged ? 'Goal unflagged.' : 'Goal flagged for review.', 'info')
  } catch (err) {
    app.toast(extractError(err, 'Could not update flag.'), 'error')
  }
}

async function removeGoal(g) {
  const ok = await app.confirm({
    title: 'Remove Platform Goal?',
    message: `Delete "${g.title}" owned by ${g.ownerEmail}?`,
    confirmText: 'Remove',
    danger: true
  })
  if (!ok) return
  try {
    await api.delete(`/admin/goals/${g.id}`)
    await Promise.all([fetchGoals(), fetchOverview(), fetchLogs()])
    app.toast('Goal removed.', 'info')
  } catch (err) {
    app.toast(extractError(err, 'Could not remove goal.'), 'error')
  }
}

async function addQuote() {
  if (busyAdminAction.value) return
  busyAdminAction.value = 'addQuote'
  try {
    await api.post('/admin/quotes', newQuote.value)
    newQuote.value = { sanskrit: '', transliteration: '', meaning: '', source: '', pillar: 'dharma' }
    await Promise.all([fetchQuotes(), app.fetchQuotes(), fetchOverview(), fetchLogs()])
    app.toast('Subhashita published live!', 'success')
  } catch (err) {
    app.toast(extractError(err), 'error')
  } finally {
    busyAdminAction.value = ''
  }
}

async function deleteQuote(q) {
  if (busyAdminAction.value) return
  const ok = await app.confirm({
    title: 'Remove Sanskrit Subhashita?',
    message: `Delete quote from "${q.source || 'Subhashita'}"?`,
    confirmText: 'Delete',
    danger: true
  })
  if (!ok) return
  busyAdminAction.value = `delQ:${q.id}`
  try {
    await api.delete(`/admin/quotes/${q.id}`)
    await Promise.all([fetchQuotes(), app.fetchQuotes(), fetchOverview(), fetchLogs()])
    app.toast('Quote removed.', 'info')
  } catch (err) {
    app.toast(extractError(err, 'Could not delete quote.'), 'error')
  } finally {
    busyAdminAction.value = ''
  }
}

async function addTemplate() {
  if (busyAdminAction.value) return
  busyAdminAction.value = 'addTpl'
  try {
    await api.post('/admin/templates', newTpl.value)
    newTpl.value = {
      title: '',
      subtitle: '',
      description: '',
      intention: '',
      pillar: 'dharma',
      category: 'personal',
      priority: 'medium',
      durationDays: 90,
      milestones: ''
    }
    await Promise.all([fetchTemplates(), app.fetchTemplates(), fetchOverview(), fetchLogs()])
    app.toast('New Sankalp Blueprint published!', 'success')
  } catch (err) {
    app.toast(extractError(err), 'error')
  } finally {
    busyAdminAction.value = ''
  }
}

async function deleteTemplate(t) {
  if (busyAdminAction.value) return
  const ok = await app.confirm({
    title: 'Remove Blueprint?',
    message: `Delete blueprint "${t.title}"?`,
    confirmText: 'Delete',
    danger: true
  })
  if (!ok) return
  busyAdminAction.value = `delT:${t.id}`
  try {
    await api.delete(`/admin/templates/${t.id}`)
    await Promise.all([fetchTemplates(), app.fetchTemplates(), fetchOverview(), fetchLogs()])
    app.toast('Blueprint removed.', 'info')
  } catch (err) {
    app.toast(extractError(err, 'Could not delete blueprint.'), 'error')
  } finally {
    busyAdminAction.value = ''
  }
}

async function runJob(name) {
  if (busyAdminAction.value) return
  busyAdminAction.value = `job:${name}`
  try {
    const res = await api.post(`/admin/jobs/run/${name}`)
    app.toast(`Job "${name}" executed: ${JSON.stringify(res.data.result)}`, 'success', 4800)
    await Promise.all([fetchOverview(), fetchLogs()])
  } catch (err) {
    app.toast(extractError(err), 'error')
  } finally {
    busyAdminAction.value = ''
  }
}

async function exportPlatformCsv() {
  try {
    const res = await api.get('/admin/export/platform-csv', { responseType: 'blob' })
    const url = window.URL.createObjectURL(new Blob([res.data]))
    const a = document.createElement('a')
    a.href = url
    a.setAttribute('download', 'sankalp_platform_goals.csv')
    document.body.appendChild(a)
    a.click()
    a.remove()
    window.URL.revokeObjectURL(url)
    app.toast('Exported platform goals CSV.', 'success')
  } catch (err) {
    app.toast(extractError(err, 'Platform export failed.'), 'error')
  }
}

onMounted(loadAll)
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1>Sabha Console — Administration</h1>
        <p>Govern users, review community Sankalps, curate wisdom, and run Celery tasks.</p>
      </div>
      <div style="display: flex; gap: 8px; flex-wrap: wrap">
        <button class="btn btn-outline btn-sm" :disabled="loading" @click="loadAll">
          <HeritageIcon name="refresh" :size="15" /> Refresh
        </button>
        <button class="btn btn-outline btn-sm" @click="exportPlatformCsv">
          <HeritageIcon name="download" :size="15" /> Export Platform CSV
        </button>
      </div>
    </div>

    <div class="tabs-bar" style="margin-bottom: 20px">
      <button class="tab-btn" :class="{ active: tab === 'overview' }" @click="tab = 'overview'">Overview</button>
      <button class="tab-btn" :class="{ active: tab === 'users' }" @click="tab = 'users'">Users ({{ usersPagination.total || users.length }})</button>
      <button class="tab-btn" :class="{ active: tab === 'goals' }" @click="tab = 'goals'">All Goals ({{ goalsPagination.total || allGoals.length }})</button>
      <button class="tab-btn" :class="{ active: tab === 'content' }" @click="tab = 'content'">Wisdom &amp; Blueprints</button>
      <button class="tab-btn" :class="{ active: tab === 'moderation' }" @click="tab = 'moderation'">Moderation ({{ reports.filter((r) => r.status === 'open').length }})</button>
      <button class="tab-btn" :class="{ active: tab === 'cohorts' }" @click="tab = 'cohorts'">Cohorts</button>
      <button class="tab-btn" :class="{ active: tab === 'logs' }" @click="tab = 'logs'">Audit Logs</button>
      <button class="tab-btn" :class="{ active: tab === 'system' }" @click="tab = 'system'">Celery &amp; Health</button>
    </div>

    <SankalpLoader
      v-if="loading"
      variant="dashboard"
      title="Loading Sabha Console…"
    />

    <!-- OVERVIEW -->
    <template v-else-if="tab === 'overview' && overview">
      <div class="kpi-grid">
        <div class="surface-card kpi-card">
          <div>
            <div class="kpi-label">Total Aspirants</div>
            <div class="kpi-value">{{ overview.metrics.totalUsers }}</div>
            <div class="kpi-sub">{{ overview.metrics.activeUsers }} active · {{ overview.metrics.adminUsers }} {{ overview.metrics.adminUsers === 1 ? 'admin' : 'admins' }}</div>
          </div>
          <div class="kpi-icon badge-moksha"><HeritageIcon name="users" :size="20" /></div>
        </div>
        <div class="surface-card kpi-card">
          <div>
            <div class="kpi-label">Platform Goals</div>
            <div class="kpi-value">{{ overview.metrics.totalGoals }}</div>
            <div class="kpi-sub">{{ overview.metrics.completedGoals }} completed · {{ overview.metrics.flaggedGoals }} flagged</div>
          </div>
          <div class="kpi-icon badge-dharma"><HeritageIcon name="target" :size="20" /></div>
        </div>
        <div class="surface-card kpi-card">
          <div>
            <div class="kpi-label">Avg Completion</div>
            <div class="kpi-value">{{ overview.metrics.avgCompletion }}%</div>
            <div class="kpi-sub">{{ overview.metrics.habitsCount }} habits · {{ overview.metrics.journalCount }} journals</div>
          </div>
          <div class="kpi-icon badge-artha"><HeritageIcon name="chart" :size="20" /></div>
        </div>
        <div class="surface-card kpi-card">
          <div>
            <div class="kpi-label">Curated Content</div>
            <div class="kpi-value">{{ overview.metrics.quotesCount + overview.metrics.templatesCount }}</div>
            <div class="kpi-sub">{{ overview.metrics.quotesCount }} verses · {{ overview.metrics.templatesCount }} blueprints</div>
          </div>
          <div class="kpi-icon badge-kama"><HeritageIcon name="scroll" :size="20" /></div>
        </div>
      </div>

      <div class="admin-two" style="margin-top: 20px">
        <div class="surface-card card-pad">
          <h3 style="margin-bottom: 14px">Community Purushartha Distribution</h3>
          <Charts
            type="pillars"
            :items="PILLARS.map((p) => {
              const cnt = overview.pillarDistribution[p.key] || 0
              const share = Math.round((cnt / Math.max(1, overview.metrics.totalGoals)) * 100)
              return {
                ...p,
                color: `var(--pillar-${p.key})`,
                count: cnt,
                avgProgress: share,
                metaText: `${cnt} ${cnt === 1 ? 'goal' : 'goals'} (${share}% share)`
              }
            })"
          />
        </div>
        <div class="surface-card card-pad">
          <h3 style="margin-bottom: 14px">Quick Operations</h3>
          <div style="display: flex; flex-direction: column; gap: 10px">
            <button class="btn btn-outline" @click="runJob('sadhana_digest')">Dispatch Daily Sadhana Digest</button>
            <button class="btn btn-outline" @click="runJob('overdue_sweep')">Run Overdue Goal Sweep</button>
            <button class="btn btn-peacock" @click="runJob('analytics_refresh')">Refresh Redis Analytics Cache</button>
          </div>
        </div>
      </div>
    </template>

    <!-- USERS -->
    <template v-else-if="tab === 'users'">
      <div style="margin-bottom: 14px">
        <input v-model="userSearch" class="input" placeholder="Search users by name or email..." aria-label="Search users" style="max-width: 340px" @input="onUserSearch" />
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>User</th>
              <th>Role</th>
              <th>Status</th>
              <th>Goals</th>
              <th>Avg Progress</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="u in users" :key="u.id">
              <td>
                <strong>{{ u.name }}</strong>
                <div style="font-size: 0.78rem; color: var(--text-muted)">{{ u.email }}</div>
              </td>
              <td><span class="badge" :class="u.role === 'admin' ? 'badge-dharma' : 'badge-neutral'">{{ u.role }}</span></td>
              <td><span class="badge" :class="u.status === 'active' ? 'badge-success' : 'badge-high'">{{ u.status }}</span></td>
              <td>{{ u.stats?.totalGoals || 0 }}</td>
              <td>{{ u.stats?.avgProgress || 0 }}%</td>
              <td>
                <div style="display: flex; gap: 6px; flex-wrap: wrap">
                  <button class="btn btn-outline btn-sm" @click="toggleRole(u)">
                    {{ u.role === 'admin' ? 'Demote' : 'Make Admin' }}
                  </button>
                  <button class="btn btn-outline btn-sm" @click="toggleSuspend(u)">
                    {{ u.status === 'active' ? 'Suspend' : 'Activate' }}
                  </button>
                  <button class="btn btn-danger btn-sm" @click="removeUser(u)">Delete</button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <PaginationBar :pagination="usersPagination" label="users" @change="fetchUsers" />
    </template>

    <!-- ALL GOALS -->
    <template v-else-if="tab === 'goals'">
      <div style="display: flex; gap: 10px; flex-wrap: wrap; align-items: center; margin-bottom: 14px">
        <input v-model="goalSearch" class="input" placeholder="Search goals or owner email..." aria-label="Search platform goals" style="max-width: 300px" @input="onGoalSearch" />
        <select v-model="goalPillar" class="select" style="width: auto; min-width: 140px" aria-label="Filter goals by pillar" @change="fetchGoals(1)">
          <option value="">All Pillars</option>
          <option v-for="p in PILLARS" :key="p.key" :value="p.key">{{ p.label }}</option>
        </select>
        <button
          class="btn btn-sm"
          :class="goalFlaggedOnly ? 'btn-danger' : 'btn-outline'"
          @click="goalFlaggedOnly = !goalFlaggedOnly; fetchGoals(1)"
        >
          <HeritageIcon name="flag" :size="13" /> Flagged Only
        </button>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Goal</th>
              <th>Owner</th>
              <th>Pillar</th>
              <th>Progress</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="g in allGoals" :key="g.id">
              <td>
                <strong>{{ g.title }}</strong>
                <span v-if="g.flagged" class="badge badge-high" style="margin-left: 6px">Flagged</span>
              </td>
              <td style="font-size: 0.84rem">{{ g.ownerEmail }}</td>
              <td><span class="badge" :class="`badge-${g.pillar}`">{{ g.pillar }}</span></td>
              <td>{{ g.progress }}%</td>
              <td style="text-transform: capitalize">{{ g.status.replace('_', ' ') }}</td>
              <td>
                <div style="display: flex; gap: 6px">
                  <button class="btn btn-outline btn-sm" @click="toggleFlagGoal(g)">
                    <HeritageIcon name="flag" :size="13" /> {{ g.flagged ? 'Unflag' : 'Flag' }}
                  </button>
                  <button class="btn btn-danger btn-sm" @click="removeGoal(g)">Remove</button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <PaginationBar :pagination="goalsPagination" label="platform goals" @change="fetchGoals" />
    </template>

    <!-- WISDOM & BLUEPRINTS -->
    <template v-else-if="tab === 'content'">
      <div class="admin-two">
        <div class="surface-card card-pad">
          <h3 style="margin-bottom: 12px">Publish Sanskrit Subhashita</h3>
          <form @submit.prevent="addQuote" style="display: flex; flex-direction: column; gap: 10px">
            <input v-model="newQuote.sanskrit" class="input sanskrit" placeholder="Sanskrit verse (Devanagari)" required />
            <input v-model="newQuote.transliteration" class="input" placeholder="Transliteration" />
            <textarea v-model="newQuote.meaning" class="textarea" rows="2" placeholder="English meaning..." required></textarea>
            <div class="form-grid-2">
              <input v-model="newQuote.source" class="input" placeholder="Source (e.g., Gita 2.47)" />
              <select v-model="newQuote.pillar" class="select" aria-label="Quote pillar">
                <option v-for="p in PILLARS" :key="p.key" :value="p.key">{{ p.label }}</option>
              </select>
            </div>
            <button type="submit" class="btn btn-primary btn-sm" :disabled="Boolean(busyAdminAction)">
              {{ busyAdminAction === 'addQuote' ? 'Publishing...' : 'Publish Quote' }}
            </button>
          </form>

          <div style="margin-top: 18px; display: flex; flex-direction: column; gap: 8px; max-height: 320px; overflow-y: auto">
            <div v-for="q in quotes" :key="q.id" class="q-row">
              <div>
                <div class="sanskrit" style="font-size: 0.88rem; color: var(--sindoor)">{{ q.sanskrit }}</div>
                <div style="font-size: 0.78rem; color: var(--text-muted)">{{ q.source }} · {{ q.pillar }}</div>
              </div>
              <button class="icon-btn" style="width: 28px; height: 28px" aria-label="Delete quote" :disabled="Boolean(busyAdminAction)" @click="deleteQuote(q)"><HeritageIcon name="trash" :size="13" /></button>
            </div>
          </div>
        </div>

        <div class="surface-card card-pad">
          <h3 style="margin-bottom: 12px">Publish Sankalp Blueprint</h3>
          <form @submit.prevent="addTemplate" style="display: flex; flex-direction: column; gap: 10px">
            <input v-model="newTpl.title" class="input" placeholder="Blueprint title" required />
            <input v-model="newTpl.subtitle" class="input" placeholder="Short subtitle" />
            <input v-model="newTpl.intention" class="input" placeholder="Guiding intention (Why)" />
            <textarea v-model="newTpl.description" class="textarea" rows="2" placeholder="Detailed description (optional)..."></textarea>
            <div class="form-grid-3">
              <select v-model="newTpl.pillar" class="select" aria-label="Blueprint pillar">
                <option v-for="p in PILLARS" :key="p.key" :value="p.key">{{ p.label }}</option>
              </select>
              <select v-model="newTpl.category" class="select" aria-label="Blueprint category">
                <option v-for="c in CATEGORIES" :key="c" :value="c">{{ c }}</option>
              </select>
              <input v-model.number="newTpl.durationDays" type="number" class="input" min="7" placeholder="Days" />
            </div>
            <textarea v-model="newTpl.milestones" class="textarea" rows="3" placeholder="One milestone per line..."></textarea>
            <button type="submit" class="btn btn-primary btn-sm" :disabled="Boolean(busyAdminAction)">
              {{ busyAdminAction === 'addTpl' ? 'Publishing...' : 'Publish Blueprint' }}
            </button>
          </form>

          <div style="margin-top: 18px; display: flex; flex-direction: column; gap: 8px; max-height: 260px; overflow-y: auto">
            <div v-for="t in templates" :key="t.id" class="q-row">
              <div>
                <strong style="font-size: 0.86rem">{{ t.title }}</strong>
                <div style="font-size: 0.76rem; color: var(--text-muted)">
                  {{ t.pillar }} · {{ t.category }} · {{ t.durationDays }}d · {{ t.milestones?.length || 0 }} milestones
                </div>
              </div>
              <button class="icon-btn" style="width: 28px; height: 28px" aria-label="Delete blueprint" @click="deleteTemplate(t)"><HeritageIcon name="trash" :size="13" /></button>
            </div>
          </div>
        </div>
      </div>
    </template>

    <!-- AUDIT LOGS -->
    <template v-else-if="tab === 'logs'">
      <div style="margin-bottom: 14px">
        <select v-model="logLevel" class="select" style="max-width: 180px" aria-label="Filter audit logs by level" @change="fetchLogs(1)">
          <option value="">All Levels</option>
          <option value="info">Info</option>
          <option value="success">Success</option>
          <option value="warning">Warning</option>
          <option value="admin">Admin</option>
        </select>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Time</th>
              <th>Level</th>
              <th>Action</th>
              <th>Actor</th>
              <th>Details</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="l in logs" :key="l.id">
              <td style="white-space: nowrap; font-size: 0.78rem">{{ new Date(l.createdAt).toLocaleString() }}</td>
              <td><span class="badge" :class="l.level === 'admin' ? 'badge-dharma' : l.level === 'success' ? 'badge-success' : l.level === 'warning' ? 'badge-medium' : 'badge-neutral'">{{ l.level }}</span></td>
              <td style="font-weight: 600; font-size: 0.82rem">{{ l.action }}</td>
              <td style="font-size: 0.82rem">{{ l.actorEmail }}</td>
              <td style="font-size: 0.84rem; color: var(--text-secondary)">{{ l.details }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <PaginationBar :pagination="logsPagination" label="audit logs" @change="fetchLogs" />
    </template>

    <!-- MODERATION -->
    <template v-else-if="tab === 'moderation'">
      <div class="surface-card table-wrap">
        <div v-if="!reports.length" style="padding: 28px; text-align: center; color: var(--text-muted)">
          All clear — no blueprint moderation reports in the queue.
        </div>
        <table v-else class="table">
          <thead>
            <tr>
              <th>Blueprint</th>
              <th>Reason</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="r in reports" :key="r.id">
              <td><strong>{{ r.templateTitle || `#${r.templateId}` }}</strong></td>
              <td style="font-size: 0.84rem; color: var(--text-secondary)">{{ r.reason }}</td>
              <td><span class="badge" :class="r.status === 'open' ? 'badge-medium' : 'badge-neutral'">{{ r.status }}</span></td>
              <td style="display: flex; gap: 6px; flex-wrap: wrap">
                <button v-if="r.status === 'open'" type="button" class="btn btn-danger btn-sm" @click="moderateReport(r.id, 'unpublish')">Unpublish</button>
                <button v-if="r.status === 'open'" type="button" class="btn btn-peacock btn-sm" @click="moderateReport(r.id, 'resolve')">Resolve</button>
                <button v-if="r.status === 'open'" type="button" class="btn btn-ghost btn-sm" @click="moderateReport(r.id, 'dismiss')">Dismiss</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>

    <!-- COHORTS -->
    <template v-else-if="tab === 'cohorts' && cohorts">
      <div class="kpi-grid">
        <div class="surface-card kpi-card">
          <div>
            <div class="kpi-label">D1 / D7 / D30 Active</div>
            <div class="kpi-value">{{ cohorts.active1d ?? 0 }} / {{ cohorts.active7d ?? 0 }} / {{ cohorts.active30d ?? 0 }}</div>
            <div class="kpi-sub">Retained aspirants by window</div>
          </div>
        </div>
        <div class="surface-card kpi-card">
          <div>
            <div class="kpi-label">Retention Rate</div>
            <div class="kpi-value">{{ cohorts.retention7dPct ?? 0 }}%</div>
            <div class="kpi-sub">7d retention · {{ cohorts.retention30dPct ?? 0 }}% (30d)</div>
          </div>
        </div>
        <div class="surface-card kpi-card">
          <div>
            <div class="kpi-label">Referred Signups</div>
            <div class="kpi-value">{{ cohorts.referredSignups ?? 0 }}</div>
            <div class="kpi-sub">Via Sangha invite links</div>
          </div>
        </div>
        <div class="surface-card kpi-card">
          <div>
            <div class="kpi-label">Push Opt-In Users</div>
            <div class="kpi-value">{{ cohorts.pushOptInUsers ?? 0 }}</div>
            <div class="kpi-sub">Subscribed to browser reminders</div>
          </div>
        </div>
      </div>
      <div v-if="cohorts.topBlueprints?.length" class="surface-card card-pad" style="margin-top: 18px">
        <h3 style="margin-bottom: 12px">Most Adopted Blueprints</h3>
        <div v-for="bp in cohorts.topBlueprints" :key="bp.slug || bp.title" style="display: flex; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid var(--border); font-size: 0.88rem">
          <span><strong>{{ bp.title }}</strong> · <span class="badge badge-neutral" style="text-transform: capitalize">{{ bp.pillar }}</span></span>
          <span>{{ bp.adoptCount }} adopted</span>
        </div>
      </div>
      <div v-if="cohorts.funnelEvents && Object.keys(cohorts.funnelEvents).length" class="surface-card card-pad" style="margin-top: 18px">
        <h3 style="margin-bottom: 12px">First-Party Funnel Events (Zero-PII)</h3>
        <div class="kpi-grid">
          <div v-for="(cnt, evtName) in cohorts.funnelEvents" :key="evtName" class="surface-card" style="padding: 12px 14px; background: var(--bg-inset)">
            <div class="kpi-label">{{ evtName.replace(/_/g, ' ') }}</div>
            <div class="kpi-value" style="font-size: 1.5rem">{{ cnt }}</div>
          </div>
        </div>
      </div>
    </template>

    <!-- CELERY & SYSTEM -->
    <template v-else-if="tab === 'system' && overview">
      <div class="admin-two">
        <div class="surface-card card-pad">
          <h3>Infrastructure Telemetry</h3>
          <div class="sys-list">
            <div><span>Redis Broker / Cache</span><span class="badge badge-gold">{{ overview.system.redis }} ({{ overview.system.redisDetail }})</span></div>
            <div><span>Celery Mode</span><span class="badge badge-neutral">{{ overview.system.celeryMode }}</span></div>
            <div><span>Flask-Caching Backend</span><span class="badge badge-neutral">{{ overview.system.cacheType }}</span></div>
            <div><span>Database Engine</span><span class="badge badge-success">{{ overview.system.database }}</span></div>
            <div><span>Queued/Completed Export Jobs</span><strong>{{ overview.metrics.exportJobsCount }}</strong></div>
          </div>
        </div>
        <div class="surface-card card-pad">
          <h3>Manual Celery Beat Triggers</h3>
          <p style="font-size: 0.86rem; color: var(--text-secondary); margin: 8px 0 14px">
            Trigger scheduled maintenance tasks on demand directly from Sabha Console.
          </p>
          <div style="display: flex; flex-direction: column; gap: 10px">
            <button class="btn btn-primary" :disabled="Boolean(busyAdminAction)" @click="runJob('sadhana_digest')">
              {{ busyAdminAction === 'job:sadhana_digest' ? 'Running...' : 'Run morning-sadhana-digest' }}
            </button>
            <button class="btn btn-outline" :disabled="Boolean(busyAdminAction)" @click="runJob('overdue_sweep')">
              {{ busyAdminAction === 'job:overdue_sweep' ? 'Running...' : 'Run overdue-goal-sweep' }}
            </button>
            <button class="btn btn-peacock" :disabled="Boolean(busyAdminAction)" @click="runJob('analytics_refresh')">
              {{ busyAdminAction === 'job:analytics_refresh' ? 'Running...' : 'Run analytics-cache-refresh' }}
            </button>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<style scoped>
.tabs-bar {
  gap: 4px;
}
.tabs-bar .tab-btn {
  padding: 7px 11px;
  font-size: 0.81rem;
  white-space: nowrap;
}
:deep(.kpi-sub),
.kpi-sub {
  font-size: 0.77rem;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.admin-two {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
  align-items: start;
}
.q-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  padding: 10px;
  background: var(--bg-inset);
  border: 1px solid var(--border);
  border-radius: 9px;
}
.sys-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-top: 14px;
}
.sys-list > div {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  padding-bottom: 10px;
  border-bottom: 1px solid var(--border);
  font-size: 0.88rem;
}
@media (max-width: 960px) {
  .admin-two {
    grid-template-columns: 1fr;
  }
}
</style>
