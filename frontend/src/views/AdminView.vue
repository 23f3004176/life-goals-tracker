<script setup>
import { ref, onMounted } from 'vue'
import api, { extractError } from '@/services/api'
import { useAppStore, PILLARS, CATEGORIES } from '@/stores/app'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'
import Charts from '@/components/Common/Charts.vue'

const app = useAppStore()
const tab = ref('overview') // overview | users | goals | content | logs | system

const overview = ref(null)
const users = ref([])
const allGoals = ref([])
const quotes = ref([])
const logs = ref([])
const userSearch = ref('')
const goalSearch = ref('')
const logLevel = ref('')
const loading = ref(true)

const newQuote = ref({ sanskrit: '', transliteration: '', meaning: '', source: '', pillar: 'dharma' })
const newTpl = ref({
  title: '',
  subtitle: '',
  pillar: 'dharma',
  category: 'personal',
  durationDays: 90,
  milestones: ''
})

async function fetchOverview() {
  const res = await api.get('/admin/overview')
  overview.value = res.data
}

async function fetchUsers() {
  const res = await api.get('/admin/users', { params: userSearch.value ? { search: userSearch.value } : {} })
  users.value = res.data.users || []
}

async function fetchGoals() {
  const res = await api.get('/admin/goals', { params: goalSearch.value ? { search: goalSearch.value } : {} })
  allGoals.value = res.data.goals || []
}

async function fetchQuotes() {
  const res = await api.get('/admin/quotes')
  quotes.value = res.data.quotes || []
}

async function fetchLogs() {
  const res = await api.get('/admin/logs', { params: logLevel.value ? { level: logLevel.value } : {} })
  logs.value = res.data.logs || []
}

async function loadAll() {
  loading.value = true
  try {
    await Promise.all([fetchOverview(), fetchUsers(), fetchGoals(), fetchQuotes(), fetchLogs(), app.fetchTemplates()])
  } catch (err) {
    app.toast(extractError(err, 'Failed to load Sabha data.'), 'error')
  } finally {
    loading.value = false
  }
}

async function toggleRole(u) {
  const nextRole = u.role === 'admin' ? 'user' : 'admin'
  try {
    await api.patch(`/admin/users/${u.id}`, { role: nextRole })
    app.toast(`${u.email} role updated to ${nextRole}.`, 'success')
    await fetchUsers()
    await fetchLogs()
  } catch (err) {
    app.toast(extractError(err), 'error')
  }
}

