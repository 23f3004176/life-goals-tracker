<script setup>
import { ref, computed, watch, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useAppStore } from '@/stores/app'
import { isSoundEnabled, setSoundEnabled } from '@/utils/celebrate'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'

const props = defineProps({
  open: { type: Boolean, default: false }
})
const emit = defineEmits(['close'])

const router = useRouter()
const auth = useAuthStore()
const app = useAppStore()
const query = ref('')
const activeIdx = ref(0)
const inputRef = ref(null)

const actions = computed(() => {
  const list = [
    { id: 'nav-dash', label: 'Go to Samiksha Dashboard', group: 'Navigate', icon: 'home', run: () => router.push('/app/dashboard') },
    { id: 'nav-goals', label: 'Go to Sankalp Patra (Goals)', group: 'Navigate', icon: 'target', run: () => router.push('/app/goals') },
    { id: 'nav-sadhana', label: 'Go to Daily Sadhana (Habits)', group: 'Navigate', icon: 'flame', run: () => router.push('/app/sadhana') },
    { id: 'nav-journal', label: 'Go to Swadhyaya Journal', group: 'Navigate', icon: 'book', run: () => router.push('/app/journal') },
    { id: 'nav-rooms', label: 'Join Dhyana Sabha (Co-Focus Rooms)', group: 'Navigate', icon: 'clock', run: () => router.push('/app/rooms') },
    { id: 'nav-challenges', label: 'Go to Vrata Challenges & Sangha Circles', group: 'Navigate', icon: 'users', run: () => router.push('/app/challenges') },
    { id: 'nav-gurukul', label: 'Go to Gurukul Cohorts & Orgs', group: 'Navigate', icon: 'sparkles', run: () => router.push('/app/gurukul') },
    { id: 'nav-tpl', label: 'Go to Sankalp Blueprints', group: 'Navigate', icon: 'scroll', run: () => router.push('/app/templates') },
    { id: 'nav-an', label: 'Go to Drishti Analytics', group: 'Navigate', icon: 'chart', run: () => router.push('/app/analytics') },
    { id: 'nav-set', label: 'Go to Profile & Settings', group: 'Navigate', icon: 'settings', run: () => router.push('/app/settings') },
    { id: 'nav-pricing', label: 'View Pricing & Student Scholarships', group: 'Navigate', icon: 'award', run: () => router.push('/pricing') },
    { id: 'act-plan', label: 'Smart Plan Decomposer (Goal → Habits)', group: 'Actions', icon: 'sparkles', run: () => router.push({ path: '/app/goals', query: { decompose: '1' } }) },
    { id: 'act-focus', label: 'Start Dhyana Focus Timer (25m)', group: 'Actions', icon: 'clock', run: () => window.dispatchEvent(new CustomEvent('sankalp:open-focus', { detail: { minutes: 25 } })) },
    { id: 'act-sidebar', label: 'Toggle Sidebar Rail ([ or Ctrl+B)', group: 'Actions', icon: 'panel-left', run: () => window.dispatchEvent(new CustomEvent('sankalp:toggle-sidebar')) },
    { id: 'act-shortcuts', label: 'Show Keyboard Shortcuts (?)', group: 'Actions', icon: 'grid', run: () => window.dispatchEvent(new CustomEvent('sankalp:open-shortcuts')) },
    { id: 'act-sound', label: 'Toggle Celebration Chimes', group: 'Actions', icon: 'volume', run: () => { const next = !isSoundEnabled(); setSoundEnabled(next); app.toast(next ? 'Celebration chimes enabled.' : 'Celebration chimes muted.', 'info') } },
    { id: 'act-new', label: 'New Sankalp Goal', group: 'Actions', icon: 'plus', run: () => router.push({ path: '/app/goals', query: { new: '1' } }) },
    { id: 'act-theme', label: app.theme === 'dark' ? 'Switch to Royal Parchment (Light)' : 'Switch to Night Darbar (Dark)', group: 'Actions', icon: app.theme === 'dark' ? 'sun' : 'moon', run: () => app.toggleTheme() },
    { id: 'act-out', label: 'Sign Out', group: 'Actions', icon: 'logout', run: async () => { await auth.signOut(); router.push('/login') } }
  ]
  if (auth.isAdmin) {
    list.splice(9, 0, { id: 'nav-admin', label: 'Go to Sabha Admin Console', group: 'Navigate', icon: 'shield', run: () => router.push('/app/admin') })
  }
  return list
})

