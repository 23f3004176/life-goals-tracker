<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useAppStore } from '@/stores/app'
import BrandCrest from '@/components/Common/BrandCrest.vue'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'
import CommandPalette from '@/components/Common/CommandPalette.vue'
import FocusTimerModal from '@/components/Common/FocusTimerModal.vue'
import LanguagePicker from '@/components/Common/LanguagePicker.vue'
import AppTourModal from '@/components/Common/AppTourModal.vue'
import ShortcutsModal from '@/components/Common/ShortcutsModal.vue'
import { isSoundEnabled, setSoundEnabled } from '@/utils/celebrate'
import { createShortcutHandler, areShortcutsEnabled, isEditableTarget } from '@/utils/shortcuts'
import { track } from '@/utils/telemetry'
import { t } from '@/utils/i18n'

const SIDEBAR_STORAGE_KEY = 'sankalp_sidebar_collapsed'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const app = useAppStore()

const showNotifs = ref(false)
const showUtils = ref(false)
const cmdOpen = ref(false)
const focusOpen = ref(false)
const tourOpen = ref(false)
const shortcutsOpen = ref(false)
const focusState = ref({ running: false, formatted: '25:00', completed: false })
const soundOn = ref(isSoundEnabled())
const notifAnchorRef = ref(null)
const utilsAnchorRef = ref(null)
const sidebarCollapsed = ref(false)
try {
  sidebarCollapsed.value = localStorage.getItem(SIDEBAR_STORAGE_KEY) === 'true'
} catch {
  sidebarCollapsed.value = false
}

// Smooth in-workspace tab transition veil ("turning a manuscript page")
const ROUTE_WHISPERS = {
  dashboard: { label: 'Samiksha', whisper: 'Quiet awareness of today’s steady path.' },
  goals: { label: 'Sankalp Patra', whisper: 'Clarity of intention precedes effortless action.' },
  sadhana: { label: 'Daily Sadhana', whisper: 'Small faithful rituals compound into mastery.' },
  journal: { label: 'Swadhyaya', whisper: 'An honest evening line turns experience into wisdom.' },
  rooms: { label: 'Dhyana Sabha', whisper: 'Shared silence steadies a wandering mind.' },
  challenges: { label: 'Vrata & Sangha', whisper: 'Walk gently beside those who honor the vow.' },
  gurukul: { label: 'Gurukul', whisper: 'Steady guidance illuminates the steep climb.' },
  templates: { label: 'Blueprints', whisper: 'Borrow timeless structure, shape it to your dharma.' },
  analytics: { label: 'Drishti', whisper: 'See patterns clearly without harsh judgment.' },
  settings: { label: 'Settings', whisper: 'As the space is ordered, the mind rests at ease.' },
  admin: { label: 'Sabha Console', whisper: 'Tend the courtyard with calm stewardship.' }
}
const isNavigating = ref(false)
const navDestLabel = ref('')
const navDestWhisper = ref('')
let navStartedAt = 0
let navHideTimer = null
let removeNavBefore = null
let removeNavAfter = null
let removeNavError = null
const prefetchedPaths = new Set()

function prefetchRoute(path) {
  if (!path || prefetchedPaths.has(path)) return
  prefetchedPaths.add(path)
  try {
    const resolved = router.resolve(path)
    resolved.matched.forEach((record) => {
      const comp = record.components?.default
      if (typeof comp === 'function') {
        comp().catch(() => { prefetchedPaths.delete(path) })
      }
    })
  } catch {
    prefetchedPaths.delete(path)
  }
}

const activeRouteTitle = computed(() => {
  const key = typeof route.name === 'string' ? route.name : ''
  if (ROUTE_WHISPERS[key]) return ROUTE_WHISPERS[key].label
  return route.meta?.title?.split('—')[0]?.trim() || 'Workspace'
})

function toggleSidebar() {
  sidebarCollapsed.value = !sidebarCollapsed.value
  try {
    localStorage.setItem(SIDEBAR_STORAGE_KEY, sidebarCollapsed.value ? 'true' : 'false')
  } catch {
    // ignore storage errors
  }
}

function onOpenTour() {
  app.sidebarOpen = false
  showUtils.value = false
  tourOpen.value = true
}

function onOpenShortcuts() {
  app.sidebarOpen = false
  showUtils.value = false
  shortcutsOpen.value = true
}

function markTourSeen() {
  try {
    localStorage.removeItem('sankalp_show_tour_once')
    if (auth.user?.id) localStorage.setItem(`sankalp_tour_seen_v1:${auth.user.id}`, '1')
  } catch {
    // ignore storage errors
  }
  track('tour_completed')
}

