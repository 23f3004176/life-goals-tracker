/**
 * Privacy-first funnel telemetry hook (zero cookies, zero PII).
 * Forwards to Plausible/Umami if configured AND sends cookieless beacons to /api/events.
 */
import { resolveApiUrl } from '@/services/api'

const FIRST_PARTY_EVENTS = new Set([
  'quiz_completed',
  'ritual_done',
  'focus_completed',
  'tour_completed',
  'upgrade_clicked',
  'shortcut_used',
  'book_printed'
])

export function track(eventName, props = {}) {
  if (typeof window === 'undefined') return
  try {
    if (typeof window.plausible === 'function') {
      window.plausible(eventName, { props })
    } else if (window.umami && typeof window.umami.track === 'function') {
      window.umami.track(eventName, props)
    }
    if (FIRST_PARTY_EVENTS.has(eventName) && typeof fetch === 'function') {
      const url = `${resolveApiUrl()}/events`
      const body = JSON.stringify({ event: eventName, meta: props || {} })
      if (navigator?.sendBeacon) {
        const blob = new Blob([body], { type: 'application/json' })
        navigator.sendBeacon(url, blob)
      } else {
        fetch(url, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body,
          keepalive: true
        }).catch(() => {})
      }
    }
  } catch {
    // telemetry must never break user flows
  }
}
