import axios from 'axios'
import { enqueueMutation, isQueueableMutation } from './offlineQueue'

export const API_BASE = (
  import.meta.env.VITE_API_URL ||
  import.meta.env.VITE_API_BASE_URL ||
  '/api'
).replace(/\/+$/, '')

export function resolveApiUrl(path = '') {
  const origin = typeof window !== 'undefined' ? window.location.origin : ''
  const fullBase = API_BASE.startsWith('http') ? API_BASE : `${origin}${API_BASE}`
  return `${fullBase}${path.startsWith('/') ? path : `/${path}`}`
}

// 60s timeout covers Render free-tier cold starts (50s+) without spurious failures
const api = axios.create({
  baseURL: API_BASE,
  timeout: 60000,
  headers: { 'Content-Type': 'application/json' }
})

let activeRequests = 0
let slowTimer = null
let slowBannerActive = false

function markRequestStart() {
  activeRequests += 1
  if (!slowTimer && !slowBannerActive) {
    slowTimer = setTimeout(() => {
      slowTimer = null
      if (activeRequests > 0) {
        slowBannerActive = true
        window.dispatchEvent(new CustomEvent('sankalp:slow-request'))
      }
    }, 4500)
  }
}

function markRequestEnd() {
  activeRequests = Math.max(0, activeRequests - 1)
  if (activeRequests === 0) {
    if (slowTimer) {
      clearTimeout(slowTimer)
      slowTimer = null
    }
    if (slowBannerActive) {
      slowBannerActive = false
      window.dispatchEvent(new CustomEvent('sankalp:request-settled'))
    }
  }
}

api.interceptors.request.use((config) => {
  markRequestStart()
  const token = localStorage.getItem('sankalp_access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

let isRefreshing = false
let pendingQueue = []

const processQueue = (error, token = null) => {
  pendingQueue.forEach((p) => {
    if (error) p.reject(error)
    else p.resolve(token)
  })
  pendingQueue = []
}

api.interceptors.response.use(
  (response) => {
    markRequestEnd()
    return response
  },
  async (error) => {
    markRequestEnd()
    const original = error.config || {}

    // Queue safe progress/update mutations when offline so they sync automatically on reconnect
    if (
      !original._skipOfflineQueue &&
      !error.response &&
      typeof navigator !== 'undefined' &&
      navigator.onLine === false &&
      isQueueableMutation(original.method, original.url)
    ) {
      let parsedData = original.data
      if (typeof parsedData === 'string') {
        try {
          parsedData = JSON.parse(parsedData || 'null')
        } catch {
          parsedData = null
        }
      }
      await enqueueMutation({
        method: original.method,
        url: original.url,
        data: parsedData
      })
      const queuedErr = new Error('Saved offline — will sync automatically when you reconnect.')
      queuedErr.isOfflineQueued = true
      return Promise.reject(queuedErr)
    }

    // Retry once on transient timeout/network error for idempotent GET requests
    if (
      original.method?.toLowerCase() === 'get' &&
      !original._netRetry &&
      (!error.response || error.code === 'ECONNABORTED')
    ) {
      original._netRetry = true
      await new Promise((r) => setTimeout(r, 1200))
      return api(original)
    }

    if (
      error.response?.status === 401 &&
      !original._retry &&
      !original.url?.includes('/auth/login') &&
      !original.url?.includes('/auth/register') &&
      !original.url?.includes('/auth/demo-login') &&
      !original.url?.includes('/auth/magic-link') &&
      !original.url?.includes('/auth/google') &&
      !original.url?.includes('/auth/logout') &&
      !original.url?.includes('/auth/refresh') &&
      !original.url?.includes('/auth/forgot-password') &&
      !original.url?.includes('/auth/reset-password')
    ) {
      const refreshToken = localStorage.getItem('sankalp_refresh_token')
      if (!refreshToken) {
        return Promise.reject(error)
      }
      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          pendingQueue.push({ resolve, reject })
        }).then((token) => {
          original.headers.Authorization = `Bearer ${token}`
          return api(original)
        })
      }
      original._retry = true
      isRefreshing = true
      try {
        const res = await axios.post(
          `${API_BASE}/auth/refresh`,
          {},
          { headers: { Authorization: `Bearer ${refreshToken}` }, timeout: 60000 }
        )
        const newToken = res.data.accessToken
        localStorage.setItem('sankalp_access_token', newToken)
        window.dispatchEvent(new CustomEvent('sankalp:token-refreshed', { detail: newToken }))
        processQueue(null, newToken)
        original.headers.Authorization = `Bearer ${newToken}`
        return api(original)
      } catch (refreshErr) {
        processQueue(refreshErr, null)
        localStorage.removeItem('sankalp_access_token')
        localStorage.removeItem('sankalp_refresh_token')
        window.dispatchEvent(new CustomEvent('sankalp:auth-expired'))
        return Promise.reject(refreshErr)
      } finally {
        isRefreshing = false
      }
    }
    return Promise.reject(error)
  }
)

export function extractError(err, fallback = 'Something went wrong. Please try again.') {
  return err?.response?.data?.error || err?.message || fallback
}

export default api
