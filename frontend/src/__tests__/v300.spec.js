import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createRouter, createMemoryHistory } from 'vue-router'
import PurusharthaQuiz from '@/components/Common/PurusharthaQuiz.vue'
import GoalDecomposerModal from '@/components/Goals/GoalDecomposerModal.vue'
import api from '@/services/api'

vi.mock('@/services/api', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    patch: vi.fn(),
    delete: vi.fn()
  },
  extractError: (err, fallback) => err?.response?.data?.error || fallback || 'Error'
}))

describe('v3.0.0 Consumer Launch Components', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
    vi.clearAllMocks()
  })

  it('PurusharthaQuiz completes 4 questions, computes balance & persists to localStorage', async () => {
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: '/', component: { template: '<div />' } },
        { path: '/register', name: 'register', component: { template: '<div />' } }
      ]
    })
    const wrapper = mount(PurusharthaQuiz, {
      global: {
        plugins: [router],
        stubs: {
          'router-link': { template: '<a><slot /></a>' },
          HeritageIcon: true
        }
      }
    })

    for (let i = 0; i < 4; i++) {
      const opts = wrapper.findAll('.q-opt')
      expect(opts.length).toBe(4)
      await opts[i === 2 ? 0 : 3].trigger('click')
    }

    expect(wrapper.find('.quiz-result').exists()).toBe(true)
    expect(wrapper.text()).toContain('81%')
    expect(wrapper.text()).toContain('Kama')
    expect(wrapper.text()).toContain('30-Day Phone-Free Mornings')
    expect(JSON.parse(localStorage.getItem('sankalp_quiz_result')).completed).toBe(true)

    await wrapper.find('.quiz-head button').trigger('click')
    expect(wrapper.find('.quiz-result').exists()).toBe(false)
    expect(localStorage.getItem('sankalp_quiz_result')).toBeNull()
  })

  it('GoalDecomposerModal calls /ai/decompose and renders editable plan preview', async () => {
    api.post.mockResolvedValueOnce({
      data: {
        source: 'local',
        plan: {
          title: 'Run half marathon',
          intention: 'Build steady endurance.',
          pillar: 'kama',
          category: 'health',
          priority: 'high',
          durationDays: 90,
          milestones: ['Base', '5k', '10k', '15k', '21k'],
          habits: [
            { title: '20 min run', sanskritName: 'Prana', timeOfDay: 'Morning' },
            { title: 'Sleep early', sanskritName: 'Nidra', timeOfDay: 'Night' }
          ]
        }
      }
    })

    const wrapper = mount(GoalDecomposerModal, {
      props: { open: true },
      global: {
        stubs: { HeritageIcon: true }
      }
    })

    await wrapper.find('#dec-prompt').setValue('Run half marathon')
    await wrapper.find('.dec-controls button').trigger('click')
    await flushPromises()

    expect(api.post).toHaveBeenCalledWith('/ai/decompose', {
      prompt: 'Run half marathon',
      durationDays: 90
    })
    expect(wrapper.find('.plan-preview').exists()).toBe(true)
    expect(wrapper.text()).toContain('5 Milestones')
    expect(wrapper.text()).toContain('2 Linked Daily Sadhana Rituals')
    expect(wrapper.text()).toContain('Adopt Sankalp Plan')
  })
})
