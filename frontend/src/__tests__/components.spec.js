import { describe, it, expect, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { useAppStore } from '@/stores/app'
import { useAuthStore } from '@/stores/auth'
import { useGoalsStore } from '@/stores/goals'
import Charts from '@/components/Common/Charts.vue'
import GoalCard from '@/components/Goals/GoalCard.vue'
import SadhanaHeatmap from '@/components/Common/SadhanaHeatmap.vue'
import CommandPalette from '@/components/Common/CommandPalette.vue'

describe('Pinia stores', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
  })

  it('toggles theme and updates data-theme attribute', () => {
    const app = useAppStore()
    expect(app.theme).toBe('light')
    app.toggleTheme()
    expect(app.theme).toBe('dark')
    expect(document.documentElement.getAttribute('data-theme')).toBe('dark')
    expect(localStorage.getItem('sankalp_theme')).toBe('dark')
  })

  it('resets user-scoped stores on logout', () => {
    const auth = useAuthStore()
    const goals = useGoalsStore()
    const app = useAppStore()

    auth.accessToken = 'abc'
    auth.user = { id: 1, name: 'Test', role: 'user' }
    goals.goals = [{ id: 99, title: 'Secret' }]
    app.notifications = [{ id: 1, title: 'Private' }]
    app.unreadCount = 1

    auth.logout()
    expect(auth.isAuthenticated).toBe(false)
    expect(goals.goals).toEqual([])
    expect(app.notifications).toEqual([])
    expect(app.unreadCount).toBe(0)
  })
})

describe('Core UI components', () => {
  it('renders unique gradient IDs across multiple donut charts in an app', () => {
    const DualCharts = {
      components: { Charts },
      template: '<div><Charts type="donut" :value="45" label="A" /><Charts type="donut" :value="80" label="B" /></div>'
    }
    const wrapper = mount(DualCharts)
    const grads = wrapper.findAll('linearGradient')
    expect(grads).toHaveLength(2)
    const id1 = grads[0].attributes('id')
    const id2 = grads[1].attributes('id')
    expect(id1).toBeTruthy()
    expect(id2).toBeTruthy()
    expect(id1).not.toBe(id2)
  })

  it('renders custom metaText on pillar bars and empty class for zero bars', () => {
    const pillars = mount(Charts, {
      props: {
        type: 'pillars',
        items: [{ key: 'dharma', label: 'Dharma', devanagari: 'धर्म', count: 2, avgProgress: 50, color: '#9b2c2c', metaText: '2 goals (50% share)' }]
      }
    })
    expect(pillars.text()).toContain('2 goals (50% share)')

    const bars = mount(Charts, {
      props: {
        type: 'bars',
        items: [{ date: '2026-12-23', label: 'Wed', value: 0, total: 5 }]
      }
    })
    expect(bars.find('.bar-fill').classes()).toContain('empty')
  })

  it('supports click and keyboard Enter activation on GoalCard', async () => {
    const goal = {
      id: 7,
      title: 'Learn Bansuri',
      pillar: 'kama',
      priority: 'medium',
      status: 'in_progress',
      progress: 40,
      targetDate: '2027-01-31',
      isOverdue: false,
      milestones: [{ id: 1, title: 'Scale', completed: true }, { id: 2, title: 'Raag Yaman', completed: false }]
    }
    const wrapper = mount(GoalCard, { props: { goal } })
    expect(wrapper.text()).toContain('1/2 milestones')
    await wrapper.trigger('keydown.enter')
    expect(wrapper.emitted('open')).toHaveLength(1)
    await wrapper.find('.btn-mark').trigger('click')
    expect(wrapper.emitted('complete')).toHaveLength(1)
    expect(wrapper.emitted('open')).toHaveLength(1)
  })

  it('renders SadhanaHeatmap Calendar and Year Grid intensity levels and summary counts', async () => {
    const wrapper = mount(SadhanaHeatmap, {
      props: {
        days: [
          { date: '2026-12-21', count: 0 },
          { date: '2026-12-22', count: 2 },
          { date: '2026-12-23', count: 4 }
        ],
        maxCount: 4,
        totalCheckins: 6,
        activeDays: 2
      }
    })
    expect(wrapper.text()).toContain('6 check-ins across 2 active days')
    expect(wrapper.find('.cal-grid .lv-0').exists()).toBe(true)
    expect(wrapper.find('.cal-grid .lv-2').exists()).toBe(true)
    expect(wrapper.find('.cal-grid .lv-4').exists()).toBe(true)

    const yearTab = wrapper.findAll('.hm-switch-btn').find((b) => b.text().includes('Year Grid'))
    await yearTab.trigger('click')
    expect(wrapper.find('.hm-grid .lv-0').exists()).toBe(true)
    expect(wrapper.find('.hm-grid .lv-2').exists()).toBe(true)
    expect(wrapper.find('.hm-grid .lv-4').exists()).toBe(true)
  })

  it('filters commands inside CommandPalette and emits close on Escape', async () => {
    const { createRouter, createMemoryHistory } = await import('vue-router')
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [{ path: '/:pathMatch(.*)*', component: { template: '<div />' } }]
    })
    setActivePinia(createPinia())
    const wrapper = mount(CommandPalette, {
      props: { open: true },
      global: { plugins: [router] }
    })
    const input = wrapper.find('.cmd-input')
    await input.setValue('Sadhana')
    expect(wrapper.findAll('.cmd-item')).toHaveLength(1)
    expect(wrapper.text()).toContain('Daily Sadhana')
    await input.trigger('keydown', { key: 'Escape' })
    expect(wrapper.emitted('close')).toHaveLength(1)
  })
})
