import api from '@/services/api'

const GUEST_KEY = 'sankalp_guest_workspace_v1'
const QUIZ_KEY = 'sankalp_quiz_result'

/**
 * Seamlessly migrates local-only Guest Mode habits/goals and Purushartha Quiz
 * into the user's real account after registration or sign-in, then clears local draft.
 */
export async function migrateGuestDataToAccount() {
  let migrated = 0
  try {
    const rawGuest = localStorage.getItem(GUEST_KEY)
    if (rawGuest) {
      const parsed = JSON.parse(rawGuest)
      const habits = Array.isArray(parsed?.habits) ? parsed.habits : []
      const goals = Array.isArray(parsed?.goals) ? parsed.goals : []

      for (const h of habits.slice(0, 8)) {
        if (h?.title) {
          await api.post('/habits', {
            title: String(h.title).slice(0, 140),
            pillar: h.pillar || 'dharma',
            timeOfDay: 'Morning',
            targetPerWeek: 7,
            graceDaysPerWeek: 1
          }).catch(() => {})
          migrated += 1
        }
      }
      for (const g of goals.slice(0, 5)) {
        if (g?.title) {
          await api.post('/goals', {
            title: String(g.title).slice(0, 180),
            pillar: g.pillar || 'artha',
            progress: Number(g.progress || 0),
            status: Number(g.progress || 0) >= 100 ? 'completed' : 'active'
          }).catch(() => {})
          migrated += 1
        }
      }
      localStorage.removeItem(GUEST_KEY)
    }

    const rawQuiz = localStorage.getItem(QUIZ_KEY)
    if (rawQuiz) {
      const q = JSON.parse(rawQuiz)
      if (q?.completed && q?.answers) {
        const entries = Object.entries(q.answers).sort((a, b) => Number(a[1]) - Number(b[1]))
        const weakest = entries[0]?.[0]
        if (weakest) {
          await api.post('/journal', {
            title: `Purushartha Balance Check — Focus on ${weakest.toUpperCase()}`,
            mood: 'reflective',
            lessons: `Initial self-check scores: ${JSON.stringify(q.answers)}. Nurturing ${weakest} next.`
          }).catch(() => {})
          migrated += 1
        }
      }
      localStorage.removeItem(QUIZ_KEY)
    }
  } catch {
    // never block auth flow
  }
  return migrated
}
