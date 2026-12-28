import { describe, it, expect, vi, beforeEach } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { mount } from '@vue/test-utils'

vi.mock('@/services/api', () => {
  const mockApi = {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    patch: vi.fn(),
    delete: vi.fn()
  }
  return {
    default: mockApi,
    extractError: (err, fb = 'Error') => err?.response?.data?.error || err?.message || fb
  }
})

import api from '@/services/api'
import { useWorkspaceStore } from '@/stores/workspace'
import { useGoalsStore } from '@/stores/goals'
import FocusTimerModal from '@/components/Common/FocusTimerModal.vue'

describe('workspace store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.clearAllMocks()
  })

  it('stores timezone-aware today and performs optimistic offline habit toggle', async () => {
    api.get.mockResolvedValueOnce({
      data: {
        days: ['2026-12-27', '2026-12-28'],
        today: '2026-12-28',
        habits: [{ id: 10, title: 'Dhyana', streak: 3, weekStatus: { '2026-12-28': false } }]
      }
    })
    const ws = useWorkspaceStore()
    await ws.fetchHabits()
    expect(ws.today).toBe('2026-12-28')

    const offlineErr = new Error('Saved offline')
    offlineErr.isOfflineQueued = true
    api.post.mockRejectedValueOnce(offlineErr)

    const res = await ws.toggleHabit(10, '2026-12-28')
    expect(res).toEqual({ queued: true })
    expect(ws.habits[0].weekStatus['2026-12-28']).toBe(true)
    expect(ws.isPendingSync(10, '2026-12-28')).toBe(true)

    ws.clearPendingSync()
    expect(ws.isPendingSync(10, '2026-12-28')).toBe(false)
  })

  it('captures journal pagination metadata', async () => {
    api.get.mockResolvedValueOnce({
      data: {
        entries: [{ id: 1, title: 'Evening win' }],
        pagination: { page: 2, perPage: 12, total: 14, totalPages: 2, hasPrev: true, hasNext: false }
      }
    })
    const ws = useWorkspaceStore()
    await ws.fetchJournal({ page: 2, per_page: 12 })
    expect(ws.entries).toHaveLength(1)
    expect(ws.journalPagination.page).toBe(2)
    expect(ws.journalPagination.total).toBe(14)
  })
})

describe('goals store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.clearAllMocks()
  })

  it('fetches goals with pagination and updates analytics', async () => {
    api.get.mockResolvedValueOnce({
      data: {
        goals: [{ id: 5, title: 'Read Gita', pillar: 'moksha', progress: 40 }],
        pagination: { page: 1, perPage: 12, total: 1, totalPages: 1, hasPrev: false, hasNext: false }
      }
    })
    const gs = useGoalsStore()
    await gs.fetchGoals()
    expect(gs.goals).toHaveLength(1)
    expect(gs.pagination.total).toBe(1)

    api.get.mockResolvedValueOnce({ data: { summary: { totalGoals: 1 }, tapasya: { xp: 120 } } })
    await gs.fetchAnalytics()
    expect(gs.analytics.tapasya.xp).toBe(120)
  })

  it('toggles milestone and replaces goal in store', async () => {
    const gs = useGoalsStore()
    gs.goals = [{ id: 5, title: 'Read Gita', progress: 0, milestones: [{ id: 1, completed: false }] }]
    api.patch.mockResolvedValueOnce({
      data: { goal: { id: 5, title: 'Read Gita', progress: 100, status: 'completed', milestones: [{ id: 1, completed: true }] } }
    })
    const updated = await gs.toggleMilestone(5, 1, { completed: true })
    expect(updated.status).toBe('completed')
    expect(gs.goals[0].progress).toBe(100)
  })
})

describe('FocusTimerModal', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
    vi.clearAllMocks()
    api.get.mockResolvedValue({ data: { habits: [], goals: [], days: [] } })
  })

  it('switches presets and restores active countdown from localStorage', async () => {
    const end = Date.now() + 185 * 1000
    localStorage.setItem(
      'sankalp_focus_timer',
      JSON.stringify({ endTimestamp: end, totalSeconds: 300, linkType: '' })
    )
    const wrapper = mount(FocusTimerModal, { props: { open: true } })
    await wrapper.vm.$nextTick()
    expect(wrapper.text()).toContain('03:0')
    expect(wrapper.text()).toContain('Pause')
    await wrapper.find('button.btn-outline').trigger('click') // Reset
    expect(wrapper.text()).toContain('05:00')
    wrapper.unmount()
  })
})
