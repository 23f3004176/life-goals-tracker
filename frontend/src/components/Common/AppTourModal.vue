<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'

const props = defineProps({
  open: { type: Boolean, default: false }
})
const emit = defineEmits(['close', 'complete'])
const router = useRouter()

const STEPS = [
  {
    key: 'welcome',
    badge: 'Step 1 of 6 · Welcome',
    icon: 'sparkles',
    title: 'Welcome to Sankalp (संकल्प)',
    sanskrit: 'धर्म · अर्थ · काम · मोक्ष',
    summary:
      'A calm, ad-free personal operating system grounded in the four Purusharthas — helping you build steady clarity instead of burnout.',
    highlights: [
      'Organize every life goal across Dharma, Artha, Kama, and Moksha',
      'Zero ads, zero guilt streaks, full data export anytime',
      'Switch between 9 Indian languages + English from the menu'
    ],
    route: '/app/dashboard',
    ctaLabel: 'Open Dashboard'
  },
  {
    key: 'dashboard',
    badge: 'Step 2 of 6 · Daily Flow',
    icon: 'sun',
    title: 'Your Daily Cockpit & Akhand Diya',
    sanskrit: 'दिनचर्या',
    summary:
      'See today’s rituals at a glance, watch your brass Akhand Diya glow brighter as you show up, and flow calmly through Morning → Night blocks.',
    highlights: [
      'Move any ritual between Morning, Afternoon, Evening, or Night with arrows',
      'Kshama Comeback card gently brings you back after a missed day',
      'Tap the Focus 25m chip or Ctrl/Cmd+K to jump anywhere fast'
    ],
    route: '/app/dashboard',
    ctaLabel: 'Go to Dashboard'
  },
  {
    key: 'goals',
    badge: 'Step 3 of 6 · Goals',
    icon: 'target',
    title: 'Sankalp Patra — Goals & Kanban',
    sanskrit: 'संकल्प पत्र',
    summary:
      'Break big ambitions into calm milestones, switch between List and Kanban board views, or share a read-only progress card with friends.',
    highlights: [
      'Smart AI Decomposer turns one wish into milestones & habits',
      'Export/import CSV & JSON or enable a private share link',
      'Adopt ready-made roadmaps from Community Blueprints'
    ],
    route: '/app/goals',
    ctaLabel: 'Explore Goals'
  },
  {
    key: 'sadhana',
    badge: 'Step 4 of 6 · Rituals',
    icon: 'flame',
    title: 'Daily Sadhana & 365-Day Heatmap',
    sanskrit: 'साधना',
    summary:
      'Build lasting habits with built-in grace days and a 2-minute “busy-day floor” so chaotic weeks never break your confidence.',
    highlights: [
      'Pair rituals with habit stacking cues (“After I ___, I will ___”)',
      'Visual 365-day consistency heatmap across all pillars',
      'Every check-in works offline and syncs automatically later'
    ],
    route: '/app/sadhana',
    ctaLabel: 'Open Sadhana'
  },
  {
    key: 'rooms',
    badge: 'Step 5 of 6 · Focus',
    icon: 'clock',
    title: 'Dhyana Focus & Silent Co-Focus Rooms',
    sanskrit: 'ध्यान सभा',
    summary:
      'Work deeply with procedural Tanpura, Monsoon Rain, and singing-bowl soundscapes — alone or silently alongside others in Dhyana Sabha.',
    highlights: [
      'Zero webcams, zero noisy chat — send silent 🙏 🔥 🌸 encouragement',
      'Keeps your phone screen awake during active focus sprints',
      'Daily 06:00 AM IST global dawn sprint countdown'
    ],
    route: '/app/rooms',
    ctaLabel: 'Visit Focus Rooms'
  },
  {
    key: 'journal',
    badge: 'Step 6 of 6 · Reflection & Setup',
    icon: 'scroll',
    title: 'Swadhyaya Journal, Coach & Settings',
    sanskrit: 'स्वाध्याय',
    summary:
      'Capture gratitude with voice or text, talk with your 3-turn Coach powered by 30-day memory, and personalize skins, calendar sync & tokens.',
    highlights: [
      'Export journals as Markdown for Obsidian or Notion',
      'Subscribe to your live webcal:// calendar feed & GitHub streak badge',
      'Replay this preview anytime from “App Tour” in the sidebar'
    ],
    route: '/app/journal',
    ctaLabel: 'Open Journal'
  }
]

const stepIndex = ref(0)
const current = computed(() => STEPS[stepIndex.value])
const isFirst = computed(() => stepIndex.value === 0)
const isLast = computed(() => stepIndex.value === STEPS.length - 1)

watch(
  () => props.open,
  (val) => {
    if (val) stepIndex.value = 0
  }
)

function prev() {
  if (!isFirst.value) stepIndex.value -= 1
}

function next() {
  if (!isLast.value) stepIndex.value += 1
  else finish()
}

function skip() {
  emit('complete')
  emit('close')
}

function finish() {
  emit('complete')
  emit('close')
}

function jumpToCurrent() {
  const target = current.value.route
  emit('complete')
  emit('close')
  router.push(target)
}

