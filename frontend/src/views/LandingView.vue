<script setup>
import { ref, computed, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useAppStore, PILLARS } from '@/stores/app'
import BrandCrest from '@/components/Common/BrandCrest.vue'
import HeritageIcon from '@/components/Common/HeritageIcon.vue'
import LotusDivider from '@/components/Common/LotusDivider.vue'
import PurusharthaQuiz from '@/components/Common/PurusharthaQuiz.vue'
import LanguagePicker from '@/components/Common/LanguagePicker.vue'
import { t } from '@/utils/i18n'

const router = useRouter()
const auth = useAuthStore()
const app = useAppStore()

// Lightweight no-signup 5-minute breath preview timer (4-4-4-4 box breathing)
const breathOpen = ref(false)
const breathRunning = ref(false)
const breathLeft = ref(300)
let breathHandle = null

const breathFormatted = computed(() => {
  const m = Math.floor(breathLeft.value / 60)
  const s = breathLeft.value % 60
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
})

const breathCue = computed(() => {
  const phase = Math.floor((300 - breathLeft.value) / 4) % 4
  return ['Inhale gently · 4s', 'Hold softly · 4s', 'Exhale slowly · 4s', 'Rest in stillness · 4s'][phase]
})

function toggleBreath() {
  if (breathRunning.value) {
    clearInterval(breathHandle)
    breathRunning.value = false
    return
  }
  breathRunning.value = true
  breathHandle = setInterval(() => {
    if (breathLeft.value <= 1) {
      clearInterval(breathHandle)
      breathRunning.value = false
      breathLeft.value = 300
    } else {
      breathLeft.value -= 1
    }
  }, 1000)
}

function resetBreath() {
  clearInterval(breathHandle)
  breathRunning.value = false
  breathLeft.value = 300
}

onUnmounted(() => clearInterval(breathHandle))

const previewMilestones = ref([
  { id: 1, title: 'Define daily 5:30 AM Brahma Muhurta study rhythm', done: true },
  { id: 2, title: 'Complete core syllabus & handwritten revision scrolls', done: true },
  { id: 3, title: 'Log 21 consecutive mornings of Surya Namaskar', done: false },
  { id: 4, title: 'Finish weekly Swadhyaya reflection & mock review', done: false }
])

const previewProgress = computed(() => {
  const done = previewMilestones.value.filter((m) => m.done).length
  return Math.round((done / previewMilestones.value.length) * 100)
})

const openFaq = ref(0)
const faqs = [
  {
    q: 'What does "Sankalp" mean and how is it different from ordinary to-do lists?',
    a: 'In classical Indian wisdom, a Sankalp is a heartfelt, unwavering vow anchored in purpose rather than a frantic checklist. Sankalp organizes your ambitions holistically across Dharma, Artha, Kama, and Moksha so growth stays deeply balanced.'
  },
  {
    q: 'Do I need to pay or create an account just to try it?',
    a: 'No. Take the 60-second Purushartha Balance quiz and try the 5-minute breath timer right on this page without signing up. The core workspace, Vrata challenges, and exports are completely free.'
  },
  {
    q: 'How do Sangha circles protect my privacy?',
    a: 'Private journals and personal goals are never shared in a Sangha circle. Friends only see your display name, Tapasya rank, streak count, and today’s ritual completion percentage — plus a warm one-tap Shubhkamna nudge.'
  },
  {
    q: 'Is my data private, exportable, and usable offline?',
    a: 'Absolutely. Export your goals as CSV, JSON, or Calendar (.ics) files anytime, print clean manuscript reports, and log daily habits offline with automatic sync when you reconnect.'
  }
]

const stories = [
  {
    name: 'Ananya Iyer',
    role: 'Civil Services Aspirant · Bengaluru',
    quote: 'Pairing my study milestones with Brahma Muhurta Sadhana turned anxiety into calm, joyful discipline.'
  },
  {
    name: 'Rohan Kulkarni',
    role: 'Architect & Flautist · Pune',
    quote: 'Balancing Artha career goals alongside evening Bansuri riyaz reminded me why beauty belongs in every ambitious life.'
  },
  {
    name: 'Dr. Meera Nair',
    role: 'Cardiologist & Marathoner · Kochi',
    quote: 'Swadhyaya reflections gave me a quiet mirror each week. This feels crafted with rare dignity and warmth.'
  }
]

