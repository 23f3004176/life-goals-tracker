<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api, { extractError, resolveApiUrl } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useAppStore } from '@/stores/app'
import { useGoalsStore } from '@/stores/goals'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'
import LanguagePicker from '@/components/Common/LanguagePicker.vue'
import { t } from '@/utils/i18n'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const app = useAppStore()
const goalsStore = useGoalsStore()
const appOrigin = typeof window !== 'undefined' ? window.location.origin : ''
const badgeUrl = computed(() => resolveApiUrl(`/analytics/badge/${auth.user?.id || 0}.svg`))
const badgeSnippet = computed(() => `![Sankalp Streak](${badgeUrl.value})`)

const defaultFocusOptions = [
  '04:30 AM (Early Brahma Muhurta)',
  '05:00 AM (Brahma Muhurta)',
  '05:30 AM (Brahma Muhurta)',
  '05:45 AM (Sunrise)',
  '06:30 AM (Sunrise)',
  '09:00 AM (Morning Focus)',
  '07:00 PM (Evening Quiet)'
]

const focusOptions = computed(() => {
  const curr = profile.value.dailyFocusTime
  if (curr && !defaultFocusOptions.includes(curr)) {
    return [curr, ...defaultFocusOptions]
  }
  return defaultFocusOptions
})

const TIMEZONE_OPTIONS = [
  { value: 'Asia/Kolkata', label: 'India Standard Time (Asia/Kolkata, UTC+5:30)' },
  { value: 'UTC', label: 'UTC (Coordinated Universal Time)' },
  { value: 'Asia/Dubai', label: 'Gulf Standard Time (Asia/Dubai, UTC+4)' },
  { value: 'Asia/Singapore', label: 'Singapore (Asia/Singapore, UTC+8)' },
  { value: 'Europe/London', label: 'London (Europe/London)' },
  { value: 'Europe/Berlin', label: 'Central Europe (Europe/Berlin)' },
  { value: 'America/New_York', label: 'US Eastern (America/New_York)' },
  { value: 'America/Chicago', label: 'US Central (America/Chicago)' },
  { value: 'America/Los_Angeles', label: 'US Pacific (America/Los_Angeles)' },
  { value: 'Australia/Sydney', label: 'Sydney (Australia/Sydney)' }
]

const profile = ref({
  name: '',
  title: '',
  motto: '',
  dailyFocusTime: '05:30 AM (Brahma Muhurta)',
  timezone: 'Asia/Kolkata',
  digestEnabled: true
})

const pwForm = ref({ currentPassword: '', newPassword: '' })
const deletePw = ref('')
const saving = ref(false)
const savingPw = ref(false)
const importing = ref(false)
const deleting = ref(false)
const verifying = ref(false)
const importInputRef = ref(null)
const telegram = ref({ configured: false, linked: false, linkCode: null })
const telegramBusy = ref(false)
const pushState = ref({ configured: false, subscribed: false, vapidPublicKey: null })
const pushBusy = ref(false)

const SKIN_OPTIONS = [
  { key: 'royal', label: 'Royal Classic', minRef: 0 },
  { key: 'terracotta', label: 'Jaipur Terracotta', minRef: 0 },
  { key: 'brass', label: 'Varanasi Brass', minRef: 0 },
  { key: 'monsoon', label: 'Kerala Monsoon', minRef: 0 },
  { key: 'sandalwood', label: 'Mysore Sandalwood', minRef: 1 },
  { key: 'ladakh', label: 'Ladakh Slate', minRef: 2 },
  { key: 'hampi', label: 'Hampi Sandstone', minRef: 3 }
]
const referrals = ref({ referralCode: '', referredCount: 0, rewards: [], unlockedSkins: ['terracotta', 'brass', 'monsoon'] })
const webcal = ref({ token: '', path: '' })
const webcalFullUrl = computed(() =>
  webcal.value?.path ? resolveApiUrl(webcal.value.path.replace(/^\/api/, '')).replace(/^http/, 'webcal') : ''
)
const tokens = ref([])
const newTokenLabel = ref('')
const revealedToken = ref('')
const patBusy = ref(false)
const rotatingCal = ref(false)
const revokingPatId = ref(null)
const docsUrl = computed(() => resolveApiUrl('/docs'))
const referralLink = computed(() =>
  referrals.value.referralCode ? `${appOrigin}/register?ref=${referrals.value.referralCode}` : ''
)
function isSkinUnlocked(s) {
  return !s.minRef || (referrals.value.referredCount || 0) >= s.minRef
}
const activeSkin = ref((() => {
  try { return localStorage.getItem('sankalp_skin') || 'royal' } catch { return 'royal' }
})())