async function toggleSuspend(u) {
  const nextStatus = u.status === 'active' ? 'suspended' : 'active'
  try {
    await api.patch(`/admin/users/${u.id}`, { status: nextStatus })
    app.toast(`${u.email} marked ${nextStatus}.`, 'info')
    await fetchUsers()
    await fetchLogs()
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
  await api.patch(`/admin/goals/${g.id}/flag`)
  await Promise.all([fetchGoals(), fetchOverview(), fetchLogs()])
  app.toast(g.flagged ? 'Goal unflagged.' : 'Goal flagged for review.', 'info')
}

async function removeGoal(g) {
  const ok = await app.confirm({
    title: 'Remove Platform Goal?',
    message: `Delete "${g.title}" owned by ${g.ownerEmail}?`,
    confirmText: 'Remove',
    danger: true
  })
  if (!ok) return
  await api.delete(`/admin/goals/${g.id}`)
  await Promise.all([fetchGoals(), fetchOverview(), fetchLogs()])
  app.toast('Goal removed.', 'info')
}

async function addQuote() {
  try {
    await api.post('/admin/quotes', newQuote.value)
    newQuote.value = { sanskrit: '', transliteration: '', meaning: '', source: '', pillar: 'dharma' }
    await Promise.all([fetchQuotes(), app.fetchQuotes(), fetchOverview(), fetchLogs()])
    app.toast('Subhashita published live!', 'success')
  } catch (err) {
    app.toast(extractError(err), 'error')
  }
}

async function deleteQuote(id) {
  await api.delete(`/admin/quotes/${id}`)
  await Promise.all([fetchQuotes(), app.fetchQuotes(), fetchOverview()])
  app.toast('Quote removed.', 'info')
}

async function addTemplate() {
  try {
    await api.post('/admin/templates', newTpl.value)
    newTpl.value = { title: '', subtitle: '', pillar: 'dharma', category: 'personal', durationDays: 90, milestones: '' }
    await Promise.all([app.fetchTemplates(), fetchOverview(), fetchLogs()])
    app.toast('New Sankalp Blueprint published!', 'success')
  } catch (err) {
    app.toast(extractError(err), 'error')
  }
}

async function runJob(name) {
  try {
    const res = await api.post(`/admin/jobs/run/${name}`)
    app.toast(`Job "${name}" executed: ${JSON.stringify(res.data.result)}`, 'success', 4800)
    await fetchLogs()
  } catch (err) {
    app.toast(extractError(err), 'error')
  }
}

async function exportPlatformCsv() {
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
      <button class="btn btn-outline btn-sm" @click="exportPlatformCsv">
        <HeritageIcon name="download" :size="15" /> Export Platform CSV
      </button>
    </div>

    <div class="tabs-bar" style="margin-bottom: 20px">
      <button class="tab-btn" :class="{ active: tab === 'overview' }" @click="tab = 'overview'">Overview</button>
      <button class="tab-btn" :class="{ active: tab === 'users' }" @click="tab = 'users'">Users ({{ users.length }})</button>
      <button class="tab-btn" :class="{ active: tab === 'goals' }" @click="tab = 'goals'">All Goals ({{ allGoals.length }})</button>
      <button class="tab-btn" :class="{ active: tab === 'content' }" @click="tab = 'content'">Wisdom &amp; Blueprints</button>
      <button class="tab-btn" :class="{ active: tab === 'logs' }" @click="tab = 'logs'">Audit Logs</button>
      <button class="tab-btn" :class="{ active: tab === 'system' }" @click="tab = 'system'">Celery &amp; Health</button>
    </div>

    <div v-if="loading" class="loading-state"><div class="spinner"></div></div>

    <!-- OVERVIEW -->
    <template v-else-if="tab === 'overview' && overview">
      <div class="kpi-grid">
        <div class="surface-card kpi-card">
          <div>
            <div class="kpi-label">Total Aspirants</div>
            <div class="kpi-value">{{ overview.metrics.totalUsers }}</div>
            <div class="kpi-sub">{{ overview.metrics.activeUsers }} active · {{ overview.metrics.adminUsers }} admins</div>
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
            :items="PILLARS.map((p) => ({
              ...p,
              color: `var(--pillar-${p.key})`,
              count: overview.pillarDistribution[p.key] || 0,
              avgProgress: Math.round(((overview.pillarDistribution[p.key] || 0) / Math.max(1, overview.metrics.totalGoals)) * 100)
            }))"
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
        <input v-model="userSearch" class="input" placeholder="Search users by name or email..." style="max-width: 340px" @input="fetchUsers" />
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
    </template>

    <!-- ALL GOALS -->
    <template v-else-if="tab === 'goals'">
      <div style="margin-bottom: 14px">
        <input v-model="goalSearch" class="input" placeholder="Search goals or owner email..." style="max-width: 340px" @input="fetchGoals" />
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
              <select v-model="newQuote.pillar" class="select">
                <option v-for="p in PILLARS" :key="p.key" :value="p.key">{{ p.label }}</option>
              </select>
            </div>
            <button type="submit" class="btn btn-primary btn-sm">Publish Quote</button>
          </form>

          <div style="margin-top: 18px; display: flex; flex-direction: column; gap: 8px; max-height: 300px; overflow-y: auto">
            <div v-for="q in quotes" :key="q.id" class="q-row">
              <div>
                <div class="sanskrit" style="font-size: 0.88rem; color: var(--sindoor)">{{ q.sanskrit }}</div>
                <div style="font-size: 0.78rem; color: var(--text-muted)">{{ q.source }}</div>
              </div>
              <button class="icon-btn" style="width: 28px; height: 28px" @click="deleteQuote(q.id)"><HeritageIcon name="trash" :size="13" /></button>
            </div>
          </div>
        </div>

        <div class="surface-card card-pad">
          <h3 style="margin-bottom: 12px">Publish Sankalp Blueprint</h3>
          <form @submit.prevent="addTemplate" style="display: flex; flex-direction: column; gap: 10px">
            <input v-model="newTpl.title" class="input" placeholder="Blueprint title" required />
            <input v-model="newTpl.subtitle" class="input" placeholder="Short subtitle" />
            <div class="form-grid-3">
              <select v-model="newTpl.pillar" class="select">
                <option v-for="p in PILLARS" :key="p.key" :value="p.key">{{ p.label }}</option>
              </select>
              <select v-model="newTpl.category" class="select">
                <option v-for="c in CATEGORIES" :key="c" :value="c">{{ c }}</option>
              </select>
              <input v-model.number="newTpl.durationDays" type="number" class="input" min="7" placeholder="Days" />
            </div>
            <textarea v-model="newTpl.milestones" class="textarea" rows="4" placeholder="One milestone per line..."></textarea>
            <button type="submit" class="btn btn-primary btn-sm">Publish Blueprint</button>
          </form>
        </div>
      </div>
    </template>

    <!-- AUDIT LOGS -->
    <template v-else-if="tab === 'logs'">
      <div style="margin-bottom: 14px">
        <select v-model="logLevel" class="select" style="max-width: 180px" @change="fetchLogs">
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
            <button class="btn btn-primary" @click="runJob('sadhana_digest')">Run morning-sadhana-digest</button>
            <button class="btn btn-outline" @click="runJob('overdue_sweep')">Run overdue-goal-sweep</button>
            <button class="btn btn-peacock" @click="runJob('analytics_refresh')">Run analytics-cache-refresh</button>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<style scoped>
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
