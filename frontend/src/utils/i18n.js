import { ref } from 'vue'

const LOCALE_KEY = 'sankalp_locale'
const SUPPORTED = ['en', 'hi', 'hinglish']

function readInitial() {
  try {
    const saved = localStorage.getItem(LOCALE_KEY)
    if (saved && SUPPORTED.includes(saved)) return saved
  } catch {
    // ignore storage errors
  }
  return 'en'
}

export const locale = ref(readInitial())

export const LOCALE_OPTIONS = [
  { code: 'en', label: 'EN' },
  { code: 'hi', label: 'हिन्दी' },
  { code: 'hinglish', label: 'Hinglish' }
]

const MESSAGES = {
  en: {
    nav_dashboard: 'Samiksha',
    nav_goals: 'Sankalp Patra',
    nav_sadhana: 'Daily Sadhana',
    nav_journal: 'Swadhyaya',
    nav_challenges: 'Vrata & Sangha',
    nav_rooms: 'Dhyana Sabha',
    nav_templates: 'Blueprints',
    nav_analytics: 'Drishti',
    nav_settings: 'Settings',
    hero_title: 'Turn Big Intentions Into Daily Rituals & Deep Focus',
    cta_demo: 'Try Free Demo',
    cta_guest: 'Start Without Account',
    cta_quiz: 'Take Balance Quiz',
    cta_breath: '5m Breath',
    focus_pill: 'Focus',
    quick_jump: 'Quick Jump',
    greeting_morning: 'Suprabhat',
    synced_private: 'Synced & Private',
    working_offline: 'Working Offline'
  },
  hi: {
    nav_dashboard: 'समीक्षा',
    nav_goals: 'संकल्प पत्र',
    nav_sadhana: 'दैनिक साधना',
    nav_journal: 'स्वाध्याय',
    nav_challenges: 'व्रत व संघ',
    nav_rooms: 'ध्यान सभा',
    nav_templates: 'ब्लूप्रिंट',
    nav_analytics: 'दृष्टि',
    nav_settings: 'सेटिंग्स',
    hero_title: 'बड़े संकल्पों को दैनिक साधना और गहरे एकाग्रता में बदलें',
    cta_demo: 'मुफ़्त डेमो देखें',
    cta_guest: 'बिना खाते शुरू करें',
    cta_quiz: 'संतुलन क्विज़',
    cta_breath: '5 मिनट प्राणायाम',
    focus_pill: 'ध्यान',
    quick_jump: 'खोजें',
    greeting_morning: 'सुप्रभात',
    synced_private: 'सुरक्षित व सिंक',
    working_offline: 'ऑफ़लाइन मोड'
  },
  hinglish: {
    nav_dashboard: 'Samiksha',
    nav_goals: 'Sankalp Patra',
    nav_sadhana: 'Roz ki Sadhana',
    nav_journal: 'Swadhyaya',
    nav_challenges: 'Vrata & Sangha',
    nav_rooms: 'Dhyana Sabha',
    nav_templates: 'Blueprints',
    nav_analytics: 'Drishti',
    nav_settings: 'Settings',
    hero_title: 'Apne Bade Iraadon Ko Roz Ki Aadat Aur Deep Focus Mein Badlein',
    cta_demo: 'Free Demo Try Karein',
    cta_guest: 'Bina Signup Shuru Karein',
    cta_quiz: 'Balance Quiz Lein',
    cta_breath: '5m Saans Break',
    focus_pill: 'Focus',
    quick_jump: 'Jump Karein',
    greeting_morning: 'Suprabhat',
    synced_private: 'Safe & Synced',
    working_offline: 'Offline Mode'
  }
}

export function setLocale(code) {
  const next = SUPPORTED.includes(code) ? code : 'en'
  locale.value = next
  try {
    localStorage.setItem(LOCALE_KEY, next)
  } catch {
    // ignore
  }
}

export function t(key, fallback = '') {
  const dict = MESSAGES[locale.value] || MESSAGES.en
  return dict[key] || MESSAGES.en[key] || fallback || key
}
