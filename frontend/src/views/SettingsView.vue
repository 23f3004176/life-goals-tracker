<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api, { extractError, resolveApiUrl } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useAppStore } from '@/stores/app'
import { useGoalsStore } from '@/stores/goals'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'
import LanguagePicker from '@/components/Common/LanguagePicker.vue'
import ToggleSwitch from '@/components/Common/ToggleSwitch.vue'
import { isSoundEnabled, setSoundEnabled, playChime } from '@/utils/celebrate'
import { areShortcutsEnabled, setShortcutsEnabled } from '@/utils/shortcuts'
import { t } from '@/utils/i18n'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const app = useAppStore()
const goalsStore = useGoalsStore()
const appOrigin = typeof window !== 'undefined' ? window.location.origin : ''

const TABS = [
  {
    key: 'identity',
    sanskrit: 'स्वत्व',
    label: 'Identity & Rhythm',
    hint: 'Who you are & your daily window',
    icon: 'sun'
  },
  {
    key: 'atmosphere',
    sanskrit: 'सौंदर्य',
    label: 'Atmosphere',
    hint: 'Theme, skins, language & sound',
    icon: 'sparkles'
  },
  {
    key: 'reminders',
    sanskrit: 'स्मरण',
    label: 'Reminders',
    hint: 'Digest, push, Telegram & calendar',
    icon: 'bell'
  },
  {
    key: 'sharing',
    sanskrit: 'संघ',
    label: 'Sharing & Sangha',
    hint: 'Public profile, badges & invites',
    icon: 'users'
  },
  {
    key: 'security',
    sanskrit: 'सुरक्षा',
    label: 'Data & Security',
    hint: 'Password, 2FA, exports & API',
    icon: 'shield'
  }
]
const VALID_TABS = new Set(TABS.map((tb) => tb.key))
const initialTab =
  typeof route.query.tab === 'string' && VALID_TABS.has(route.query.tab)
    ? route.query.tab
    : 'identity'
const activeTab = ref(initialTab)
const currentTabMeta = computed(() => TABS.find((tb) => tb.key === activeTab.value) || TABS[0])

function switchTab(key) {
  if (!VALID_TABS.has(key)) return
  activeTab.value = key
  if (route.query.tab !== key) {
    router.replace({ path: '/app/settings', query: { ...route.query, tab: key } }).catch(() => {})
  }
}

watch(
  () => route.query.tab,
  (val) => {
    if (typeof val === 'string' && VALID_TABS.has(val)) {
      activeTab.value = val
    }
  }
)

const badgeUrl = computed(() => resolveApiUrl(`/analytics/badge/${auth.user?.id || 0}.svg`))
const badgeSnippet = computed(() => `![Sankalp Streak](${badgeUrl.value})`)
const badgePreviewError = ref(false)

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

const loadingInitial = ref(true)
const pwForm = ref({ currentPassword: '', newPassword: '' })
const deletePw = ref('')
const dangerExpanded = ref(false)
const saving = ref(false)
const savingDigest = ref(false)
const savingPw = ref(false)
const importing = ref(false)
const exportingKey = ref('')
const deleting = ref(false)
const verifying = ref(false)
const importInputRef = ref(null)
const telegram = ref({ configured: false, linked: false, linkCode: null })
const telegramBusy = ref(false)
const pushState = ref({ configured: false, subscribed: false, vapidPublicKey: null })
const pushBusy = ref(false)
const soundOn = ref(isSoundEnabled())
const highContrast = ref((() => {
  try { return localStorage.getItem('sankalp_high_contrast') === 'true' } catch { return false }
})())
const reducedMotion = ref((() => {
  try { return localStorage.getItem('sankalp_reduced_motion') === 'true' } catch { return false }
})())
const shortcutsOn = ref(areShortcutsEnabled())
const totpSetup = ref(null)
const totpVerifyCode = ref('')
const totpDisableInput = ref('')
const totpBusy = ref(false)

function setHighContrast(val) {
  highContrast.value = Boolean(val)
  if (val) document.documentElement.setAttribute('data-contrast', 'high')
  else document.documentElement.removeAttribute('data-contrast')
  try { localStorage.setItem('sankalp_high_contrast', val ? 'true' : 'false') } catch { /* ignore */ }
  app.toast(val ? 'High-contrast reading mode enabled.' : 'Standard heritage contrast restored.', 'info')
}

function setReducedMotion(val) {
  reducedMotion.value = Boolean(val)
  if (val) document.documentElement.setAttribute('data-motion', 'reduced')
  else document.documentElement.removeAttribute('data-motion')
  try { localStorage.setItem('sankalp_reduced_motion', val ? 'true' : 'false') } catch { /* ignore */ }
  app.toast(val ? 'Reduced motion enabled.' : 'Subtle animations restored.', 'info')
}

function setShortcutsToggle(val) {
  shortcutsOn.value = setShortcutsEnabled(val)
}

function openShortcutsGuide() {
  window.dispatchEvent(new CustomEvent('sankalp:open-shortcuts'))
}

async function startTotpSetup() {
  if (totpBusy.value) return
  totpBusy.value = true
  try {
    const res = await api.post('/auth/2fa/setup')
    totpSetup.value = res.data
    app.toast('Add the Base32 secret to your authenticator app, then verify.', 'info')
  } catch (err) {
    app.toast(extractError(err, 'Could not start 2FA setup.'), 'error')
  } finally {
    totpBusy.value = false
  }
}

async function confirmTotpSetup() {
  if (totpBusy.value || !totpVerifyCode.value.trim()) return
  totpBusy.value = true
  try {
    await api.post('/auth/2fa/verify', { code: totpVerifyCode.value.trim() })
    totpSetup.value = null
    totpVerifyCode.value = ''
    await auth.refreshMe()
    app.toast('Two-factor authentication enabled!', 'success')
  } catch (err) {
    app.toast(extractError(err, 'Invalid 6-digit code.'), 'error')
  } finally {
    totpBusy.value = false
  }
}

