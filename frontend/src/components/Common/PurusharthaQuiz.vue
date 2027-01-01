<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api, { extractError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useAppStore } from '@/stores/app'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'

const emit = defineEmits(['start-demo'])
const router = useRouter()
const auth = useAuthStore()
const app = useAppStore()
const bundleBusy = ref(false)
const STORAGE_KEY = 'sankalp_quiz_result'

const QUESTIONS = [
  {
    key: 'dharma',
    label: 'Dharma · Purpose & Duty',
    devanagari: 'धर्म',
    color: '#9C4221',
    prompt: 'How clearly do your daily actions reflect what truly matters to you?',
    options: [
      { score: 1, text: 'Often drifting or reactive' },
      { score: 2, text: 'Some clarity, inconsistent' },
      { score: 3, text: 'Mostly intentional' },
      { score: 4, text: 'Deeply anchored daily' }
    ]
  },
  {
    key: 'artha',
    label: 'Artha · Craft & Stability',
    devanagari: 'अर्थ',
    color: '#B7791F',
    prompt: 'How steady are your focused work, learning, and financial habits?',
    options: [
      { score: 1, text: 'Scattered or stressed' },
      { score: 2, text: 'Building momentum' },
      { score: 3, text: 'Steady & improving' },
      { score: 4, text: 'Calm & compounding' }
    ]
  },
  {
    key: 'kama',
    label: 'Kama · Vitality & Joy',
    devanagari: 'काम',
    color: '#1F6F5F',
    prompt: 'How well are you tending your health, rest, creativity, and joy?',
    options: [
      { score: 1, text: 'Running on empty' },
      { score: 2, text: 'Neglected on busy days' },
      { score: 3, text: 'Balanced most weeks' },
      { score: 4, text: 'Energized & playful' }
    ]
  },
  {
    key: 'moksha',
    label: 'Moksha · Stillness & Growth',
    devanagari: 'मोक्ष',
    color: '#2B4C7E',
    prompt: 'How often do you pause for silence, reflection, or gratitude?',
    options: [
      { score: 1, text: 'Rarely find quiet time' },
      { score: 2, text: 'Once in a while' },
      { score: 3, text: 'Several times a week' },
      { score: 4, text: 'A daily sanctuary' }
    ]
  }
]

const RECOMMENDATIONS = {
  dharma: {
    challenge: '21-Day Brahma Muhurta',
    tip: 'Protect 20 quiet morning minutes for your most meaningful vow before opening any feed.'
  },
  artha: {
    challenge: '108-Day Craft & Deep Work',
    tip: 'Anchor one distraction-free 45-minute Ekagrata block each day toward your finest work.'
  },
  kama: {
    challenge: '30-Day Phone-Free Mornings',
    tip: 'Guard your energy and rest with movement, sunlight, and phone-free first mornings.'
  },
  moksha: {
    challenge: '40-Day Daily Swadhyaya',
    tip: 'Close each evening with three calm lines of gratitude and reflection in Swadhyaya.'
  }
}

const step = ref(0)
const answers = ref({ dharma: 0, artha: 0, kama: 0, moksha: 0 })
const completed = ref(false)

onMounted(() => {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (raw) {
      const parsed = JSON.parse(raw)
      if (parsed && parsed.answers) {
        answers.value = { ...answers.value, ...parsed.answers }
        if (parsed.completed) completed.value = true
      }
    }
  } catch {
    // ignore storage errors
  }
})

function pick(qKey, score) {
  answers.value[qKey] = score
  if (step.value < QUESTIONS.length - 1) {
    step.value += 1
  } else {
    completed.value = true
    try {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({ answers: answers.value, completed: true, savedAt: new Date().toISOString() })
      )
    } catch {
      // ignore storage errors
    }
  }
}

function retake() {
  answers.value = { dharma: 0, artha: 0, kama: 0, moksha: 0 }
  step.value = 0
  completed.value = false
  try {
    localStorage.removeItem(STORAGE_KEY)
  } catch {
    // ignore
  }
}

