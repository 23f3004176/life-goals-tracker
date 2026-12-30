/**
 * Nada — Procedural Web Audio API soundscape synthesizer (zero MP3 assets, 100% offline).
 * Layers: Tanpura Drone (Sa–Pa), Brown Noise, Monsoon Rain, and Soft Harmonic Pad.
 */
let audioCtx = null
let bellCtx = null
let masterGain = null
let nodes = null
let bellTimer = null

const PRESETS = {
  off: { tanpura: 0, brown: 0, rain: 0, pad: 0, bellMinutes: 0 },
  dawn: { tanpura: 0.35, brown: 0, rain: 0.15, pad: 0.3, bellMinutes: 10 },
  deep: { tanpura: 0.12, brown: 0.45, rain: 0.25, pad: 0.1, bellMinutes: 0 },
  dusk: { tanpura: 0.28, brown: 0.1, rain: 0.22, pad: 0.35, bellMinutes: 10 },
  om: { tanpura: 0.5, brown: 0, rain: 0.08, pad: 0.4, bellMinutes: 5 },
  night: { tanpura: 0.2, brown: 0.15, rain: 0.45, pad: 0.25, bellMinutes: 0 }
}

export function getPreset(name) {
  return { ...(PRESETS[name] || PRESETS.off) }
}

function makeNoiseBuffer(ctx, kind = 'brown') {
  const length = ctx.sampleRate * 3
  const buffer = ctx.createBuffer(1, length, ctx.sampleRate)
  const data = buffer.getChannelData(0)
  let last = 0
  for (let i = 0; i < length; i++) {
    const white = Math.random() * 2 - 1
    if (kind === 'brown') {
      data[i] = (last + 0.02 * white) / 1.02
      last = data[i]
      data[i] *= 2.8
    } else {
      data[i] = white * 0.35
    }
  }
  return buffer
}

export function playTempleBell() {
  if (typeof window === 'undefined') return
  const AudioCtor = window.AudioContext || window.webkitAudioContext
  if (!AudioCtor) return
  try {
    const ctx = audioCtx || bellCtx || (bellCtx = new AudioCtor())
    if (ctx.state === 'suspended') ctx.resume().catch(() => {})
    const now = ctx.currentTime
    ;[216, 432, 648].forEach((freq, idx) => {
      const osc = ctx.createOscillator()
      const gain = ctx.createGain()
      osc.type = 'sine'
      osc.frequency.setValueAtTime(freq, now)
      const peak = idx === 0 ? 0.08 : idx === 1 ? 0.045 : 0.02
      gain.gain.setValueAtTime(0.0001, now)
      gain.gain.exponentialRampToValueAtTime(peak, now + 0.025)
      gain.gain.exponentialRampToValueAtTime(0.0001, now + 3.2 - idx * 0.6)
      osc.connect(gain)
      gain.connect(ctx.destination)
      osc.start(now)
      osc.stop(now + 3.3)
    })
  } catch {
    // ignore autoplay blocks
  }
}

