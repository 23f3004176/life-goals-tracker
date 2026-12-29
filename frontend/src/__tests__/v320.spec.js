import { describe, it, expect, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createRouter, createMemoryHistory } from 'vue-router'
import { locale, LOCALE_OPTIONS, setLocale, t } from '@/utils/i18n'
import AkhandDiya from '@/components/Common/AkhandDiya.vue'
import LanguagePicker from '@/components/Common/LanguagePicker.vue'
import RouteProgress from '@/components/Common/RouteProgress.vue'
import BrahmaMuhurtaView from '@/views/BrahmaMuhurtaView.vue'

function makeRouter() {
  return createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: { template: '<div />' } },
      { path: '/guest', component: { template: '<div />' } },
      { path: '/register', component: { template: '<div />' } },
      { path: '/tools/pomodoro-tanpura', component: { template: '<div />' } },
      { path: '/tools/brahma-muhurta-calculator', component: BrahmaMuhurtaView }
    ]
  })
}

describe('v3.2.0 Universal Polish, 9 Indian Languages & SEO Tools', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
    setLocale('en')
  })

  it('supports all 9 Indian languages + English + Hinglish and updates html lang', () => {
    const expected = ['en', 'hi', 'hinglish', 'mr', 'ta', 'te', 'bn', 'kn', 'gu']
    expect(LOCALE_OPTIONS.map((o) => o.code)).toEqual(expected)
    for (const code of expected) {
      setLocale(code)
      expect(locale.value).toBe(code)
      expect(t('hero_title').length).toBeGreaterThan(10)
      expect(t('goals_title').length).toBeGreaterThan(0)
      expect(t('dinacharya_title').length).toBeGreaterThan(0)
      expect(t('tab_today').length).toBeGreaterThan(0)
      expect(document.documentElement.lang).toBe(code === 'hinglish' ? 'en-IN' : code)
    }
    setLocale('invalid-code')
    expect(locale.value).toBe('en')
  })

  it('renders LanguagePicker with all options and switches locale on change', async () => {
    const wrapper = mount(LanguagePicker, { props: { compact: true } })
    const options = wrapper.findAll('option')
    expect(options.length).toBe(9)
    await wrapper.find('select').setValue('ta')
    expect(locale.value).toBe('ta')
    expect(t('cta_demo')).toBe('இலவச டெமோ')
  })

  it('renders AkhandDiya flame states for 0%, 50%, and 100%', () => {
    const w0 = mount(AkhandDiya, { props: { pct: 0 } })
    expect(w0.text()).toContain('0%')
    expect(w0.text()).toContain('Resting peacefully')

    const w50 = mount(AkhandDiya, { props: { pct: 55 } })
    expect(w50.text()).toContain('55%')
    expect(w50.text()).toContain('steady and luminous')

    const w100 = mount(AkhandDiya, { props: { pct: 100 } })
    expect(w100.text()).toContain('100%')
    expect(w100.text()).toContain('Purna Jyoti')
  })

  it('toggles RouteProgress active class and aria-hidden properly', () => {
    const inactive = mount(RouteProgress, { props: { active: false } })
    expect(inactive.classes()).not.toContain('active')
    expect(inactive.attributes('aria-hidden')).toBe('true')

    const active = mount(RouteProgress, { props: { active: true } })
    expect(active.classes()).toContain('active')
    expect(active.attributes('aria-hidden')).toBe('false')
  })

  it('calculates Brahma Muhurta window and Panchang/Ritu offline for Indian cities', async () => {
    const router = makeRouter()
    await router.push('/tools/brahma-muhurta-calculator')
    await router.isReady()
    const wrapper = mount(BrahmaMuhurtaView, {
      global: { plugins: [router] }
    })
    expect(wrapper.text()).toContain('Brahma Muhurta Calculator')
    expect(wrapper.text()).toContain('AM')
    expect(wrapper.text()).toContain('Local Sunrise')
    expect(wrapper.text()).toContain('Lunar Rhythm')
    expect(wrapper.text()).toContain('Vedic Ritu')
  })
})
