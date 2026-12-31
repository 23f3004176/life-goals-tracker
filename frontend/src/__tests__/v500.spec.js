import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createRouter, createMemoryHistory } from 'vue-router'
import ToggleSwitch from '@/components/Common/ToggleSwitch.vue'
import ShortcutsModal from '@/components/Common/ShortcutsModal.vue'
import AppShell from '@/components/Layout/AppShell.vue'
import PricingView from '@/views/PricingView.vue'
import GurukulView from '@/views/GurukulView.vue'
import { createShortcutHandler } from '@/utils/shortcuts'
import { encryptText, decryptText, isCryptoSupported, isEncryptedPayload } from '@/utils/crypto'
import api from '@/services/api'

describe('v5.0.0 ToggleSwitch, Shortcuts, Crypto, Pricing & Gurukul', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
    vi.restoreAllMocks()
  })

  it('ToggleSwitch emits update:modelValue on click and Space/Enter with proper ARIA', async () => {
    const wrapper = mount(ToggleSwitch, {
      props: { modelValue: false, label: 'Calm Mode', description: 'Hide extra charts' }
    })
    const btn = wrapper.find('[role="switch"]')
    expect(btn.attributes('aria-checked')).toBe('false')
    await btn.trigger('click')
    expect(wrapper.emitted('update:modelValue')?.[0]).toEqual([true])
    await wrapper.find('.toggle-copy').trigger('click')
    expect(wrapper.emitted('update:modelValue')?.[1]).toEqual([true])
    await btn.trigger('keydown.space')
    expect(wrapper.emitted('update:modelValue')?.[2]).toEqual([true])
  })

  it('Shortcuts engine ignores editable inputs and supports g+d, ?, f, and [', () => {
    const router = { push: vi.fn() }
    const onToggleHelp = vi.fn()
    const onToggleFocus = vi.fn()
    const onToggleSidebar = vi.fn()
    const handler = createShortcutHandler({ router, onToggleHelp, onToggleFocus, onToggleSidebar })

    // Ignored inside input
    handler({ key: '?', target: { tagName: 'INPUT' }, preventDefault: vi.fn() })
    handler({ key: '[', target: { tagName: 'TEXTAREA' }, preventDefault: vi.fn() })
    expect(onToggleHelp).not.toHaveBeenCalled()
    expect(onToggleSidebar).not.toHaveBeenCalled()

    // '?' opens guide
    handler({ key: '?', target: { tagName: 'BODY' }, preventDefault: vi.fn() })
    expect(onToggleHelp).toHaveBeenCalledTimes(1)

    // '[' toggles sidebar rail
    handler({ key: '[', target: { tagName: 'BODY' }, preventDefault: vi.fn() })
    expect(onToggleSidebar).toHaveBeenCalledTimes(1)

    // 'f' toggles focus timer
    handler({ key: 'f', target: { tagName: 'BODY' }, preventDefault: vi.fn() })
    expect(onToggleFocus).toHaveBeenCalledTimes(1)

    // 'g' then 'd' navigates to Dashboard
    handler({ key: 'g', target: { tagName: 'BODY' }, preventDefault: vi.fn() })
    handler({ key: 'd', target: { tagName: 'BODY' }, preventDefault: vi.fn() })
    expect(router.push).toHaveBeenCalledWith('/app/dashboard')
  })

  it('AppShell desktop sidebar toggle collapses rail, persists state, and responds to Ctrl+B and [', async () => {
    vi.spyOn(api, 'get').mockResolvedValue({ data: { notifications: [], unreadCount: 0, status: 'ok' } })
    const origBeacon = navigator.sendBeacon
    navigator.sendBeacon = vi.fn(() => true)
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: '/app/dashboard', component: { template: '<div>Dash</div>' }, meta: { title: 'Dashboard — Sankalp' } },
        { path: '/app/goals', component: { template: '<div>Goals</div>' } },
        { path: '/app/sadhana', component: { template: '<div>Sadhana</div>' } },
        { path: '/app/journal', component: { template: '<div>Journal</div>' } },
        { path: '/app/rooms', component: { template: '<div>Rooms</div>' } },
        { path: '/app/challenges', component: { template: '<div>Challenges</div>' } },
        { path: '/app/gurukul', component: { template: '<div>Gurukul</div>' } },
        { path: '/app/templates', component: { template: '<div>Templates</div>' } },
        { path: '/app/analytics', component: { template: '<div>Analytics</div>' } },
        { path: '/app/settings', component: { template: '<div>Settings</div>' } },
        { path: '/', component: { template: '<div>Home</div>' } },
        { path: '/login', component: { template: '<div>Login</div>' } }
      ]
    })
    await router.push('/app/dashboard')
    await router.isReady()

    const wrapper = mount(AppShell, {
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

    const toggle = wrapper.find('#desktop-sidebar-toggle')
    const sidebar = wrapper.find('#app-sidebar')
    expect(toggle.attributes('aria-expanded')).toBe('true')
    expect(sidebar.classes()).not.toContain('collapsed')

    await toggle.trigger('click')
    expect(toggle.attributes('aria-expanded')).toBe('false')
    expect(sidebar.classes()).toContain('collapsed')
    expect(wrapper.find('.app-shell').classes()).toContain('sidebar-collapsed')
    expect(localStorage.getItem('sankalp_sidebar_collapsed')).toBe('true')

    // Ctrl+B expands back
    window.dispatchEvent(new KeyboardEvent('keydown', { key: 'b', ctrlKey: true }))
    await flushPromises()
    expect(toggle.attributes('aria-expanded')).toBe('true')
    expect(localStorage.getItem('sankalp_sidebar_collapsed')).toBe('false')

    // '[' collapses again
    window.dispatchEvent(new KeyboardEvent('keydown', { key: '[' }))
    await flushPromises()
    expect(toggle.attributes('aria-expanded')).toBe('false')
    expect(sidebar.classes()).toContain('collapsed')
    expect(navigator.sendBeacon).toHaveBeenCalled()
    expect(navigator.sendBeacon.mock.calls[0][0]).toMatch(/\/api\/events$/)
    expect(navigator.sendBeacon.mock.calls[0][0]).not.toContain('//events')

    wrapper.unmount()
    navigator.sendBeacon = origBeacon
  })

  it('ShortcutsModal renders cheat-sheet groups and toggles shortcut preference', async () => {
    const wrapper = mount(ShortcutsModal, {
      props: { open: true },
      global: { stubs: { HeritageIcon: true, teleport: true } }
    })
    expect(wrapper.text()).toContain('Keyboard Shortcuts')
    expect(wrapper.text()).toContain('Dashboard (Today)')
    await wrapper.find('#shortcuts-modal-toggle').trigger('click')
    expect(localStorage.getItem('sankalp_shortcuts_enabled')).toBe('false')
  })

  it('crypto.js performs AES-256-GCM encrypt/decrypt round-trip when SubtleCrypto is available', async () => {
    if (!isCryptoSupported()) return
    const secret = 'Om shanti shanti shanti — private reflection'
    const cipher = await encryptText(secret, 'my-strong-passphrase')
    expect(isEncryptedPayload(cipher)).toBe(true)
    expect(cipher).not.toContain('private reflection')
    const plain = await decryptText(cipher, 'my-strong-passphrase')
    expect(plain).toBe(secret)
    await expect(decryptText(cipher, 'wrong-passphrase')).rejects.toThrow()
  })

  it('PricingView switches INR/USD and Monthly/Annual via ToggleSwitches', async () => {
    vi.spyOn(api, 'get').mockResolvedValue({
      data: {
        scholarshipsFunded: 4,
        razorpayConfigured: false,
        stripeConfigured: false,
        plans: [
          { code: 'free', name: 'Sadhaka Free', badge: 'Core', priceINR: 0, priceUSD: 0, interval: 'forever', description: 'Free', features: ['Goals'] },
          { code: 'india_annual', name: 'India Annual', badge: 'Best', priceINR: 999, priceUSD: 0, interval: 'year', description: 'IN', features: ['Plus'] },
          { code: 'india_monthly', name: 'India Monthly', badge: 'UPI', priceINR: 149, priceUSD: 0, interval: 'month', description: 'IN', features: ['Plus'] },
          { code: 'global_annual', name: 'Global Annual', badge: 'Best', priceINR: 0, priceUSD: 49, interval: 'year', description: 'GL', features: ['Plus'] },
          { code: 'global_monthly', name: 'Global Monthly', badge: 'Stripe', priceINR: 0, priceUSD: 7.99, interval: 'month', description: 'GL', features: ['Plus'] },
          { code: 'campus', name: 'Campus B2B', badge: 'B2B', priceINR: 0, priceUSD: 0, interval: 'custom', description: 'Org', features: ['Orgs'] }
        ]
      }
    })
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: '/', component: { template: '<div />' } },
        { path: '/pricing', component: PricingView },
        { path: '/gurukul', component: { template: '<div />' } },
        { path: '/blueprints', component: { template: '<div />' } },
        { path: '/login', component: { template: '<div />' } },
        { path: '/register', component: { template: '<div />' } }
      ]
    })
    await router.push('/pricing')
    await router.isReady()
    const wrapper = mount(PricingView, {
      global: { plugins: [router, createPinia()], stubs: { BrandCrest: true, HeritageIcon: true } }
    })
    await flushPromises()
    expect(wrapper.text()).toContain('₹999')
    await wrapper.find('#pricing-interval-toggle').trigger('click')
    expect(wrapper.text()).toContain('₹149')
    await wrapper.find('#pricing-currency-toggle').trigger('click')
    expect(wrapper.text()).toContain('$7.99')
  })

  it('GurukulView renders cohorts and Campus & Teams tab cleanly', async () => {
    vi.spyOn(api, 'get').mockImplementation((url) => {
      if (url === '/gurukul/cohorts') {
        return Promise.resolve({
          data: {
            platformFeePct: 15,
            cohorts: [
              {
                slug: 'dawn-21',
                title: '21-Day Dawn Reset',
                description: 'Wake up gently',
                pillar: 'dharma',
                durationDays: 21,
                priceINR: 0,
                priceUSD: 0,
                creatorName: 'Sankalp Curated',
                scheduleNote: '05:30 AM IST',
                enrolledCount: 12,
                enrolled: false
              }
            ]
          }
        })
      }
      return Promise.resolve({ data: { organizations: [] } })
    })
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: '/', component: { template: '<div />' } },
        { path: '/gurukul', component: GurukulView },
        { path: '/pricing', component: { template: '<div />' } },
        { path: '/login', name: 'login', component: { template: '<div />' } }
      ]
    })
    await router.push('/gurukul')
    await router.isReady()
    const wrapper = mount(GurukulView, {
      global: { plugins: [router, createPinia()], stubs: { BrandCrest: true, HeritageIcon: true } }
    })
    await flushPromises()
    expect(wrapper.text()).toContain('21-Day Dawn Reset')
    await wrapper.get('[role="tab"]:nth-child(2)').trigger('click')
    expect(wrapper.text()).toContain('Sign in to create or join a private Campus or Workplace Sangha workspace.')
  })
})
