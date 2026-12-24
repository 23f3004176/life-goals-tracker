import { defineStore } from 'pinia'
import api from '@/services/api'

let toastSeq = 1

export const PILLARS = [
  {
    key: 'dharma',
    label: 'Dharma',
    devanagari: 'धर्म',
    subtitle: 'Purpose, Duty & Growth',
    desc: 'Noble responsibilities, learning, mastery, and contribution to society.'
  },
  {
    key: 'artha',
    label: 'Artha',
    devanagari: 'अर्थ',
    subtitle: 'Career & Prosperity',
    desc: 'Righteous livelihood, financial security, craft, and worldly stewardship.'
  },
  {
    key: 'kama',
    label: 'Kama',
    devanagari: 'काम',
    subtitle: 'Vitality, Joy & Bonds',
    desc: 'Health, creative arts, loving family relationships, and balanced delight.'
  },
  {
    key: 'moksha',
    label: 'Moksha',
    devanagari: 'मोक्ष',
    subtitle: 'Wisdom & Inner Peace',
    desc: 'Mindfulness, Swadhyaya reflection, spiritual depth, and quiet equanimity.'
  }
]

export const CATEGORIES = [
  'career',
  'education',
  'health',
  'financial',
  'personal',
  'relationships',
  'spiritual',
  'creative'
]

export const useAppStore = defineStore('app', {
  state: () => ({
    theme: localStorage.getItem('sankalp_theme') || 'light',
    sidebarOpen: false,
    toasts: [],
    quotes: [],
    quoteIndex: 0,
    templates: [],
    notifications: [],
    unreadCount: 0,
    health: null,
    confirmState: {
      open: false,
      title: '',
      message: '',
      confirmText: 'Confirm',
      danger: false,
      resolve: null
    }
  }),
  getters: {
    currentQuote: (state) => state.quotes[state.quoteIndex] || null,
    demoEnabled: (state) => state.health?.features?.demoEnabled ?? true
  },
  actions: {
    applyTheme(mode) {
      this.theme = mode === 'dark' ? 'dark' : 'light'
      localStorage.setItem('sankalp_theme', this.theme)
      document.documentElement.setAttribute('data-theme', this.theme)
      const meta = document.querySelector('meta[name="theme-color"]')
      if (meta) {
        meta.setAttribute('content', this.theme === 'dark' ? '#130f0c' : '#143B40')
      }
    },
    toggleTheme() {
      this.applyTheme(this.theme === 'dark' ? 'light' : 'dark')
    },
    toast(message, type = 'info', duration = 3600) {
      const id = toastSeq++
      this.toasts.push({ id, message, type })
      setTimeout(() => {
        this.removeToast(id)
      }, duration)
    },
    removeToast(id) {
      this.toasts = this.toasts.filter((t) => t.id !== id)
    },
    confirm({ title, message, confirmText = 'Confirm', danger = false }) {
      return new Promise((resolve) => {
        this.confirmState = { open: true, title, message, confirmText, danger, resolve }
      })
    },
    resolveConfirm(accepted) {
      const fn = this.confirmState.resolve
      this.confirmState = { ...this.confirmState, open: false, resolve: null }
      if (fn) fn(accepted)
    },
    nextQuote() {
      if (!this.quotes.length) return
      this.quoteIndex = (this.quoteIndex + 1) % this.quotes.length
    },
    async fetchQuotes() {
      try {
        const res = await api.get('/quotes')
        this.quotes = res.data.quotes || []
      } catch {
        // silent
      }
    },
    async fetchTemplates() {
      try {
        const res = await api.get('/templates')
        this.templates = res.data.templates || []
      } catch {
        // silent
      }
    },
    async fetchNotifications() {
      try {
        const res = await api.get('/notifications')
        this.notifications = res.data.notifications || []
        this.unreadCount = res.data.unreadCount || 0
      } catch {
        // silent
      }
    },
    async markAllNotificationsRead() {
      await api.post('/notifications/read-all')
      this.notifications = this.notifications.map((n) => ({ ...n, read: true }))
      this.unreadCount = 0
    },
    async fetchHealth() {
      try {
        const res = await api.get('/health')
        this.health = res.data
      } catch {
        this.health = null
      }
    }
  }
})
