/**
 * Privacy-first funnel telemetry hook (zero cookies, zero third-party requests unless Plausible/Umami is configured).
 */
export function track(eventName, props = {}) {
  if (typeof window === 'undefined') return
  try {
    if (typeof window.plausible === 'function') {
      window.plausible(eventName, { props })
    } else if (window.umami && typeof window.umami.track === 'function') {
      window.umami.track(eventName, props)
    }
  } catch {
    // telemetry must never break user flows
  }
}
