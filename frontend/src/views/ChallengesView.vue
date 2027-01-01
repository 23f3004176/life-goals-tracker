<script setup>
import { ref, onMounted } from 'vue'
import api, { extractError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useAppStore } from '@/stores/app'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'
import EmptyState from '@/components/Common/EmptyState.vue'
import SankalpLoader from '@/components/Common/SankalpLoader.vue'
import { celebrate } from '@/utils/celebrate'
import { t } from '@/utils/i18n'

const auth = useAuthStore()
const app = useAppStore()
const appOrigin = typeof window !== 'undefined' ? window.location.origin : 'https://life-goals-tracker-gamma.vercel.app'

const tab = ref('vrata')
const loadingChallenges = ref(false)
const loadingCircles = ref(false)
const challenges = ref([])
const circles = ref([])
const busySlug = ref('')
const busyNudge = ref('')

const newCircleName = ref('')
const inviteCode = ref('')
const creatingCircle = ref(false)
const joiningCircle = ref(false)

async function loadChallenges() {
  loadingChallenges.value = true
  try {
    const res = await api.get('/challenges')
    challenges.value = res.data.challenges || []
  } catch (err) {
    app.toast(extractError(err, 'Could not load Vrata challenges.'), 'error')
  } finally {
    loadingChallenges.value = false
  }
}

async function loadCircles() {
  loadingCircles.value = true
  try {
    const res = await api.get('/sangha/circles')
    circles.value = res.data.circles || []
  } catch (err) {
    app.toast(extractError(err, 'Could not load Sangha circles.'), 'error')
  } finally {
    loadingCircles.value = false
  }
}

async function joinChallenge(ch) {
  if (busySlug.value) return
  busySlug.value = ch.slug
  try {
    const res = await api.post(`/challenges/${ch.slug}/join`)
    app.toast(res.data.message || `Joined ${ch.title}!`, 'success')
    celebrate({ xp: 15, label: `Joined ${ch.title}!`, tone: 'milestone' })
    await loadChallenges()
  } catch (err) {
    app.toast(extractError(err, 'Could not join challenge.'), 'error')
  } finally {
    busySlug.value = ''
  }
}

async function leaveChallenge(ch) {
  if (busySlug.value) return
  const ok = await app.confirm({
    title: `Leave ${ch.title}?`,
    message: 'Your linked Sadhana habit and past check-ins will remain safe in your account.',
    confirmText: 'Leave Vrata'
  })
  if (!ok) return
  busySlug.value = ch.slug
  try {
    const res = await api.delete(`/challenges/${ch.slug}/leave`)
    app.toast(res.data.message || 'Left challenge.', 'info')
    await loadChallenges()
  } catch (err) {
    app.toast(extractError(err, 'Could not leave challenge.'), 'error')
  } finally {
    busySlug.value = ''
  }
}

function downloadCertificate(ch) {
  const canvas = document.createElement('canvas')
  canvas.width = 1080
  canvas.height = 760
  const ctx = canvas.getContext('2d')
  if (!ctx) return

  const grad = ctx.createLinearGradient(0, 0, 1080, 760)
  grad.addColorStop(0, '#FBF5E8')
  grad.addColorStop(1, '#F1E3C6')
  ctx.fillStyle = grad
  ctx.fillRect(0, 0, 1080, 760)

  ctx.strokeStyle = '#9C4221'
  ctx.lineWidth = 10
  ctx.strokeRect(28, 28, 1024, 704)
  ctx.strokeStyle = '#C9963B'
  ctx.lineWidth = 3
  ctx.strokeRect(46, 46, 988, 668)

  ctx.textAlign = 'center'
  ctx.fillStyle = '#9C4221'
  ctx.font = 'bold 28px Georgia, serif'
  ctx.fillText('व्रत पूर्णता प्रमाणपत्र · VRATA CERTIFICATE', 540, 130)

  ctx.fillStyle = '#143B40'
  ctx.font = 'italic 26px Georgia, serif'
  ctx.fillText('Awarded with reverence to', 540, 215)

  ctx.fillStyle = '#1E1A16'
  ctx.font = 'bold 58px Georgia, serif'
  ctx.fillText(auth.user?.name || 'Sankalp Aspirant', 540, 300)

  ctx.fillStyle = '#5C4F42'
  ctx.font = '24px sans-serif'
  ctx.fillText(`for steadfast completion of the ${ch.durationDays}-day Vrata`, 540, 370)

  ctx.fillStyle = '#9C4221'
  ctx.font = 'bold 42px Georgia, serif'
  ctx.fillText(ch.title, 540, 445)

  ctx.fillStyle = '#143B40'
  ctx.font = '22px Georgia, serif'
  ctx.fillText(`Daily Ritual: ${ch.dailyRitualTitle}`, 540, 515)

  ctx.fillStyle = '#7A6B5A'
  ctx.font = '18px sans-serif'
  ctx.fillText(`Completed ${ch.completedDays}/${ch.durationDays} days · Sankalp Calm Life OS`, 540, 640)

  const link = document.createElement('a')
  link.download = `sankalp-vrata-${ch.slug}.png`
  link.href = canvas.toDataURL('image/png')
  link.click()
  app.toast('Vrata completion certificate downloaded!', 'success')
}