const bars = computed(() =>
  QUESTIONS.map((q) => ({
    key: q.key,
    label: q.label.split(' · ')[0],
    devanagari: q.devanagari,
    color: q.color,
    score: answers.value[q.key] || 0,
    pct: Math.round(((answers.value[q.key] || 0) / 4) * 100)
  }))
)

const weakest = computed(() => {
  const sorted = [...bars.value].sort((a, b) => a.score - b.score)
  return sorted[0] || bars.value[0]
})

const strongest = computed(() => {
  const sorted = [...bars.value].sort((a, b) => b.score - a.score)
  return sorted[0] || bars.value[0]
})

const avgScore = computed(() => {
  const sum = bars.value.reduce((acc, b) => acc + b.pct, 0)
  return Math.round(sum / bars.value.length)
})

const rec = computed(() => RECOMMENDATIONS[weakest.value?.key || 'dharma'])

async function addStarterBundle() {
  const pillar = weakest.value?.key || 'dharma'
  if (!auth.isAuthenticated) {
    app.toast('Create a free account to add this tailored starter bundle!', 'info')
    router.push({ name: 'register' })
    return
  }
  bundleBusy.value = true
  try {
    await api.post('/ai/starter-bundle', { pillar })
    app.toast(`Added 1 goal + 2 micro-habits for ${weakest.value?.label || pillar}!`, 'success')
    router.push('/app/dashboard')
  } catch (err) {
    app.toast(extractError(err, 'Could not add starter bundle.'), 'error')
  } finally {
    bundleBusy.value = false
  }
}

function downloadStoryCard() {
  const canvas = document.createElement('canvas')
  canvas.width = 1080
  canvas.height = 1920
  const ctx = canvas.getContext('2d')
  if (!ctx) return

  const grad = ctx.createLinearGradient(0, 0, 0, 1920)
  grad.addColorStop(0, '#143B40')
  grad.addColorStop(0.55, '#0F2A2E')
  grad.addColorStop(1, '#091A1D')
  ctx.fillStyle = grad
  ctx.fillRect(0, 0, 1080, 1920)

  ctx.strokeStyle = '#D9AA4E'
  ctx.lineWidth = 8
  ctx.strokeRect(56, 56, 968, 1808)
  ctx.strokeStyle = 'rgba(217, 170, 78, 0.35)'
  ctx.lineWidth = 2
  ctx.strokeRect(76, 76, 928, 1768)

  ctx.textAlign = 'center'
  ctx.fillStyle = '#F0CA72'
  ctx.font = 'bold 34px Georgia, serif'
  ctx.fillText('पुरुषार्थ संतुलन', 540, 220)

  ctx.fillStyle = '#FFF6E5'
  ctx.font = 'bold 64px Georgia, serif'
  ctx.fillText('My Purushartha Balance', 540, 320)

  ctx.fillStyle = '#D9AA4E'
  ctx.font = 'bold 124px Georgia, serif'
  ctx.fillText(`${avgScore.value}%`, 540, 500)

  ctx.fillStyle = '#E6D7BE'
  ctx.font = '32px sans-serif'
  ctx.fillText('Harmony Index · Self-Assessment', 540, 565)

  // Horizontal pillar bars
  let y = 720
  for (const b of bars.value) {
    ctx.textAlign = 'left'
    ctx.fillStyle = '#FFF6E5'
    ctx.font = 'bold 38px Georgia, serif'
    ctx.fillText(`${b.label} (${b.devanagari})`, 140, y)

    ctx.textAlign = 'right'
    ctx.fillStyle = '#F0CA72'
    ctx.fillText(`${b.pct}%`, 940, y)

    ctx.fillStyle = 'rgba(255, 246, 229, 0.14)'
    ctx.fillRect(140, y + 26, 800, 34)
    ctx.fillStyle = b.color
    ctx.fillRect(140, y + 26, Math.round(800 * (b.pct / 100)), 34)
    y += 170
  }

  ctx.textAlign = 'center'
  ctx.fillStyle = 'rgba(217, 170, 78, 0.16)'
  ctx.fillRect(140, 1420, 800, 220)
  ctx.fillStyle = '#F0CA72'
  ctx.font = 'bold 28px sans-serif'
  ctx.fillText(`LEADING: ${strongest.value.label.toUpperCase()} · NURTURE NEXT: ${weakest.value.label.toUpperCase()}`, 540, 1495)

  ctx.fillStyle = '#FFF6E5'
  ctx.font = 'italic 34px Georgia, serif'
  ctx.fillText(`Recommended: ${rec.value.challenge}`, 540, 1570)

  ctx.fillStyle = '#CBBDA6'
  ctx.font = '28px Georgia, serif'
  ctx.fillText('sankalp · Calm Life OS', 540, 1780)

  const link = document.createElement('a')
  link.download = 'sankalp-purushartha-story.png'
  link.href = canvas.toDataURL('image/png')
  if (typeof navigator !== 'undefined' && typeof navigator.share === 'function' && typeof File !== 'undefined' && canvas.toBlob) {
    canvas.toBlob(async (blob) => {
      if (!blob) return link.click()
      const file = new File([blob], 'sankalp-purushartha-story.png', { type: 'image/png' })
      try {
        if (!navigator.canShare || navigator.canShare({ files: [file] })) {
          await navigator.share({ title: 'My Purushartha Balance', text: 'Check your calm life balance on Sankalp!', files: [file] })
          return
        }
      } catch (err) {
        if (err?.name === 'AbortError') return
      }
      link.click()
    }, 'image/png')
  } else {
    link.click()
  }
}
</script>