async function enterDemo(role = 'user') {
  try {
    await auth.demoLogin(role)
    app.toast(
      role === 'admin' ? 'Welcome to the Admin Sabha Console.' : 'Swagatam! Exploring Aspirant Demo.',
      'success'
    )
    router.push(role === 'admin' ? '/app/admin' : '/app/dashboard')
  } catch (err) {
    app.toast(err.message, 'error')
  }
}
</script>

<template>
  <div class="landing">
    <!-- Heritage Sticky Header -->
    <header class="land-nav">
      <div class="container nav-inner">
        <router-link to="/">
          <BrandCrest :size="38" />
        </router-link>
        <nav class="nav-links" aria-label="Landing navigation">
          <a href="#purushartha">Purushartha</a>
          <a href="#features">Features</a>
          <a href="#quiz">Balance Quiz</a>
          <a href="#stories">Aspirants</a>
          <a href="#faq">FAQ</a>
        </nav>
        <div class="nav-cta">
          <div class="nav-util">
            <LanguagePicker compact />
            <button
              class="icon-btn"
              @click="app.toggleTheme()"
              :aria-label="app.theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'"
            >
              <HeritageIcon :name="app.theme === 'dark' ? 'sun' : 'moon'" :size="17" />
            </button>
          </div>
          <div class="nav-auth">
            <template v-if="auth.isAuthenticated">
              <router-link :to="auth.isAdmin ? '/app/admin' : '/app/dashboard'" class="btn btn-primary btn-sm">
                Open Workspace →
              </router-link>
            </template>
            <template v-else>
              <router-link to="/login" class="btn btn-outline btn-sm">Sign In</router-link>
              <router-link to="/register" class="btn btn-primary btn-sm">Start Free</router-link>
            </template>
          </div>
        </div>
      </div>
    </header>

    <!-- Grand Heritage Hero -->
    <section class="hero-band">
      <div class="container hero-grid">
        <div class="hero-copy">
          <p class="hero-shloka sanskrit">उद्यमेन हि सिध्यन्ति कार्याणि न मनोरथैः</p>
          <h1>{{ t('hero_title') }}</h1>
          <p class="hero-desc">
            The calm, anti-hustle life OS inspired by timeless Indian wisdom.
            Balance <strong>Dharma, Artha, Kama &amp; Moksha</strong> with smart goal plans,
            gentle Sadhana streaks, voice-guided Swadhyaya, and mindful accountability circles.
          </p>
          <div class="hero-actions">
            <template v-if="app.demoEnabled">
              <button class="btn btn-primary btn-lg hero-cta-main" :disabled="auth.loading" @click="enterDemo('user')">
                <HeritageIcon name="sparkles" :size="18" />
                {{ t('cta_demo') }}
              </button>
              <a href="#quiz" class="btn btn-peacock btn-lg hero-cta-main">
                <HeritageIcon name="lotus" :size="18" />
                {{ t('cta_quiz') }}
              </a>
            </template>
            <template v-else>
              <router-link to="/register" class="btn btn-primary btn-lg hero-cta-main">Begin Your Sankalp</router-link>
              <a href="#quiz" class="btn btn-peacock btn-lg hero-cta-main">{{ t('cta_quiz') }}</a>
            </template>
            <button type="button" class="btn btn-outline btn-lg hero-cta-sub" @click="breathOpen = true">
              <HeritageIcon name="clock" :size="17" />
              {{ t('cta_breath') }}
            </button>
            <router-link to="/guest" class="btn btn-outline btn-lg hero-cta-sub">
              {{ t('cta_guest') }}
            </router-link>
          </div>
          <div class="hero-trust" aria-label="Core promises">
            <span class="trust-pill">Free Core</span>
            <span class="trust-pill">Private &amp; Exportable</span>
            <span class="trust-pill">Offline PWA</span>
            <span class="trust-pill">No Dark Patterns</span>
          </div>
        </div>

        <div class="hero-art-frame">
          <div class="jharokha-card">
            <img
              src="/images/hero-heritage.webp"
              alt="Classical Indian sandstone jharokha overlooking a tranquil lotus pond at sunrise with brass diya and scroll"
              fetchpriority="high"
            />
            <div class="art-caption">
              <span class="sanskrit">शुभ संकल्प</span>
              <span>Write your vow at dawn · Tend it with steady grace</span>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- Live Sanskrit Wisdom Strip -->
    <section v-if="app.currentQuote" class="wisdom-strip">
      <div class="container wisdom-inner">
        <div class="wisdom-text">
          <p class="wisdom-sk sanskrit">{{ app.currentQuote.sanskrit }}</p>
          <p class="wisdom-en editorial-serif">“{{ app.currentQuote.meaning }}” — <span>{{ app.currentQuote.source }}</span></p>
        </div>
        <button class="btn btn-outline-light btn-sm" @click="app.nextQuote()">
          <HeritageIcon name="refresh" :size="14" /> Next Verse
        </button>
      </div>
    </section>

    <!-- The Four Purusharthas -->
    <section id="purushartha" class="section">
      <div class="container">
        <div class="section-head">
          <LotusDivider label="Ancient Philosophy" compact />
          <h2>Organize Life Across the Four Purusharthas</h2>
          <p>
            Unlike rigid productivity apps that chase only hustle, Sankalp honors the complete
            classical Indian blueprint for a flourishing, dignified life.
          </p>
        </div>

        <div class="pillars-grid">
          <div
            v-for="p in PILLARS"
            :key="p.key"
            class="pillar-card surface-card interactive"
          >
            <div class="pillar-top">
              <span class="badge" :class="`badge-${p.key}`">{{ p.label }}</span>
              <span class="pillar-dev sanskrit">{{ p.devanagari }}</span>
            </div>
            <h3>{{ p.subtitle }}</h3>
            <p>{{ p.desc }}</p>
          </div>
        </div>
      </div>
    </section>

    <!-- Comprehensive Features -->
    <section id="features" class="section section-tint">
      <div class="container">
        <div class="section-head">
          <LotusDivider label="Calm Tools For Whole-Life Growth" compact />
          <h2>Every Tool You Need, Crafted With Warmth</h2>
          <p>Thoughtfully designed to build real consistency without noise, guilt, or hustle.</p>
        </div>

        <div class="features-grid">
          <div class="feat-card surface-card">
            <div class="feat-ico badge-dharma"><HeritageIcon name="sparkles" :size="20" /></div>
            <h3>Smart Sankalp Decomposer</h3>
            <p>Turn a fuzzy intention into a balanced pillar plan, five realistic milestones, and two daily rituals in one click.</p>
          </div>
          <div class="feat-card surface-card">
            <div class="feat-ico badge-kama"><HeritageIcon name="flame" :size="20" /></div>
            <h3>Gentle Sadhana Streaks</h3>
            <p>Interactive 7-day ritual grid with built-in grace days so life's busy seasons never wipe out your hard-won momentum.</p>
          </div>
          <div class="feat-card surface-card">
            <div class="feat-ico badge-moksha"><HeritageIcon name="book" :size="20" /></div>
            <h3>Voice-to-Swadhyaya</h3>
            <p>Speak or write daily reflections capturing gratitude, wins, and lessons — automatically linked to your Sankalp goals.</p>
          </div>
          <div class="feat-card surface-card">
            <div class="feat-ico badge-artha"><HeritageIcon name="users" :size="20" /></div>
            <h3>Vrata Challenges &amp; Sangha</h3>
            <p>Join 21, 30, 40, or 108-day Vrata vows with completion certificates and private invite-only circles that protect your journals.</p>
          </div>
          <div class="feat-card surface-card">
            <div class="feat-ico badge-dharma"><HeritageIcon name="chart" :size="20" /></div>
            <h3>Drishti &amp; Story Cards</h3>
            <p>Weekly Samiksha narrative, Tapasya rank progression, focus hours, and vertical 9:16 share cards you can save anywhere.</p>
          </div>
          <div class="feat-card surface-card">
            <div class="feat-ico badge-moksha"><HeritageIcon name="calendar" :size="20" /></div>
            <h3>Calendar, Offline &amp; More</h3>
            <p>Export recurring focus blocks as .ics files, log rituals offline, install the new-tab extension, or connect Telegram quick-log.</p>
          </div>
        </div>
      </div>
    </section>

    <!-- No-Signup Purushartha Balance Quiz -->
    <section id="quiz" class="section">
      <div class="container" style="max-width: 820px">
        <div class="section-head">
          <LotusDivider label="Try Before You Sign Up" compact />
          <h2>Check Your Balance in 60 Seconds</h2>
          <p>No account required. Get a personalized starting Vrata and a shareable 9:16 story card right now.</p>
        </div>
        <PurusharthaQuiz @start-demo="enterDemo('user')" />
      </div>
    </section>

    <!-- Interactive Milestone Preview -->
    <section id="preview" class="section section-tint">
      <div class="container preview-grid">
        <div class="preview-visual">
          <img
            src="/images/lotus-mandala.webp"
            alt="Classical Indian lotus mandala medallion"
            class="mandala-art spin-slow"
            loading="lazy"
          />
          <div class="preview-stat">
            <strong>{{ previewProgress }}%</strong>
            <span>Live Progress</span>
          </div>
        </div>
        <div class="manuscript-panel preview-panel">
          <span class="badge badge-artha" style="margin-bottom: 10px">Interactive Preview</span>
          <h2>Experience a Live Sankalp Card</h2>
          <p style="color: var(--text-secondary); margin: 8px 0 16px">
            Click any milestone below to watch your Sankalp progress recalculate effortlessly — just like inside your personal workspace.
          </p>
          <div class="progress-track" style="height: 10px; margin-bottom: 14px">
            <div
              class="progress-fill"
              :class="{ done: previewProgress === 100 }"
              :style="{ width: previewProgress + '%' }"
            ></div>
          </div>
          <ul class="preview-ms">
            <li v-for="m in previewMilestones" :key="m.id">
              <label>
                <input type="checkbox" v-model="m.done" />
                <span :class="{ done: m.done }">{{ m.title }}</span>
              </label>
            </li>
          </ul>
          <div style="margin-top: 20px; display: flex; gap: 10px; flex-wrap: wrap">
            <router-link to="/register" class="btn btn-primary">Create Your Free Account</router-link>
            <button class="btn btn-outline" @click="enterDemo('user')">Open Full Workspace</button>
          </div>
        </div>
      </div>
    </section>

    <!-- Aspirant Stories -->
    <section id="stories" class="section">
      <div class="container">
        <div class="section-head">
          <LotusDivider label="Sangha Voices" compact />
          <h2>Loved by Disciplined Aspirants</h2>
        </div>
        <div class="stories-grid">
          <blockquote v-for="s in stories" :key="s.name" class="story-card surface-card">
            <p class="editorial-serif story-quote">“{{ s.quote }}”</p>
            <footer>
              <strong>{{ s.name }}</strong>
              <span>{{ s.role }}</span>
            </footer>
          </blockquote>
        </div>
      </div>
    </section>

    <!-- Calm Principles Strip -->
    <section class="section arch-band">
      <div class="container arch-inner">
        <div>
          <span class="badge badge-gold">Open &amp; Respectful By Design</span>
          <h2>Your Attention &amp; Data Belong to You</h2>
          <p>
            Built to feel like a serene personal sanctuary — never an ad-driven feed.
            Export everything anytime, practice offline, or invite a tiny trusted circle.
          </p>
        </div>
        <div class="arch-pills">
          <div class="arch-pill">Zero Ads or Feeds</div>
          <div class="arch-pill">Private Sangha Mode</div>
          <div class="arch-pill">Grace-Day Streaks</div>
          <div class="arch-pill">CSV · JSON · .ics Export</div>
          <div class="arch-pill">Browser New-Tab Pack</div>
          <div class="arch-pill">Offline-Ready PWA</div>
        </div>
      </div>
    </section>

    <!-- FAQ -->
    <section id="faq" class="section">
      <div class="container" style="max-width: 820px">
        <div class="section-head">
          <LotusDivider label="Frequently Asked" compact />
          <h2>Questions &amp; Answers</h2>
        </div>
        <div class="faq-list">
          <div v-for="(f, i) in faqs" :key="f.q" class="faq-item surface-card">
            <button class="faq-q" :aria-expanded="openFaq === i" @click="openFaq = openFaq === i ? -1 : i">
              <span>{{ f.q }}</span>
              <span class="faq-sign">{{ openFaq === i ? '−' : '+' }}</span>
            </button>
            <p v-if="openFaq === i" class="faq-a">{{ f.a }}</p>
          </div>
        </div>
      </div>
    </section>

    <!-- Royal Footer -->
    <footer class="land-footer">
      <div class="container footer-inner">
        <div>
          <BrandCrest :size="40" light />
          <p class="footer-tagline">
            Crafted with devotion to timeless Indian wisdom and calm, thoughtful living.
          </p>
          <p class="sanskrit footer-bless">सर्वे भवन्तु सुखिनः । सर्वे सन्तु निरामयाः ॥</p>
        </div>
        <div class="footer-links">
          <div>
            <h4>Explore</h4>
            <router-link to="/pricing">Pricing &amp; Scholarships</router-link>
            <router-link to="/gurukul">Gurukul Cohorts</router-link>
            <router-link to="/quiz">Purushartha Quiz</router-link>
            <router-link to="/tools/brahma-muhurta-calculator">Brahma Muhurta Calculator</router-link>
            <router-link to="/tools/pomodoro-tanpura">Pomodoro + Tanpura</router-link>
            <router-link to="/blueprints">Community Blueprints</router-link>
            <router-link to="/guest">Guest Workspace</router-link>
          </div>
          <div>
            <h4>Trust &amp; Info</h4>
            <router-link to="/privacy">Privacy Policy</router-link>
            <router-link to="/terms">Terms of Use</router-link>
            <router-link to="/security">Security</router-link>
            <router-link to="/roadmap">Roadmap</router-link>
            <router-link to="/status">System Status</router-link>
            <router-link to="/changelog">Changelog</router-link>
          </div>
        </div>
      </div>
      <div class="container footer-bottom">
        <span>© {{ new Date().getFullYear() }} Sankalp — Calm Life OS</span>
        <span>Private · Exportable · Open Source</span>
      </div>
    </footer>

    <!-- No-Signup 5-Minute Breath Preview Modal -->
    <div v-if="breathOpen" class="modal-backdrop" @click.self="breathOpen = false">
      <div class="modal-card breath-modal">
        <div class="modal-header">
          <div>
            <span class="badge badge-gold">No Signup Needed</span>
            <h3 style="margin-top: 6px">5-Minute Pranayama Breath</h3>
          </div>
          <button class="icon-btn" @click="breathOpen = false" aria-label="Close breath timer">
            <HeritageIcon name="x" :size="16" />
          </button>
        </div>
        <div class="breath-center">
          <div class="breath-orb" :class="{ active: breathRunning }">
            <strong>{{ breathFormatted }}</strong>
          </div>
          <p class="editorial-serif breath-cue">{{ breathRunning ? breathCue : 'Pause, soften your shoulders, and breathe evenly.' }}</p>
          <div style="display: flex; gap: 10px; justify-content: center; margin-top: 16px">
            <button type="button" class="btn btn-primary" @click="toggleBreath">
              {{ breathRunning ? 'Pause' : 'Begin 5m Breath' }}
            </button>
            <button type="button" class="btn btn-outline" @click="resetBreath">Reset</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.landing {
  overflow-x: clip;
}
.land-nav {
  position: sticky;
  top: 0;
  z-index: 50;
  background: color-mix(in srgb, var(--bg-surface) 92%, transparent);
  -webkit-backdrop-filter: blur(10px);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--border);
}
.nav-inner {
  min-height: 70px;
  padding-top: 10px;
  padding-bottom: 10px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 10px 14px;
}
.nav-links {
  display: flex;
  gap: 22px;
  font-size: 0.88rem;
  font-weight: 600;
  color: var(--text-secondary);
}
.nav-links a:hover {
  color: var(--sindoor);
}
.nav-cta {
  display: flex;
  align-items: center;
  gap: 10px;
}
.nav-util,
.nav-auth {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* Hero */
.hero-band {
  padding: 58px 0 64px;
  background: radial-gradient(circle at 80% 20%, rgba(182, 138, 45, 0.14), transparent 52%),
              radial-gradient(circle at 12% 80%, rgba(155, 44, 44, 0.08), transparent 45%);
}
.hero-grid {
  display: grid;
  grid-template-columns: 1.04fr 1fr;
  gap: 44px;
  align-items: center;
}
.hero-shloka {
  font-size: 1.06rem;
  font-weight: 600;
  color: var(--sindoor);
  margin-bottom: 12px;
  padding-left: 12px;
  border-left: 3px solid var(--gold);
}
.hero-copy h1 {
  font-family: var(--font-heading);
  font-size: clamp(2.45rem, 4.6vw, 3.85rem);
  font-weight: 700;
  line-height: 1.08;
  letter-spacing: -0.01em;
}
.hero-desc {
  margin-top: 18px;
  font-size: 1.02rem;
  line-height: 1.66;
  color: var(--text-secondary);
  max-width: 560px;
}
.hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 26px;
}
.hero-trust {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 22px;
}
.trust-pill {
  display: inline-flex;
  align-items: center;
  padding: 4px 11px;
  border-radius: 99px;
  border: 1px solid var(--border);
  background: var(--bg-surface);
  color: var(--text-secondary);
  font-size: 0.76rem;
  font-weight: 600;
  white-space: nowrap;
}
.jharokha-card {
  position: relative;
  border-radius: 24px;
  padding: 10px;
  background: linear-gradient(155deg, #d9aa4e, #9b2c2c, #174e52);
  box-shadow: var(--shadow-lg);
}
.jharokha-card img {
  display: block;
  width: 100%;
  border-radius: 17px;
  object-fit: cover;
  aspect-ratio: 16 / 10;
}
.art-caption {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  padding: 10px 14px 4px;
  color: #fff6e5;
  font-size: 0.78rem;
}
.art-caption .sanskrit {
  font-weight: 700;
  color: #fde49f;
}

/* Wisdom strip */
.wisdom-strip {
  background: linear-gradient(90deg, var(--bg-hero-deep) 0%, #1c4c50 50%, var(--bg-hero-deep-2) 100%);
  color: var(--text-on-dark);
  border-top: 1px solid rgba(217, 170, 78, 0.38);
  border-bottom: 1px solid rgba(217, 170, 78, 0.38);
  padding: 20px 0;
}
.wisdom-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
}
.wisdom-sk {
  font-size: 1.05rem;
  color: #f0ca72;
  margin-bottom: 4px;
}
.wisdom-en {
  font-size: 1.12rem;
  font-style: italic;
  color: #f7f0e2;
}
.wisdom-en span {
  font-style: normal;
  font-size: 0.86rem;
  color: #ede2cc;
}

/* Sections */
.section {
  padding: 72px 0;
}
.section-tint {
  background: var(--bg-subtle);
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
}
.section-head {
  text-align: center;
  max-width: 680px;
  margin: 0 auto 42px;
}
.section-head h2 {
  font-size: clamp(1.65rem, 3vw, 2.35rem);
  margin-bottom: 10px;
}
.section-head p {
  color: var(--text-secondary);
  font-size: 0.98rem;
}

.pillars-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 18px;
}
.pillar-card {
  padding: 24px 20px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.pillar-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.pillar-dev {
  font-size: 1.35rem;
  font-weight: 700;
  color: var(--gold);
}
.pillar-card h3 {
  font-size: 1.06rem;
}
.pillar-card p {
  font-size: 0.88rem;
  color: var(--text-secondary);
}

.features-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 20px;
}
.feat-card {
  padding: 24px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.feat-ico {
  width: 44px;
  height: 44px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.feat-card h3 {
  font-size: 1.08rem;
}
.feat-card p {
  font-size: 0.9rem;
  color: var(--text-secondary);
}

/* Preview */
.preview-grid {
  display: grid;
  grid-template-columns: 0.85fr 1.15fr;
  gap: 44px;
  align-items: center;
}
.preview-visual {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
}
.mandala-art {
  width: 100%;
  max-width: 360px;
  border-radius: 50%;
  box-shadow: var(--shadow-lg);
  border: 2px solid var(--border-strong);
}
.preview-stat {
  position: absolute;
  width: 112px;
  height: 112px;
  border-radius: 50%;
  background: var(--bg-surface);
  border: 2px solid var(--gold);
  box-shadow: var(--shadow-md);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}
.preview-stat strong {
  font-family: var(--font-display);
  font-size: 1.75rem;
  color: var(--sindoor);
  line-height: 1;
}
.preview-stat span {
  font-size: 0.7rem;
  font-weight: 700;
  color: var(--text-muted);
  text-transform: uppercase;
  margin-top: 4px;
}
.preview-ms {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 9px;
}
.preview-ms li label {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
  border-radius: 10px;
  background: var(--bg-surface);
  border: 1px solid var(--border);
  cursor: pointer;
  font-size: 0.92rem;
}
.preview-ms span.done {
  text-decoration: line-through;
  color: var(--text-muted);
}

/* Stories */
.stories-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 20px;
}
.story-card {
  margin: 0;
  padding: 26px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 18px;
}
.story-quote {
  font-size: 1.2rem;
  font-style: italic;
  line-height: 1.5;
  color: var(--text-primary);
}
.story-card footer strong {
  display: block;
  font-size: 0.94rem;
}
.story-card footer span {
  font-size: 0.8rem;
  color: var(--text-muted);
}

/* Architecture */
.arch-band {
  background: linear-gradient(135deg, var(--bg-hero-deep), var(--bg-hero-deep-2));
  color: var(--text-on-dark);
  padding: 56px 0;
}
.arch-inner {
  display: grid;
  grid-template-columns: 1.15fr 0.85fr;
  gap: 32px;
  align-items: center;
}
.arch-inner h2 {
  color: #fff6e5;
  margin: 12px 0 10px;
  font-size: 1.9rem;
}
.arch-inner p {
  color: #d6ccba;
  font-size: 0.96rem;
}
.arch-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}
.arch-pill {
  padding: 10px 15px;
  border-radius: 99px;
  background: rgba(255, 250, 240, 0.08);
  border: 1px solid rgba(217, 170, 78, 0.42);
  color: #f7e6bf;
  font-size: 0.84rem;
  font-weight: 600;
}

