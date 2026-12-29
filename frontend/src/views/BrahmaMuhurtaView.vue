<script setup>
import { ref, computed } from 'vue'
import BrandCrest from '@/components/Common/BrandCrest.vue'
import LanguagePicker from '@/components/Common/LanguagePicker.vue'
import { shareText } from '@/utils/share'
import { useAppStore } from '@/stores/app'

const app = useAppStore()

const CITIES = [
  { name: 'Mumbai', lat: 19.076, lon: 72.8777, tz: 5.5 },
  { name: 'New Delhi', lat: 28.6139, lon: 77.209, tz: 5.5 },
  { name: 'Bengaluru', lat: 12.9716, lon: 77.5946, tz: 5.5 },
  { name: 'Chennai', lat: 13.0827, lon: 80.2707, tz: 5.5 },
  { name: 'Kolkata', lat: 22.5726, lon: 88.3639, tz: 5.5 },
  { name: 'Pune', lat: 18.5204, lon: 73.8567, tz: 5.5 },
  { name: 'Hyderabad', lat: 17.385, lon: 78.4867, tz: 5.5 },
  { name: 'Ahmedabad', lat: 23.0225, lon: 72.5714, tz: 5.5 },
  { name: 'Jaipur', lat: 26.9124, lon: 75.7873, tz: 5.5 },
  { name: 'Varanasi', lat: 25.3176, lon: 82.9739, tz: 5.5 },
  { name: 'London', lat: 51.5072, lon: -0.1276, tz: 0 },
  { name: 'New York', lat: 40.7128, lon: -74.006, tz: -5 },
  { name: 'San Francisco', lat: 37.7749, lon: -122.4194, tz: -8 }
]

const selectedCity = ref(CITIES[1])
const dateStr = ref(new Date().toISOString().slice(0, 10))

function toRad(deg) {
  return (deg * Math.PI) / 180
}
function toDeg(rad) {
  return (rad * 180) / Math.PI
}
function fmtMinutes(totalMins) {
  const m = ((Math.round(totalMins) % 1440) + 1440) % 1440
  const hh = Math.floor(m / 60)
  const mm = m % 60
  const ampm = hh >= 12 ? 'PM' : 'AM'
  const h12 = hh % 12 === 0 ? 12 : hh % 12
  return `${h12}:${String(mm).padStart(2, '0')} ${ampm}`
}

// NOAA simplified solar sunrise approximation (zero external APIs)
const timings = computed(() => {
  const { lat, lon, tz } = selectedCity.value
  const d = new Date(`${dateStr.value}T12:00:00Z`)
  const start = new Date(Date.UTC(d.getUTCFullYear(), 0, 0))
  const dayOfYear = Math.floor((d - start) / 86400000)

  const gamma = ((2 * Math.PI) / 365) * (dayOfYear - 1)
  const eqTime =
    229.18 *
    (0.000075 +
      0.001868 * Math.cos(gamma) -
      0.032077 * Math.sin(gamma) -
      0.014615 * Math.cos(2 * gamma) -
      0.040849 * Math.sin(2 * gamma))
  const decl =
    0.006918 -
    0.399912 * Math.cos(gamma) +
    0.070257 * Math.sin(gamma) -
    0.006758 * Math.cos(2 * gamma) +
    0.000907 * Math.sin(2 * gamma) -
    0.002697 * Math.cos(3 * gamma) +
    0.00148 * Math.sin(3 * gamma)

  const cosHa =
    Math.cos(toRad(90.833)) / (Math.cos(toRad(lat)) * Math.cos(decl)) -
    Math.tan(toRad(lat)) * Math.tan(decl)
  const clamped = Math.max(-1, Math.min(1, cosHa))
  const haDeg = toDeg(Math.acos(clamped))

  const sunriseUtc = 720 - 4 * (lon + haDeg) - eqTime
  const sunsetUtc = 720 - 4 * (lon - haDeg) - eqTime
  const sunriseLocal = sunriseUtc + tz * 60
  const sunsetLocal = sunsetUtc + tz * 60

  return {
    brahmaStart: fmtMinutes(sunriseLocal - 96),
    brahmaEnd: fmtMinutes(sunriseLocal - 48),
    sunrise: fmtMinutes(sunriseLocal),
    sunset: fmtMinutes(sunsetLocal),
    sandhya: fmtMinutes(sunsetLocal)
  }
})

// Pure client-side synodic lunar rhythm & Vedic Ritu season indicator
const panchang = computed(() => {
  const d = new Date(`${dateStr.value}T12:00:00Z`)
  const refNewMoon = Date.UTC(2000, 0, 6, 18, 14, 0)
  const synodicMs = 29.530588853 * 86400000
  const ageDays = ((((d.getTime() - refNewMoon) % synodicMs) + synodicMs) % synodicMs) / 86400000
  let tithi = 'Regular Sadhana Day'
  if (ageDays < 1.2 || ageDays > 28.3) tithi = 'Amavasya (New Moon · Rest & Reset)'
  else if (Math.abs(ageDays - 14.76) < 1.0) tithi = 'Purnima (Full Moon · Gratitude)'
  else if (Math.abs(ageDays - 10.8) < 0.9 || Math.abs(ageDays - 25.5) < 0.9) tithi = 'Near Ekadashi (Lightness & Focus)'

  const m = d.getUTCMonth() + 1
  const rituMap = {
    1: 'Shishira (Winter Stillness)', 2: 'Shishira (Winter Stillness)',
    3: 'Vasanta (Spring Renewal)', 4: 'Vasanta (Spring Renewal)',
    5: 'Grishma (Summer Discipline)', 6: 'Grishma (Summer Discipline)',
    7: 'Varsha (Monsoon Reflection)', 8: 'Varsha (Monsoon Reflection)',
    9: 'Sharad (Autumn Clarity)', 10: 'Sharad (Autumn Clarity)',
    11: 'Hemanta (Late Autumn Warmth)', 12: 'Hemanta (Late Autumn Warmth)'
  }
  return { tithi, ritu: rituMap[m] || 'Sharad' }
})

