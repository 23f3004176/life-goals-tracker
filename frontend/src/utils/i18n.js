import { ref } from 'vue'

const LOCALE_KEY = 'sankalp_locale'
const SUPPORTED = ['en', 'hi', 'hinglish', 'mr', 'ta', 'te', 'bn', 'kn', 'gu']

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
  { code: 'en', label: 'EN', native: 'English' },
  { code: 'hi', label: 'हिन्दी', native: 'हिन्दी (Hindi)' },
  { code: 'hinglish', label: 'Hinglish', native: 'Hinglish' },
  { code: 'mr', label: 'मराठी', native: 'मराठी (Marathi)' },
  { code: 'ta', label: 'தமிழ்', native: 'தமிழ் (Tamil)' },
  { code: 'te', label: 'తెలుగు', native: 'తెలుగు (Telugu)' },
  { code: 'bn', label: 'বাংলা', native: 'বাংলা (Bengali)' },
  { code: 'kn', label: 'ಕನ್ನಡ', native: 'ಕನ್ನಡ (Kannada)' },
  { code: 'gu', label: 'ગુજરાતી', native: 'ગુજરાતી (Gujarati)' }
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
    cta_guest: 'Try Without Account',
    cta_quiz: 'Take Balance Quiz',
    cta_breath: '5m Breath',
    focus_pill: 'Focus',
    quick_jump: 'Quick Jump',
    greeting_morning: 'Suprabhat',
    synced_private: 'Synced & Private',
    working_offline: 'Working Offline',
    loading_calm: 'Preparing your sanctuary…',
    tab_today: 'Today',
    tab_goals: 'Goals',
    tab_focus: 'Focus',
    tab_rooms: 'Rooms',
    tab_insights: 'Insights'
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
    hero_title: 'बड़े संकल्पों को दैनिक साधना और गहरी एकाग्रता में बदलें',
    cta_demo: 'मुफ़्त डेमो देखें',
    cta_guest: 'बिना खाते शुरू करें',
    cta_quiz: 'संतुलन क्विज़',
    cta_breath: '5 मिनट प्राणायाम',
    focus_pill: 'ध्यान',
    quick_jump: 'खोजें',
    greeting_morning: 'सुप्रभात',
    synced_private: 'सुरक्षित व सिंक',
    working_offline: 'ऑफ़लाइन मोड',
    loading_calm: 'आपका साधना कक्ष तैयार हो रहा है…',
    tab_today: 'आज',
    tab_goals: 'लक्ष्य',
    tab_focus: 'ध्यान',
    tab_rooms: 'सभा',
    tab_insights: 'दृष्टि'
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
    working_offline: 'Offline Mode',
    loading_calm: 'Aapka workspace load ho raha hai…',
    tab_today: 'Aaj',
    tab_goals: 'Goals',
    tab_focus: 'Focus',
    tab_rooms: 'Rooms',
    tab_insights: 'Insights'
  },
  mr: {
    nav_dashboard: 'समीक्षा',
    nav_goals: 'संकल्प पत्र',
    nav_sadhana: 'दैनिक साधना',
    nav_journal: 'स्वाध्याय',
    nav_challenges: 'व्रत व संघ',
    nav_rooms: 'ध्यान सभा',
    nav_templates: 'ब्लूप्रिंट्स',
    nav_analytics: 'दृष्टी',
    nav_settings: 'सेटिंग्ज',
    hero_title: 'मोठे संकल्प रोजच्या सवयी आणि शांत एकाग्रतेत रूपांतरित करा',
    cta_demo: 'मोफत डेमो पहा',
    cta_guest: 'खात्याशिवाय सुरू करा',
    cta_quiz: 'संतुलन चाचणी',
    cta_breath: '5 मि. प्राणायाम',
    focus_pill: 'ध्यान',
    quick_jump: 'शोधा',
    greeting_morning: 'सुप्रभात',
    synced_private: 'सुरक्षित व सिंक',
    working_offline: 'ऑफलाइन मोड',
    loading_calm: 'तुमचे दालन तयार होत आहे…',
    tab_today: 'आज',
    tab_goals: 'ध्येये',
    tab_focus: 'ध्यान',
    tab_rooms: 'सभा',
    tab_insights: 'दृष्टी'
  },
  ta: {
    nav_dashboard: 'சமீக்ஷா',
    nav_goals: 'சங்கல்ப பத்ரா',
    nav_sadhana: 'தினசரி சாதனா',
    nav_journal: 'ஸ்வாத்யாயா',
    nav_challenges: 'விரத & சங்கம்',
    nav_rooms: 'தியான சபை',
    nav_templates: 'வழிகாட்டிகள்',
    nav_analytics: 'திருஷ்டி',
    nav_settings: 'அமைப்புகள்',
    hero_title: 'பெரிய இலக்குகளை அமைதியான தினசரி பழக்கங்களாக மாற்றுங்கள்',
    cta_demo: 'இலவச டெமோ',
    cta_guest: 'கணக்கின்றி தொடங்க',
    cta_quiz: 'சமநிலை வினாடி வினா',
    cta_breath: '5 நிமிட மூச்சு',
    focus_pill: 'தியானம்',
    quick_jump: 'தேடுக',
    greeting_morning: 'காலை வணக்கம்',
    synced_private: 'பாதுகாப்பானது',
    working_offline: 'ஆஃப்லைன்',
    loading_calm: 'உங்கள் இடம் தயாராகிறது…',
    tab_today: 'இன்று',
    tab_goals: 'இலக்கு',
    tab_focus: 'கவனம்',
    tab_rooms: 'சபை',
    tab_insights: 'பார்வை'
  },
  te: {
    nav_dashboard: 'సమీక్ష',
    nav_goals: 'సంకల్ప పత్రం',
    nav_sadhana: 'దైనందిన సాధన',
    nav_journal: 'స్వాధ్యాయ',
    nav_challenges: 'వ్రత & సంఘం',
    nav_rooms: 'ధ్యాన సభ',
    nav_templates: 'బ్లూప్రింట్లు',
    nav_analytics: 'దృష్టి',
    nav_settings: 'సెట్టింగులు',
    hero_title: 'పెద్ద ఆశయాలను ప్రశాంతమైన రోజువారీ అలవాట్లుగా మార్చండి',
    cta_demo: 'ఉచిత డెమో',
    cta_guest: 'ఖాతా లేకుండా ప్రారంభించండి',
    cta_quiz: 'సమతుల్య క్విజ్',
    cta_breath: '5 ని. శ్వాస',
    focus_pill: 'ధ్యానం',
    quick_jump: 'వెతుకు',
    greeting_morning: 'శుభోదయం',
    synced_private: 'సురక్షితం',
    working_offline: 'ఆఫ్‌లైన్',
    loading_calm: 'మీ సాధన మందిరం సిద్ధమవుతోంది…',
    tab_today: 'ఈరోజు',
    tab_goals: 'లక్ష్యాలు',
    tab_focus: 'ధ్యానం',
    tab_rooms: 'సభ',
    tab_insights: 'దృష్టి'
  },
  bn: {
    nav_dashboard: 'সমীক্ষা',
    nav_goals: 'সংকল্প পত্র',
    nav_sadhana: 'দৈনিক সাধনা',
    nav_journal: 'স্বাধ্যায়',
    nav_challenges: 'ব্রত ও সংঘ',
    nav_rooms: 'ধ্যান সভা',
    nav_templates: 'ব্লুপ্রিন্ট',
    nav_analytics: 'দৃষ্টি',
    nav_settings: 'সেটিংস',
    hero_title: 'বড় ইচ্ছাগুলোকে প্রতিদিনের শান্ত অভ্যাস ও গভীর মনোযোগে রূপান্তর করুন',
    cta_demo: 'ফ্রি ডেমো দেখুন',
    cta_guest: 'অ্যাকাউন্ট ছাড়াই শুরু করুন',
    cta_quiz: 'ভারসাম্য কুইজ',
    cta_breath: '৫ মিনিট শ্বাস',
    focus_pill: 'মনোযোগ',
    quick_jump: 'খুঁজুন',
    greeting_morning: 'সুপ্রভাত',
    synced_private: 'সুরক্ষিত ও সিঙ্ক',
    working_offline: 'অফলাইন',
    loading_calm: 'আপনার স্থান প্রস্তুত হচ্ছে…',
    tab_today: 'আজ',
    tab_goals: 'লক্ষ্য',
    tab_focus: 'ধ্যান',
    tab_rooms: 'সভা',
    tab_insights: 'দৃষ্টি'
  },
  kn: {
    nav_dashboard: 'ಸಮೀಕ್ಷಾ',
    nav_goals: 'ಸಂಕಲ್ಪ ಪತ್ರ',
    nav_sadhana: 'ದೈನಂದಿನ ಸಾಧನ',
    nav_journal: 'ಸ್ವಾಧ್ಯಾಯ',
    nav_challenges: 'ವ್ರತ & ಸಂಘ',
    nav_rooms: 'ಧ್ಯಾನ ಸಭಾ',
    nav_templates: 'ಮಾರ್ಗದರ್ಶಿಗಳು',
    nav_analytics: 'ದೃಷ್ಟಿ',
    nav_settings: 'ಸೆಟ್ಟಿಂಗ್ಸ್',
    hero_title: 'ದೊಡ್ಡ ಗುರಿಗಳನ್ನು ಶಾಂತ ದೈನಂದಿನ ಅಭ್ಯಾಸಗಳಾಗಿ ಬದಲಾಯಿಸಿ',
    cta_demo: 'ಉಚಿತ ಡೆಮೊ',
    cta_guest: 'ಖಾತೆಯಿಲ್ಲದೆ ಪ್ರಾರಂಭಿಸಿ',
    cta_quiz: 'ಸಮತೋಲನ ಕ್ವಿಜ್',
    cta_breath: '5 ನಿ. ಉಸಿರು',
    focus_pill: 'ಧ್ಯಾನ',
    quick_jump: 'ಹುಡುಕಿ',
    greeting_morning: 'ಶುಭೋದಯ',
    synced_private: 'ಸುರಕ್ಷಿತ',
    working_offline: 'ಆಫ್‌ಲೈನ್',
    loading_calm: 'ನಿಮ್ಮ ಸ್ಥಳ ಸಿದ್ಧವಾಗುತ್ತಿದೆ…',
    tab_today: 'ಇಂದು',
    tab_goals: 'ಗುರಿಗಳು',
    tab_focus: 'ಧ್ಯಾನ',
    tab_rooms: 'ಸಭಾ',
    tab_insights: 'ದೃಷ್ಟಿ'
  },
  gu: {
    nav_dashboard: 'સમીક્ષા',
    nav_goals: 'સંકલ્પ પત્ર',
    nav_sadhana: 'દૈનિક સાધના',
    nav_journal: 'સ્વાધ્યાય',
    nav_challenges: 'વ્રત અને સંઘ',
    nav_rooms: 'ધ્યાન સભા',
    nav_templates: 'બ્લૂપ્રિન્ટ્સ',
    nav_analytics: 'દૃષ્ટિ',
    nav_settings: 'સેટિંગ્સ',
    hero_title: 'મોટા સંકલ્પોને રોજિંદી આદતો અને શાંત એકાગ્રતામાં ફેરવો',
    cta_demo: 'મફત ડેમો જુઓ',
    cta_guest: 'ખાતા વગર શરૂ કરો',
    cta_quiz: 'સંતુલન ક્વિઝ',
    cta_breath: '5 મિ. શ્વાસ',
    focus_pill: 'ધ્યાન',
    quick_jump: 'શોધો',
    greeting_morning: 'સુપ્રભાત',
    synced_private: 'સુરક્ષિત',
    working_offline: 'ઑફલાઇન',
    loading_calm: 'તમારી જગ્યા તૈયાર થઈ રહી છે…',
    tab_today: 'આજ',
    tab_goals: 'ધ્યેય',
    tab_focus: 'ધ્યાન',
    tab_rooms: 'સભા',
    tab_insights: 'દૃષ્ટિ'
  }
}

export function setLocale(code) {
  const next = SUPPORTED.includes(code) ? code : 'en'
  locale.value = next
  try {
    localStorage.setItem(LOCALE_KEY, next)
    if (typeof document !== 'undefined') {
      document.documentElement.lang = next === 'hinglish' ? 'en-IN' : next
    }
  } catch {
    // ignore
  }
}

export function t(key, fallback = '') {
  const dict = MESSAGES[locale.value] || MESSAGES.en
  return dict[key] || MESSAGES.en[key] || fallback || key
}