const navItems = computed(() => {
  const items = [
    { to: '/app/dashboard', label: t('nav_dashboard'), sub: 'Dashboard', icon: 'home' },
    { to: '/app/goals', label: t('nav_goals'), sub: 'My Goals', icon: 'target' },
    { to: '/app/sadhana', label: t('nav_sadhana'), sub: 'Habits', icon: 'flame' },
    { to: '/app/journal', label: t('nav_journal'), sub: 'Journal', icon: 'book' },
    { to: '/app/rooms', label: t('nav_rooms'), sub: 'Co-Focus', icon: 'clock' },
    { to: '/app/challenges', label: t('nav_challenges'), sub: 'Challenges', icon: 'users' },
    { to: '/app/gurukul', label: 'Gurukul', sub: 'Cohorts & Orgs', icon: 'sparkles' },
    { to: '/app/templates', label: t('nav_templates'), sub: 'Templates', icon: 'scroll' },
    { to: '/app/analytics', label: t('nav_analytics'), sub: 'Insights', icon: 'chart' },
    { to: '/app/settings', label: t('nav_settings'), sub: 'Profile', icon: 'settings' }
  ]
  if (auth.isAdmin) {
    items.unshift({ to: '/app/admin', label: 'Sabha Console', sub: 'Admin', icon: 'shield' })
  }
  return items
})

