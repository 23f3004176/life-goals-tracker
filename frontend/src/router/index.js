import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const routes = [
  {
    path: '/',
    name: 'landing',
    component: () => import('@/views/LandingView.vue'),
    meta: { title: 'Sankalp (संकल्प) — Life Goals Tracker' }
  },
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/LoginView.vue'),
    meta: { guestOnly: true, title: 'Sign In — Sankalp' }
  },
  {
    path: '/register',
    name: 'register',
    component: () => import('@/views/RegisterView.vue'),
    meta: { guestOnly: true, title: 'Begin Your Sankalp — Register' }
  },
  {
    path: '/forgot-password',
    name: 'forgot-password',
    component: () => import('@/views/ForgotPasswordView.vue'),
    meta: { guestOnly: true, title: 'Reset Password — Sankalp' }
  },
  {
    path: '/reset-password',
    name: 'reset-password',
    component: () => import('@/views/ResetPasswordView.vue'),
    meta: { title: 'Set New Password — Sankalp' }
  },
  {
    path: '/share/:token',
    name: 'shared-goal',
    component: () => import('@/views/SharedGoalView.vue'),
    meta: { title: 'Shared Sankalp — Sangha View' }
  },
  {
    path: '/b/:slug',
    name: 'public-blueprint',
    component: () => import('@/views/BlueprintPublicView.vue'),
    meta: { title: 'Creator Blueprint — Sankalp' }
  },
  {
    path: '/blueprints',
    name: 'blueprints-gallery',
    component: () => import('@/views/BlueprintsGalleryView.vue'),
    meta: { title: 'Community Blueprints — Sankalp' }
  },
  {
    path: '/blueprints/:category',
    name: 'blueprints-category',
    component: () => import('@/views/BlueprintsGalleryView.vue'),
    meta: { title: 'Blueprints by Category — Sankalp' }
  },
  {
    path: '/pricing',
    name: 'pricing',
    component: () => import('@/views/PricingView.vue'),
    meta: { title: 'Pricing & Scholarships — Sankalp' }
  },
  {
    path: '/gurukul',
    name: 'gurukul-public',
    component: () => import('@/views/GurukulView.vue'),
    meta: { title: 'Gurukul Cohorts & Orgs — Sankalp' }
  },
  {
    path: '/guest',
    name: 'guest',
    component: () => import('@/views/GuestWorkspaceView.vue'),
    meta: { title: 'Guest Workspace — Try Sankalp Free' }
  },
  {
    path: '/quiz',
    name: 'quiz',
    component: () => import('@/views/QuizPageView.vue'),
    meta: { title: 'Purushartha Balance Quiz — Sankalp' }
  },
  {
    path: '/tools/brahma-muhurta-calculator',
    name: 'brahma-muhurta',
    component: () => import('@/views/BrahmaMuhurtaView.vue'),
    meta: { title: 'Brahma Muhurta Calculator — Sankalp' }
  },
  {
    path: '/tools/pomodoro-tanpura',
    name: 'pomodoro-tanpura',
    component: () => import('@/views/PomodoroTanpuraView.vue'),
    meta: { title: 'Pomodoro + Tanpura Studio — Sankalp' }
  },
  {
    path: '/u/:id',
    name: 'public-profile',
    component: () => import('@/views/PublicProfileView.vue'),
    meta: { title: 'Aspirant Profile — Sankalp' }
  },
  {
    path: '/privacy',
    name: 'privacy',
    component: () => import('@/views/InfoPageView.vue'),
    meta: { pageKey: 'privacy', title: 'Privacy Policy — Sankalp' }
  },
  {
    path: '/terms',
    name: 'terms',
    component: () => import('@/views/InfoPageView.vue'),
    meta: { pageKey: 'terms', title: 'Terms of Use — Sankalp' }
  },
  {
    path: '/changelog',
    name: 'changelog',
    component: () => import('@/views/InfoPageView.vue'),
    meta: { pageKey: 'changelog', title: 'Changelog — Sankalp' }
  },
  {
    path: '/security',
    name: 'security',
    component: () => import('@/views/InfoPageView.vue'),
    meta: { pageKey: 'security', title: 'Security — Sankalp' }
  },
  {
    path: '/roadmap',
    name: 'roadmap',
    component: () => import('@/views/InfoPageView.vue'),
    meta: { pageKey: 'roadmap', title: 'Public Roadmap — Sankalp' }
  },
  {
    path: '/status',
    name: 'status',
    component: () => import('@/views/InfoPageView.vue'),
    meta: { pageKey: 'status', title: 'System Status — Sankalp' }
  },
  {
    path: '/app',
    component: () => import('@/components/Layout/AppShell.vue'),
    meta: { requiresAuth: true },
    children: [
      { path: '', redirect: '/app/dashboard' },
      {
        path: 'dashboard',
        name: 'dashboard',
        component: () => import('@/views/DashboardView.vue'),
        meta: { title: 'Samiksha Dashboard — Sankalp' }
      },
      {
        path: 'goals',
        name: 'goals',
        component: () => import('@/views/GoalsView.vue'),
        meta: { title: 'Sankalp Patra — My Goals' }
      },
      {
        path: 'sadhana',
        name: 'sadhana',
        component: () => import('@/views/SadhanaView.vue'),
        meta: { title: 'Daily Sadhana — Habits & Streaks' }
      },
      {
        path: 'journal',
        name: 'journal',
        component: () => import('@/views/JournalView.vue'),
        meta: { title: 'Swadhyaya — Reflection Journal' }
      },
      {
        path: 'challenges',
        name: 'challenges',
        component: () => import('@/views/ChallengesView.vue'),
        meta: { title: 'Vrata & Sangha — Challenges & Circles' }
      },
      {
        path: 'gurukul',
        name: 'gurukul',
        component: () => import('@/views/GurukulView.vue'),
        meta: { title: 'Gurukul Cohorts & Orgs — Sankalp' }
      },
      {
        path: 'rooms',
        name: 'rooms',
        component: () => import('@/views/FocusRoomsView.vue'),
        meta: { title: 'Dhyana Sabha — Co-Focus Rooms' }
      },
      {
        path: 'templates',
        name: 'templates',
        component: () => import('@/views/TemplatesView.vue'),
        meta: { title: 'Sankalp Blueprints — Templates' }
      },
      {
        path: 'analytics',
        name: 'analytics',
        component: () => import('@/views/AnalyticsView.vue'),
        meta: { title: 'Drishti — Analytics & Badges' }
      },
      {
        path: 'settings',
        name: 'settings',
        component: () => import('@/views/SettingsView.vue'),
        meta: { title: 'Profile & Settings — Sankalp' }
      },
      {
        path: 'admin',
        name: 'admin',
        component: () => import('@/views/AdminView.vue'),
        meta: { requiresAdmin: true, title: 'Sabha Console — Admin' }
      }
    ]
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/views/NotFoundView.vue'),
    meta: { title: 'Page Not Found — Sankalp' }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(to) {
    if (to.hash) return { el: to.hash, behavior: 'smooth' }
    return { top: 0 }
  }
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  if (!auth.initialized) {
    await auth.init()
  }

  document.title = to.meta?.title || 'Sankalp (संकल्प) — Life Goals Tracker'

  if (to.meta.requiresAuth && !auth.isAuthenticated) {
    return { name: 'login', query: { next: to.fullPath } }
  }
  if (to.meta.requiresAdmin && !auth.isAdmin) {
    return { name: 'dashboard' }
  }
  if (to.meta.guestOnly && auth.isAuthenticated) {
    return { name: auth.isAdmin ? 'admin' : 'dashboard' }
  }
  return true
})

export default router
