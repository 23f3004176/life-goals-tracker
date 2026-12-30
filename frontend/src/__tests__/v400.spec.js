import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createRouter, createMemoryHistory } from 'vue-router'
import { getPreset, playTempleBell } from '@/utils/soundscape'
import { acquireWakeLock, releaseWakeLock } from '@/utils/wakeLock'
import PwaInstallPrompt from '@/components/Common/PwaInstallPrompt.vue'
import AppTourModal from '@/components/Common/AppTourModal.vue'
import BlueprintsGalleryView from '@/views/BlueprintsGalleryView.vue'
import api, { resolveApiUrl } from '@/services/api'

describe('v4.0.0 utilities and components', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
    vi.restoreAllMocks()
  })

  it('soundscape exposes dusk & om presets and reuses bell AudioContext', () => {
    expect(getPreset('dusk').tanpura).toBeGreaterThan(0)
    expect(getPreset('om').bellMinutes).toBe(5)

    let created = 0
    class FakeAudioContext {
      constructor() {
        created += 1
        this.state = 'running'
        this.currentTime = 0
        this.destination = {}
      }
      resume() {
        return Promise.resolve()
      }
      createOscillator() {
        return {
          type: 'sine',
          frequency: { setValueAtTime: vi.fn() },
          connect: vi.fn(),
          start: vi.fn(),
          stop: vi.fn()
        }
      }
      createGain() {
        return {
          gain: { setValueAtTime: vi.fn(), exponentialRampToValueAtTime: vi.fn() },
          connect: vi.fn()
        }
      }
    }
    window.AudioContext = FakeAudioContext
    playTempleBell()
    playTempleBell()
    expect(created).toBe(1)
  })

  it('wakeLock acquires and releases gracefully', async () => {
    const release = vi.fn(() => Promise.resolve())
    Object.defineProperty(navigator, 'wakeLock', {
      configurable: true,
      value: { request: vi.fn(() => Promise.resolve({ released: false, release, addEventListener: vi.fn() })) }
    })
    expect(await acquireWakeLock()).toBe(true)
    await releaseWakeLock()
    expect(release).toHaveBeenCalledTimes(1)
  })

  it('PwaInstallPrompt appears only after celebration event', async () => {
    const wrapper = mount(PwaInstallPrompt)
    expect(wrapper.find('.pwa-banner').exists()).toBe(false)

    const evt = new Event('beforeinstallprompt')
    evt.preventDefault = vi.fn()
    evt.prompt = vi.fn()
    evt.userChoice = Promise.resolve({ outcome: 'accepted' })
    window.dispatchEvent(evt)
    await wrapper.vm.$nextTick()
    expect(wrapper.find('.pwa-banner').exists()).toBe(false)

    window.dispatchEvent(new Event('sankalp:celebrate'))
    await wrapper.vm.$nextTick()
    expect(wrapper.find('.pwa-banner').exists()).toBe(true)
    await wrapper.find('button.btn-ghost').trigger('click')
    expect(localStorage.getItem('sankalp_pwa_prompt_dismissed')).toBe('1')
  })

  it('BlueprintsGalleryView fetches and renders public blueprints', async () => {
    vi.spyOn(api, 'get').mockResolvedValue({
      data: {
        templates: [
          {
            id: 42,
            slug: 'morning-dharma-42',
            title: 'Morning Dharma Roadmap',
            description: 'Calm 30-day routine',
            pillar: 'dharma',
            category: 'personal',
            durationDays: 30,
            adoptCount: 12,
            authorName: 'Sankalp'
          }
        ]
      }
    })
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: '/', component: { template: '<div />' } },
        { path: '/blueprints', component: BlueprintsGalleryView },
        { path: '/b/:slug', component: { template: '<div />' } },
        { path: '/quiz', component: { template: '<div />' } },
        { path: '/tools/brahma-muhurta-calculator', component: { template: '<div />' } },
        { path: '/login', component: { template: '<div />' } }
      ]
    })
    await router.push('/blueprints')
    await router.isReady()
    const wrapper = mount(BlueprintsGalleryView, {
      global: { plugins: [router, createPinia()] }
    })
    await flushPromises()
    expect(wrapper.text()).toContain('Morning Dharma Roadmap')
    expect(wrapper.text()).toContain('12 adopted')
  })

  it('AppTourModal navigates through steps, skips cleanly, and resolveApiUrl builds full URL', async () => {
    expect(resolveApiUrl('/docs')).toContain('/api/docs')
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: '/', component: { template: '<div />' } },
        { path: '/app/dashboard', component: { template: '<div />' } },
        { path: '/app/goals', component: { template: '<div />' } },
        { path: '/app/sadhana', component: { template: '<div />' } },
        { path: '/app/rooms', component: { template: '<div />' } },
        { path: '/app/journal', component: { template: '<div />' } }
      ]
    })
    const wrapper = mount(AppTourModal, {
      props: { open: true },
      global: { plugins: [router] }
    })
    expect(wrapper.text()).toContain('Step 1 of 6')
    await wrapper.find('button.btn-primary').trigger('click')
    expect(wrapper.text()).toContain('Step 2 of 6')
    await wrapper.find('button[aria-label="Skip app tour"]').trigger('click')
    expect(wrapper.emitted('complete')).toBeTruthy()
    expect(wrapper.emitted('close')).toBeTruthy()
  })
})
