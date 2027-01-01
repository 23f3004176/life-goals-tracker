<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import api, { extractError } from '@/services/api'
import { useAppStore } from '@/stores/app'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'
import SoundscapeMixer from '@/components/Common/SoundscapeMixer.vue'
import SankalpLoader from '@/components/Common/SankalpLoader.vue'
import { celebrate } from '@/utils/celebrate'
import { playTempleBell } from '@/utils/soundscape'
import { acquireWakeLock, releaseWakeLock } from '@/utils/wakeLock'
import { track } from '@/utils/telemetry'
import { t } from '@/utils/i18n'

const app = useAppStore()
const rooms = ref([])
const nextGlobalSprint = ref(null)
const loading = ref(false)
const activeSlug = ref('')
const statusNote = ref('Deep Focus')
const selectedMinutes = ref(25)
const secondsLeft = ref(25 * 60)
const running = ref(false)
const floatingReactions = ref([])
let reactionSeq = 0
let lastEventId = 0
let timerHandle = null
let heartbeatHandle = null
let eventsHandle = null

function spawnReaction(glyph) {
  const id = ++reactionSeq
  const left = 18 + Math.round(Math.random() * 64)
  floatingReactions.value.push({ id, glyph, left })
  setTimeout(() => {
    floatingReactions.value = floatingReactions.value.filter((r) => r.id !== id)
  }, 1900)
}

async function sendReaction(glyph) {
  spawnReaction(glyph)
  if (!activeSlug.value) return
  try {
    const res = await api.post(`/rooms/${activeSlug.value}/react`, { glyph })
    if (res.data?.reaction?.id && res.data.reaction.id > lastEventId) {
      lastEventId = res.data.reaction.id
    }
  } catch {
    // non-blocking optimistic reaction
  }
}

async function pollRoomEvents() {
  if (!activeSlug.value) return
  try {
    const res = await api.get(`/rooms/${activeSlug.value}/events`, {
      params: { since_id: lastEventId }
    })
    const list = res.data?.reactions || []
    for (const ev of list) {
      if (ev.id > lastEventId) lastEventId = ev.id
      spawnReaction(ev.glyph)
    }
  } catch {
    // silent polling retry
  }
}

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
    nextGlobalSprint.value = res.data.nextGlobalSprint || null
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
    if (res.data.nextGlobalSprint) nextGlobalSprint.value = res.data.nextGlobalSprint
  } catch {
    // non-fatal presence refresh
  }
}

function toggleRoomRunning() {
  running.value = !running.value
  if (running.value) acquireWakeLock()
  else releaseWakeLock()
}