const initials = computed(() => {
  const name = auth.user?.name || 'A'
  return name
    .split(' ')
    .filter(Boolean)
    .map((p) => p[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()
})

const serviceLabel = computed(() => {
  if (!auth.isAdmin) {
    return app.health?.status === 'ok' ? t('synced_private') : t('working_offline')
  }
  const s = app.health?.services
  if (!s) return 'API Connected'
  if (s.redis === 'connected') return 'Redis + Celery Live'
  return 'Flask API Live'
})

async function handleLogout() {
  await auth.signOut()
  app.toast('Signed out gracefully. Shubh Din!', 'info')
  router.push('/login')
}

async function openNotifs() {
  showUtils.value = false
  showNotifs.value = !showNotifs.value
  if (showNotifs.value) {
    await app.fetchNotifications()
  }
}

function toggleUtils() {
  showNotifs.value = false
  showUtils.value = !showUtils.value
}

async function markAllRead() {
  try {
    await app.markAllNotificationsRead()
    app.toast('All notifications marked read.', 'success')
  } catch {
    app.toast('Could not mark notifications read.', 'error')
  }
}

function handleDocumentClick(e) {
  if (showNotifs.value && notifAnchorRef.value && !notifAnchorRef.value.contains(e.target)) {
    showNotifs.value = false
  }
  if (showUtils.value && utilsAnchorRef.value && !utilsAnchorRef.value.contains(e.target)) {
    showUtils.value = false
  }
}

function toggleSound() {
  soundOn.value = setSoundEnabled(!soundOn.value)
  app.toast(soundOn.value ? 'Celebration chimes enabled.' : 'Celebration chimes muted.', 'info')
}

function onOpenFocus() {
  focusOpen.value = true
  showNotifs.value = false
  cmdOpen.value = false
}

function onSoundChanged(e) {
  soundOn.value = Boolean(e?.detail)
}

const shortcutHandler = createShortcutHandler({
  router,
  onToggleHelp: () => { shortcutsOpen.value = !shortcutsOpen.value },
  onToggleFocus: () => { focusOpen.value = !focusOpen.value },
  onToggleTheme: () => { app.toggleTheme() },
  onToggleSound: () => { toggleSound() },
  onToggleSidebar: () => { toggleSidebar() },
  onOpenTour: () => { tourOpen.value = true },
  onShortcutUsed: (combo) => { track('shortcut_used', { combo }) }
})

function handleKeydown(e) {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
    e.preventDefault()
    cmdOpen.value = !cmdOpen.value
    showNotifs.value = false
    return
  }
  if (
    (e.metaKey || e.ctrlKey) &&
    !e.altKey &&
    !e.shiftKey &&
    e.key.toLowerCase() === 'b' &&
    areShortcutsEnabled() &&
    !isEditableTarget(e.target)
  ) {
    e.preventDefault()
    toggleSidebar()
    track('shortcut_used', { combo: 'Ctrl+B' })
    return
  }
  if (e.key === 'Escape') {
    showNotifs.value = false
    showUtils.value = false
    cmdOpen.value = false
    focusOpen.value = false
    shortcutsOpen.value = false
    tourOpen.value = false
    app.sidebarOpen = false
    return
  }
  shortcutHandler(e)
}

onMounted(() => {
  try {
    const savedSkin = localStorage.getItem('sankalp_skin')
    if (savedSkin && savedSkin !== 'royal') document.documentElement.setAttribute('data-skin', savedSkin)
  } catch {
    // ignore
  }
  app.fetchNotifications()
  app.fetchHealth()
  try {
    if (localStorage.getItem('sankalp_show_tour_once') === '1') {
      tourOpen.value = true
    }
  } catch {
    // ignore
  }
  removeNavBefore = router.beforeEach((to, from) => {
    if (to.path === from.path) return
    if (!to.path.startsWith('/app')) return
    showNotifs.value = false
    showUtils.value = false
    clearTimeout(navHideTimer)
    const meta = ROUTE_WHISPERS[typeof to.name === 'string' ? to.name : '']
    navDestLabel.value = meta?.label || to.meta?.title?.split('—')[0]?.trim() || 'sanctuary'
    navDestWhisper.value = meta?.whisper || 'Stepping gently into the next view.'
    navStartedAt = Date.now()
    isNavigating.value = true
  })
  const settleNav = () => {
    clearTimeout(navHideTimer)
    const elapsed = Date.now() - navStartedAt
    const wait = Math.max(0, 240 - elapsed)
    navHideTimer = setTimeout(() => {
      isNavigating.value = false
    }, wait)
  }
  removeNavAfter = router.afterEach(settleNav)
  removeNavError = router.onError(settleNav)
  document.addEventListener('click', handleDocumentClick)
  window.addEventListener('keydown', handleKeydown)
  window.addEventListener('sankalp:open-focus', onOpenFocus)
  window.addEventListener('sankalp:open-tour', onOpenTour)
  window.addEventListener('sankalp:open-shortcuts', onOpenShortcuts)
  window.addEventListener('sankalp:toggle-sidebar', toggleSidebar)
  window.addEventListener('sankalp:sound-changed', onSoundChanged)
})

onUnmounted(() => {
  clearTimeout(navHideTimer)
  removeNavBefore?.()
  removeNavAfter?.()
  removeNavError?.()
  document.removeEventListener('click', handleDocumentClick)
  window.removeEventListener('keydown', handleKeydown)
  window.removeEventListener('sankalp:open-focus', onOpenFocus)
  window.removeEventListener('sankalp:open-tour', onOpenTour)
  window.removeEventListener('sankalp:open-shortcuts', onOpenShortcuts)
  window.removeEventListener('sankalp:toggle-sidebar', toggleSidebar)
  window.removeEventListener('sankalp:sound-changed', onSoundChanged)
})
</script>

<template>
  <div class="app-shell" :class="{ 'sidebar-collapsed': sidebarCollapsed }">
    <a href="#main-content" class="skip-link">Skip to main content</a>
    <!-- Mobile backdrop -->
    <div
      v-if="app.sidebarOpen"
      class="sidebar-backdrop"
      @click="app.sidebarOpen = false"
    ></div>

    <!-- Royal Peacock Sidebar -->
    <aside
      id="app-sidebar"
      class="sidebar"
      :class="{ open: app.sidebarOpen, collapsed: sidebarCollapsed }"
    >
      <div class="sidebar-top">
        <router-link
          to="/app/dashboard"
          class="sidebar-brand-link"
          aria-label="Sankalp Home"
          @click="app.sidebarOpen = false"
        >
          <BrandCrest :size="38" light />
        </router-link>
        <button
          id="desktop-sidebar-toggle"
          type="button"
          class="desktop-sidebar-toggle"
          @click="toggleSidebar"
          :aria-expanded="!sidebarCollapsed"
          aria-controls="app-sidebar"
          :aria-label="sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'"
          :title="sidebarCollapsed ? 'Expand sidebar ([ or Ctrl+B)' : 'Collapse sidebar ([ or Ctrl+B)'"
        >
          <HeritageIcon name="panel-left" :size="16" />
        </button>
        <button class="sidebar-close" @click="app.sidebarOpen = false" aria-label="Close navigation">
          <HeritageIcon name="x" :size="18" />
        </button>
      </div>

      <nav class="sidebar-nav" aria-label="Main navigation">
        <router-link
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="nav-item"
          :class="{ active: route.path === item.to }"
          :aria-label="item.label"
          :title="sidebarCollapsed ? `${item.label} (${item.sub})` : undefined"
          @pointerenter="prefetchRoute(item.to)"
          @focus="prefetchRoute(item.to)"
          @click="app.sidebarOpen = false"
        >
          <HeritageIcon :name="item.icon" :size="18" />
          <div class="nav-label">
            <span class="nav-main">{{ item.label }}</span>
            <span class="nav-sub">{{ item.sub }}</span>
          </div>
        </router-link>
      </nav>

      <div class="sidebar-footer">
        <div class="sidebar-lang">
          <LanguagePicker dark />
        </div>
        <div class="stack-status" :title="sidebarCollapsed ? serviceLabel : undefined">
          <span class="status-dot" :class="{ live: app.health?.status === 'ok' }"></span>
          <span>{{ serviceLabel }}</span>
        </div>
        <div class="user-chip" :title="sidebarCollapsed ? (auth.user?.name || 'Aspirant') : undefined">
          <div class="avatar">{{ initials }}</div>
          <div class="user-chip-info">
            <strong>{{ auth.user?.name }}</strong>
            <span>{{ auth.isAdmin ? 'Sabha Admin' : auth.user?.title || 'Aspirant' }}</span>
          </div>
        </div>
        <div class="sidebar-footer-actions">
          <button
            class="logout-btn"
            aria-label="App Preview Tour"
            :title="sidebarCollapsed ? 'App Preview Tour' : 'Open App Preview Tour (Shift+P)'"
            @click="onOpenTour"
          >
            <HeritageIcon name="sparkles" :size="15" />
            <span>Tour</span>
          </button>
          <button
            class="logout-btn"
            aria-label="Sign Out"
            :title="sidebarCollapsed ? 'Sign Out' : undefined"
            @click="handleLogout"
          >
            <HeritageIcon name="logout" :size="15" />
            <span>Sign Out</span>
          </button>
        </div>
      </div>
    </aside>

    <!-- Main Workspace Area -->
    <div class="shell-right">
      <header class="topbar">
        <!-- Zone 1: Mobile menu + single calm sanctuary label -->
        <div class="topbar-left">
          <button
            class="mobile-menu-btn icon-btn topbar-icon"
            @click="app.sidebarOpen = true"
            aria-label="Open menu"
          >
            <HeritageIcon name="menu" :size="18" />
          </button>
          <div class="topbar-greeting">
            <span class="topbar-brand sanskrit">ॐ संकल्प</span>
            <span class="topbar-route">{{ activeRouteTitle }}</span>
          </div>
        </div>

        <!-- Zone 2: Centered Ekagrata quick-command bar -->
        <div class="topbar-center hide-sm">
          <button
            type="button"
            class="cmd-trigger"
            @click="cmdOpen = true"
            aria-label="Open quick command palette"
          >
            <span class="cmd-left">
              <HeritageIcon name="search" :size="14" />
              <span>{{ t('quick_jump') }}</span>
            </span>
            <kbd>⌘K</kbd>
          </button>
        </div>

        <!-- Zone 3: Crisp 5-control balanced action cluster (all 36px height) -->
        <div class="topbar-actions">
          <button
            type="button"
            class="focus-pill"
            :class="{ running: focusState.running }"
            @click="focusOpen = true"
            aria-label="Open Dhyana focus timer"
            title="Dhyana Focus Timer (f)"
          >
            <HeritageIcon name="clock" :size="14" />
            <span>{{ focusState.running ? focusState.formatted : t('focus_pill') }}</span>
          </button>

          <LanguagePicker compact class="topbar-lang" />

          <button
            class="icon-btn topbar-icon"
            @click="app.toggleTheme()"
            :title="app.theme === 'dark' ? 'Switch to Royal Parchment' : 'Switch to Night Darbar'"
            aria-label="Toggle theme"
          >
            <HeritageIcon :name="app.theme === 'dark' ? 'sun' : 'moon'" :size="17" />
          </button>

          <div ref="notifAnchorRef" class="notif-anchor">
            <button
              class="icon-btn topbar-icon"
              @click="openNotifs"
              aria-label="Notifications"
              :aria-expanded="showNotifs"
              title="Notifications"
            >
              <HeritageIcon name="bell" :size="17" />
              <span v-if="app.unreadCount > 0" class="notif-badge">{{ app.unreadCount }}</span>
            </button>
            <div v-if="showNotifs" class="notif-dropdown surface-card">
              <div class="notif-head">
                <strong>Sandesh (Notifications)</strong>
                <button
                  v-if="app.unreadCount > 0"
                  class="btn btn-ghost btn-sm"
                  @click="markAllRead"
                >
                  Mark all read
                </button>
              </div>
              <div v-if="!app.notifications.length" class="notif-empty">
                All quiet in your courtyard.
              </div>
              <div v-else class="notif-list">
                <div
                  v-for="n in app.notifications.slice(0, 8)"
                  :key="n.id"
                  class="notif-row"
                  :class="{ unread: !n.read }"
                >
                  <strong>{{ n.title }}</strong>
                  <p>{{ n.message }}</p>
                </div>
              </div>
            </div>
          </div>

          <div ref="utilsAnchorRef" class="notif-anchor hide-sm">
            <button
              type="button"
              class="icon-btn topbar-icon"
              @click="toggleUtils"
              aria-label="More workspace options"
              aria-haspopup="menu"
              :aria-expanded="showUtils"
              title="More options"
            >
              <HeritageIcon name="more" :size="17" />
            </button>
            <div v-if="showUtils" class="utils-dropdown surface-card" role="menu">
              <button
                type="button"
                role="menuitem"
                class="utils-item"
                @click="toggleSound"
              >
                <HeritageIcon :name="soundOn ? 'volume' : 'volume-x'" :size="15" />
                <span>{{ soundOn ? 'Mute chimes' : 'Enable chimes' }}</span>
              </button>
              <button
                type="button"
                role="menuitem"
                class="utils-item"
                @click="onOpenShortcuts"
              >
                <HeritageIcon name="help" :size="15" />
                <span>Keyboard shortcuts</span>
                <kbd>?</kbd>
              </button>
              <button
                type="button"
                role="menuitem"
                class="utils-item"
                @click="onOpenTour"
              >
                <HeritageIcon name="sparkles" :size="15" />
                <span>App Preview Tour</span>
              </button>
              <div class="utils-sep"></div>
              <router-link
                to="/"
                role="menuitem"
                class="utils-item"
                @click="showUtils = false"
              >
                <HeritageIcon name="home" :size="15" />
                <span>Public Home Page</span>
              </router-link>
            </div>
          </div>
        </div>
      </header>

      <main id="main-content" tabindex="-1" class="app-main" :class="{ 'is-navigating': isNavigating }" @click="showNotifs = false; showUtils = false">
        <!-- Calm In-Workspace Tab-Transition Veil -->
        <transition name="veil-fade">
          <div v-if="isNavigating" class="route-veil" role="status" aria-live="polite">
            <div class="route-veil-card surface-card">
              <div class="rv-halo-wrap" aria-hidden="true">
                <span class="rv-halo"></span>
                <svg viewBox="0 0 48 48" width="28" height="28" class="rv-lotus">
                  <path d="M24 8 C28.5 15.5 29.5 23.5 24 32 C18.5 23.5 19.5 15.5 24 8Z" fill="#e6903f" />
                  <path d="M24 32 C16 29 10.5 22.5 10.5 15 C16.5 17 21 24 24 32Z" fill="#d9aa4e" opacity="0.88" />
                  <path d="M24 32 C32 29 37.5 22.5 37.5 15 C31.5 17 27 24 24 32Z" fill="#d9aa4e" opacity="0.88" />
                  <path d="M10 35.5 Q24 41.5 38 35.5" stroke="#b68a2d" stroke-width="2.2" stroke-linecap="round" fill="none" />
                </svg>
              </div>
              <strong>Opening {{ navDestLabel }}…</strong>
              <p class="rv-whisper editorial-serif">“{{ navDestWhisper }}”</p>
              <div class="rv-track" aria-hidden="true">
                <div class="rv-bar"></div>
              </div>
            </div>
          </div>
        </transition>

        <router-view v-slot="{ Component, route: activeRoute }">
          <transition name="page-turn" mode="out-in">
            <component :is="Component" :key="activeRoute.path" />
          </transition>
        </router-view>
      </main>
    </div>

    <!-- Native-feeling 5-tab Mobile Bottom Navigation Bar -->
    <nav class="mobile-bottom-nav glass-surface" aria-label="Mobile navigation">
      <router-link to="/app/dashboard" class="mbn-item" :class="{ active: route.path === '/app/dashboard' }" @pointerenter="prefetchRoute('/app/dashboard')">
        <HeritageIcon name="home" :size="19" />
        <span>{{ t('tab_today') }}</span>
      </router-link>
      <router-link to="/app/goals" class="mbn-item" :class="{ active: route.path === '/app/goals' }" @pointerenter="prefetchRoute('/app/goals')">
        <HeritageIcon name="target" :size="19" />
        <span>{{ t('tab_goals') }}</span>
      </router-link>
      <button type="button" class="mbn-item mbn-focus" @click="focusOpen = true" :aria-label="t('tab_focus')">
        <HeritageIcon name="clock" :size="20" />
        <span>{{ focusState.running ? focusState.formatted : t('tab_focus') }}</span>
      </button>
      <router-link to="/app/rooms" class="mbn-item" :class="{ active: route.path === '/app/rooms' }" @pointerenter="prefetchRoute('/app/rooms')">
        <HeritageIcon name="users" :size="19" />
        <span>{{ t('tab_rooms') }}</span>
      </router-link>
      <router-link to="/app/analytics" class="mbn-item" :class="{ active: route.path === '/app/analytics' }" @pointerenter="prefetchRoute('/app/analytics')">
        <HeritageIcon name="chart" :size="19" />
        <span>{{ t('tab_insights') }}</span>
      </router-link>
    </nav>

    <CommandPalette :open="cmdOpen" @close="cmdOpen = false" />
    <FocusTimerModal :open="focusOpen" @close="focusOpen = false" @tick="focusState = $event" />
    <AppTourModal :open="tourOpen" @close="tourOpen = false" @complete="markTourSeen" />
    <ShortcutsModal :open="shortcutsOpen" @close="shortcutsOpen = false" />
  </div>
</template>

<style scoped>
.app-shell {
  min-height: 100vh;
  min-height: 100dvh;
  display: flex;
}

.sidebar-lang {
  display: none;
  justify-content: flex-start;
  margin-bottom: 2px;
}

.sidebar {
  width: 268px;
  flex-shrink: 0;
  background: linear-gradient(180deg, var(--bg-hero-deep) 0%, var(--bg-hero-deep-2) 100%);
  color: var(--text-on-dark);
  border-right: 1px solid var(--border-on-dark);
  display: flex;
  flex-direction: column;
  position: fixed;
  inset: 0 auto 0 0;
  z-index: 60;
  padding: 14px 12px;
  overflow-x: hidden;
  transition: transform var(--t-base), width var(--t-base), padding var(--t-base);
}

.sidebar-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 2px 4px 12px;
  border-bottom: 1px solid rgba(217, 170, 78, 0.22);
}