function ensureGraph() {
  if (typeof window === 'undefined') return null
  const AudioCtor = window.AudioContext || window.webkitAudioContext
  if (!AudioCtor) return null
  if (audioCtx && nodes) {
    if (audioCtx.state === 'suspended') audioCtx.resume().catch(() => {})
    return nodes
  }

  audioCtx = new AudioCtor()
  masterGain = audioCtx.createGain()
  masterGain.gain.value = 0.7
  masterGain.connect(audioCtx.destination)

  // 1. Tanpura Drone (Sa 130.81Hz C3, Pa 196Hz G3, upper Sa 261.63Hz C4)
  const tanpuraGain = audioCtx.createGain()
  tanpuraGain.gain.value = 0
  const tanpuraFilter = audioCtx.createBiquadFilter()
  tanpuraFilter.type = 'lowpass'
  tanpuraFilter.frequency.value = 520
  tanpuraFilter.connect(tanpuraGain)
  tanpuraGain.connect(masterGain)
  ;[130.81, 196.0, 261.63].forEach((freq, idx) => {
    const osc = audioCtx.createOscillator()
    osc.type = idx === 0 ? 'triangle' : 'sine'
    osc.frequency.value = freq
    const oscGain = audioCtx.createGain()
    oscGain.gain.value = idx === 0 ? 0.16 : 0.08
    osc.connect(oscGain)
    oscGain.connect(tanpuraFilter)
    osc.start()
  })

  // 2. Brown Noise
  const brownGain = audioCtx.createGain()
  brownGain.gain.value = 0
  const brownSrc = audioCtx.createBufferSource()
  brownSrc.buffer = makeNoiseBuffer(audioCtx, 'brown')
  brownSrc.loop = true
  const brownFilter = audioCtx.createBiquadFilter()
  brownFilter.type = 'lowpass'
  brownFilter.frequency.value = 380
  brownSrc.connect(brownFilter)
  brownFilter.connect(brownGain)
  brownGain.connect(masterGain)
  brownSrc.start()

  // 3. Monsoon Rain (bandpass filtered noise)
  const rainGain = audioCtx.createGain()
  rainGain.gain.value = 0
  const rainSrc = audioCtx.createBufferSource()
  rainSrc.buffer = makeNoiseBuffer(audioCtx, 'white')
  rainSrc.loop = true
  const rainFilter = audioCtx.createBiquadFilter()
  rainFilter.type = 'bandpass'
  rainFilter.frequency.value = 1100
  rainFilter.Q.value = 0.65
  rainSrc.connect(rainFilter)
  rainFilter.connect(rainGain)
  rainGain.connect(masterGain)
  rainSrc.start()

  // 4. Soft Harmonic Breath Pad (gentle LFO-modulated Cmaj chord)
  const padGain = audioCtx.createGain()
  padGain.gain.value = 0
  const padFilter = audioCtx.createBiquadFilter()
  padFilter.type = 'lowpass'
  padFilter.frequency.value = 440
  const lfo = audioCtx.createOscillator()
  lfo.frequency.value = 0.12
  const lfoGain = audioCtx.createGain()
  lfoGain.gain.value = 110
  lfo.connect(lfoGain)
  lfoGain.connect(padFilter.frequency)
  lfo.start()
  padFilter.connect(padGain)
  padGain.connect(masterGain)
  ;[220, 277.18, 329.63].forEach((freq) => {
    const osc = audioCtx.createOscillator()
    osc.type = 'sine'
    osc.frequency.value = freq
    const g = audioCtx.createGain()
    g.gain.value = 0.06
    osc.connect(g)
    g.connect(padFilter)
    osc.start()
  })

  nodes = { tanpuraGain, brownGain, rainGain, padGain }
  return nodes
}

export function applySoundscape(levels = {}) {
  const anyActive =
    (levels.tanpura || 0) > 0 ||
    (levels.brown || 0) > 0 ||
    (levels.rain || 0) > 0 ||
    (levels.pad || 0) > 0

  if (bellTimer) {
    clearInterval(bellTimer)
    bellTimer = null
  }
  if (!anyActive) {
    stopSoundscape()
    return
  }

  const g = ensureGraph()
  if (!g || !audioCtx) return
  const now = audioCtx.currentTime
  g.tanpuraGain.gain.setTargetAtTime(Number(levels.tanpura || 0) * 0.55, now, 0.15)
  g.brownGain.gain.setTargetAtTime(Number(levels.brown || 0) * 0.45, now, 0.15)
  g.rainGain.gain.setTargetAtTime(Number(levels.rain || 0) * 0.35, now, 0.15)
  g.padGain.gain.setTargetAtTime(Number(levels.pad || 0) * 0.5, now, 0.15)

  const mins = Number(levels.bellMinutes || 0)
  if (mins > 0) {
    bellTimer = setInterval(() => playTempleBell(), mins * 60 * 1000)
  }
}

export function stopSoundscape() {
  if (bellTimer) {
    clearInterval(bellTimer)
    bellTimer = null
  }
  if (nodes && audioCtx) {
    const now = audioCtx.currentTime
    nodes.tanpuraGain.gain.setTargetAtTime(0, now, 0.1)
    nodes.brownGain.gain.setTargetAtTime(0, now, 0.1)
    nodes.rainGain.gain.setTargetAtTime(0, now, 0.1)
    nodes.padGain.gain.setTargetAtTime(0, now, 0.1)
  }
}
