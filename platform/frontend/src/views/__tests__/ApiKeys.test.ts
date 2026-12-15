import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createApp } from 'vue'
import { createPinia, setActivePinia } from 'pinia'

vi.mock('@/api', () => ({
  apiKeyApi: { list: vi.fn(async () => []), create: vi.fn(), remove: vi.fn() },
}))

import ElementPlus from 'element-plus'
import { apiKeyApi } from '@/api'
import { useAppStore } from '@/stores'
import ApiKeys from '../ApiKeys.vue'

describe('API 密钥页帮助内容', () => {
  let app: ReturnType<typeof createApp> | undefined
  let host: HTMLDivElement

  beforeEach(() => {
    ;(globalThis as any).ResizeObserver = class {
      observe() {}
      unobserve() {}
      disconnect() {}
    }
    setActivePinia(createPinia())
    const store = useAppStore()
    store.projects = [{ id: 1, name: '示例项目' } as any]
    store.currentProjectId = 1
    store.user = { id: 1, username: 'admin', role: 'admin' } as any
    host = document.createElement('div')
    document.body.appendChild(host)
  })

  afterEach(() => {
    app?.unmount()
    app = undefined
    host.remove()
    vi.clearAllMocks()
  })

  it('keeps the authentication details in a contextual help tooltip', async () => {
    const mounted = createApp(ApiKeys as any)
    mounted.use(ElementPlus)
    mounted.mount(host)
    app = mounted
    await new Promise((resolve) => setTimeout(resolve, 0))

    expect(host.querySelector('.usage-tip')).toBeNull()
    expect(host.querySelector('.hint-tip-icon')).not.toBeNull()
    expect(host.textContent).not.toContain('Authorization: Bearer fin_xxx')
    expect(apiKeyApi.list).toHaveBeenCalledWith(undefined)
  })
})