function selectSkin(key) {
  const meta = SKIN_OPTIONS.find((s) => s.key === key)
  if (meta && !isSkinUnlocked(meta)) {
    app.toast(`Invite ${meta.minRef} friend${meta.minRef === 1 ? '' : 's'} to unlock ${meta.label}!`, 'info')
    return
  }
  activeSkin.value = key
  if (key === 'royal') document.documentElement.removeAttribute('data-skin')
  else document.documentElement.setAttribute('data-skin', key)
  try { localStorage.setItem('sankalp_skin', key) } catch { /* ignore */ }
  app.toast(`Switched palette to ${meta?.label || key}.`, 'success')
}

async function copyText(val, label) {
  try {
    await navigator.clipboard.writeText(val)
    app.toast(`Copied ${label}!`, 'success')
  } catch {
    app.toast(val, 'info')
  }
}

async function rotateWebcal() {
  if (rotatingCal.value) return
  rotatingCal.value = true
  try {
    const res = await api.post('/calendar/feed/rotate')
    webcal.value = res.data || webcal.value
    app.toast('Rotated private calendar feed URL.', 'success')
  } catch (err) {
    app.toast(extractError(err, 'Could not rotate calendar feed.'), 'error')
  } finally {
    rotatingCal.value = false
  }
}

async function createPat() {
  const label = newTokenLabel.value.trim()
  if (patBusy.value || label.length < 2) return
  patBusy.value = true
  try {
    const res = await api.post('/auth/tokens', { label })
    revealedToken.value = res.data?.token || ''
    if (res.data?.record) tokens.value.unshift(res.data.record)
    newTokenLabel.value = ''
    app.toast('Personal Access Token created — copy it now!', 'success')
  } catch (err) {
    app.toast(extractError(err, 'Could not create token.'), 'error')
  } finally {
    patBusy.value = false
  }
}

async function revokePat(id) {
  if (revokingPatId.value !== null) return
  revokingPatId.value = id
  try {
    await api.delete(`/auth/tokens/${id}`)
    tokens.value = tokens.value.filter((tk) => tk.id !== id)
    app.toast('Token revoked.', 'info')
  } catch (err) {
    app.toast(extractError(err, 'Could not revoke token.'), 'error')
  } finally {
    revokingPatId.value = null
  }
}

async function enableBrowserPush() {
  if (!pushState.value.configured || !('serviceWorker' in navigator) || !('PushManager' in window)) {
    app.toast('Web Push needs VAPID keys configured on the server.', 'info')
    return
  }
  pushBusy.value = true
  try {
    const perm = await Notification.requestPermission()
    if (perm !== 'granted') {
      app.toast('Notification permission was declined.', 'warning')
      return
    }
    const reg = await navigator.serviceWorker.ready
    const sub = await reg.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: pushState.value.vapidPublicKey
    })
    await api.post('/integrations/push/subscribe', sub.toJSON())
    pushState.value.subscribed = true
    app.toast('Smart browser reminders enabled!', 'success')
  } catch (err) {
    app.toast(extractError(err, 'Could not enable browser reminders.'), 'error')
  } finally {
    pushBusy.value = false
  }
}

async function disableBrowserPush() {
  pushBusy.value = true
  try {
    await api.post('/integrations/push/unsubscribe', {})
    pushState.value.subscribed = false
    app.toast('Browser reminders turned off.', 'info')
  } catch (err) {
    app.toast(extractError(err, 'Could not turn off reminders.'), 'error')
  } finally {
    pushBusy.value = false
  }
}

async function exportCalendar() {
  try {
    await goalsStore.downloadBlob('/calendar/sankalp.ics', 'sankalp.ics')
    app.toast('Downloaded sankalp.ics — import into Google or Apple Calendar!', 'success')
  } catch (err) {
    app.toast(extractError(err, 'Could not export calendar.'), 'error')
  }
}