function onKeydown(e) {
  if (!props.open) return
  if (e.key === 'Escape') skip()
  else if (e.key === 'ArrowRight') next()
  else if (e.key === 'ArrowLeft') prev()
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onUnmounted(() => window.removeEventListener('keydown', onKeydown))
</script>

<template>
  <transition name="tour-fade">
    <div
      v-if="open"
      class="tour-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label="Sankalp app preview tour"
      @click.self="skip"
    >
      <div class="tour-card">
        <div class="tour-top">
          <span class="badge badge-gold">{{ current.badge }}</span>
          <button type="button" class="btn btn-ghost btn-sm" @click="skip" aria-label="Skip app tour">
            Skip Preview
          </button>
        </div>

        <div class="tour-hero">
          <div class="tour-icon-wrap">
            <HeritageIcon :name="current.icon" :size="28" />
          </div>
          <div>
            <p class="tour-sanskrit sanskrit">{{ current.sanskrit }}</p>
            <h2>{{ current.title }}</h2>
          </div>
        </div>

        <p class="tour-summary">{{ current.summary }}</p>

        <ul class="tour-list">
          <li v-for="(item, idx) in current.highlights" :key="idx">
            <span class="tour-check" aria-hidden="true">✓</span>
            <span>{{ item }}</span>
          </li>
        </ul>

        <div class="tour-dots" role="tablist" aria-label="Tour steps">
          <button
            v-for="(st, idx) in STEPS"
            :key="st.key"
            type="button"
            class="tour-dot"
            :class="{ active: idx === stepIndex, done: idx < stepIndex }"
            :aria-label="`Go to step ${idx + 1}: ${st.title}`"
            @click="stepIndex = idx"
          ></button>
        </div>

        <div class="tour-actions">
          <div class="tour-nav-left">
            <button type="button" class="btn btn-outline btn-sm" :disabled="isFirst" @click="prev">
              ← Back
            </button>
            <button type="button" class="btn btn-ghost btn-sm" @click="jumpToCurrent">
              {{ current.ctaLabel }} ↗
            </button>
          </div>
          <button type="button" class="btn btn-primary btn-sm" @click="next">
            {{ isLast ? 'Start My Sankalp ✓' : 'Next →' }}
          </button>
        </div>
      </div>
    </div>
  </transition>
</template>

<style scoped>
.tour-backdrop {
  position: fixed;
  inset: 0;
  z-index: 1100;
  background: rgba(15, 23, 24, 0.62);
  backdrop-filter: blur(4px);
  -webkit-backdrop-filter: blur(4px);
  display: grid;
  place-items: center;
  padding: 16px;
}
.tour-card {
  width: 100%;
  max-width: 540px;
  max-height: calc(100dvh - 32px);
  overflow-y: auto;
  background: var(--bg-surface);
  border: 1px solid color-mix(in srgb, var(--gold) 45%, var(--border));
  border-radius: 20px;
  padding: 24px;
  box-shadow: var(--shadow-lg);
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.tour-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
}
.tour-hero {
  display: flex;
  align-items: center;
  gap: 14px;
}
.tour-icon-wrap {
  width: 54px;
  height: 54px;
  border-radius: 16px;
  flex-shrink: 0;
  display: grid;
  place-items: center;
  background: linear-gradient(135deg, color-mix(in srgb, var(--gold) 24%, var(--bg-surface)), color-mix(in srgb, var(--sindoor) 12%, var(--bg-surface)));
  color: var(--sindoor);
  border: 1px solid color-mix(in srgb, var(--gold) 40%, var(--border));
}
.tour-sanskrit {
  font-size: 0.85rem;
  color: var(--sindoor);
  font-weight: 600;
  margin-bottom: 2px;
}
.tour-hero h2 {
  font-size: 1.32rem;
  line-height: 1.25;
}
.tour-summary {
  color: var(--text-secondary);
  font-size: 0.94rem;
  line-height: 1.55;
}
.tour-list {
  list-style: none;
  margin: 0;
  padding: 12px 14px;
  border-radius: 14px;
  background: var(--bg-inset);
  border: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.tour-list li {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  font-size: 0.86rem;
  color: var(--text-primary);
}
.tour-check {
  color: var(--tulsi);
  font-weight: 700;
  flex-shrink: 0;
}
.tour-dots {
  display: flex;
  justify-content: center;
  gap: 8px;
}
.tour-dot {
  width: 10px;
  height: 10px;
  border-radius: 99px;
  border: 0;
  padding: 0;
  background: var(--border-strong);
  cursor: pointer;
  transition: width 0.2s ease, background-color 0.2s ease;
}
.tour-dot.done {
  background: color-mix(in srgb, var(--gold) 65%, var(--border));
}
.tour-dot.active {
  width: 26px;
  background: var(--sindoor);
}
.tour-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.tour-nav-left {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}
.tour-fade-enter-active,
.tour-fade-leave-active {
  transition: opacity 0.2s ease;
}
.tour-fade-enter-from,
.tour-fade-leave-to {
  opacity: 0;
}
@media (max-width: 480px) {
  .tour-card {
    padding: 18px;
    gap: 13px;
  }
  .tour-hero h2 {
    font-size: 1.16rem;
  }
}
</style>
