import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'

vi.mock('@/api', () => ({
  projectApi: { list: vi.fn() },
  envApi: { list: vi.fn() },
  authApi: { me: vi.fn(), login: vi.fn() },
  dictApi: { getMap: vi.fn() },
  getToken: vi.fn(),
  setToken: vi.fn(),
  clearToken: vi.fn(),
}))

import { projectApi } from '@/api'
import { useAppStore } from './index'

function deferred<T>() {
  let resolve!: (value: T) => void
  let reject!: (reason?: unknown) => void
  const promise = new Promise<T>((resolvePromise, rejectPromise) => {
    resolve = resolvePromise
    reject = rejectPromise
  })
  return { promise, resolve, reject }
}

describe('app store project loading', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.clearAllMocks()
  })

  it('tracks pending and completed project list requests', async () => {
    const request = deferred<any[]>()
    vi.mocked(projectApi.list).mockReturnValue(request.promise)
    const store = useAppStore() as any

    const load = store.loadProjects()
    expect(store.projectsLoading).toBe(true)

    request.resolve([{ id: 1, name: 'P1' }])
    await load

    expect(store.projectsLoading).toBe(false)
    expect(store.projectsLoadError).toBe(false)
    expect(store.projects).toHaveLength(1)
  })

  it('clears loading and records failure when project loading rejects', async () => {
    const request = deferred<any[]>()
    vi.mocked(projectApi.list).mockReturnValue(request.promise)
    const store = useAppStore() as any

    const load = store.loadProjects()
    expect(store.projectsLoading).toBe(true)
    request.reject(new Error('offline'))
    await expect(load).rejects.toThrow('offline')

    expect(store.projectsLoading).toBe(false)
    expect(store.projectsLoadError).toBe(true)
  })
})