async function generateTelegramCode() {
  telegramBusy.value = true
  try {
    const res = await api.post('/integrations/telegram/link-code')
    telegram.value.linkCode = res.data.linkCode
    app.toast(`Generated code ${res.data.linkCode}. Send "/start ${res.data.linkCode}" to the bot.`, 'success')
  } catch (err) {
    app.toast(extractError(err, 'Could not generate link code.'), 'error')
  } finally {
    telegramBusy.value = false
  }
}

async function unlinkTelegram() {
  telegramBusy.value = true
  try {
    await api.post('/integrations/telegram/unlink')
    telegram.value = { ...telegram.value, linked: false, linkCode: null }
    app.toast('Telegram disconnected.', 'info')
  } catch (err) {
    app.toast(extractError(err, 'Could not disconnect Telegram.'), 'error')
  } finally {
    telegramBusy.value = false
  }
}

async function saveProfile() {
  saving.value = true
  try {
    const loc = (() => {
      try { return localStorage.getItem('sankalp_locale') || 'en' } catch { return 'en' }
    })()
    await auth.updateProfile({ ...profile.value, preferredTheme: app.theme, preferredLocale: loc })
    app.toast('Profile preferences saved.', 'success')
  } catch (err) {
    app.toast(extractError(err, 'Could not update profile.'), 'error')
  } finally {
    saving.value = false
  }
}

async function selectTheme(mode) {
  app.applyTheme(mode)
  try {
    await auth.updateProfile({ preferredTheme: app.theme })
  } catch {
    // local preference already applied
  }
}

async function requestVerifyEmail() {
  verifying.value = true
  try {
    const res = await api.post('/auth/verify-email/request')
    app.toast(res.data.message || 'Verification requested.', res.data.sent ? 'success' : 'info')
  } catch (err) {
    app.toast(extractError(err, 'Could not request verification email.'), 'error')
  } finally {
    verifying.value = false
  }
}

async function updatePassword() {
  savingPw.value = true
  try {
    const res = await auth.changePassword(pwForm.value.currentPassword, pwForm.value.newPassword)
    pwForm.value = { currentPassword: '', newPassword: '' }
    app.toast(res?.message || 'Password updated securely.', 'success')
  } catch (err) {
    app.toast(extractError(err, 'Could not change password.'), 'error')
  } finally {
    savingPw.value = false
  }
}

async function exportFile(fmt) {
  try {
    await goalsStore.downloadBlob(`/goals/export/${fmt}`, `sankalp_goals.${fmt}`)
    app.toast(`Downloaded sankalp_goals.${fmt}`, 'success')
  } catch (err) {
    app.toast(extractError(err, 'Export failed.'), 'error')
  }
}

async function exportFullArchive() {
  try {
    await goalsStore.downloadBlob('/auth/export-all', 'sankalp_full_archive.json')
    app.toast('Downloaded complete personal archive (JSON).', 'success')
  } catch (err) {
    app.toast(extractError(err, 'Archive export failed.'), 'error')
  }
}

async function copyBadgeSnippet() {
  try {
    await navigator.clipboard.writeText(badgeSnippet.value)
    app.toast('Copied GitHub README live streak badge!', 'success')
  } catch {
    app.toast(badgeSnippet.value, 'info')
  }
}

function triggerImport() {
  importInputRef.value?.click()
}

async function handleImportFile(e) {
  const file = e.target.files?.[0]
  if (!file) return
  importing.value = true
  try {
    const res = await goalsStore.importGoalsFile(file)
    app.toast(res.message || `Imported ${res.importedCount} goals!`, 'success')
  } catch (err) {
    app.toast(extractError(err, 'Import failed.'), 'error')
  } finally {
    importing.value = false
    e.target.value = ''
  }
}

async function handleDeleteAccount() {
  if (!deletePw.value) return
  const ok = await app.confirm({
    title: 'Permanently delete your account?',
    message: 'All your Sankalp goals, milestones, Sadhana logs, and journal entries will be removed permanently.',
    confirmText: 'Delete Account',
    danger: true
  })
  if (!ok) return
  deleting.value = true
  try {
    await auth.deleteAccount(deletePw.value)
    app.toast('Your account has been permanently deleted.', 'info')
    router.push('/')
  } catch (err) {
    app.toast(extractError(err, 'Could not delete account.'), 'error')
  } finally {
    deleting.value = false
  }
}

