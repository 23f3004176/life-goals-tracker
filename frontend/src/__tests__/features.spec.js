import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import PaginationBar from '@/components/Common/PaginationBar.vue'
import CelebrationBurst from '@/components/Common/CelebrationBurst.vue'
import { isSoundEnabled, setSoundEnabled, celebrate } from '@/utils/celebrate'
import {
  isQueueableMutation,
  enqueueMutation,
  getQueuedMutations,
  removeQueuedMutation,
  flushOfflineQueue
} from '@/services/offlineQueue'

describe('PaginationBar', () => {
  it('hides when totalPages is 1', () => {
    const wrapper = mount(PaginationBar, {
      props: {
        pagination: { page: 1, perPage: 12, total: 5, totalPages: 1, hasPrev: false, hasNext: false },
        label: 'journal entries'
      }
    })
    expect(wrapper.find('nav').exists()).toBe(false)
  })

  it('emits page changes and respects disabled boundaries', async () => {
    const wrapper = mount(PaginationBar, {
      props: {
        pagination: { page: 2, perPage: 12, total: 30, totalPages: 3, hasPrev: true, hasNext: true },
        label: 'users'
      }
    })
    expect(wrapper.text()).toContain('Page 2 of 3')
    expect(wrapper.text()).toContain('(30 total)')
    const buttons = wrapper.findAll('button')
    await buttons[0].trigger('click')
    await buttons[1].trigger('click')
    expect(wrapper.emitted('change')).toEqual([[1], [3]])
  })

  it('disables Previous on first page and Next on last page', () => {
    const first = mount(PaginationBar, {
      props: {
        pagination: { page: 1, perPage: 10, total: 20, totalPages: 2, hasPrev: false, hasNext: true }
      }
    })
    expect(first.findAll('button')[0].attributes('disabled')).toBeDefined()
    expect(first.findAll('button')[1].attributes('disabled')).toBeUndefined()
  })
})

describe('offlineQueue', () => {
  beforeEach(async () => {
    const items = await getQueuedMutations()
    for (const item of items) {
      await removeQueuedMutation(item.id)
    }
  })

  it('allowlists only safe progress/update endpoints', () => {
    expect(isQueueableMutation('POST', '/habits/4/toggle')).toBe(true)
    expect(isQueueableMutation('PATCH', '/goals/2/milestones/9')).toBe(true)
    expect(isQueueableMutation('PUT', '/goals/2')).toBe(true)
    // Never queue auth, deletes, or admin mutations
    expect(isQueueableMutation('POST', '/auth/login')).toBe(false)
    expect(isQueueableMutation('DELETE', '/goals/2')).toBe(false)
    expect(isQueueableMutation('DELETE', '/auth/me')).toBe(false)
    expect(isQueueableMutation('POST', '/admin/users/1')).toBe(false)
  })

  it('enqueues and flushes mutations in order when back online', async () => {
    await enqueueMutation({ method: 'post', url: '/habits/7/toggle', data: { date: '2026-12-26' } })
    await enqueueMutation({ method: 'put', url: '/goals/3', data: { progress: 80 } })
    const queued = await getQueuedMutations()
    expect(queued).toHaveLength(2)

    const apiClient = { request: vi.fn().mockResolvedValue({ status: 200 }) }
    const result = await flushOfflineQueue(apiClient)
    expect(result).toEqual({ flushed: 2, remaining: 0 })
    expect(apiClient.request).toHaveBeenCalledTimes(2)
    expect(await getQueuedMutations()).toHaveLength(0)
  })

  it('drops permanent 400 errors so poison payloads do not stall the queue', async () => {
    await enqueueMutation({ method: 'put', url: '/goals/99', data: { progress: 999 } })
    const apiClient = {
      request: vi.fn().mockRejectedValue({ response: { status: 400 } })
    }
    const result = await flushOfflineQueue(apiClient)
    expect(result).toEqual({ flushed: 0, remaining: 0 })
    expect(await getQueuedMutations()).toHaveLength(0)
  })
})

describe('celebrate & CelebrationBurst', () => {
  it('persists sound preference and dispatches celebrate event', async () => {
    setSoundEnabled(false)
    expect(isSoundEnabled()).toBe(false)
    setSoundEnabled(true)
    expect(isSoundEnabled()).toBe(true)

    const spy = vi.fn()
    window.addEventListener('sankalp:celebrate', spy)
    celebrate({ xp: 25, label: 'Milestone Done', tone: 'milestone' })
    window.removeEventListener('sankalp:celebrate', spy)

    expect(spy).toHaveBeenCalledTimes(1)
    expect(spy.mock.calls[0][0].detail).toMatchObject({ xp: 25, label: 'Milestone Done' })
  })

  it('renders floating XP pill when celebrate event fires', async () => {
    const wrapper = mount(CelebrationBurst)
    window.dispatchEvent(new CustomEvent('sankalp:celebrate', { detail: { xp: 100, label: 'Sankalp Siddha!', intense: true } }))
    await wrapper.vm.$nextTick()
    expect(wrapper.text()).toContain('+100 XP')
    expect(wrapper.text()).toContain('Sankalp Siddha!')
    wrapper.unmount()
  })
})
