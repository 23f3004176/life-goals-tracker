const SOUND_KEY = 'sankalp_sound'

export function isSoundEnabled() {
  try {
    const val = localStorage.getItem(SOUND_KEY)
    return val === null ? true : val !== 'off'
  } catch {
    return true
  }
}

export function setSoundEnabled(enabled) {
  try {
    localStorage.setItem(SOUND_KEY, enabled ? 'on' : 'off')
  } catch {
    // ignore storage errors
  }
  if (typeof window !== 'undefined') {
    window.dispatchEvent(new CustomEvent('sankalp:sound-changed', { detail: enabled }))
  }
  return enabled
}

export function playChime(tone = 'tick') {
  if (!isSoundEnabled() || typeof window === 'undefined') return
  const AudioCtx = window.AudioContext || window.webkitAudioContext
  if (!AudioCtx) return
  try {
    const ctx = new AudioCtx()
    const now = ctx.currentTime
    const notes =
      tone === 'complete'
        ? [523.25, 659.25, 783.99, 1046.5]
        : tone === 'milestone'
          ? [440, 554.37, 659.25]
          : tone === 'focus'
            ? [396, 528, 792]
            : [587.33, 880]

    notes.forEach((freq, i) => {
      const osc = ctx.createOscillator()
      const gain = ctx.createGain()
      osc.type = 'sine'
      osc.frequency.setValueAtTime(freq, now + i * 0.065)
      const peak = tone === 'complete' ? 0.09 : 0.06
      const dur = tone === 'focus' ? 1.1 : tone === 'complete' ? 0.65 : 0.35
      gain.gain.setValueAtTime(0.0001, now + i * 0.065)
      gain.gain.exponentialRampToValueAtTime(peak, now + i * 0.065 + 0.02)
      gain.gain.exponentialRampToValueAtTime(0.0001, now + i * 0.065 + dur)
      osc.connect(gain)
      gain.connect(ctx.destination)
      osc.start(now + i * 0.065)
      osc.stop(now + i * 0.065 + dur + 0.04)
    })

    setTimeout(() => ctx.close().catch(() => {}), 1800)
  } catch {
    // ignore autoplay blocks silently
  }
}

export function triggerHaptic(kind = 'tick') {
  if (typeof navigator === 'undefined' || typeof navigator.vibrate !== 'function') return
  try {
    if (kind === 'complete') navigator.vibrate([18, 40, 28])
    else if (kind === 'milestone' || kind === 'focus') navigator.vibrate([14, 24, 14])
    else navigator.vibrate(10)
  } catch {
    // ignore unsupported haptic errors
  }
}

export function celebrate({ xp = 0, label = '', tone = 'tick', intense = false } = {}) {
  playChime(tone)
  triggerHaptic(tone)
  if (typeof window !== 'undefined') {
    window.dispatchEvent(
      new CustomEvent('sankalp:celebrate', {
        detail: { xp, label, tone, intense }
      })
    )
  }
}