.sidebar-brand-link {
  display: inline-flex;
  align-items: center;
  min-width: 0;
}

.sidebar-close {
  display: none;
  border: 1px solid rgba(217, 170, 78, 0.35);
  background: transparent;
  color: #f7f0e2;
  border-radius: 8px;
  padding: 5px;
}

.sidebar-nav {
  flex: 1;
  overflow-y: auto;
  overflow-x: hidden;
  display: flex;
  flex-direction: column;
  gap: 1px;
  margin-top: 8px;
  scrollbar-width: none;
}

.sidebar-nav::-webkit-scrollbar {
  width: 0;
  height: 0;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 5.5px 11px;
  border-radius: 11px;
  color: #d6ccba;
  border: 1px solid transparent;
  transition: all var(--t-fast);
  white-space: nowrap;
}

.nav-item :deep(svg) {
  flex-shrink: 0;
}

.nav-item:hover {
  background: rgba(255, 250, 240, 0.08);
  color: #fff8ed;
}

.nav-item.active {
  background: linear-gradient(90deg, rgba(181, 59, 47, 0.85), rgba(155, 44, 44, 0.65));
  color: #fffaf0;
  border-color: rgba(217, 170, 78, 0.45);
  box-shadow: 0 4px 14px rgba(0, 0, 0, 0.25);
}

