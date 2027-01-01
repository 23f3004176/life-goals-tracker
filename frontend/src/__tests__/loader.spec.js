import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createRouter, createMemoryHistory } from 'vue-router'
import SankalpLoader from '@/components/Common/SankalpLoader.vue'
import RouteProgress from '@/components/Common/RouteProgress.vue'
import GoalsView from '@/views/GoalsView.vue'
import api from '@/services/api'

describe('v5.1.0 Calm Waiting Experience & Goals Export Dropdown', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
    vi.restoreAllMocks()
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('SankalpLoader renders role="status", contextual title, and layout-matched variants', () => {
    for (const variant of ['dashboard', 'cards', 'table', 'split', 'minimal']) {
      const wrapper = mount(SankalpLoader, {
        props: { variant, title: `Loading ${variant}…`, count: 3 }
      })
      const status = wrapper.find('[role="status"]')
      expect(status.exists()).toBe(true)
      expect(wrapper.text()).toContain(`Loading ${variant}…`)
      if (variant === 'cards') {
        expect(wrapper.findAll('.sl-ghost-card').length).toBe(3)
      }
      wrapper.unmount()
    }
  })

  it('SankalpLoader wakeup Prana Pause card advances stages, minimizes to pill, and expands back', async () => {
    vi.useFakeTimers()
    const wrapper = mount(SankalpLoader, {
      props: { variant: 'wakeup' }
    })

    expect(wrapper.find('.wakeup-card').exists()).toBe(true)
    expect(wrapper.text()).toContain('Opening your quiet sanctuary')
    expect(wrapper.text()).toContain('Inhale gently')

    // Advance 12s to verify stage progression & breath cue change
    vi.advanceTimersByTime(12000)
    await flushPromises()
    expect(wrapper.text()).toContain('Waking the server from rest')
    expect(wrapper.text()).toContain('Rest in stillness')

    // Minimize to subtle corner pill
    const hideBtn = wrapper.find('.wk-min-btn')
    expect(hideBtn.exists()).toBe(true)
    await hideBtn.trigger('click')
    expect(wrapper.find('.wakeup-card').exists()).toBe(false)
    const pill = wrapper.find('.wakeup-pill')
    expect(pill.exists()).toBe(true)
    expect(pill.text()).toContain('Waking sanctuary · 12s')

    // Expand back
    await pill.trigger('click')
    expect(wrapper.find('.wakeup-card').exists()).toBe(true)
    wrapper.unmount()
  })

  it('RouteProgress renders accessible progressbar markup', () => {
    const wrapper = mount(RouteProgress)
    expect(wrapper.classes()).toContain('route-progress')
    wrapper.unmount()
  })

  it('GoalsView Export dropdown opens on click and closes on Escape or outside click', async () => {
    vi.spyOn(api, 'get').mockImplementation((url) => {
      if (url.includes('/goals/exports')) {
        return Promise.resolve({ data: { jobs: [] } })
      }
      return Promise.resolve({
        data: {
          goals: [],
          pagination: { page: 1, perPage: 12, total: 0, totalPages: 1, hasNext: false, hasPrev: false }
        }
      })
    })

    const router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: '/app/goals', component: GoalsView },
        { path: '/app/dashboard', component: { template: '<div>Dash</div>' } }
      ]
    })
    await router.push('/app/goals')
    await router.isReady()

    const wrapper = mount(GoalsView, {
      attachTo: document.body,
      global: {
        plugins: [router, createPinia()],
        stubs: {
          GoalCard: true,
          GoalFormModal: true,
          GoalDetailDrawer: true,
          GoalDecomposerModal: true,
          PaginationBar: true
        }
      }
    })
    await flushPromises()

    const trigger = wrapper.find('.export-dropdown-wrap button[aria-haspopup="menu"]')
    expect(trigger.exists()).toBe(true)
    expect(trigger.attributes('aria-expanded')).toBe('false')
    expect(wrapper.find('[role="menu"]').exists()).toBe(false)

    // Open
    await trigger.trigger('click')
    expect(trigger.attributes('aria-expanded')).toBe('true')
    const menu = wrapper.find('[role="menu"]')
    expect(menu.exists()).toBe(true)
    expect(menu.findAll('[role="menuitem"]').length).toBe(5)

    // Close on Escape
    window.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await flushPromises()
    expect(wrapper.find('[role="menu"]').exists()).toBe(false)
    expect(trigger.attributes('aria-expanded')).toBe('false')

    // Open and close on outside click
    await trigger.trigger('click')
    expect(wrapper.find('[role="menu"]').exists()).toBe(true)
    document.body.click()
    await flushPromises()
    expect(wrapper.find('[role="menu"]').exists()).toBe(false)

    wrapper.unmount()
  })

  it('AppShell renders balanced 3-zone topbar utilities menu and smooth route transition veil', async () => {
    const AppShell = (await import('@/components/Layout/AppShell.vue')).default
    vi.spyOn(api, 'get').mockResolvedValue({ data: { notifications: [], unreadCount: 0, status: 'ok' } })
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: '/app/dashboard', name: 'dashboard', component: { template: '<div>Dash</div>' }, meta: { title: 'Samiksha — Sankalp' } },
        { path: '/app/goals', name: 'goals', component: { template: '<div>Goals</div>' }, meta: { title: 'Sankalp Patra — Sankalp' } },
        { path: '/app/sadhana', name: 'sadhana', component: { template: '<div>Sadhana</div>' }, meta: { title: 'Daily Sadhana — Sankalp' } },
        { path: '/app/journal', name: 'journal', component: { template: '<div>Journal</div>' } },
        { path: '/app/rooms', name: 'rooms', component: { template: '<div>Rooms</div>' } },
        { path: '/app/challenges', name: 'challenges', component: { template: '<div>Challenges</div>' } },
        { path: '/app/gurukul', name: 'gurukul', component: { template: '<div>Gurukul</div>' } },
        { path: '/app/templates', name: 'templates', component: { template: '<div>Templates</div>' } },
        { path: '/app/analytics', name: 'analytics', component: { template: '<div>Analytics</div>' } },
        { path: '/app/settings', name: 'settings', component: { template: '<div>Settings</div>' } },
        { path: '/', component: { template: '<div>Home</div>' } },
        { path: '/login', component: { template: '<div>Login</div>' } }
      ]
    })
    await router.push('/app/dashboard')
    await router.isReady()

    const wrapper = mount(AppShell, {
      attachTo: document.body,
      global: {
        plugins: [router, createPinia()],
        stubs: {
          BrandCrest: true,
          CommandPalette: true,
          FocusTimerModal: true,
          LanguagePicker: true,
          AppTourModal: true,
          ShortcutsModal: true
        }
      }
    })
    await flushPromises()

    // Utilities menu opens and exposes Chimes, Shortcuts, Tour, Home
    const moreBtn = wrapper.find('button[aria-label="More workspace options"]')
    expect(moreBtn.exists()).toBe(true)
    await moreBtn.trigger('click')
    expect(wrapper.find('.utils-dropdown').exists()).toBe(true)
    expect(wrapper.findAll('.utils-dropdown [role="menuitem"]').length).toBe(4)

    // Route change shows calm lotus transition veil
    vi.useFakeTimers()
    await router.push('/app/sadhana')
    await flushPromises()
    expect(wrapper.find('.route-veil').exists()).toBe(true)
    expect(wrapper.find('.route-veil').text()).toContain('Opening Daily Sadhana')

    // Settles smoothly after calm dwell
    vi.advanceTimersByTime(300)
    await flushPromises()
    expect(wrapper.find('.route-veil').exists()).toBe(false)

    wrapper.unmount()
  })
})
