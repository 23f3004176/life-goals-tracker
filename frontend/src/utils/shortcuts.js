/**
 * Global keyboard shortcuts engine for Sankalp.
 * Safely ignores typing inside inputs, textareas, selects, and contenteditable regions.
 */

export const SHORTCUTS_STORAGE_KEY = 'sankalp_shortcuts_enabled'

export const SHORTCUT_GROUPS = [
  {
    title: 'Navigation (press G then key)',
    items: [
      { keys: ['g', 'd'], label: 'Dashboard (Today)' },
      { keys: ['g', 'g'], label: 'Sankalp Patra (Goals)' },
      { keys: ['g', 's'], label: 'Daily Sadhana (Habits)' },
      { keys: ['g', 'j'], label: 'Swadhyaya (Journal)' },
      { keys: ['g', 'r'], label: 'Dhyana Sabha (Rooms)' },
      { keys: ['g', 'c'], label: 'Vrata & Sangha (Challenges)' },
      { keys: ['g', 'u'], label: 'Gurukul Cohorts & Orgs' },
      { keys: ['g', 'a'], label: 'Drishti (Analytics)' },
      { keys: ['g', ','], label: 'Settings Sanctuaries' }
    ]
  },
  {
    title: 'Actions & Calm Controls',
    items: [
      { keys: ['?'], label: 'Show keyboard shortcuts guide' },
      { keys: ['⌘/Ctrl', 'K'], label: 'Quick command palette' },
      { keys: ['⌘/Ctrl', 'B'], label: 'Toggle sidebar rail' },
      { keys: ['['], label: 'Toggle sidebar rail' },
      { keys: ['f'], label: 'Toggle Dhyana Focus Timer' },
      { keys: ['t'], label: 'Toggle Light / Dark theme' },
      { keys: ['m'], label: 'Mute / unmute chimes' },
      { keys: ['n'], label: 'Jump to New Goal' },
      { keys: ['Shift', 'P'], label: 'Open App Preview Tour' },
      { keys: ['Esc'], label: 'Close open dialog / menu' }
    ]
  }
]

export function areShortcutsEnabled() {
  try {
    return localStorage.getItem(SHORTCUTS_STORAGE_KEY) !== 'false'
  } catch {
    return true
  }
}

export function setShortcutsEnabled(enabled) {
  try {
    localStorage.setItem(SHORTCUTS_STORAGE_KEY, enabled ? 'true' : 'false')
    window.dispatchEvent(new CustomEvent('sankalp:shortcuts-changed', { detail: Boolean(enabled) }))
  } catch {
    // ignore storage errors
  }
  return Boolean(enabled)
}

export function isEditableTarget(target) {
  if (!target || typeof target !== 'object') return false
  const tag = String(target.tagName || '').toLowerCase()
  if (tag === 'input' || tag === 'textarea' || tag === 'select') return true
  if (target.isContentEditable) return true
  return false
}

export function createShortcutHandler({
  router,
  onToggleHelp,
  onToggleFocus,
  onToggleTheme,
  onToggleSound,
  onToggleSidebar,
  onOpenTour,
  onShortcutUsed
}) {
  let pendingG = false
  let pendingTimer = null

  const clearPending = () => {
    pendingG = false
    if (pendingTimer) {
      clearTimeout(pendingTimer)
      pendingTimer = null
    }
  }

  const goMap = {
    d: '/app/dashboard',
    g: '/app/goals',
    s: '/app/sadhana',
    j: '/app/journal',
    r: '/app/rooms',
    c: '/app/challenges',
    u: '/app/gurukul',
    a: '/app/analytics',
    ',': '/app/settings'
  }

  return function handleKeydown(e) {
    if (!areShortcutsEnabled()) return
    if (e.metaKey || e.ctrlKey || e.altKey) return
    if (isEditableTarget(e.target)) return

    const key = e.key
    const lower = key.toLowerCase()

    if (pendingG) {
      const dest = goMap[lower]
      clearPending()
      if (dest) {
        e.preventDefault()
        onShortcutUsed?.(`g+${lower}`)
        router?.push(dest)
      }
      return
    }

    if (key === '?') {
      e.preventDefault()
      onShortcutUsed?.('?')
      onToggleHelp?.()
      return
    }
    if (key === '[' && !e.shiftKey) {
      e.preventDefault()
      onShortcutUsed?.('[')
      onToggleSidebar?.()
      return
    }
    if (lower === 'g' && !e.shiftKey) {
      pendingG = true
      pendingTimer = setTimeout(clearPending, 1100)
      return
    }
    if (lower === 'f' && !e.shiftKey) {
      e.preventDefault()
      onShortcutUsed?.('f')
      onToggleFocus?.()
      return
    }
    if (lower === 't' && !e.shiftKey) {
      e.preventDefault()
      onShortcutUsed?.('t')
      onToggleTheme?.()
      return
    }
    if (lower === 'm' && !e.shiftKey) {
      e.preventDefault()
      onShortcutUsed?.('m')
      onToggleSound?.()
      return
    }
    if (lower === 'n' && !e.shiftKey) {
      e.preventDefault()
      onShortcutUsed?.('n')
      router?.push({ path: '/app/goals', query: { new: '1' } })
      return
    }
    if (e.shiftKey && lower === 'p') {
      e.preventDefault()
      onShortcutUsed?.('Shift+P')
      onOpenTour?.()
    }
  }
}
