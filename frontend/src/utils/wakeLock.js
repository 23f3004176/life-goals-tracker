/**
 * Screen Wake Lock helper — keeps phone/tablet screen awake during active Dhyana sprints.
 * Gracefully no-ops in unsupported browsers (e.g. older Firefox/Safari).
 */
let activeSentinel = null

export async function acquireWakeLock() {
  if (typeof navigator === 'undefined' || !navigator.wakeLock?.request) return false
  try {
    if (activeSentinel && !activeSentinel.released) return true
    activeSentinel = await navigator.wakeLock.request('screen')
    activeSentinel.addEventListener?.('release', () => {
      activeSentinel = null
    })
    return true
  } catch {
    return false
  }
}

export async function releaseWakeLock() {
  if (!activeSentinel) return
  try {
    await activeSentinel.release()
  } catch {
    // ignore release errors
  } finally {
    activeSentinel = null
  }
}