async function disableTotp() {
  if (totpBusy.value || !totpDisableInput.value.trim()) return
  totpBusy.value = true
  try {
    const val = totpDisableInput.value.trim()
    const payload = /^\d{6}$/.test(val) ? { code: val } : { password: val }
    await api.post('/auth/2fa/disable', payload)
    totpDisableInput.value = ''
    await auth.refreshMe()
    app.toast('Two-factor authentication disabled.', 'info')
  } catch (err) {
    app.toast(extractError(err, 'Could not disable 2FA.'), 'error')
  } finally {
    totpBusy.value = false
  }
}

const SKIN_OPTIONS = [
  { key: 'royal', label: 'Royal Classic', subtitle: 'Sindoor · Mayura · Gold', minRef: 0, swatches: ['#9b2c2c', '#174e52', '#b68a2d'] },
  { key: 'terracotta', label: 'Jaipur Terracotta', subtitle: 'Warm sandstone & clay', minRef: 0, swatches: ['#b2432a', '#6b3d2e', '#c98632'] },
  { key: 'brass', label: 'Varanasi Brass', subtitle: 'Ghat bronze & deep indigo', minRef: 0, swatches: ['#8b5a14', '#2f4858', '#b88a1e'] },
  { key: 'monsoon', label: 'Kerala Monsoon', subtitle: 'Backwater teal & moss', minRef: 0, swatches: ['#24685e', '#133f4a', '#8d9f48'] },
  { key: 'sandalwood', label: 'Mysore Sandalwood', subtitle: 'Calm chandan warmth', minRef: 1, swatches: ['#9a5b32', '#4e3b2e', '#c69c5b'] },
  { key: 'ladakh', label: 'Ladakh Slate', subtitle: 'High-altitude sky & stone', minRef: 2, swatches: ['#3d5a80', '#1d3557', '#98b4d4'] },
  { key: 'hampi', label: 'Hampi Sandstone', subtitle: 'Ancient granite & amber', minRef: 3, swatches: ['#a64b2a', '#5c3a21', '#d08c46'] }
]

const referrals = ref({ referralCode: '', referredCount: 0, rewards: [], unlockedSkins: ['terracotta', 'brass', 'monsoon'] })
const referralPct = computed(() => Math.min(100, Math.round(((referrals.value.referredCount || 0) / 3) * 100)))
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

const pwStrength = computed(() => {
  const p = pwForm.value.newPassword
  if (!p) return null
  if (p.length < 6) return { label: 'Too short (min 6 chars)', cls: 'weak', pct: 20 }
  const score = [/[A-Z]/.test(p), /[0-9]/.test(p), /[^A-Za-z0-9]/.test(p), p.length >= 10].filter(Boolean).length
  if (score >= 3) return { label: 'Strong password', cls: 'strong', pct: 100 }
  if (score >= 1) return { label: 'Good password', cls: 'good', pct: 65 }
  return { label: 'Fair — add numbers or symbols', cls: 'fair', pct: 40 }
})

function isSkinUnlocked(s) {
  return !s.minRef || (referrals.value.referredCount || 0) >= s.minRef
}

const activeSkin = ref((() => {
  try { return localStorage.getItem('sankalp_skin') || 'royal' } catch { return 'royal' }
})())

function selectSkin(key) {
  const meta = SKIN_OPTIONS.find((s) => s.key === key)
  if (meta && !isSkinUnlocked(meta)) {
    app.toast(`Invite ${meta.minRef} friend${meta.minRef === 1 ? '' : 's'} in Sharing & Sangha to unlock ${meta.label}.`, 'info')
    switchTab('sharing')
    return
  }
  activeSkin.value = key
  if (key === 'royal') document.documentElement.removeAttribute('data-skin')
  else document.documentElement.setAttribute('data-skin', key)
  try { localStorage.setItem('sankalp_skin', key) } catch { /* ignore */ }
  app.toast(`Switched palette to ${meta?.label || key}.`, 'success')
}

function toggleSound() {
  const next = !soundOn.value
  soundOn.value = next
  setSoundEnabled(next)
  if (next) playChime('tick')
  app.toast(next ? 'Gentle chimes enabled.' : 'Sound muted for silent practice.', 'info')
}

function testChime() {
  if (!soundOn.value) {
    soundOn.value = true
    setSoundEnabled(true)
  }
  playChime('milestone')
}

function onSoundChanged(e) {
  if (typeof e?.detail === 'boolean') soundOn.value = e.detail
}

function openAppTour() {
  window.dispatchEvent(new CustomEvent('sankalp:open-tour'))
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
  if (pushBusy.value) return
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
  if (pushBusy.value) return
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
  if (exportingKey.value) return
  exportingKey.value = 'ics'
  try {
    await goalsStore.downloadBlob('/calendar/sankalp.ics', 'sankalp.ics')
    app.toast('Downloaded sankalp.ics — import into Google or Apple Calendar!', 'success')
  } catch (err) {
    app.toast(extractError(err, 'Could not export calendar.'), 'error')
  } finally {
    exportingKey.value = ''
  }
}

async function generateTelegramCode() {
  if (telegramBusy.value) return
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
  if (telegramBusy.value) return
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
  if (saving.value) return
  saving.value = true
  try {
    const loc = (() => {
      try { return localStorage.getItem('sankalp_locale') || 'en' } catch { return 'en' }
    })()
    await auth.updateProfile({ ...profile.value, preferredTheme: app.theme, preferredLocale: loc })
    app.toast('Identity & rhythm saved.', 'success')
  } catch (err) {
    app.toast(extractError(err, 'Could not update profile.'), 'error')
  } finally {
    saving.value = false
  }
}

async function toggleDigestSetting(nextVal) {
  if (savingDigest.value) return
  const prev = Boolean(profile.value.digestEnabled)
  const next = typeof nextVal === 'boolean' ? nextVal : !prev
  profile.value.digestEnabled = next
  savingDigest.value = true
  try {
    await auth.updateProfile({ digestEnabled: next })
    app.toast(next ? 'Daily Sadhana digest turned on.' : 'Daily Sadhana digest paused.', 'success')
  } catch (err) {
    profile.value.digestEnabled = prev
    app.toast(extractError(err, 'Could not update digest preference.'), 'error')
  } finally {
    savingDigest.value = false
  }
}