async function createCircle() {
  if (creatingCircle.value || newCircleName.value.trim().length < 2) return
  creatingCircle.value = true
  try {
    const res = await api.post('/sangha/circles', { name: newCircleName.value.trim() })
    circles.value.unshift(res.data.circle)
    newCircleName.value = ''
    app.toast(`Created '${res.data.circle.name}'! Share code ${res.data.circle.inviteCode}.`, 'success')
  } catch (err) {
    app.toast(extractError(err, 'Could not create circle.'), 'error')
  } finally {
    creatingCircle.value = false
  }
}

async function joinCircle() {
  if (joiningCircle.value || !inviteCode.value.trim()) return
  joiningCircle.value = true
  try {
    const res = await api.post('/sangha/join', { inviteCode: inviteCode.value.trim() })
    inviteCode.value = ''
    app.toast(res.data.message || 'Joined Sangha circle!', 'success')
    await loadCircles()
  } catch (err) {
    app.toast(extractError(err, 'Invalid invite code.'), 'error')
  } finally {
    joiningCircle.value = false
  }
}

const leavingCircleId = ref(null)
async function leaveCircle(circle) {
  if (leavingCircleId.value) return
  const ok = await app.confirm({
    title: `Leave "${circle.name}"?`,
    message: 'You can always rejoin later with the invite code.',
    confirmText: 'Leave Circle',
    danger: true
  })
  if (!ok) return
  leavingCircleId.value = circle.id
  try {
    await api.delete(`/sangha/circles/${circle.id}/leave`)
    circles.value = circles.value.filter((c) => c.id !== circle.id)
    app.toast('Left Sangha circle.', 'info')
  } catch (err) {
    app.toast(extractError(err, 'Could not leave circle.'), 'error')
  } finally {
    leavingCircleId.value = null
  }
}

async function copyCode(code) {
  try {
    await navigator.clipboard.writeText(code)
    app.toast(`Copied invite code ${code}`, 'success')
  } catch {
    app.toast(`Invite code: ${code}`, 'info')
  }
}

async function sendNudge(circle, member) {
  const key = `${circle.id}-${member.userId}`
  if (busyNudge.value === key) return
  busyNudge.value = key
  try {
    const res = await api.post(`/sangha/circles/${circle.id}/nudge/${member.userId}`)
    app.toast(res.data.message || 'Shubhkamna sent!', 'success')
  } catch (err) {
    app.toast(extractError(err, 'Could not send nudge.'), 'error')
  } finally {
    busyNudge.value = ''
  }
}