onMounted(async () => {
  const verifyToken = typeof route.query.verify === 'string' ? route.query.verify : ''
  if (verifyToken) {
    try {
      await api.post('/auth/verify-email/confirm', { token: verifyToken })
      app.toast('Email address verified!', 'success')
    } catch (err) {
      app.toast(extractError(err, 'Verification link invalid or expired.'), 'error')
    } finally {
      router.replace({ path: '/app/settings', query: {} })
    }
  }
  try {
    const u = await auth.refreshMe()
    profile.value = {
      name: u.name || '',
      title: u.title || '',
      motto: u.motto || '',
      dailyFocusTime: u.dailyFocusTime || '05:30 AM (Brahma Muhurta)',
      timezone: u.timezone || 'Asia/Kolkata',
      digestEnabled: u.digestEnabled !== false
    }
  } catch (err) {
    app.toast(extractError(err, 'Could not load profile details.'), 'error')
  }
  try {
    const [tg, ps, refRes, calRes, tokRes] = await Promise.all([
      api.get('/integrations/telegram/status').catch(() => null),
      api.get('/integrations/push/status').catch(() => null),
      api.get('/auth/referrals').catch(() => null),
      api.get('/calendar/feed-info').catch(() => null),
      api.get('/auth/tokens').catch(() => null)
    ])
    if (tg?.data) telegram.value = tg.data
    if (ps?.data) pushState.value = ps.data
    if (refRes?.data) referrals.value = refRes.data
    if (calRes?.data) webcal.value = calRes.data
    if (tokRes?.data?.tokens) tokens.value = tokRes.data.tokens
  } catch {
    // optional integrations
  }
  await app.fetchHealth()
})
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1>{{ t('settings_title') }}</h1>
        <p>{{ t('settings_sub') }}</p>
      </div>
    </div>

    <div class="set-grid">
      <div class="set-col">
        <form @submit.prevent="saveProfile" class="surface-card card-pad set-card">
          <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap">
            <h3>Personal Identity</h3>
            <span class="badge" :class="auth.user?.emailVerified ? 'badge-success' : 'badge-neutral'">
              {{ auth.user?.emailVerified ? 'Email Verified' : 'Unverified' }}
            </span>
          </div>
          <div class="field">
            <label for="set-name">Full Name</label>
            <input id="set-name" v-model="profile.name" class="input" required minlength="2" />
          </div>
          <div class="field">
            <label for="set-title">Calling / Title</label>
            <input id="set-title" v-model="profile.title" class="input" placeholder="e.g., Engineer & Learner" />
          </div>
          <div class="field">
            <label for="set-motto">Guiding Motto</label>
            <textarea id="set-motto" v-model="profile.motto" class="textarea" rows="2"></textarea>
          </div>
          <div class="form-grid-2">
            <div class="field">
              <label for="set-focus">Preferred Daily Focus Hour</label>
              <select id="set-focus" v-model="profile.dailyFocusTime" class="select">
                <option v-for="opt in focusOptions" :key="opt" :value="opt">{{ opt }}</option>
              </select>
            </div>
            <div class="field">
              <label for="set-tz">Your Timezone</label>
              <select id="set-tz" v-model="profile.timezone" class="select">
                <option v-for="tz in TIMEZONE_OPTIONS" :key="tz.value" :value="tz.value">{{ tz.label }}</option>
              </select>
            </div>
          </div>
          <label class="digest-check">
            <input type="checkbox" v-model="profile.digestEnabled" />
            <span>Receive daily Sadhana morning digest notifications &amp; emails</span>
          </label>
          <div style="display: flex; gap: 10px; flex-wrap: wrap">
            <button type="submit" class="btn btn-primary" :disabled="saving">
              {{ saving ? 'Saving...' : t('btn_save_profile') }}
            </button>
            <button
              v-if="!auth.user?.emailVerified"
              type="button"
              class="btn btn-outline btn-sm"
              :disabled="verifying"
              @click="requestVerifyEmail"
            >
              {{ verifying ? 'Sending...' : 'Send Verification Email' }}
            </button>
          </div>
        </form>

        <form @submit.prevent="handleDeleteAccount" class="surface-card card-pad set-card danger-zone">
          <h3 style="color: var(--danger)">Danger Zone — Delete Account</h3>
          <p style="font-size: 0.84rem; color: var(--text-secondary)">
            Permanently remove your profile, goals, habits, and journal entries. Enter your current password to confirm.
          </p>
          <div style="display: flex; gap: 8px; flex-wrap: wrap">
            <input
              v-model="deletePw"
              type="password"
              class="input"
              placeholder="Current password"
              autocomplete="current-password"
              style="flex: 1; min-width: 180px"
              required
            />
            <button type="submit" class="btn btn-danger btn-sm" :disabled="deleting">
              {{ deleting ? 'Deleting...' : 'Delete My Account' }}
            </button>
          </div>
        </form>
      </div>

      <div class="set-col">
        <div class="surface-card card-pad set-card">
          <h3>Appearance &amp; Heritage Skins</h3>
          <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px">
            <button
              type="button"
              class="btn"
              :class="app.theme === 'light' ? 'btn-primary' : 'btn-outline'"
              @click="selectTheme('light')"
            >
              <HeritageIcon name="sun" :size="16" /> Royal Parchment
            </button>
            <button
              type="button"
              class="btn"
              :class="app.theme === 'dark' ? 'btn-primary' : 'btn-outline'"
              @click="selectTheme('dark')"
            >
              <HeritageIcon name="moon" :size="16" /> Night Darbar
            </button>
          </div>
          <div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; margin-top: 4px">
            <button
              v-for="s in SKIN_OPTIONS"
              :key="s.key"
              type="button"
              class="btn btn-sm"
              :class="activeSkin === s.key ? 'btn-peacock' : 'btn-outline'"
              :style="!isSkinUnlocked(s) ? 'opacity: 0.65' : ''"
              @click="selectSkin(s.key)"
            >
              {{ s.label }} <span v-if="!isSkinUnlocked(s)" style="font-size: 0.7rem">({{ s.minRef }} ref)</span>
            </button>
          </div>
          <div style="display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; margin-top: 6px; padding-top: 10px; border-top: 1px dashed var(--border)">
            <span style="font-size: 0.84rem; color: var(--text-secondary); font-weight: 600">Language / भाषा</span>
            <LanguagePicker />
          </div>
        </div>

        <form @submit.prevent="updatePassword" class="surface-card card-pad set-card">
          <h3>Security &amp; Password</h3>
          <div class="field">
            <label for="set-curpw">Current Password</label>
            <input id="set-curpw" v-model="pwForm.currentPassword" type="password" class="input" required autocomplete="current-password" />
          </div>
          <div class="field">
            <label for="set-newpw">New Password</label>
            <input id="set-newpw" v-model="pwForm.newPassword" type="password" class="input" minlength="6" required autocomplete="new-password" />
          </div>
          <button type="submit" class="btn btn-outline" :disabled="savingPw">
            {{ savingPw ? 'Updating...' : 'Update Password' }}
          </button>
          <p style="font-size: 0.78rem; color: var(--text-muted)">
            Updating your password automatically signs out other active devices.
          </p>
        </form>

        <div class="surface-card card-pad set-card">
          <h3>Data Portability &amp; Calendar</h3>
          <div style="display: flex; gap: 8px; flex-wrap: wrap">
            <button type="button" class="btn btn-outline btn-sm" @click="exportFile('csv')">
              <HeritageIcon name="download" :size="14" /> Export CSV
            </button>
            <button type="button" class="btn btn-outline btn-sm" @click="exportFile('json')">
              <HeritageIcon name="download" :size="14" /> Export JSON
            </button>
            <button type="button" class="btn btn-outline btn-sm" @click="exportFullArchive">
              <HeritageIcon name="download" :size="14" /> Full Archive (JSON)
            </button>
            <button type="button" class="btn btn-outline btn-sm" @click="exportCalendar">
              <HeritageIcon name="calendar" :size="14" /> Calendar (.ics)
            </button>
            <button type="button" class="btn btn-peacock btn-sm" :disabled="importing" @click="triggerImport">
              <HeritageIcon name="plus" :size="14" /> {{ importing ? 'Importing...' : 'Import JSON / CSV' }}
            </button>
            <input ref="importInputRef" type="file" accept=".json,.csv,application/json,text/csv" style="display: none" @change="handleImportFile" />
          </div>
          <div v-if="auth.user?.id" class="tg-code-box" style="display: flex; flex-direction: column; gap: 8px">
            <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap">
              <strong>Live README Streak Badge &amp; Showcase</strong>
              <router-link :to="`/u/${auth.user.id}`" class="btn btn-outline btn-sm">Open Public Profile →</router-link>
            </div>
            <code style="word-break: break-all; font-size: 0.76rem">{{ badgeSnippet }}</code>
            <div>
              <button type="button" class="btn btn-ghost btn-sm" @click="copyBadgeSnippet">
                <HeritageIcon name="copy" :size="13" /> Copy Markdown Badge
              </button>
            </div>
          </div>
          <div v-if="auth.isAdmin && app.health" class="health-grid">
            <div><span>Backend</span><strong>{{ app.health.stack?.backend }}</strong></div>
            <div><span>Database</span><strong>{{ app.health.services?.database }}</strong></div>
            <div><span>Redis</span><strong>{{ app.health.services?.redis }}</strong></div>
            <div><span>Celery</span><strong>{{ app.health.services?.celery }}</strong></div>
          </div>
        </div>

        <div class="surface-card card-pad set-card">
          <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap">
            <h3>Telegram Quick-Log</h3>
            <span class="badge" :class="telegram.linked ? 'badge-success' : 'badge-neutral'">
              {{ telegram.linked ? 'Linked' : 'Not Linked' }}
            </span>
          </div>
          <p style="font-size: 0.84rem; color: var(--text-secondary)">
            Log habits with <code>done &lt;habit&gt;</code>, check <code>/today</code>, or save wins with <code>win: &lt;note&gt;</code> straight from Telegram.
          </p>
          <div v-if="telegram.linkCode && !telegram.linked" class="tg-code-box">
            Send to your Sankalp bot: <code>/start {{ telegram.linkCode }}</code>
          </div>
          <div style="display: flex; gap: 8px; flex-wrap: wrap">
            <button
              v-if="!telegram.linked"
              type="button"
              class="btn btn-peacock btn-sm"
              :disabled="telegramBusy"
              @click="generateTelegramCode"
            >
              {{ telegram.linkCode ? 'Regenerate Code' : 'Generate Link Code' }}
            </button>
            <button
              v-else
              type="button"
              class="btn btn-outline btn-sm"
              :disabled="telegramBusy"
              @click="unlinkTelegram"
            >
              Disconnect Telegram
            </button>
          </div>
          <p v-if="!telegram.configured" style="font-size: 0.76rem; color: var(--text-muted)">
            Optional server setup: set <code>TELEGRAM_BOT_TOKEN</code> and <code>TELEGRAM_WEBHOOK_SECRET</code> to activate live replies.
          </p>
        </div>

        <div class="surface-card card-pad set-card">
          <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap">
            <h3>Smart Browser Reminders</h3>
            <span class="badge" :class="pushState.subscribed ? 'badge-success' : 'badge-neutral'">
              {{ pushState.subscribed ? 'Active' : 'Off' }}
            </span>
          </div>
          <p style="font-size: 0.84rem; color: var(--text-secondary)">
            Gentle PWA push nudges near your daily focus window with a 1-tap “Mark Done” button.
          </p>
          <div style="display: flex; gap: 8px; flex-wrap: wrap">
            <button v-if="!pushState.subscribed" type="button" class="btn btn-peacock btn-sm" :disabled="pushBusy" @click="enableBrowserPush">
              Enable Reminders
            </button>
            <button v-else type="button" class="btn btn-outline btn-sm" :disabled="pushBusy" @click="disableBrowserPush">
              Turn Off
            </button>
          </div>
          <p v-if="!pushState.configured" style="font-size: 0.76rem; color: var(--text-muted)">
            Optional server setup: configure <code>VAPID_PUBLIC_KEY</code> &amp; <code>VAPID_PRIVATE_KEY</code> (see <code>docs/LAUNCH_KIT.md</code>).
          </p>
        </div>

        <div class="surface-card card-pad set-card">
          <h3>Live Calendar Feed (<code>webcal://</code>)</h3>
          <p style="font-size: 0.84rem; color: var(--text-secondary)">
            Subscribe once in Google or Apple Calendar so goal deadlines stay automatically in sync.
          </p>
          <div v-if="webcalFullUrl" class="tg-code-box" style="word-break: break-all; font-size: 0.76rem">
            {{ webcalFullUrl }}
          </div>
          <div style="display: flex; gap: 8px; flex-wrap: wrap">
            <button v-if="webcalFullUrl" type="button" class="btn btn-outline btn-sm" @click="copyText(webcalFullUrl, 'webcal URL')">
              Copy Feed URL
            </button>
            <button type="button" class="btn btn-ghost btn-sm" :disabled="rotatingCal" @click="rotateWebcal">
              {{ rotatingCal ? 'Rotating...' : 'Rotate Private Link' }}
            </button>
          </div>
        </div>

        <div class="surface-card card-pad set-card">
          <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap">
            <h3>Sangha Referral Rewards</h3>
            <span class="badge badge-gold">{{ referrals.referredCount || 0 }} joined</span>
          </div>
          <p style="font-size: 0.84rem; color: var(--text-secondary)">
            Invite friends to unlock heritage palettes: <strong>1</strong> Sandalwood · <strong>2</strong> Ladakh Slate · <strong>3</strong> Hampi Sandstone.
          </p>
          <div v-if="referralLink" class="tg-code-box" style="word-break: break-all; font-size: 0.78rem">
            {{ referralLink }}
          </div>
          <button v-if="referralLink" type="button" class="btn btn-peacock btn-sm" @click="copyText(referralLink, 'invite link')">
            Copy Invite Link
          </button>
        </div>

        <div class="surface-card card-pad set-card">
          <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap">
            <h3>Personal Access Tokens (API)</h3>
            <a :href="docsUrl" target="_blank" rel="noopener" class="btn btn-ghost btn-sm">Open API Docs →</a>
          </div>
          <form @submit.prevent="createPat" style="display: flex; gap: 8px; flex-wrap: wrap">
            <input v-model="newTokenLabel" class="input" placeholder="Token label (e.g., Raycast, CLI)" style="flex: 1; min-width: 160px" />
            <button type="submit" class="btn btn-primary btn-sm" :disabled="patBusy || newTokenLabel.trim().length < 2">
              {{ patBusy ? 'Creating...' : 'Create Token' }}
            </button>
          </form>
          <div v-if="revealedToken" class="tg-code-box" style="display: flex; flex-direction: column; gap: 6px">
            <strong style="font-size: 0.78rem">Copy now (shown only once):</strong>
            <code style="word-break: break-all; font-size: 0.75rem">{{ revealedToken }}</code>
            <button type="button" class="btn btn-outline btn-sm" @click="copyText(revealedToken, 'API token')">Copy Token</button>
          </div>
          <div v-if="tokens.length" style="display: flex; flex-direction: column; gap: 6px">
            <div v-for="tk in tokens" :key="tk.id" style="display: flex; justify-content: space-between; align-items: center; gap: 8px; font-size: 0.8rem">
              <span><strong>{{ tk.name || tk.label }}</strong> (<code>{{ tk.prefix || tk.tokenPrefix }}…</code>)</span>
              <button type="button" class="btn btn-ghost btn-sm" :disabled="revokingPatId === tk.id" @click="revokePat(tk.id)">
                {{ revokingPatId === tk.id ? 'Revoking...' : 'Revoke' }}
              </button>
            </div>
          </div>
        </div>

        <div class="surface-card card-pad set-card">
          <h3>Sankalp Dakshina · Zero-Ads Pledge</h3>
          <p style="font-size: 0.84rem; color: var(--text-secondary)">
            Sankalp’s core workspace is <strong>forever free with zero ads and zero guilt</strong>. Optional Supporter checkout (Razorpay/UPI &amp; Stripe) will activate here once merchant keys are configured.
          </p>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.set-grid {
  display: grid;
  grid-template-columns: 1.05fr 0.95fr;
  gap: 18px;
  align-items: start;
}
.set-col {
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.set-card {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.digest-check {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 0.86rem;
  color: var(--text-secondary);
  cursor: pointer;
}
.danger-zone {
  border-color: rgba(155, 44, 44, 0.35);
}
.health-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 10px;
  margin-top: 6px;
}
.health-grid > div {
  background: var(--bg-inset);
  border: 1px solid var(--border);
  border-radius: 9px;
  padding: 9px 12px;
  font-size: 0.8rem;
}
.health-grid span {
  display: block;
  color: var(--text-muted);
  font-size: 0.72rem;
  text-transform: uppercase;
}
@media (max-width: 900px) {
  .set-grid {
    grid-template-columns: 1fr;
  }
}
.tg-code-box {
  padding: 10px 12px;
  border-radius: 10px;
  background: color-mix(in srgb, var(--peacock) 10%, var(--bg-surface-muted));
  border: 1px dashed color-mix(in srgb, var(--gold) 55%, var(--border));
  font-size: 0.86rem;
}
</style>