/* FAQ */
.faq-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.faq-q {
  width: 100%;
  background: transparent;
  border: none;
  padding: 18px 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  text-align: left;
  font-weight: 600;
  font-size: 0.98rem;
}
.faq-sign {
  font-size: 1.35rem;
  color: var(--gold);
  font-weight: 700;
}
.faq-a {
  padding: 0 20px 18px;
  color: var(--text-secondary);
  font-size: 0.92rem;
  line-height: 1.62;
}

/* Footer */
.land-footer {
  background: #0d2629;
  color: #f0e6d2;
  padding: 52px 0 26px;
  border-top: 2px solid var(--gold);
}
.footer-inner {
  display: flex;
  justify-content: space-between;
  gap: 36px;
  flex-wrap: wrap;
  padding-bottom: 30px;
  border-bottom: 1px solid rgba(217, 170, 78, 0.22);
}
.footer-tagline {
  max-width: 380px;
  font-size: 0.88rem;
  color: #c8bba4;
  margin-top: 12px;
}
.footer-bless {
  margin-top: 10px;
  color: #e6bd68;
  font-size: 0.92rem;
}
.footer-links {
  display: flex;
  flex-wrap: wrap;
  gap: 28px 44px;
}
.footer-links h4 {
  color: #f7f0e2;
  font-size: 0.86rem;
  margin-bottom: 10px;
}
.footer-links a {
  display: block;
  font-size: 0.86rem;
  color: #c8bba4;
  margin-bottom: 6px;
}
.footer-links a:hover {
  color: #e6bd68;
}
.footer-bottom {
  padding-top: 18px;
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 10px;
  font-size: 0.78rem;
  color: #9fb0ad;
}

