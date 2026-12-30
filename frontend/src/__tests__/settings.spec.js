import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createRouter, createMemoryHistory } from 'vue-router'
import SettingsView from '@/views/SettingsView.vue'
import api from '@/services/api'

describe('SettingsView — 5-sanctuary Sattvic organization', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
    vi.restoreAllMocks()
    vi.spyOn(api, 'get').mockImplementation((url) => {
      if (url === '/auth/me') {
        return Promise.resolve({
          data: {
            user: {
              id: 7,
              name: 'Ananya Rao',
              email: 'ananya@sankalp.in',
              title: 'Researcher',
              motto: 'Steady breath, steady craft.',
              dailyFocusTime: '05:30 AM (Brahma Muhurta)',
              timezone: 'Asia/Kolkata',
              digestEnabled: true,
              emailVerified: false
            }
          }
        })
      }
      if (url === '/auth/referrals') {
        return Promise.resolve({ data: { referralCode: 'ANANYA01', referredCount: 1, unlockedSkins: ['sandalwood'] } })
      }
      if (url === '/calendar/feed-info') {
        return Promise.resolve({ data: { token: 'tok1234567890123456', path: '/api/calendar/feed/tok1234567890123456.ics' } })
      }
      if (url === '/auth/tokens') return Promise.resolve({ data: { tokens: [] } })
      if (url === '/integrations/telegram/status') return Promise.resolve({ data: { configured: false, linked: false } })
      if (url === '/integrations/push/status') return Promise.resolve({ data: { configured: false, subscribed: false } })
      if (url === '/health') return Promise.resolve({ data: { status: 'ok', services: {} } })
      return Promise.resolve({ data: {} })
    })
  })

  async function mountSettings(path = '/app/settings') {
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: '/', component: { template: '<div />' } },
        { path: '/app/settings', component: SettingsView },
        { path: '/u/:id', component: { template: '<div />' } }
      ]
    })
    await router.push(path)
    await router.isReady()
    const wrapper = mount(SettingsView, {
      global: {
        plugins: [router, createPinia()],
        stubs: { HeritageIcon: true, LanguagePicker: true }
      }
    })
    await flushPromises()
    return wrapper
  }

  it('renders exactly 5 calm tabs and keeps Danger Zone collapsed in Security tab', async () => {
    const wrapper = await mountSettings()
    const tabs = wrapper.findAll('[role="tab"]')
    expect(tabs.length).toBe(5)
    expect(wrapper.text()).toContain('Personal Identity')
    expect(wrapper.text()).not.toContain('Permanently Delete')

    await tabs[1].trigger('click')
    await flushPromises()
    expect(wrapper.findAll('.skin-card').length).toBe(7)
    expect(wrapper.findAll('.swatch-dot').length).toBe(21)

    await tabs[4].trigger('click')
    await flushPromises()
    expect(wrapper.text()).toContain('Data Sovereignty & Backups')
    expect(wrapper.find('.danger-form').exists()).toBe(false)

    await wrapper.find('.danger-toggle').trigger('click')
    expect(wrapper.find('.danger-form').exists()).toBe(true)
  })

  it('supports deep-linking directly to ?tab=reminders', async () => {
    const wrapper = await mountSettings('/app/settings?tab=reminders')
    expect(wrapper.text()).toContain('Daily Sadhana Digest')
    expect(wrapper.text()).toContain('Telegram Quick-Log')
    expect(wrapper.text()).toContain('webcal://')
  })
})
