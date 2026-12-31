import { defineStore } from 'pinia'
import api, { extractError } from '@/services/api'
import { useGoalsStore } from '@/stores/goals'
import { useWorkspaceStore } from '@/stores/workspace'
import { useAppStore } from '@/stores/app'
import { migrateGuestDataToAccount } from '@/utils/migration'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    user: null,
    accessToken: localStorage.getItem('sankalp_access_token') || '',
    initialized: false,
    loading: false
  }),
  getters: {
    isAuthenticated: (state) => Boolean(state.user && state.accessToken),
    isAdmin: (state) => state.user?.role === 'admin'
  },
  actions: {
    _resetUserStores() {
      useGoalsStore().$reset()
      useWorkspaceStore().$reset()
      const app = useAppStore()
      app.notifications = []
      app.unreadCount = 0
    },
    _setSession(data) {
      this._resetUserStores()
      this.accessToken = data.accessToken
      this.user = data.user
      localStorage.setItem('sankalp_access_token', data.accessToken)
      if (data.refreshToken) {
        localStorage.setItem('sankalp_refresh_token', data.refreshToken)
      }
      if (data.user?.preferredTheme && !localStorage.getItem('sankalp_theme')) {
        useAppStore().applyTheme(data.user.preferredTheme)
      }
    },
    async init() {
      if (this.initialized) return
      if (!this.accessToken) {
        this.initialized = true
        return
      }
      try {
        const res = await api.get('/auth/me')
        this.user = res.data.user
      } catch {
        this.logout()
      } finally {
        this.initialized = true
      }
    },
    async login(email, password, totpCode = '') {
      this.loading = true
      try {
        const body = { email, password }
        if (totpCode) body.totpCode = totpCode
        const res = await api.post('/auth/login', body)
        if (res.data?.requiresTotp) {
          return { requiresTotp: true, message: res.data.message || 'Enter your 6-digit authenticator code.' }
        }
        this._setSession(res.data)
        migrateGuestDataToAccount().catch(() => {})
        return res.data.user
      } catch (err) {
        throw new Error(extractError(err, 'Login failed.'), { cause: err })
      } finally {
        this.loading = false
      }
    },
    async register(payload) {
      this.loading = true
      try {
        const res = await api.post('/auth/register', payload)
        this._setSession(res.data)
        try {
          localStorage.setItem('sankalp_show_tour_once', '1')
        } catch {
          // ignore storage errors
        }
        migrateGuestDataToAccount().catch(() => {})
        return res.data.user
      } catch (err) {
        throw new Error(extractError(err, 'Registration failed.'), { cause: err })
      } finally {
        this.loading = false
      }
    },
    async demoLogin(role = 'user') {
      this.loading = true
      try {
        const res = await api.post('/auth/demo-login', { role })
        this._setSession(res.data)
        return res.data.user
      } catch (err) {
        throw new Error(extractError(err, 'Could not enter demo mode.'), { cause: err })
      } finally {
        this.loading = false
      }
    },
    async refreshMe() {
      const res = await api.get('/auth/me')
      this.user = res.data.user
      return this.user
    },
    async updateProfile(payload) {
      try {
        const res = await api.put('/auth/profile', payload)
        this.user = res.data.user
        return this.user
      } catch (err) {
        throw new Error(extractError(err, 'Could not update profile.'), { cause: err })
      }
    },
    async changePassword(currentPassword, newPassword) {
      try {
        const res = await api.put('/auth/password', { currentPassword, newPassword })
        if (res.data?.accessToken) {
          this.accessToken = res.data.accessToken
          localStorage.setItem('sankalp_access_token', res.data.accessToken)
        }
        if (res.data?.refreshToken) {
          localStorage.setItem('sankalp_refresh_token', res.data.refreshToken)
        }
        return res.data
      } catch (err) {
        throw new Error(extractError(err, 'Could not change password.'), { cause: err })
      }
    },
    async deleteAccount(password) {
      try {
        const res = await api.delete('/auth/me', { data: { password } })
        this.logout()
        return res.data
      } catch (err) {
        throw new Error(extractError(err, 'Could not delete account.'), { cause: err })
      }
    },
    async signOut() {
      const refreshToken = localStorage.getItem('sankalp_refresh_token') || ''
      if (this.accessToken) {
        try {
          await api.post('/auth/logout', refreshToken ? { refreshToken } : {})
        } catch {
          // Proceed with local logout even if token is already expired or server unreachable
        }
      }
      this.logout()
    },
    logout() {
      this.user = null
      this.accessToken = ''
      localStorage.removeItem('sankalp_access_token')
      localStorage.removeItem('sankalp_refresh_token')
      this._resetUserStores()
    }
  }
})