@media (max-width: 1020px) {
  .hero-grid,
  .preview-grid,
  .arch-inner {
    grid-template-columns: 1fr;
  }
  .pillars-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .features-grid,
  .stories-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .nav-links {
    display: none;
  }
}

@media (max-width: 680px) {
  .pillars-grid,
  .features-grid,
  .stories-grid {
    grid-template-columns: 1fr;
  }
  .wisdom-inner {
    flex-direction: column;
    align-items: flex-start;
  }
  .section {
    padding: 50px 0;
  }
  .art-caption {
    flex-direction: column;
    align-items: flex-start;
  }
  .nav-inner {
    padding-top: 10px;
    padding-bottom: 10px;
    gap: 10px;
  }
  .nav-inner :deep(.crest-sub) {
    display: none;
  }
  .nav-inner :deep(.crest-name) {
    font-size: 1rem;
  }
  .nav-inner :deep(.crest-dev) {
    font-size: 0.84rem;
  }
  .nav-inner :deep(.brand-crest) {
    gap: 8px;
  }
  .nav-inner :deep(.crest-img) {
    width: 32px;
    height: 32px;
  }
  .nav-cta {
    display: contents;
  }
  .nav-util {
    margin-left: auto;
    gap: 6px;
  }
  .nav-auth {
    width: 100%;
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
  }
  .nav-auth .btn {
    width: 100%;
    justify-content: center;
  }
  .nav-auth > :only-child {
    grid-column: 1 / -1;
  }
  .hero-band {
    padding: 28px 0 42px;
  }
  .hero-copy h1 {
    font-size: 2.2rem;
    line-height: 1.1;
  }
  .hero-desc {
    margin-top: 14px;
    font-size: 0.95rem;
    line-height: 1.6;
  }
  .hero-actions {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 9px;
    margin-top: 20px;
  }
  .hero-cta-main {
    grid-column: 1 / -1;
    width: 100%;
    justify-content: center;
    padding: 12px 18px;
    font-size: 0.94rem;
  }
  .hero-cta-sub {
    width: 100%;
    justify-content: center;
    padding: 10px 10px;
    font-size: 0.84rem;
    white-space: normal;
    text-align: center;
    min-height: 44px;
  }
  .hero-trust {
    gap: 6px;
    margin-top: 16px;
  }
  .trust-pill {
    font-size: 0.72rem;
    padding: 3px 9px;
  }
}

.breath-modal {
  max-width: 440px;
}
.breath-center {
  padding: 20px 12px 10px;
  text-align: center;
}
.breath-orb {
  width: 164px;
  height: 164px;
  margin: 0 auto 18px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  border: 2px solid color-mix(in srgb, var(--gold) 65%, transparent);
  background: radial-gradient(circle at 35% 30%, color-mix(in srgb, var(--gold) 22%, var(--bg-surface)), color-mix(in srgb, var(--peacock) 14%, var(--bg-surface)));
  transition: transform 0.6s ease;
}
.breath-orb strong {
  font-size: 2.1rem;
  color: var(--peacock);
  font-variant-numeric: tabular-nums;
}
.breath-orb.active {
  animation: breath-pulse 16s ease-in-out infinite;
}
.breath-cue {
  color: var(--text-secondary);
  font-size: 1.02rem;
}
@keyframes breath-pulse {
  0%, 100% { transform: scale(0.92); }
  25%, 50% { transform: scale(1.08); }
  75% { transform: scale(0.92); }
}
</style>