onMounted(() => {
  loadChallenges()
  loadCircles()
})
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1>{{ t('challenges_title') }}</h1>
        <p>{{ t('challenges_sub') }}</p>
      </div>
      <div class="tab-switch">
        <button class="tab-btn" :class="{ active: tab === 'vrata' }" @click="tab = 'vrata'">
          <HeritageIcon name="award" :size="15" /> Vrata Challenges
        </button>
        <button class="tab-btn" :class="{ active: tab === 'sangha' }" @click="tab = 'sangha'">
          <HeritageIcon name="users" :size="15" /> Sangha Circles
        </button>
      </div>
    </div>

    <!-- Tab 1: Vrata Challenges -->
    <template v-if="tab === 'vrata'">
      <SankalpLoader
        v-if="loadingChallenges"
        variant="cards"
        :count="4"
        title="Loading Vrata challenges…"
      />
      <div v-else class="vrata-grid">
        <article v-for="ch in challenges" :key="ch.slug" class="surface-card card-pad vrata-card">
          <div class="vrata-top">
            <span class="badge" :class="`badge-${ch.pillar}`">{{ ch.pillar }}</span>
            <span class="badge badge-gold">{{ ch.durationDays }} Days</span>
          </div>
          <p class="sanskrit vrata-dev">{{ ch.devanagari }}</p>
          <h3>{{ ch.title }}</h3>
          <p class="vrata-desc">{{ ch.description }}</p>
          <div class="vrata-meta">
            <span><HeritageIcon name="flame" :size="14" /> {{ ch.dailyRitualTitle }}</span>
            <span><HeritageIcon name="users" :size="14" /> {{ ch.participantsCount }} joined</span>
          </div>

          <div v-if="ch.joined" class="vrata-progress">
            <div class="vrata-prog-row">
              <strong>{{ ch.completedDays }} / {{ ch.durationDays }} days</strong>
              <span class="badge" :class="ch.completed ? 'badge-success' : ch.completedToday ? 'badge-gold' : 'badge-neutral'">
                {{ ch.completed ? 'Vrata Complete!' : ch.completedToday ? 'Logged Today' : 'Due Today' }}
              </span>
            </div>
            <div class="progress-track" style="height: 8px">
              <div class="progress-fill" :class="{ done: ch.completed }" :style="{ width: ch.progressPct + '%' }"></div>
            </div>
            <div class="vrata-actions">
              <router-link to="/app/sadhana" class="btn btn-primary btn-sm">Log in Sadhana</router-link>
              <button v-if="ch.completed" class="btn btn-peacock btn-sm" @click="downloadCertificate(ch)">
                <HeritageIcon name="download" :size="14" /> Certificate
              </button>
              <button class="btn btn-ghost btn-sm" :disabled="busySlug === ch.slug" @click="leaveChallenge(ch)">
                Leave
              </button>
            </div>
          </div>
          <div v-else class="vrata-actions">
            <button class="btn btn-primary btn-sm" :disabled="busySlug === ch.slug" @click="joinChallenge(ch)">
              {{ busySlug === ch.slug ? 'Joining...' : 'Join Vrata' }}
            </button>
          </div>
        </article>
      </div>
    </template>

    <!-- Tab 2: Private Sangha Circles -->
    <template v-else>
      <div class="sangha-setup-grid">
        <form class="surface-card card-pad sangha-form" @submit.prevent="createCircle">
          <h3>Create a Private Circle</h3>
          <p class="muted-note">Only display name, Tapasya rank, streak, and today’s % are visible — never private journals or goals.</p>
          <div class="inline-row">
            <input v-model="newCircleName" class="input" placeholder="e.g., Dawn Readers Club" minlength="2" required />
            <button type="submit" class="btn btn-primary btn-sm" :disabled="creatingCircle">
              {{ creatingCircle ? 'Creating...' : 'Create' }}
            </button>
          </div>
        </form>

        <form class="surface-card card-pad sangha-form" @submit.prevent="joinCircle">
          <h3>Join With Invite Code</h3>
          <p class="muted-note">Paste an 8-character invite code shared by a friend or study group.</p>
          <div class="inline-row">
            <input v-model="inviteCode" class="input invite-input" placeholder="e.g., AB12CD34" maxlength="16" required />
            <button type="submit" class="btn btn-peacock btn-sm" :disabled="joiningCircle">
              {{ joiningCircle ? 'Joining...' : 'Join' }}
            </button>
          </div>
        </form>
      </div>

      <SankalpLoader
        v-if="loadingCircles"
        variant="cards"
        :count="2"
        title="Loading Sangha circles…"
      />
      <EmptyState
        v-else-if="!circles.length"
        icon="users"
        title="Walk Together in Quiet Accountability"
        subtitle="Create a small Sangha circle or join one with an invite code."
      />
      <div v-else class="circles-stack">
        <section v-for="circle in circles" :key="circle.id" class="surface-card card-pad circle-card">
          <div class="circle-head">
            <div>
              <h3>{{ circle.name }}</h3>
              <p class="muted-note">{{ circle.membersCount }} member{{ circle.membersCount === 1 ? '' : 's' }} · Privacy-safe view</p>
            </div>
            <div style="display: flex; gap: 8px; align-items: center; flex-wrap: wrap">
              <button type="button" class="badge badge-gold code-btn" @click="copyCode(circle.inviteCode)">
                <HeritageIcon name="copy" :size="12" /> {{ circle.inviteCode }}
              </button>
              <a
                class="btn btn-outline btn-sm"
                :href="`https://wa.me/?text=${encodeURIComponent(`Join my private Sankalp Sangha circle '${circle.name}' with invite code: ${circle.inviteCode} — ${appOrigin}/app/challenges`)}`"
                target="_blank"
                rel="noopener noreferrer"
              >
                WhatsApp
              </a>
              <button type="button" class="btn btn-ghost btn-sm" @click="leaveCircle(circle)">Leave</button>
            </div>
          </div>

          <div class="member-list">
            <div v-for="m in circle.members" :key="m.userId" class="member-row">
              <div class="member-info">
                <strong>{{ m.name }} <span v-if="m.isSelf" class="badge badge-neutral">You</span></strong>
                <span>Lv {{ m.rankLevel }} {{ m.rankTitle }} · {{ m.streak }}d streak</span>
              </div>
              <div class="member-right">
                <div class="member-prog">
                  <div class="progress-track" style="height: 7px; width: 96px">
                    <div class="progress-fill" :class="{ done: m.todayPct === 100 }" :style="{ width: m.todayPct + '%' }"></div>
                  </div>
                  <small>{{ m.todayDone }}/{{ m.todayTotal }} ({{ m.todayPct }}%)</small>
                </div>
                <button
                  v-if="!m.isSelf"
                  type="button"
                  class="btn btn-outline btn-sm"
                  :disabled="busyNudge === `${circle.id}-${m.userId}`"
                  @click="sendNudge(circle, m)"
                >
                  Shubhkamna
                </button>
              </div>
            </div>
          </div>
        </section>
      </div>
    </template>
  </div>