const filtered = computed(() => {
  const q = query.value.trim().toLowerCase()
  if (!q) return actions.value
  return actions.value.filter(
    (a) => a.label.toLowerCase().includes(q) || a.group.toLowerCase().includes(q)
  )
})

watch(
  () => props.open,
  async (val) => {
    if (val) {
      query.value = ''
      activeIdx.value = 0
      await nextTick()
      inputRef.value?.focus()
    }
  }
)

watch(query, () => {
  activeIdx.value = 0
})

function runItem(item) {
  if (!item) return
  emit('close')
  item.run()
}

function onKeydown(e) {
  if (e.key === 'Escape') {
    emit('close')
  } else if (e.key === 'ArrowDown') {
    e.preventDefault()
    if (filtered.value.length) activeIdx.value = (activeIdx.value + 1) % filtered.value.length
  } else if (e.key === 'ArrowUp') {
    e.preventDefault()
    if (filtered.value.length) activeIdx.value = (activeIdx.value - 1 + filtered.value.length) % filtered.value.length
  } else if (e.key === 'Enter') {
    e.preventDefault()
    runItem(filtered.value[activeIdx.value])
  }
}
</script>

<template>
  <div v-if="open" class="cmd-backdrop" @click.self="emit('close')">
    <div class="cmd-box surface-card" role="dialog" aria-modal="true" aria-label="Quick command palette">
      <div class="cmd-search">
        <HeritageIcon name="search" :size="17" />
        <input
          ref="inputRef"
          v-model="query"
          class="cmd-input"
          placeholder="Jump to a page or run an action..."
          @keydown="onKeydown"
        />
        <kbd class="cmd-kbd">ESC</kbd>
      </div>
      <div class="cmd-list" role="listbox">
        <div v-if="!filtered.length" class="cmd-empty">No matching commands.</div>
        <button
          v-for="(item, idx) in filtered"
          :key="item.id"
          type="button"
          class="cmd-item"
          :class="{ active: idx === activeIdx }"
          role="option"
          :aria-selected="idx === activeIdx"
          @mouseenter="activeIdx = idx"
          @click="runItem(item)"
        >
          <span class="cmd-ico"><HeritageIcon :name="item.icon" :size="15" /></span>
          <span class="cmd-label">{{ item.label }}</span>
          <span class="cmd-group">{{ item.group }}</span>
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.cmd-backdrop {
  position: fixed;
  inset: 0;
  z-index: 900;
  background: rgba(15, 22, 23, 0.55);
  -webkit-backdrop-filter: blur(4px);
  backdrop-filter: blur(4px);
  display: flex;
  align-items: flex-start;
  justify-content: center;
  padding: 12vh 16px 24px;
}
.cmd-box {
  width: 100%;
  max-width: 540px;
  overflow: hidden;
  box-shadow: var(--shadow-lg);
}
.cmd-search {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px 16px;
  border-bottom: 1px solid var(--border);
  color: var(--text-muted);
}
.cmd-input {
  flex: 1;
  border: none;
  background: transparent;
  outline: none;
  font-size: 0.96rem;
  color: var(--text-primary);
}
.cmd-kbd {
  font-size: 0.68rem;
  font-weight: 700;
  padding: 2px 6px;
  border-radius: 5px;
  background: var(--bg-inset);
  border: 1px solid var(--border);
  color: var(--text-muted);
}
.cmd-list {
  max-height: 340px;
  overflow-y: auto;
  padding: 6px;
}
.cmd-item {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border: none;
  background: transparent;
  border-radius: 9px;
  text-align: left;
  color: var(--text-primary);
  font-size: 0.9rem;
}
.cmd-item.active {
  background: var(--gold-soft);
  color: var(--sindoor);
}
.cmd-ico {
  width: 24px;
  display: inline-flex;
  justify-content: center;
  color: var(--gold);
}
.cmd-label {
  flex: 1;
  font-weight: 600;
}
.cmd-group {
  font-size: 0.72rem;
  color: var(--text-muted);
}
.cmd-empty {
  padding: 24px;
  text-align: center;
  color: var(--text-muted);
  font-size: 0.88rem;
}
</style>
