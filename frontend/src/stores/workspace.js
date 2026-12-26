import { defineStore } from 'pinia'
import api from '@/services/api'

export const useWorkspaceStore = defineStore('workspace', {
  state: () => ({
    days: [],
    habits: [],
    heatmap: { days: [], maxCount: 0, totalCheckins: 0, activeDays: 0 },
    entries: [],
    journalPagination: { page: 1, perPage: 12, total: 0, totalPages: 1, hasNext: false, hasPrev: false },
    loadingHabits: false,
    loadingJournal: false
  }),
  actions: {
    async fetchHabits() {
      this.loadingHabits = true
      try {
        const res = await api.get('/habits')
        this.days = res.data.days || []
        this.habits = res.data.habits || []
      } finally {
        this.loadingHabits = false
      }
    },
    async fetchHeatmap() {
      const res = await api.get('/habits/heatmap')
      this.heatmap = res.data || { days: [], maxCount: 0, totalCheckins: 0, activeDays: 0 }
      return this.heatmap
    },
    async createHabit(payload) {
      const res = await api.post('/habits', payload)
      this.habits.push(res.data.habit)
      return res.data.habit
    },
    async updateHabit(id, payload) {
      const res = await api.put(`/habits/${id}`, payload)
      const idx = this.habits.findIndex((h) => h.id === id)
      if (idx !== -1) this.habits[idx] = res.data.habit
      return res.data.habit
    },
    async deleteHabit(id) {
      await api.delete(`/habits/${id}`)
      this.habits = this.habits.filter((h) => h.id !== id)
    },
    async toggleHabit(id, dateStr) {
      const res = await api.post(`/habits/${id}/toggle`, { date: dateStr })
      const idx = this.habits.findIndex((h) => h.id === id)
      if (idx !== -1) this.habits[idx] = res.data.habit
      this.fetchHeatmap().catch(() => {})
      return res.data.habit
    },
    async fetchJournal(params = {}) {
      this.loadingJournal = true
      try {
        const res = await api.get('/journal', { params })
        this.entries = res.data.entries || []
        if (res.data.pagination) {
          this.journalPagination = res.data.pagination
        }
      } finally {
        this.loadingJournal = false
      }
    },
    async createEntry(payload) {
      const res = await api.post('/journal', payload)
      this.entries.unshift(res.data.entry)
      return res.data.entry
    },
    async updateEntry(id, payload) {
      const res = await api.put(`/journal/${id}`, payload)
      const idx = this.entries.findIndex((e) => e.id === id)
      if (idx !== -1) this.entries[idx] = res.data.entry
      return res.data.entry
    },
    async deleteEntry(id) {
      await api.delete(`/journal/${id}`)
      this.entries = this.entries.filter((e) => e.id !== id)
    }
  }
})