</template>

<style scoped>
.tab-switch {
  display: inline-flex;
  gap: 6px;
  padding: 4px;
  border-radius: 12px;
  background: var(--bg-surface-muted);
  border: 1px solid var(--border);
}
.tab-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  border: 0;
  background: transparent;
  color: var(--text-secondary);
  padding: 8px 14px;
  border-radius: 9px;
  font-weight: 600;
  font-size: 0.85rem;
  cursor: pointer;
}
.tab-btn.active {
  background: var(--bg-surface);
  color: var(--text-primary);
  box-shadow: var(--shadow-sm);
}
.vrata-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}
.vrata-card {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.vrata-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.vrata-dev {
  color: var(--sindoor);
  font-size: 0.96rem;
}
.vrata-desc {
  color: var(--text-secondary);
  font-size: 0.88rem;
  line-height: 1.5;
}
.vrata-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  font-size: 0.8rem;
  color: var(--text-muted);
}
.vrata-meta span {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}
.vrata-progress {
  margin-top: auto;
  padding-top: 8px;
  border-top: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.vrata-prog-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 0.85rem;
}
.vrata-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 4px;
}
.sangha-setup-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 18px;
}
.sangha-form {
  display: flex;
  flex-direction: column;
  gap: 10px;
  height: 100%;
}
.muted-note {
  font-size: 0.82rem;
  color: var(--text-secondary);
}
.inline-row {
  display: flex;
  gap: 8px;
  margin-top: auto;
}
.invite-input {
  text-transform: uppercase;
}
.invite-input::placeholder {
  text-transform: none;
}
.circles-stack {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.circle-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 14px;
  flex-wrap: wrap;
}
.code-btn {
  border: 0;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  letter-spacing: 0.08em;
}
.member-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.member-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 12px;
  border-radius: 12px;
  background: var(--bg-surface-muted);
  flex-wrap: wrap;
}
.member-info strong {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 0.92rem;
}
.member-info span {
  font-size: 0.8rem;
  color: var(--text-muted);
}
.member-right {
  display: flex;
  align-items: center;
  gap: 12px;
}
.member-prog {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 4px;
}
.member-prog small {
  font-size: 0.74rem;
  color: var(--text-secondary);
}
@media (max-width: 780px) {
  .vrata-grid,
  .sangha-setup-grid {
    grid-template-columns: 1fr;
  }
}
</style>
