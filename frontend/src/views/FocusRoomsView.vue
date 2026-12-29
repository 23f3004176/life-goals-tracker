<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import api, { extractError } from '@/services/api'
import { useAppStore } from '@/stores/app'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'
import SoundscapeMixer from '@/components/Common/SoundscapeMixer.vue'
import { celebrate } from '@/utils/celebrate'
import { playTempleBell } from '@/utils/soundscape'
import { track } from '@/utils/telemetry'

const app = useAppStore()
const rooms = ref([])
const loading = ref(false)
const activeSlug = ref('')
const statusNote = ref('Deep Focus')
const selectedMinutes = ref(25)
const secondsLeft = ref(25 * 60)
const running = ref(false)
let timerHandle = null
let heartbeatHandle = null

const activeRoom = computed(() => rooms.value.find((r) => r.slug === activeSlug.value) || null)

const formattedTimer = computed(() => {
  const m = Math.floor(secondsLeft.value / 60)
  const s = secondsLeft.value % 60
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
})

async function loadRooms() {
  loading.value = true
  try {
    const res = await api.get('/rooms')
    rooms.value = res.data.rooms || []
  } catch (err) {
    app.toast(extractError(err, 'Could not load focus rooms.'), 'error')
  } finally {
    loading.value = false
  }
}

async function sendHeartbeat(slug) {
  try {
    const minsLeft = Math.max(1, Math.ceil(secondsLeft.value / 60))
    const room = rooms.value.find((r) => r.slug === slug)
    const res = await api.post(`/rooms/${slug}/heartbeat`, {
      pillar: room?.pillar || 'artha',
      statusNote: statusNote.value.trim() || 'Deep Focus',
      minutesLeft: minsLeft
    })
    rooms.value = res.data.rooms || rooms.value
  } catch {
    // non-fatal presence refresh
  }
}

async function joinRoom(room) {
  activeSlug.value = room.slug
  secondsLeft.value = selectedMinutes.value * 60
  running.value = true
  playTempleBell()
  track('room_joined', { room: room.slug })
  await sendHeartbeat(room.slug)

  clearInterval(timerHandle)
  clearInterval(heartbeatHandle)
  timerHandle = setInterval(async () => {
    if (!running.value) return
    if (secondsLeft.value <= 1) {
      secondsLeft.value = 0
      running.value = false
      clearInterval(timerHandle)
      celebrate({ xp: 15, label: 'Sabha Focus Complete', tone: 'focus', intense: true })
      try {
        await api.post('/focus/sessions', {
          durationMinutes: selectedMinutes.value,
          label: `${room.title} — ${statusNote.value || 'Co-Focus'}`
        })
      } catch {
        // non-blocking
      }
      app.toast(`Completed ${selectedMinutes.value}m in ${room.title}! (+15 XP)`, 'success')
    } else {
      secondsLeft.value -= 1
    }
  }, 1000)

  heartbeatHandle = setInterval(() => {
    if (activeSlug.value) sendHeartbeat(activeSlug.value)
  }, 30000)
}

async function leaveActiveRoom() {
  const prev = activeSlug.value
  activeSlug.value = ''
  running.value = false
  clearInterval(timerHandle)
  clearInterval(heartbeatHandle)
  if (prev) {
    try {
      const res = await api.post(`/rooms/${prev}/leave`)
      rooms.value = res.data.rooms || rooms.value
    } catch {
      // ignore
    }
  }
}