.nav-label {
  display: flex;
  flex-direction: column;
  line-height: 1.15;
}

.nav-main {
  font-size: 0.86rem;
  font-weight: 600;
}

.nav-sub {
  font-size: 0.67rem;
  opacity: 0.72;
}

.sidebar-footer {
  margin-top: 8px;
  padding-top: 10px;
  border-top: 1px solid rgba(217, 170, 78, 0.2);
  display: flex;
  flex-direction: column;
  gap: 7px;
}

.sidebar-footer-actions {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 6px;
}

.stack-status {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 5px 10px;
  border-radius: 99px;
  font-size: 0.72rem;
  background: rgba(255, 250, 240, 0.07);
  color: #d6ccba;
  border: 1px solid rgba(217, 170, 78, 0.2);
}

.status-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #d9aa4e;
}
.status-dot.live {
  background: #4cc38a;
  box-shadow: 0 0 8px rgba(76, 195, 138, 0.75);
}

.user-chip {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 6px 8px;
  border-radius: 11px;
  background: rgba(255, 250, 240, 0.06);
}

.avatar {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: linear-gradient(135deg, #d9aa4e, #9b2c2c);
  color: #fff8ed;
  font-family: var(--font-display);
  font-size: 0.8rem;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.user-chip-info {
  min-width: 0;
  display: flex;
  flex-direction: column;
}
.user-chip-info strong {
  font-size: 0.82rem;
  color: #fff8ed;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.user-chip-info span {
  font-size: 0.69rem;
  color: #cbbda6;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.logout-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 7px 8px;
  border-radius: 9px;
  background: transparent;
  border: 1px solid rgba(217, 170, 78, 0.28);
  color: #e6d7be;
  font-weight: 600;
  font-size: 0.79rem;
  white-space: nowrap;
  transition: all var(--t-fast);
}

.logout-btn:hover {
  background: rgba(155, 44, 44, 0.35);
  border-color: rgba(217, 170, 78, 0.55);
  color: #fff;
}

.shell-right {
  flex: 1;
  margin-left: 268px;
  min-width: 0;
  display: flex;
  flex-direction: column;
  transition: margin-left var(--t-base);
}

.topbar {
  height: 64px;
  padding: 0 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  border-bottom: 1px solid var(--border);
  background: var(--bg-surface);
  position: sticky;
  top: 0;
  z-index: 40;
}

.topbar-left {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
  flex: 1 1 auto;
}

.topbar-center {
  display: flex;
  justify-content: center;
  flex: 0 1 260px;
  min-width: 156px;
}

.topbar-icon {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  flex-shrink: 0;
}

.mobile-menu-btn {
  display: none;
}

.desktop-sidebar-toggle {
  width: 30px;
  height: 30px;
  border-radius: 8px;
  border: 1px solid rgba(217, 170, 78, 0.28);
  background: rgba(255, 250, 240, 0.06);
  color: #e6d7be;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  cursor: pointer;
  transition: all var(--t-fast);
}
.desktop-sidebar-toggle:hover {
  background: rgba(217, 170, 78, 0.16);
  border-color: rgba(217, 170, 78, 0.6);
  color: #fff8ed;
}

.topbar-greeting {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
  font-size: 0.92rem;
}

.topbar-brand {
  display: none;
  color: var(--sindoor);
  font-weight: 700;
  white-space: nowrap;
}
.topbar-route {
  font-family: var(--font-body);
  font-weight: 700;
  font-size: 0.94rem;
  letter-spacing: -0.01em;
  color: var(--text-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.topbar-actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
  flex: 0 0 auto;
}

.cmd-trigger {
  display: inline-flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  width: 100%;
  height: 36px;
  padding: 0 11px 0 12px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: var(--bg-inset);
  color: var(--text-secondary);
  font-size: 0.81rem;
  font-weight: 600;
  transition: border-color var(--t-fast), color var(--t-fast), background var(--t-fast);
}
.cmd-left {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.cmd-trigger:hover {
  border-color: var(--gold);
  color: var(--sindoor);
  background: var(--bg-surface);
}
.cmd-trigger kbd {
  font-size: 0.68rem;
  padding: 2px 6px;
  border-radius: 5px;
  background: var(--bg-surface);
  border: 1px solid var(--border);
  color: var(--text-muted);
  flex-shrink: 0;
}

.notif-anchor {
  position: relative;
}

.notif-badge {
  position: absolute;
  top: -5px;
  right: -5px;
  min-width: 19px;
  height: 19px;
  padding: 0 5px;
  border-radius: 99px;
  border: 2px solid var(--bg-surface);
  background: var(--sindoor);
  color: #fff;
  font-size: 0.65rem;
  font-weight: 700;
  line-height: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  pointer-events: none;
}

.notif-dropdown {
  position: absolute;
  right: 0;
  top: 44px;
  width: 320px;
  z-index: 90;
  box-shadow: var(--shadow-lg);
  overflow: hidden;
}

.utils-dropdown {
  position: absolute;
  right: 0;
  top: 44px;
  min-width: 214px;
  padding: 6px;
  border-radius: 13px;
  border: 1px solid var(--border-strong);
  background: var(--bg-surface);
  box-shadow: var(--shadow-lg);
  z-index: 90;
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.utils-item {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 8px 10px;
  border: 0;
  border-radius: 9px;
  background: transparent;
  color: var(--text-primary);
  font-size: 0.83rem;
  font-weight: 600;
  text-align: left;
  text-decoration: none;
  cursor: pointer;
  transition: background var(--t-fast), color var(--t-fast);
}
.utils-item:hover {
  background: var(--bg-inset);
  color: var(--sindoor);
}
.utils-item kbd {
  margin-left: auto;
  font-size: 0.68rem;
  padding: 1px 6px;
  border-radius: 4px;
  border: 1px solid var(--border);
  background: var(--bg-inset);
  color: var(--text-muted);
}
.utils-sep {
  height: 1px;
  background: var(--border);
  margin: 4px 6px;
}

.notif-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 14px;
  border-bottom: 1px solid var(--border);
  font-size: 0.86rem;
}

.notif-list {
  max-height: 300px;
  overflow-y: auto;
}

.notif-row {
  padding: 11px 14px;
  border-bottom: 1px solid var(--border);
  font-size: 0.82rem;
}
.notif-row.unread {
  background: var(--gold-soft);
}
.notif-row strong {
  display: block;
  margin-bottom: 2px;
}
.notif-row p {
  color: var(--text-secondary);
}
.notif-empty {
  padding: 20px;
  text-align: center;
  color: var(--text-muted);
  font-size: 0.85rem;
}

.app-main {
  position: relative;
  flex: 1;
  padding: 24px 28px 48px;
  max-width: 1320px;
  width: 100%;
  margin: 0 auto;
}

/* Smooth page-turn transition between tabs */
.page-turn-enter-active {
  transition: opacity 260ms cubic-bezier(0.22, 1, 0.36, 1), transform 260ms cubic-bezier(0.22, 1, 0.36, 1);
}
.page-turn-leave-active {
  transition: opacity 120ms ease;
}
.page-turn-enter-from {
  opacity: 0;
  transform: translateY(8px);
}
.page-turn-leave-to {
  opacity: 0;
}

/* Calm In-Workspace Tab Transition Veil */
.route-veil {
  position: fixed;
  top: 64px;
  left: 268px;
  right: 0;
  bottom: 0;
  z-index: 35;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  background: color-mix(in srgb, var(--bg-page) 80%, transparent);
  -webkit-backdrop-filter: blur(4px);
  backdrop-filter: blur(4px);
  pointer-events: auto;
  transition: left var(--t-base);
}
.app-shell.sidebar-collapsed .route-veil {
  left: 76px;
}
.route-veil-card {
  width: min(340px, 100%);
  padding: 24px 26px;
  border-radius: 18px;
  border: 1px solid color-mix(in srgb, var(--gold) 45%, var(--border-strong));
  background: var(--bg-surface);
  box-shadow: var(--shadow-lg);
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 8px;
}
.rv-halo-wrap {
  position: relative;
  width: 52px;
  height: 52px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 2px;
}
.rv-halo {
  position: absolute;
  inset: 0;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(230, 144, 63, 0.34), rgba(217, 170, 78, 0.08) 70%, transparent);
  animation: rv-breathe 2.2s ease-in-out infinite;
}
.rv-lotus {
  position: relative;
  z-index: 1;
}
.route-veil-card strong {
  font-size: 0.96rem;
  color: var(--text-primary);
}
.rv-whisper {
  font-size: 0.84rem;
  color: var(--text-secondary);
  line-height: 1.4;
}
.rv-track {
  width: 100%;
  height: 3px;
  margin-top: 6px;
  border-radius: 99px;
  background: var(--bg-inset);
  overflow: hidden;
}
.rv-bar {
  height: 100%;
  width: 48%;
  border-radius: 99px;
  background: linear-gradient(90deg, transparent, var(--gold), var(--saffron), var(--sindoor), transparent);
  animation: rv-slide 1.1s cubic-bezier(0.4, 0, 0.2, 1) infinite;
}
.veil-fade-enter-active,
.veil-fade-leave-active {
  transition: opacity 180ms ease;
}
.veil-fade-enter-from,
.veil-fade-leave-to {
  opacity: 0;
}
@keyframes rv-breathe {
  0%, 100% { transform: scale(0.88); opacity: 0.65; }
  50% { transform: scale(1.18); opacity: 1; }
}
@keyframes rv-slide {
  0% { transform: translateX(-110%); }
  100% { transform: translateX(230%); }
}

.sidebar-backdrop {
  display: none;
}

.focus-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 36px;
  padding: 0 13px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: var(--bg-inset);
  color: var(--text-primary);
  font-size: 0.8rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  flex-shrink: 0;
  transition: all var(--t-fast);
}
.focus-pill:hover {
  border-color: var(--gold);
  color: var(--sindoor);
  background: var(--bg-surface);
}
.focus-pill.running {
  background: linear-gradient(135deg, #1b4346 0%, #102a2c 100%);
  color: #f4d382;
  border-color: rgba(217, 170, 78, 0.72);
  box-shadow: 0 2px 10px rgba(16, 42, 44, 0.25);
}

.mobile-bottom-nav {
  display: none;
}

@media (min-width: 961px) {
  .app-shell.sidebar-collapsed .sidebar {
    width: 76px;
    padding: 20px 10px;
  }
  .app-shell.sidebar-collapsed .shell-right {
    margin-left: 76px;
  }
  .app-shell.sidebar-collapsed .sidebar-top {
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 10px;
    padding: 2px 0 14px;
  }
  .app-shell.sidebar-collapsed .desktop-sidebar-toggle {
    width: 34px;
    height: 34px;
  }
  .app-shell.sidebar-collapsed .sidebar-top :deep(.crest-text) {
    display: none;
  }
  .app-shell.sidebar-collapsed .sidebar-nav {
    align-items: center;
  }
  .app-shell.sidebar-collapsed .nav-item {
    width: 46px;
    height: 46px;
    padding: 0;
    justify-content: center;
    gap: 0;
  }
  .app-shell.sidebar-collapsed .nav-label,
  .app-shell.sidebar-collapsed .sidebar-lang,
  .app-shell.sidebar-collapsed .stack-status span:last-child,
  .app-shell.sidebar-collapsed .user-chip-info,
  .app-shell.sidebar-collapsed .logout-btn span {
    display: none;
  }
  .app-shell.sidebar-collapsed .sidebar-footer {
    align-items: center;
  }
  .app-shell.sidebar-collapsed .sidebar-footer-actions {
    grid-template-columns: 1fr;
    justify-items: center;
  }
  .app-shell.sidebar-collapsed .stack-status {
    width: 36px;
    height: 36px;
    padding: 0;
    justify-content: center;
    gap: 0;
  }
  .app-shell.sidebar-collapsed .user-chip {
    padding: 4px;
    justify-content: center;
  }
  .app-shell.sidebar-collapsed .logout-btn {
    width: 44px;
    height: 38px;
    padding: 0;
    gap: 0;
  }
}

@media (max-width: 1140px) {
  .topbar-lang {
    display: none;
  }
  .sidebar-lang {
    display: flex;
  }
  .topbar-center {
    flex: 0 1 210px;
    min-width: 140px;
  }
}
@media (max-width: 960px) {
  .sidebar {
    transform: translateX(-100%);
  }
  .sidebar.open {
    transform: translateX(0);
  }
  .sidebar-close,
  .mobile-menu-btn {
    display: inline-flex;
  }
  .desktop-sidebar-toggle {
    display: none;
  }
  .sidebar-backdrop {
    display: block;
    position: fixed;
    inset: 0;
    background: rgba(0, 0, 0, 0.5);
    z-index: 50;
  }
  .shell-right {
    margin-left: 0;
    transition: none;
  }
  .topbar {
    display: flex;
    justify-content: space-between;
    height: 56px;
    padding: 0 14px;
    gap: 10px;
  }
  .topbar-brand {
    display: inline;
  }
  .route-veil {
    top: 56px;
    left: 0;
  }
  .app-shell.sidebar-collapsed .route-veil {
    left: 0;
  }
  .app-main {
    padding: 18px 16px 40px;
  }
  .hide-sm {
    display: none;
  }
}

@media (max-width: 768px) {
  .topbar-route {
    display: none;
  }
  .topbar-actions {
    gap: 6px;
    flex-shrink: 1;
    min-width: 0;
  }
  .route-veil {
    bottom: calc(64px + env(safe-area-inset-bottom, 0px));
  }
  .app-main {
    padding: 16px 12px calc(92px + env(safe-area-inset-bottom, 0px));
    min-width: 0;
    max-width: 100vw;
  }
  .mobile-bottom-nav {
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    position: fixed;
    left: 0;
    right: 0;
    bottom: 0;
    z-index: 45;
    background: color-mix(in srgb, var(--bg-surface) 94%, transparent);
    -webkit-backdrop-filter: blur(12px);
    backdrop-filter: blur(12px);
    border-top: 1px solid var(--border-strong);
    padding: 6px 6px calc(6px + env(safe-area-inset-bottom, 0px));
    box-shadow: 0 -6px 24px rgba(10, 8, 6, 0.22);
  }
  .mbn-item {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 2px;
    padding: 5px 2px;
    border: 0;
    background: transparent;
    border-radius: 10px;
    color: var(--text-muted);
    font-size: 0.68rem;
    font-weight: 600;
    min-height: 44px;
  }
  .mbn-item.active {
    color: var(--sindoor);
    background: var(--gold-soft);
  }
  .mbn-focus {
    color: var(--peacock);
  }
}

@media (prefers-reduced-motion: reduce) {
  .rv-halo,
  .rv-bar {
    animation: none;
  }
  .page-turn-enter-active,
  .page-turn-leave-active,
  .veil-fade-enter-active,
  .veil-fade-leave-active {
    transition: none;
  }
}

@media (max-width: 480px) {
  .topbar-lang {
    display: none;
  }
  .sidebar-lang {
    display: flex;
  }
  .topbar-brand {
    font-size: 0.92rem;
    white-space: nowrap;
  }
}
</style>