<template>
  <div class="quiz-card manuscript-panel">
    <div class="quiz-head">
      <div>
        <span class="badge badge-gold">60-Second Self-Check · No Signup</span>
        <h3 style="margin-top: 8px">Discover Your Purushartha Balance</h3>
      </div>
      <button v-if="completed" class="btn btn-ghost btn-sm" @click="retake">
        <HeritageIcon name="refresh" :size="14" /> Retake
      </button>
    </div>

    <div v-if="!completed" class="quiz-body">
      <div class="quiz-dots" role="tablist" aria-label="Quiz progress">
        <button
          v-for="(q, idx) in QUESTIONS"
          :key="q.key"
          type="button"
          class="quiz-dot"
          :class="{ active: idx === step, done: answers[q.key] > 0 }"
          @click="step = idx"
          :aria-label="`Question ${idx + 1}: ${q.label}`"
        ></button>
      </div>

      <div class="q-meta">
        <span class="badge" :class="`badge-${QUESTIONS[step].key}`" style="text-transform: none">{{ QUESTIONS[step].label }}</span>
        <span class="sanskrit q-dev">{{ QUESTIONS[step].devanagari }}</span>
      </div>
      <p class="q-prompt editorial-serif">{{ QUESTIONS[step].prompt }}</p>
      <div class="q-options">
        <button
          v-for="opt in QUESTIONS[step].options"
          :key="opt.score"
          type="button"
          class="q-opt"
          :class="{ selected: answers[QUESTIONS[step].key] === opt.score }"
          @click="pick(QUESTIONS[step].key, opt.score)"
        >
          <span class="q-num">{{ opt.score }}</span>
          <span>{{ opt.text }}</span>
        </button>
      </div>
    </div>

    <div v-else class="quiz-result">
      <div class="res-summary">
        <div class="res-score">
          <strong>{{ avgScore }}%</strong>
          <span>Balance Index</span>
        </div>
        <div class="res-copy">
          <p class="res-lead">
            Strongest in <strong>{{ strongest.label }}</strong> · Ready to nurture
            <strong>{{ weakest.label }}</strong> next.
          </p>
          <p class="res-tip">{{ rec.tip }}</p>
          <span class="badge badge-artha">Suggested Vrata: {{ rec.challenge }}</span>
        </div>
      </div>

      <div class="res-bars">
        <div v-for="b in bars" :key="b.key" class="res-bar-row">
          <div class="res-bar-label">
            <span>{{ b.label }}</span>
            <strong>{{ b.pct }}%</strong>
          </div>
          <div class="progress-track" style="height: 8px">
            <div class="progress-fill" :style="{ width: b.pct + '%', background: b.color }"></div>
          </div>
        </div>
      </div>

      <div class="res-actions">
        <button
          type="button"
          class="btn btn-primary btn-sm"
          :disabled="bundleBusy"
          @click="addStarterBundle"
        >
          {{ bundleBusy ? 'Adding Bundle...' : `Add ${weakest.label} Starter Bundle` }}
        </button>
        <button type="button" class="btn btn-peacock btn-sm" @click="downloadStoryCard">
          <HeritageIcon name="download" :size="14" /> Download 9:16 Story Card
        </button>
        <router-link to="/register" class="btn btn-outline btn-sm">
          Save Plan Free <HeritageIcon name="arrow-right" :size="14" />
        </router-link>
        <button type="button" class="btn btn-ghost btn-sm" @click="emit('start-demo')">
          Try Demo Workspace
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.quiz-card {
  padding: 24px;
}
.quiz-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 16px;
}
.quiz-head h3 {
  font-size: 1.25rem;
}
.quiz-dots {
  display: flex;
  gap: 8px;
  margin-bottom: 16px;
}
.quiz-dot {
  flex: 1;
  height: 5px;
  border-radius: 99px;
  border: 0;
  background: var(--border);
  cursor: pointer;
  transition: background 0.2s;
}
.quiz-dot.done {
  background: color-mix(in srgb, var(--gold) 70%, transparent);
}
.quiz-dot.active {
  background: var(--sindoor);
}
.q-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}
.q-dev {
  color: var(--sindoor);
  font-size: 1.05rem;
}
.q-prompt {
  font-size: 1.15rem;
  color: var(--text-primary);
  margin-bottom: 14px;
}
.q-options {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}
.q-opt {
  display: flex;
  align-items: center;
  gap: 10px;
  text-align: left;
  padding: 12px 14px;
  border-radius: 12px;
  border: 1px solid var(--border);
  background: var(--bg-surface);
  color: var(--text-primary);
  font-weight: 600;
  font-size: 0.9rem;
  cursor: pointer;
  transition: all 0.16s ease;
}
.q-opt:hover,
.q-opt.selected {
  border-color: var(--sindoor);
  background: color-mix(in srgb, var(--sindoor) 8%, var(--bg-surface));
}
.q-num {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: var(--bg-surface-muted);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 0.78rem;
  font-weight: 700;
  flex-shrink: 0;
}
.res-summary {
  display: flex;
  gap: 18px;
  align-items: center;
  margin-bottom: 16px;
}
.res-score {
  min-width: 92px;
  text-align: center;
  padding: 12px;
  border-radius: 14px;
  background: color-mix(in srgb, var(--peacock) 10%, var(--bg-surface));
  border: 1px solid color-mix(in srgb, var(--gold) 45%, var(--border));
}
.res-score strong {
  display: block;
  font-size: 1.7rem;
  color: var(--peacock);
  line-height: 1.1;
}
.res-score span {
  font-size: 0.7rem;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.04em;
}
.res-lead {
  font-size: 0.94rem;
  color: var(--text-primary);
  margin-bottom: 4px;
}
.res-tip {
  font-size: 0.85rem;
  color: var(--text-secondary);
  margin-bottom: 8px;
}
.res-bars {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px 18px;
  margin-bottom: 18px;
}
.res-bar-label {
  display: flex;
  justify-content: space-between;
  font-size: 0.82rem;
  margin-bottom: 5px;
  color: var(--text-secondary);
}
.res-actions {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}
@media (max-width: 640px) {
  .q-options,
  .res-bars {
    grid-template-columns: 1fr;
  }
  .res-summary {
    flex-direction: column;
    align-items: flex-start;
  }
}
</style>
