import { defineStore } from 'pinia'
import api from '@/services/api'

export const useGoalsStore = defineStore('goals', {
  state: () => ({
    goals: [],
    pagination: { page: 1, perPage: 24, total: 0, totalPages: 1, hasNext: false, hasPrev: false },
    loading: false,
    analytics: null,
    exportJobs: [],
    filters: {
      search: '',
      pillar: '',
      category: '',
      priority: '',
      status: '',
      overdue: false,
      sort: 'newest'
    }
  }),
  actions: {
    async fetchGoals(extraParams = {}) {
      this.loading = true
      try {
        const params = { ...extraParams }
        Object.entries(this.filters).forEach(([k, v]) => {
          if (v === true) params[k] = 'true'
          else if (v) params[k] = v
        })
        const res = await api.get('/goals', { params })
        this.goals = res.data.goals || []
        if (res.data.pagination) this.pagination = res.data.pagination
        return this.goals
      } finally {
        this.loading = false
      }
    },
    async createGoal(payload) {
      const res = await api.post('/goals', payload)
      this.analytics = null
      await this.fetchGoals()
      return res.data.goal
    },
    async updateGoal(id, payload) {
      const res = await api.put(`/goals/${id}`, payload)
      const updated = res.data.goal
      this.analytics = null
      const idx = this.goals.findIndex((g) => g.id === id)
      if (idx !== -1) this.goals[idx] = updated
      else await this.fetchGoals()
      return updated
    },
    async deleteGoal(id) {
      await api.delete(`/goals/${id}`)
      this.analytics = null
      this.goals = this.goals.filter((g) => g.id !== id)
    },
    async duplicateGoal(id) {
      const res = await api.post(`/goals/${id}/duplicate`)
      this.analytics = null
      await this.fetchGoals()
      return res.data.goal
    },
    async enableShare(id) {
      const res = await api.post(`/goals/${id}/share`)
      const idx = this.goals.findIndex((g) => g.id === id)
      if (idx !== -1) this.goals[idx] = res.data.goal
      return res.data
    },
    async disableShare(id) {
      const res = await api.delete(`/goals/${id}/share`)
      const idx = this.goals.findIndex((g) => g.id === id)
      if (idx !== -1) this.goals[idx] = res.data.goal
      return res.data
    },
    async importGoalsFile(file) {
      const fd = new FormData()
      fd.append('file', file)
      const res = await api.post('/goals/import', fd, {
        headers: { 'Content-Type': 'multipart/form-data' }
      })
      this.analytics = null
      await this.fetchGoals()
      return res.data
    },
    async addMilestone(goalId, title) {
      const res = await api.post(`/goals/${goalId}/milestones`, { title })
      const updated = res.data.goal
      this.analytics = null
      const idx = this.goals.findIndex((g) => g.id === goalId)
      if (idx !== -1) this.goals[idx] = updated
      return updated
    },
    async toggleMilestone(goalId, milestoneId, payload = {}) {
      const res = await api.patch(`/goals/${goalId}/milestones/${milestoneId}`, payload)
      const updated = res.data.goal
      this.analytics = null
      const idx = this.goals.findIndex((g) => g.id === goalId)
      if (idx !== -1) this.goals[idx] = updated
      return updated
    },
    async deleteMilestone(goalId, milestoneId) {
      const res = await api.delete(`/goals/${goalId}/milestones/${milestoneId}`)
      const updated = res.data.goal
      this.analytics = null
      const idx = this.goals.findIndex((g) => g.id === goalId)
      if (idx !== -1) this.goals[idx] = updated
      return updated
    },
    async adoptTemplate(templateId) {
      const res = await api.post(`/templates/${templateId}/adopt`)
      this.analytics = null
      await this.fetchGoals()
      return res.data.goal
    },
    async fetchAnalytics() {
      const res = await api.get('/analytics/me')
      this.analytics = res.data
      return res.data
    },
    async requestAsyncExport() {
      const res = await api.post('/goals/export/async')
      await this.fetchExportJobs()
      return res.data.job
    },
    async fetchExportJobs() {
      const res = await api.get('/goals/export/jobs')
      this.exportJobs = res.data.jobs || []
      return this.exportJobs
    },
    async downloadBlob(url, filename) {
      const res = await api.get(url, { responseType: 'blob' })
      const blobUrl = window.URL.createObjectURL(new Blob([res.data]))
      const link = document.createElement('a')
      link.href = blobUrl
      link.setAttribute('download', filename)
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(blobUrl)
    }
  }
})