function onShortcutsChanged(e) {
  if (typeof e?.detail === 'boolean') shortcutsOn.value = e.detail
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
  if (verifying.value) return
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
  if (savingPw.value) return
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
  if (exportingKey.value) return
  exportingKey.value = fmt
  try {
    await goalsStore.downloadBlob(`/goals/export/${fmt}`, `sankalp_goals.${fmt}`)
    app.toast(`Downloaded sankalp_goals.${fmt}`, 'success')
  } catch (err) {
    app.toast(extractError(err, 'Export failed.'), 'error')
  } finally {
    exportingKey.value = ''
  }
}

async function exportFullArchive() {
  if (exportingKey.value) return
  exportingKey.value = 'archive'
  try {
    await goalsStore.downloadBlob('/auth/export-all', 'sankalp_full_archive.json')
    app.toast('Downloaded complete personal archive (JSON).', 'success')
  } catch (err) {
    app.toast(extractError(err, 'Archive export failed.'), 'error')
  } finally {
    exportingKey.value = ''
  }
}

async function copyBadgeSnippet() {
  await copyText(badgeSnippet.value, 'Markdown streak badge')
}

function triggerImport() {
  if (importing.value) return
  importInputRef.value?.click()
}

async function handleImportFile(e) {
  const file = e.target.files?.[0]
  if (!file || importing.value) return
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
  if (deleting.value || !deletePw.value) return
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
  window.addEventListener('sankalp:sound-changed', onSoundChanged)
  window.addEventListener('sankalp:shortcuts-changed', onShortcutsChanged)
  const verifyToken = typeof route.query.verify === 'string' ? route.query.verify : ''
  if (verifyToken) {
    try {
      await api.post('/auth/verify-email/confirm', { token: verifyToken })
      app.toast('Email address verified!', 'success')
    } catch (err) {
      app.toast(extractError(err, 'Verification link invalid or expired.'), 'error')
    } finally {
      router.replace({ path: '/app/settings', query: { tab: 'identity' } }).catch(() => {})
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
  } finally {
    loadingInitial.value = false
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

onUnmounted(() => {
  window.removeEventListener('sankalp:sound-changed', onSoundChanged)
  window.removeEventListener('sankalp:shortcuts-changed', onShortcutsChanged)
})
</script>

<template>
  <div class="settings-sanctuary">
    <div class="page-head">
      <div>
        <h1>{{ t('settings_title') }}</h1>
        <p>{{ t('settings_sub') }}</p>
      </div>
      <button type="button" class="btn btn-outline btn-sm" @click="openAppTour">
        <HeritageIcon name="sparkles" :size="14" /> App Preview Tour
      </button>
    </div>

    <div class="sanctuary-layout">
      <!-- Calm Pancha-Kosha Navigation Rail (Desktop: vertical · Mobile: horizontal scroll strip) -->
      <nav class="sanctuary-rail surface-card" aria-label="Settings sections">
        <p class="rail-whisper sanskrit">यथा चित्तं तथा वाचः</p>
        <p class="rail-whisper-en">“As the mind is ordered, so the path unfolds.”</p>
        <div class="rail-list" role="tablist">
          <button
            v-for="tb in TABS"
            :key="tb.key"
            type="button"
            role="tab"
            :aria-selected="activeTab === tb.key"
            class="rail-item"
            :class="{ active: activeTab === tb.key }"
            @click="switchTab(tb.key)"
          >
            <span class="rail-icon"><HeritageIcon :name="tb.icon" :size="16" /></span>
            <span class="rail-text">
              <span class="rail-top-row">
                <strong>{{ tb.label }}</strong>
                <span class="rail-sk sanskrit">{{ tb.sanskrit }}</span>
              </span>
              <span class="rail-hint">{{ tb.hint }}</span>
            </span>
            <span
              v-if="tb.key === 'identity' && !auth.user?.emailVerified"
              class="rail-pill warn"
              title="Email not yet verified"
            >•</span>
            <span
              v-else-if="tb.key === 'sharing' && (referrals.referredCount || 0) > 0"
              class="rail-pill"
            >{{ referrals.referredCount }}</span>
          </button>
        </div>
      </nav>

      <!-- Focused Single-Section Workspace (Progressive Disclosure) -->
      <div class="sanctuary-body">
        <header class="section-banner">
          <div>
            <span class="section-sk sanskrit">{{ currentTabMeta.sanskrit }}</span>
            <h2>{{ currentTabMeta.label }}</h2>
            <p>{{ currentTabMeta.hint }}</p>
          </div>
          <span v-if="activeTab === 'identity'" class="badge" :class="auth.user?.emailVerified ? 'badge-success' : 'badge-neutral'">
            {{ auth.user?.emailVerified ? 'Email Verified' : 'Unverified Email' }}
          </span>
          <span v-else-if="activeTab === 'reminders'" class="badge" :class="pushState.subscribed || telegram.linked ? 'badge-success' : 'badge-neutral'">
            {{ pushState.subscribed || telegram.linked ? 'Connected' : 'Calm / Quiet' }}
          </span>
          <span v-else-if="activeTab === 'sharing'" class="badge badge-gold">
            {{ referrals.referredCount || 0 }} / 3 Sangha Invites
          </span>
        </header>

        <div v-if="loadingInitial" class="skeleton-stack" role="status" aria-label="Loading settings">
          <div class="skeleton" style="height: 220px; border-radius: 16px"></div>
          <div class="skeleton" style="height: 120px; border-radius: 16px"></div>
        </div>

        <!-- TAB 1: IDENTITY & RHYTHM (Swatva) -->
        <div v-else-if="activeTab === 'identity'" class="tab-stack">
          <form @submit.prevent="saveProfile" class="surface-card card-pad set-card">
            <div class="card-title-row">
              <div>
                <h3>Personal Identity</h3>
                <p class="card-sub">Self-concordant goals start with remembering who you are becoming.</p>
              </div>
            </div>
            <div class="form-grid-2">
              <div class="field">
                <label for="set-name">Full Name</label>
                <input id="set-name" v-model="profile.name" class="input" required minlength="2" />
              </div>
              <div class="field">
                <label for="set-title">Calling / Title</label>
                <input id="set-title" v-model="profile.title" class="input" placeholder="e.g., Engineer & Learner" />
              </div>
            </div>
            <div class="field">
              <label for="set-motto">Guiding Sankalp Motto</label>
              <textarea id="set-motto" v-model="profile.motto" class="textarea" rows="2" placeholder="One calm sentence that steadies you on hard days..."></textarea>
            </div>

            <div class="divider-line"></div>

            <div>
              <h3>Circadian Rhythm &amp; <em>Dinacharya</em></h3>
              <p class="card-sub">Anchoring your key ritual to a consistent daily window reduces decision fatigue.</p>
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

            <div class="action-row">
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

          <div class="surface-card card-pad calm-strip">
            <div>
              <strong>New to Sankalp or want a refresher?</strong>
              <p class="card-sub">Walk through all 6 sanctuaries in a calm 60-second interactive preview.</p>
            </div>
            <button type="button" class="btn btn-peacock btn-sm" @click="openAppTour">
              Replay Tour →
            </button>
          </div>
        </div>

        <!-- TAB 2: ATMOSPHERE (Saundarya) -->
        <div v-else-if="activeTab === 'atmosphere'" class="tab-stack">
          <div class="surface-card card-pad set-card">
            <div>
              <h3>Light &amp; Dark Sanctuary</h3>
              <p class="card-sub">Match screen brightness to your circadian rhythm — parchment by day, darbar indigo by night.</p>
            </div>
            <div class="theme-choice-grid">
              <button
                type="button"
                class="theme-card"
                :class="{ active: app.theme === 'light' }"
                @click="selectTheme('light')"
              >
                <span class="theme-preview light-prev" aria-hidden="true">
                  <HeritageIcon name="sun" :size="18" />
                </span>
                <span class="theme-meta">
                  <strong>Royal Parchment</strong>
                  <span>Warm ivory · Daylight focus</span>
                </span>
              </button>
              <button
                type="button"
                class="theme-card"
                :class="{ active: app.theme === 'dark' }"
                @click="selectTheme('dark')"
              >
                <span class="theme-preview dark-prev" aria-hidden="true">
                  <HeritageIcon name="moon" :size="18" />
                </span>
                <span class="theme-meta">
                  <strong>Night Darbar</strong>
                  <span>Soft deep ink · Evening rest</span>
                </span>
              </button>
            </div>
          </div>

          <div class="surface-card card-pad set-card">
            <div>
              <h3>Heritage Color Palettes</h3>
              <p class="card-sub">Choose accents that evoke stillness. Invite friends to unlock regional palettes.</p>
            </div>
            <div class="skin-grid">
              <button
                v-for="s in SKIN_OPTIONS"
                :key="s.key"
                type="button"
                class="skin-card"
                :class="{ active: activeSkin === s.key, locked: !isSkinUnlocked(s) }"
                @click="selectSkin(s.key)"
              >
                <span class="swatch-row" aria-hidden="true">
                  <span v-for="hex in s.swatches" :key="hex" class="swatch-dot" :style="{ background: hex }"></span>
                </span>
                <span class="skin-info">
                  <strong>{{ s.label }}</strong>
                  <span>{{ isSkinUnlocked(s) ? s.subtitle : `Unlock at ${s.minRef} invite${s.minRef === 1 ? '' : 's'}` }}</span>
                </span>
                <span v-if="activeSkin === s.key" class="skin-check" aria-hidden="true">✓</span>
              </button>
            </div>
          </div>

          <div class="surface-card card-pad set-card">
            <div class="pref-row">
              <div>
                <h3>Language / भाषा</h3>
                <p class="card-sub">Reading in your heart language lowers cognitive load and deepens reflection.</p>
              </div>
              <LanguagePicker />
            </div>
            <div class="divider-line"></div>
            <div class="pref-row">
              <div>
                <h3>Gentle Chimes &amp; Feedback Sound</h3>
                <p class="card-sub">Subtle audio rewards reinforce habit cues without harsh alerts.</p>
              </div>
              <div style="display: flex; gap: 8px; flex-wrap: wrap">
                <button type="button" class="btn btn-ghost btn-sm" @click="testChime">Preview Chime</button>
                <button
                  type="button"
                  class="btn btn-sm"
                  :class="soundOn ? 'btn-peacock' : 'btn-outline'"
                  @click="toggleSound"
                >
                  <HeritageIcon :name="soundOn ? 'volume' : 'volume-x'" :size="14" />
                  {{ soundOn ? 'Sound On' : 'Muted' }}
                </button>
              </div>
            </div>
          </div>

          <div class="surface-card card-pad set-card">
            <div>
              <h3>Calm Accessibility &amp; Keyboard Navigation</h3>
              <p class="card-sub">Fine-tune contrast, motion, and single-key navigation for comfortable daily use.</p>
            </div>
            <ToggleSwitch
              id="set-high-contrast"
              :model-value="highContrast"
              label="High-Contrast Reading Mode"
              description="Crisper ink and stronger borders for sunlight or low-vision readability."
              @update:model-value="setHighContrast"
            />
            <div class="divider-line"></div>
            <ToggleSwitch
              id="set-reduced-motion"
              :model-value="reducedMotion"
              label="Reduced Motion Mode"
              description="Pause shimmer and transition animations for sensory calm."
              @update:model-value="setReducedMotion"
            />
            <div class="divider-line"></div>
            <ToggleSwitch
              id="set-shortcuts-enabled"
              :model-value="shortcutsOn"
              label="Keyboard Shortcuts"
              description="Enable g+d navigation, f for focus timer, t for theme, and ? for guide."
              @update:model-value="setShortcutsToggle"
            />
            <div class="action-row">
              <button type="button" class="btn btn-outline btn-sm" @click="openShortcutsGuide">
                View Shortcuts (?)
              </button>
            </div>
          </div>
        </div>

        <!-- TAB 3: REMINDERS (Smarana) -->
        <div v-else-if="activeTab === 'reminders'" class="tab-stack">
          <div class="surface-card card-pad set-card">
            <ToggleSwitch
              id="set-digest-toggle"
              :model-value="profile.digestEnabled"
              :disabled="savingDigest"
              label="Daily Sadhana Digest"
              description="One calm summary near your focus window — never noisy spam."
              @update:model-value="toggleDigestSetting"
            />
            <div class="divider-line"></div>
            <div class="pref-row">
              <div>
                <div class="inline-title">
                  <h3>Smart Browser Reminders</h3>
                  <span class="badge" :class="pushState.subscribed ? 'badge-success' : 'badge-neutral'">
                    {{ pushState.subscribed ? 'Active' : 'Off' }}
                  </span>
                </div>
                <p class="card-sub">Gentle PWA push nudges with a 1-tap “Mark Done” action.</p>
                <p v-if="!pushState.configured" class="micro-note">
                  Optional server setup: configure <code>VAPID_PUBLIC_KEY</code> &amp; <code>VAPID_PRIVATE_KEY</code> (see <code>docs/LAUNCH_KIT.md</code>).
                </p>
              </div>
              <button
                v-if="!pushState.subscribed"
                type="button"
                class="btn btn-peacock btn-sm"
                :disabled="pushBusy"
                @click="enableBrowserPush"
              >
                {{ pushBusy ? 'Enabling...' : 'Enable Reminders' }}
              </button>
              <button
                v-else
                type="button"
                class="btn btn-outline btn-sm"
                :disabled="pushBusy"
                @click="disableBrowserPush"
              >
                {{ pushBusy ? 'Turning off...' : 'Turn Off' }}
              </button>
            </div>
          </div>

          <div class="surface-card card-pad set-card">
            <div class="card-title-row">
              <div>
                <h3>Telegram Quick-Log</h3>
                <p class="card-sub">Reply <code>done &lt;habit&gt;</code>, <code>/today</code>, or <code>win: &lt;note&gt;</code> straight from Telegram.</p>
              </div>
              <span class="badge" :class="telegram.linked ? 'badge-success' : 'badge-neutral'">
                {{ telegram.linked ? 'Linked' : 'Not Linked' }}
              </span>
            </div>
            <div v-if="telegram.linkCode && !telegram.linked" class="tg-code-box">
              Send to your Sankalp bot: <code>/start {{ telegram.linkCode }}</code>
            </div>
            <div class="action-row">
              <button
                v-if="!telegram.linked"
                type="button"
                class="btn btn-peacock btn-sm"
                :disabled="telegramBusy"
                @click="generateTelegramCode"
              >
                {{ telegramBusy ? 'Working...' : telegram.linkCode ? 'Regenerate Code' : 'Generate Link Code' }}
              </button>
              <button
                v-else
                type="button"
                class="btn btn-outline btn-sm"
                :disabled="telegramBusy"
                @click="unlinkTelegram"
              >
                {{ telegramBusy ? 'Disconnecting...' : 'Disconnect Telegram' }}
              </button>
            </div>
            <p v-if="!telegram.configured" class="micro-note">
              Optional server setup: set <code>TELEGRAM_BOT_TOKEN</code> and <code>TELEGRAM_WEBHOOK_SECRET</code> to activate live replies.
            </p>
          </div>

          <div class="surface-card card-pad set-card">
            <div>
              <h3>Calendar Sync (<code>webcal://</code> &amp; <code>.ics</code>)</h3>
              <p class="card-sub">Keep goal deadlines visible alongside your daily meetings in Google or Apple Calendar.</p>
            </div>
            <div v-if="webcalFullUrl" class="tg-code-box mono-box">
              {{ webcalFullUrl }}
            </div>
            <div class="action-row">
              <button v-if="webcalFullUrl" type="button" class="btn btn-peacock btn-sm" @click="copyText(webcalFullUrl, 'webcal URL')">
                Copy Live Feed URL
              </button>
              <button type="button" class="btn btn-outline btn-sm" :disabled="Boolean(exportingKey)" @click="exportCalendar">
                <HeritageIcon name="calendar" :size="14" /> {{ exportingKey === 'ics' ? 'Downloading...' : 'Download .ics Snapshot' }}
              </button>
              <button type="button" class="btn btn-ghost btn-sm" :disabled="rotatingCal" @click="rotateWebcal">
                {{ rotatingCal ? 'Rotating...' : 'Rotate Private Link' }}
              </button>
            </div>
          </div>
        </div>

        <!-- TAB 4: SHARING & SANGHA (Sangha) -->
        <div v-else-if="activeTab === 'sharing'" class="tab-stack">
          <div class="surface-card card-pad set-card">
            <div class="card-title-row">
              <div>
                <h3>Public Profile &amp; Live Streak Badge</h3>
                <p class="card-sub">Share gentle accountability on GitHub READMEs, portfolios, or blogs — journals always stay private.</p>
              </div>
              <router-link v-if="auth.user?.id" :to="`/u/${auth.user.id}`" class="btn btn-outline btn-sm">
                Open Public Profile →
              </router-link>
            </div>
            <div v-if="auth.user?.id && !badgePreviewError" class="badge-preview-box">
              <img :src="badgeUrl" alt="Live Sankalp streak badge preview" @error="badgePreviewError = true" />
            </div>
            <div class="tg-code-box mono-box">
              {{ badgeSnippet }}
            </div>
            <div class="action-row">
              <button type="button" class="btn btn-peacock btn-sm" @click="copyBadgeSnippet">
                <HeritageIcon name="copy" :size="13" /> Copy Markdown Badge
              </button>
            </div>
          </div>

          <div class="surface-card card-pad set-card">
            <div class="card-title-row">
              <div>
                <h3>Sangha Referral Rewards</h3>
                <p class="card-sub">Growing a quiet circle unlocks heritage palettes: <strong>1</strong> Sandalwood · <strong>2</strong> Ladakh Slate · <strong>3</strong> Hampi Sandstone.</p>
              </div>
              <span class="badge badge-gold">{{ referrals.referredCount || 0 }} / 3 joined</span>
            </div>
            <div class="progress-track" style="height: 8px">
              <div class="progress-fill" :style="{ width: referralPct + '%' }"></div>
            </div>
            <div class="milestone-chips">
              <span class="badge" :class="(referrals.referredCount || 0) >= 1 ? 'badge-success' : 'badge-neutral'">1 · Sandalwood</span>
              <span class="badge" :class="(referrals.referredCount || 0) >= 2 ? 'badge-success' : 'badge-neutral'">2 · Ladakh Slate</span>
              <span class="badge" :class="(referrals.referredCount || 0) >= 3 ? 'badge-success' : 'badge-neutral'">3 · Hampi Sandstone</span>
            </div>
            <div v-if="referralLink" class="tg-code-box mono-box">
              {{ referralLink }}
            </div>
            <div class="action-row">
              <button v-if="referralLink" type="button" class="btn btn-peacock btn-sm" @click="copyText(referralLink, 'invite link')">
                <HeritageIcon name="copy" :size="13" /> Copy Invite Link
              </button>
            </div>
          </div>

          <div class="surface-card card-pad set-card pledge-card">
            <h3>Sankalp Dakshina · Zero-Ads Pledge</h3>
            <p class="card-sub">
              Your attention is sacred. Sankalp’s core sanctuary is <strong>forever free with zero ads, zero trackers, and zero guilt</strong>. Explore optional Supporter plans, Vidyarthi scholarships, and Gurukul cohorts below.
            </p>
            <div class="action-row">
              <router-link to="/pricing" class="btn btn-primary btn-sm">View Plans &amp; Scholarships →</router-link>
              <router-link to="/app/gurukul" class="btn btn-outline btn-sm">Open Gurukul &amp; Orgs</router-link>
            </div>
          </div>
        </div>

        <!-- TAB 5: DATA & SECURITY (Suraksha) -->
        <div v-else-if="activeTab === 'security'" class="tab-stack">
          <div class="surface-card card-pad set-card">
            <div class="card-title-row">
              <div>
                <h3>Two-Factor Authentication (TOTP)</h3>
                <p class="card-sub">Protect your account with Google Authenticator, Authy, or 1Password (RFC 6238).</p>
              </div>
              <span class="badge" :class="auth.user?.totpEnabled ? 'badge-success' : 'badge-neutral'">
                {{ auth.user?.totpEnabled ? 'Enabled' : 'Off' }}
              </span>
            </div>

            <template v-if="!auth.user?.totpEnabled">
              <div v-if="!totpSetup" class="action-row">
                <button type="button" class="btn btn-peacock btn-sm" :disabled="totpBusy" @click="startTotpSetup">
                  {{ totpBusy ? 'Generating…' : 'Set Up Authenticator 2FA' }}
                </button>
              </div>
              <div v-else style="display: flex; flex-direction: column; gap: 10px">
                <p class="card-sub">Add this manual Base32 secret to your authenticator app:</p>
                <div class="tg-code-box mono-box">{{ totpSetup.secret }}</div>
                <div class="inline-form">
                  <input v-model="totpVerifyCode" type="text" inputmode="numeric" maxlength="6" class="input" placeholder="6-digit code" style="max-width: 160px" />
                  <button type="button" class="btn btn-primary btn-sm" :disabled="totpBusy || totpVerifyCode.length < 6" @click="confirmTotpSetup">
                    Verify &amp; Enable
                  </button>
                  <button type="button" class="btn btn-ghost btn-sm" @click="totpSetup = null">Cancel</button>
                </div>
              </div>
            </template>
            <div v-else class="inline-form">
              <input v-model="totpDisableInput" type="password" class="input" placeholder="Current password or 6-digit code" style="flex: 1; min-width: 200px" />
              <button type="button" class="btn btn-outline btn-sm" :disabled="totpBusy || !totpDisableInput.trim()" @click="disableTotp">
                Disable 2FA
              </button>
            </div>
          </div>

          <form @submit.prevent="updatePassword" class="surface-card card-pad set-card">
            <div>
              <h3>Password &amp; Active Devices</h3>
              <p class="card-sub">Updating your password automatically signs out all other active devices.</p>
            </div>
            <div class="form-grid-2">
              <div class="field">
                <label for="set-curpw">Current Password</label>
                <input id="set-curpw" v-model="pwForm.currentPassword" type="password" class="input" required autocomplete="current-password" />
              </div>
              <div class="field">
                <label for="set-newpw">New Password</label>
                <input id="set-newpw" v-model="pwForm.newPassword" type="password" class="input" minlength="6" required autocomplete="new-password" />
              </div>
            </div>
            <div v-if="pwStrength" class="pw-meter">
              <div class="progress-track" style="height: 5px">
                <div class="progress-fill" :class="pwStrength.cls" :style="{ width: pwStrength.pct + '%' }"></div>
              </div>
              <span class="micro-note">{{ pwStrength.label }}</span>
            </div>
            <div class="action-row">
              <button type="submit" class="btn btn-primary btn-sm" :disabled="savingPw">
                {{ savingPw ? 'Updating...' : 'Update Password' }}
              </button>
            </div>
          </form>

          <div class="surface-card card-pad set-card">
            <div>
              <h3>Data Sovereignty &amp; Backups</h3>
              <p class="card-sub">Your reflections and goals belong completely to you — export or import anytime.</p>
            </div>
            <div class="action-row">
              <button type="button" class="btn btn-outline btn-sm" :disabled="Boolean(exportingKey)" @click="exportFile('csv')">
                <HeritageIcon name="download" :size="14" /> {{ exportingKey === 'csv' ? 'Exporting...' : 'Goals CSV' }}
              </button>
              <button type="button" class="btn btn-outline btn-sm" :disabled="Boolean(exportingKey)" @click="exportFile('json')">
                <HeritageIcon name="download" :size="14" /> {{ exportingKey === 'json' ? 'Exporting...' : 'Goals JSON' }}
              </button>
              <button type="button" class="btn btn-outline btn-sm" :disabled="Boolean(exportingKey)" @click="exportFullArchive">
                <HeritageIcon name="download" :size="14" /> {{ exportingKey === 'archive' ? 'Exporting...' : 'Full GDPR Archive' }}
              </button>
              <button type="button" class="btn btn-peacock btn-sm" :disabled="importing" @click="triggerImport">
                <HeritageIcon name="plus" :size="14" /> {{ importing ? 'Importing...' : 'Import JSON / CSV' }}
              </button>
              <input ref="importInputRef" type="file" accept=".json,.csv,application/json,text/csv" style="display: none" @change="handleImportFile" />
            </div>
          </div>

          <div class="surface-card card-pad set-card">
            <div class="card-title-row">
              <div>
                <h3>Personal Access Tokens (API)</h3>
                <p class="card-sub">Connect scripts, Raycast, VS Code, or Obsidian using revocable <code>skp_...</code> tokens.</p>
              </div>
              <a :href="docsUrl" target="_blank" rel="noopener noreferrer" class="btn btn-ghost btn-sm">Open API Docs →</a>
            </div>
            <form @submit.prevent="createPat" class="inline-form">
              <input v-model="newTokenLabel" class="input" placeholder="Token label (e.g., Raycast, CLI)" style="flex: 1; min-width: 160px" />
              <button type="submit" class="btn btn-primary btn-sm" :disabled="patBusy || newTokenLabel.trim().length < 2">
                {{ patBusy ? 'Creating...' : 'Create Token' }}
              </button>
            </form>
            <div v-if="revealedToken" class="tg-code-box" style="display: flex; flex-direction: column; gap: 6px">
              <strong style="font-size: 0.78rem">Copy now (shown only once):</strong>
              <code class="mono-box">{{ revealedToken }}</code>
              <div>
                <button type="button" class="btn btn-outline btn-sm" @click="copyText(revealedToken, 'API token')">Copy Token</button>
              </div>
            </div>
            <div v-if="tokens.length" class="token-list">
              <div v-for="tk in tokens" :key="tk.id" class="token-row">
                <span><strong>{{ tk.name || tk.label }}</strong> · <code>{{ tk.prefix || tk.tokenPrefix }}…</code></span>
                <button type="button" class="btn btn-ghost btn-sm" :disabled="revokingPatId === tk.id" @click="revokePat(tk.id)">
                  {{ revokingPatId === tk.id ? 'Revoking...' : 'Revoke' }}
                </button>
              </div>
            </div>
          </div>

          <div v-if="auth.isAdmin && app.health" class="surface-card card-pad set-card">
            <h3>Admin System Telemetry</h3>
            <div class="health-grid">
              <div><span>Backend</span><strong>{{ app.health.stack?.backend }}</strong></div>
              <div><span>Database</span><strong>{{ app.health.services?.database }}</strong></div>
              <div><span>Redis</span><strong>{{ app.health.services?.redis }}</strong></div>
              <div><span>Celery</span><strong>{{ app.health.services?.celery }}</strong></div>
            </div>
          </div>

          <!-- Intentionally separated & collapsed Danger Zone for psychological safety -->
          <div class="surface-card card-pad danger-zone">
            <button
              type="button"
              class="danger-toggle"
              :aria-expanded="dangerExpanded"
              @click="dangerExpanded = !dangerExpanded"
            >
              <span>
                <strong style="color: var(--danger)">Delete Account</strong>
                <span class="card-sub" style="display: block">Permanently erase all personal data (irreversible)</span>
              </span>
              <span class="badge badge-neutral">{{ dangerExpanded ? 'Hide' : 'Show Options' }}</span>
            </button>
            <form v-if="dangerExpanded" @submit.prevent="handleDeleteAccount" class="danger-form">
              <p class="card-sub">
                We recommend downloading your Full GDPR Archive first. Enter your current password to confirm permanent deletion.
              </p>
              <div class="inline-form">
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
                  {{ deleting ? 'Deleting...' : 'Permanently Delete' }}
                </button>
              </div>
            </form>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.settings-sanctuary {
  min-width: 0;
}
.sanctuary-layout {
  display: grid;
  grid-template-columns: 270px minmax(0, 1fr);
  gap: 20px;
  align-items: start;
}
.sanctuary-rail {
  padding: 16px 12px;
  position: sticky;
  top: 78px;
}
.rail-whisper {
  font-size: 0.92rem;
  color: var(--sindoor);
  font-weight: 600;
  padding: 0 8px;
}
.rail-whisper-en {
  font-size: 0.74rem;
  color: var(--text-muted);
  font-style: italic;
  padding: 2px 8px 12px;
  border-bottom: 1px dashed var(--border);
  margin-bottom: 10px;
}
.rail-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.rail-item {
  width: 100%;
  text-align: left;
  border: 1px solid transparent;
  background: transparent;
  border-radius: 12px;
  padding: 10px;
  display: flex;
  align-items: center;
  gap: 10px;
  cursor: pointer;
  transition: background-color 0.16s ease, border-color 0.16s ease;
}
.rail-item:hover {
  background: var(--bg-inset);
}
.rail-item.active {
  background: color-mix(in srgb, var(--gold) 16%, var(--bg-surface));
  border-color: color-mix(in srgb, var(--gold) 50%, var(--border));
}
.rail-icon {
  width: 32px;
  height: 32px;
  border-radius: 9px;
  flex-shrink: 0;
  display: grid;
  place-items: center;
  background: var(--bg-inset);
  color: var(--text-secondary);
}
.rail-item.active .rail-icon {
  background: var(--sindoor);
  color: #fff8ee;
}
.rail-text {
  min-width: 0;
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 1px;
}
.rail-top-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 6px;
}
.rail-top-row strong {
  font-size: 0.86rem;
  color: var(--text-primary);
  white-space: nowrap;
}
.rail-sk {
  font-size: 0.72rem;
  color: var(--sindoor);
  opacity: 0.85;
}
.rail-hint {
  font-size: 0.72rem;
  color: var(--text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.rail-pill {
  min-width: 18px;
  height: 18px;
  padding: 0 5px;
  border-radius: 99px;
  background: var(--gold);
  color: #fff;
  font-size: 0.68rem;
  font-weight: 700;
  display: grid;
  place-items: center;
}
.rail-pill.warn {
  min-width: 9px;
  width: 9px;
  height: 9px;
  padding: 0;
  background: var(--saffron);
  font-size: 0;
}

.sanctuary-body {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.section-banner {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 12px;
  flex-wrap: wrap;
  padding: 2px 2px 10px;
  border-bottom: 1px solid var(--border);
}
.section-sk {
  font-size: 0.82rem;
  color: var(--sindoor);
  font-weight: 600;
  display: block;
}
.section-banner h2 {
  font-size: 1.38rem;
  margin-top: 1px;
}
.section-banner p {
  font-size: 0.84rem;
  color: var(--text-secondary);
}
.tab-stack,
.skeleton-stack {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.set-card {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.card-sub {
  font-size: 0.82rem;
  color: var(--text-secondary);
  margin-top: 2px;
}
.micro-note {
  font-size: 0.75rem;
  color: var(--text-muted);
  margin-top: 4px;
}
.card-title-row,
.pref-row,
.calm-strip {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}
.inline-title {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.action-row,
.inline-form,
.milestone-chips {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  align-items: center;
}
.divider-line {
  height: 1px;
  background: var(--border);
  margin: 2px 0;
}

.theme-choice-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}
.theme-card {
  border: 1.5px solid var(--border);
  background: var(--bg-inset);
  border-radius: 14px;
  padding: 12px;
  display: flex;
  align-items: center;
  gap: 12px;
  text-align: left;
  cursor: pointer;
  transition: border-color 0.16s ease, transform 0.16s ease;
}
.theme-card:hover {
  border-color: var(--gold);
}
.theme-card.active {
  border-color: var(--sindoor);
  background: color-mix(in srgb, var(--gold) 12%, var(--bg-surface));
}
.theme-preview {
  width: 44px;
  height: 44px;
  border-radius: 12px;
  display: grid;
  place-items: center;
  flex-shrink: 0;
}
.light-prev {
  background: #faf4e8;
  color: #9b2c2c;
  border: 1px solid #e0cfaf;
}
.dark-prev {
  background: #143b40;
  color: #f0ca72;
  border: 1px solid #265960;
}
.theme-meta {
  display: flex;
  flex-direction: column;
  gap: 1px;
  min-width: 0;
}
.theme-meta strong {
  font-size: 0.9rem;
}
.theme-meta span {
  font-size: 0.76rem;
  color: var(--text-muted);
}

.skin-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(215px, 1fr));
  gap: 10px;
}
.skin-card {
  border: 1.5px solid var(--border);
  background: var(--bg-inset);
  border-radius: 12px;
  padding: 10px 12px;
  display: flex;
  align-items: center;
  gap: 10px;
  text-align: left;
  cursor: pointer;
  transition: border-color 0.16s ease;
}
.skin-card:hover {
  border-color: var(--gold);
}
.skin-card.active {
  border-color: var(--sindoor);
  background: color-mix(in srgb, var(--gold) 12%, var(--bg-surface));
}
.skin-card.locked {
  opacity: 0.7;
}
.swatch-row {
  display: inline-flex;
  gap: 3px;
  flex-shrink: 0;
}
.swatch-dot {
  width: 12px;
  height: 22px;
  border-radius: 4px;
}
.skin-info {
  min-width: 0;
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 1px;
}
.skin-info strong {
  font-size: 0.84rem;
}
.skin-info span {
  font-size: 0.72rem;
  color: var(--text-muted);
}
.skin-check {
  color: var(--sindoor);
  font-weight: 800;
  font-size: 0.9rem;
}

.badge-preview-box {
  padding: 12px;
  border-radius: 12px;
  background: var(--bg-inset);
  border: 1px solid var(--border);
  overflow-x: auto;
}
.badge-preview-box img {
  display: block;
  max-width: 100%;
  height: auto;
}
.pledge-card {
  background: linear-gradient(135deg, color-mix(in srgb, var(--gold) 10%, var(--bg-surface)), var(--bg-surface));
  border-color: color-mix(in srgb, var(--gold) 45%, var(--border));
}
.tg-code-box {
  padding: 10px 12px;
  border-radius: 10px;
  background: color-mix(in srgb, var(--peacock) 8%, var(--bg-inset));
  border: 1px dashed color-mix(in srgb, var(--gold) 55%, var(--border));
  font-size: 0.82rem;
}
.mono-box {
  font-family: ui-monospace, SFMono-Regular, monospace;
  font-size: 0.76rem;
  word-break: break-all;
}
.token-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.token-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  font-size: 0.82rem;
  padding: 8px 10px;
  border-radius: 10px;
  background: var(--bg-inset);
}
.pw-meter {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.pw-meter .progress-fill.strong {
  background: var(--tulsi);
}
.pw-meter .progress-fill.good {
  background: var(--gold);
}
.pw-meter .progress-fill.weak,
.pw-meter .progress-fill.fair {
  background: var(--sindoor);
}
.health-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
  gap: 10px;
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
  font-size: 0.7rem;
  text-transform: uppercase;
}
.danger-zone {
  border-color: rgba(155, 44, 44, 0.25);
  background: color-mix(in srgb, var(--danger) 3%, var(--bg-surface));
}
.danger-toggle {
  width: 100%;
  border: 0;
  background: transparent;
  padding: 0;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  text-align: left;
  cursor: pointer;
}
.danger-form {
  margin-top: 14px;
  padding-top: 14px;
  border-top: 1px dashed rgba(155, 44, 44, 0.28);
  display: flex;
  flex-direction: column;
  gap: 10px;
}

@media (max-width: 900px) {
  .sanctuary-layout {
    grid-template-columns: minmax(0, 1fr);
    gap: 14px;
  }
  .sanctuary-rail {
    position: static;
    padding: 10px;
  }
  .rail-whisper,
  .rail-whisper-en,
  .rail-sk,
  .rail-hint {
    display: none;
  }
  .rail-list {
    flex-direction: row;
    overflow-x: auto;
    gap: 6px;
    padding-bottom: 2px;
  }
  .rail-item {
    width: auto;
    flex-shrink: 0;
    padding: 8px 12px;
  }
  .theme-choice-grid {
    grid-template-columns: 1fr;
  }
}
</style>