const roomBusy = ref(false)
async function joinRoom(room) {
  if (roomBusy.value) return
  roomBusy.value = true
  activeSlug.value = room.slug
  secondsLeft.value = selectedMinutes.value * 60
  running.value = true
  lastEventId = 0
  acquireWakeLock()
  playTempleBell()
  track('room_joined', { room: room.slug })
  try {
    await sendHeartbeat(room.slug)
  } finally {
    roomBusy.value = false
  }

  clearInterval(timerHandle)
  clearInterval(heartbeatHandle)
  clearInterval(eventsHandle)
  timerHandle = setInterval(async () => {
    if (!running.value) return
    if (secondsLeft.value <= 1) {
      secondsLeft.value = 0
      running.value = false
      releaseWakeLock()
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

  eventsHandle = setInterval(pollRoomEvents, 5000)
}

async function leaveActiveRoom() {
  if (roomBusy.value) return
  roomBusy.value = true
  const prev = activeSlug.value
  activeSlug.value = ''
  running.value = false
  releaseWakeLock()
  clearInterval(timerHandle)
  clearInterval(heartbeatHandle)
  clearInterval(eventsHandle)
  try {
    if (prev) {
      const res = await api.post(`/rooms/${prev}/leave`)
      rooms.value = res.data.rooms || rooms.value
    }
  } catch {
    // ignore
  } finally {
    roomBusy.value = false
  }
}

onMounted(loadRooms)
onUnmounted(() => {
  releaseWakeLock()
  clearInterval(timerHandle)
  clearInterval(heartbeatHandle)
  clearInterval(eventsHandle)
  if (activeSlug.value) {
    api.post(`/rooms/${activeSlug.value}/leave`).catch(() => {})
  }
})
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1>{{ t('rooms_title') }}</h1>
        <p>{{ t('rooms_sub') }}</p>
      </div>
      <button class="btn btn-outline btn-sm" :disabled="loading" @click="loadRooms">
        <HeritageIcon name="refresh" :size="14" /> {{ t('btn_refresh') }}
      </button>
    </div>

    <div v-if="nextGlobalSprint" class="surface-card card-pad" style="margin-bottom: 14px; display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap">
      <div>
        <span class="badge badge-gold">Daily Global Ritual</span>
        <strong style="margin-left: 8px">{{ nextGlobalSprint.title || 'Global Brahma Muhurta Sprint' }}</strong>
      </div>
      <span class="muted" style="font-size: 0.84rem">
        {{ nextGlobalSprint.timeIst || '06:00 AM IST daily' }}
        <template v-if="nextGlobalSprint.minutesUntil">
          · in {{ Math.floor(nextGlobalSprint.minutesUntil / 60) }}h {{ nextGlobalSprint.minutesUntil % 60 }}m
        </template>
      </span>
    </div>

    <div v-if="activeRoom" class="manuscript-panel active-room">
      <div class="reaction-stage" aria-hidden="true">
        <span
          v-for="r in floatingReactions"
          :key="r.id"
          class="reaction-float"
          :style="{ left: r.left + '%' }"
        >{{ r.glyph }}</span>
      </div>
      <div class="active-room-top">
        <div>
          <span class="badge badge-gold">{{ activeRoom.activeCount }} focusing now</span>
          <h2 style="margin-top: 6px">{{ activeRoom.title }}</h2>
          <p class="muted">{{ statusNote || 'Deep Focus' }} · No webcams, pure presence</p>
        </div>
        <div class="sabha-clock">{{ formattedTimer }}</div>
      </div>

      <div class="active-room-actions" style="flex-wrap: wrap; align-items: center">
        <button class="btn btn-primary btn-sm" @click="toggleRoomRunning">
          {{ running ? 'Pause' : 'Resume' }}
        </button>
        <button class="btn btn-outline btn-sm" @click="leaveActiveRoom">Leave Room</button>
        <div class="silent-reactions" role="group" aria-label="Send silent encouragement">
          <button type="button" class="react-btn" title="Respectful bow" @click="sendReaction('🙏')">🙏</button>
          <button type="button" class="react-btn" title="Keep the flame steady" @click="sendReaction('🔥')">🔥</button>
          <button type="button" class="react-btn" title="Calm bloom" @click="sendReaction('🌸')">🌸</button>
        </div>
      </div>

      <SoundscapeMixer :initial-preset="activeRoom.preset || 'deep'" style="margin-top: 14px" />

      <div v-if="activeRoom.participants?.length" class="presence-chips">
        <span v-for="(p, idx) in activeRoom.participants" :key="idx" class="presence-pill">
          <span class="dot-live"></span>
          <strong>{{ p.displayName }}</strong> · {{ p.statusNote }}
        </span>
      </div>
    </div>

    <div class="surface-card card-pad room-setup" style="align-items: flex-end">
      <div class="field" style="flex: 1; min-width: 200px">
        <label for="sabha-intent">What are you working on?</label>
        <input id="sabha-intent" v-model="statusNote" class="input" maxlength="80" placeholder="e.g., Polity revision, API build, Reading..." style="height: 42px" />
      </div>
      <div class="field" style="width: 140px">
        <label for="sabha-dur">Session</label>
        <select id="sabha-dur" v-model.number="selectedMinutes" class="select" style="height: 42px">
          <option :value="15">15 min</option>
          <option :value="25">25 min</option>
          <option :value="50">50 min</option>
          <option :value="90">90 min</option>
        </select>
      </div>
    </div>

    <SankalpLoader
      v-if="loading && !rooms.length"
      variant="cards"
      :count="4"
      title="Entering Dhyana Sabha…"
    />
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
  position: relative;
  overflow: hidden;
  padding: 22px;
  margin-bottom: 18px;
}
.reaction-stage {
  position: absolute;
  inset: 0;
  pointer-events: none;
  overflow: hidden;
}
.reaction-float {
  position: absolute;
  bottom: 16px;
  font-size: 1.5rem;
  animation: float-up 1.9s ease-out forwards;
}
@keyframes float-up {
  0% { opacity: 0.95; transform: translateY(0) scale(0.9); }
  100% { opacity: 0; transform: translateY(-130px) scale(1.25); }
}
.silent-reactions {
  display: inline-flex;
  gap: 6px;
  margin-left: auto;
}
.react-btn {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  border: 1px solid var(--border-strong);
  background: var(--bg-surface);
  font-size: 1rem;
  transition: transform var(--t-fast);
}
.react-btn:hover {
  transform: scale(1.12);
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