async function shareWindow() {
  const txt = `Brahma Muhurta in ${selectedCity.value.name} on ${dateStr.value}: ${timings.value.brahmaStart} – ${timings.value.brahmaEnd} (Sunrise ${timings.value.sunrise}). Calculated on Sankalp!`
  const res = await shareText({
    title: 'Brahma Muhurta Window',
    text: txt,
    url: typeof window !== 'undefined' ? window.location.href : ''
  })
  if (res === 'copied') app.toast('Copied timing to clipboard!', 'success')
}
</script>

<template>
  <div class="bm-page min-h-dvh">
    <header class="bm-nav">
      <div class="container nav-row">
        <router-link to="/"><BrandCrest :size="36" /></router-link>
        <div class="nav-right">
          <LanguagePicker compact />
          <router-link to="/tools/pomodoro-tanpura" class="btn btn-outline btn-sm">Pomodoro + Tanpura</router-link>
          <router-link to="/register" class="btn btn-primary btn-sm">Track Daily</router-link>
        </div>
      </div>
    </header>

    <main class="container bm-main">
      <div class="bm-head">
        <span class="badge badge-gold">Free Solar Tool · Works Offline</span>
        <h1>Brahma Muhurta Calculator</h1>
        <p>Find the serene 48-minute pre-dawn window (96 to 48 min before sunrise) ideal for meditation, study, and daily Sankalp.</p>
      </div>

      <section class="manuscript-panel bm-card">
        <div class="form-grid-2">
          <div class="field">
            <label for="bm-city">City</label>
            <select id="bm-city" v-model="selectedCity" class="select">
              <option v-for="c in CITIES" :key="c.name" :value="c">{{ c.name }}</option>
            </select>
          </div>
          <div class="field">
            <label for="bm-date">Date</label>
            <input id="bm-date" v-model="dateStr" type="date" class="input" />
          </div>
        </div>

        <div class="bm-hero">
          <span class="sanskrit bm-sk">ब्रह्ममुहूर्त</span>
          <strong>{{ timings.brahmaStart }} — {{ timings.brahmaEnd }}</strong>
          <small>{{ selectedCity.name }} · {{ dateStr }}</small>
        </div>

        <div class="bm-grid">
          <div class="bm-stat surface-card">
            <span>Local Sunrise</span>
            <strong>{{ timings.sunrise }}</strong>
          </div>
          <div class="bm-stat surface-card">
            <span>Evening Sandhya</span>
            <strong>{{ timings.sandhya }}</strong>
          </div>
          <div class="bm-stat surface-card">
            <span>Local Sunset</span>
            <strong>{{ timings.sunset }}</strong>
          </div>
        </div>
        <div class="bm-grid" style="grid-template-columns: repeat(2, minmax(0, 1fr)); margin-top: 10px">
          <div class="bm-stat surface-card">
            <span>Lunar Rhythm</span>
            <strong style="font-size: 0.9rem">{{ panchang.tithi }}</strong>
          </div>
          <div class="bm-stat surface-card">
            <span>Vedic Ritu (Season)</span>
            <strong style="font-size: 0.9rem">{{ panchang.ritu }}</strong>
          </div>
        </div>

        <p class="bm-note">
          Calculated locally using standard solar geometry (standard meridian time zone; DST regions may differ by 1 hour in summer).
        </p>

        <div style="display: flex; gap: 10px; justify-content: center; flex-wrap: wrap; margin-top: 16px">
          <button type="button" class="btn btn-peacock" @click="shareWindow">Share Timing</button>
          <router-link to="/guest" class="btn btn-primary">Try Morning Ritual Free →</router-link>
        </div>
      </section>
    </main>
  </div>
</template>

<style scoped>
.bm-nav {
  border-bottom: 1px solid var(--border);
  background: var(--bg-surface);
  padding: 12px 0;
}
.nav-row,
.nav-right {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
}
.bm-main {
  max-width: 760px;
  padding: 40px 20px 64px;
}
.bm-head {
  text-align: center;
  margin-bottom: 24px;
}
.bm-head h1 {
  margin: 10px 0 8px;
  font-size: clamp(1.8rem, 3.8vw, 2.5rem);
}
.bm-head p {
  color: var(--text-secondary);
}
.bm-card {
  padding: 24px;
}
.bm-hero {
  margin: 22px 0 18px;
  padding: 24px;
  border-radius: 16px;
  text-align: center;
  background: linear-gradient(135deg, var(--bg-hero-deep), var(--bg-hero-deep-2));
  color: #fff6e5;
  border: 1px solid var(--border-on-dark);
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.bm-sk {
  color: #f0ca72;
  font-size: 1.05rem;
}
.bm-hero strong {
  font-family: var(--font-display);
  font-size: clamp(1.4rem, 4vw, 2.1rem);
  letter-spacing: 0.03em;
}
.bm-hero small {
  color: rgba(255, 246, 229, 0.78);
}
.bm-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}
.bm-stat {
  padding: 14px;
  text-align: center;
}
.bm-stat span {
  display: block;
  font-size: 0.76rem;
  color: var(--text-muted);
  margin-bottom: 4px;
}
.bm-stat strong {
  font-size: 1.05rem;
}
.bm-note {
  margin-top: 14px;
  text-align: center;
  font-size: 0.78rem;
  color: var(--text-muted);
}
@media (max-width: 640px) {
  .bm-grid {
    grid-template-columns: 1fr;
  }
}
</style>
