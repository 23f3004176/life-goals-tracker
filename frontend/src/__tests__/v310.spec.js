import { describe, it, expect, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import GuestWorkspaceView from '@/views/GuestWorkspaceView.vue'
import SoundscapeMixer from '@/components/Common/SoundscapeMixer.vue'
import { setLocale, t } from '@/utils/i18n'
import { buildWhatsAppUrl } from '@/utils/share'
import { track } from '@/utils/telemetry'

describe('v3.1.0 World-Class Features', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
    setLocale('en')
  })

  it('i18n switches cleanly between English, Hindi, and Hinglish', () => {
    expect(t('nav_sadhana')).toBe('Daily Sadhana')
    setLocale('hi')
    expect(t('nav_sadhana')).toBe('दैनिक साधना')
    setLocale('hinglish')
    expect(t('nav_sadhana')).toBe('Roz ki Sadhana')
  })

  it('buildWhatsAppUrl encodes text properly & telemetry fails safely', () => {
    const url = buildWhatsAppUrl('Join my Sankalp circle!')
    expect(url).toContain('https://wa.me/?text=')
    expect(url).toContain(encodeURIComponent('Join my Sankalp circle!'))
    expect(() => track('test_event', { ok: true })).not.toThrow()
  })

  it('GuestWorkspaceView lets visitors toggle rituals & add goals locally without login', async () => {
    const wrapper = mount(GuestWorkspaceView, {
      global: {
        stubs: {
          'router-link': { template: '<a><slot /></a>' },
          BrandCrest: true,
          HeritageIcon: true
        }
      }
    })

    expect(wrapper.text()).toContain('Zero Signup')
    await wrapper.find('.g-row').trigger('click')
    expect(wrapper.text()).toContain('1 / 3 done')

    await wrapper.find('.g-goals button').trigger('click')
    expect(wrapper.text()).toContain('50%')
  })

  it('SoundscapeMixer renders 4 ambient sliders and preset pills', async () => {
    const wrapper = mount(SoundscapeMixer, { props: { compact: true } })
    expect(wrapper.findAll('input[type="range"]').length).toBe(4)
    expect(wrapper.text()).toContain('Tanpura')
    expect(wrapper.text()).toContain('Monsoon Rain')
    expect(wrapper.findAll('.preset-row .preset-pill').length).toBe(6)
    expect(wrapper.findAll('.bell-row .preset-pill').length).toBe(4)
  })
})