onMounted(loadRooms)
onUnmounted(() => {
  clearInterval(timerHandle)
  clearInterval(heartbeatHandle)
  if (activeSlug.value) {
    api.post(`/rooms/${activeSlug.value}/leave`).catch(() => {})
  }
})
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1>Dhyana Sabha — Co-Focus Rooms</h1>
        <p>Silent, camera-free virtual study halls. Feel quiet company while you do your deepest work.</p>
      </div>
      <button class="btn btn-outline btn-sm" :disabled="loading" @click="loadRooms">
        <HeritageIcon name="refresh" :size="14" /> Refresh Presence
      </button>
    </div>

    <div v-if="activeRoom" class="manuscript-panel active-room">
      <div class="active-room-top">
        <div>
          <span class="badge badge-gold">{{ activeRoom.activeCount }} focusing now</span>
          <h2 style="margin-top: 6px">{{ activeRoom.title }}</h2>
          <p class="muted">{{ statusNote || 'Deep Focus' }} · No webcams, pure presence</p>
        </div>
        <div class="sabha-clock">{{ formattedTimer }}</div>
      </div>

      <div class="active-room-actions">
        <button class="btn btn-primary btn-sm" @click="running = !running">
          {{ running ? 'Pause' : 'Resume' }}
        </button>
        <button class="btn btn-outline btn-sm" @click="leaveActiveRoom">Leave Room</button>
      </div>

      <SoundscapeMixer :initial-preset="activeRoom.preset || 'deep'" style="margin-top: 14px" />

      <div v-if="activeRoom.participants?.length" class="presence-chips">
        <span v-for="(p, idx) in activeRoom.participants" :key="idx" class="presence-pill">
          <span class="dot-live"></span>
          <strong>{{ p.displayName }}</strong> · {{ p.statusNote }}
        </span>
      </div>
    </div>

    <div class="surface-card card-pad room-setup">
      <div class="field" style="flex: 1; min-width: 200px">
        <label for="sabha-intent">What are you working on?</label>
        <input id="sabha-intent" v-model="statusNote" class="input" maxlength="80" placeholder="e.g., Polity revision, API build, Reading..." />
      </div>
      <div class="field" style="width: 140px">
        <label for="sabha-dur">Session</label>
        <select id="sabha-dur" v-model.number="selectedMinutes" class="select">
          <option :value="15">15 min</option>
          <option :value="25">25 min</option>
          <option :value="50">50 min</option>
          <option :value="90">90 min</option>
        </select>
      </div>
    </div>

    <div v-if="loading && !rooms.length" class="loading-state"><div class="spinner"></div></div>
    <div v-else class="rooms-grid">
      <article v-for="room in rooms" :key="room.slug" class="surface-card card-pad room-card">
        <div class="room-top">
          <span class="badge" :class="`badge-${room.pillar}`">{{ room.pillar }}</span>
          <span class="live-badge">
            <span class="dot-live"></span>
            {{ room.activeCount }} active
          </span>
        </div>
        <p class="sanskrit room-dev">{{ room.devanagari }}</p>
        <h3>{{ room.title }}</h3>
        <p class="muted">{{ room.description }}</p>
        <div class="room-foot">
          <button
            class="btn btn-sm"
            :class="activeSlug === room.slug ? 'btn-peacock' : 'btn-primary'"
            @click="joinRoom(room)"
          >
            {{ activeSlug === room.slug ? 'Restart Session' : `Join ${selectedMinutes}m Sprint` }}
          </button>
        </div>
      </article>
    </div>
  </div>
</template>

<style scoped>
.active-room {
  padding: 22px;
  margin-bottom: 18px;
}
.active-room-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}
.sabha-clock {
  font-size: clamp(2.2rem, 5vw, 3.2rem);
  font-weight: 800;
  color: var(--peacock);
  font-variant-numeric: tabular-nums;
}
.active-room-actions {
  display: flex;
  gap: 10px;
  margin-top: 12px;
}
.presence-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 14px;
}
.presence-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 11px;
  border-radius: 99px;
  background: var(--bg-surface);
  border: 1px solid var(--border);
  font-size: 0.78rem;
}
.room-setup {
  display: flex;
  gap: 14px;
  align-items: flex-end;
  flex-wrap: wrap;
  margin-bottom: 18px;
}
.rooms-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}
.room-card {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.room-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.live-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 0.78rem;
  font-weight: 600;
  color: var(--text-secondary);
}
.dot-live {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #2f855a;
}
.room-dev {
  color: var(--sindoor);
  font-size: 0.96rem;
}
.muted {
  color: var(--text-secondary);
  font-size: 0.87rem;
}
.room-foot {
  margin-top: auto;
  padding-top: 8px;
}
@media (max-width: 720px) {
  .rooms-grid {
    grid-template-columns: 1fr;
  }
}
</style>
