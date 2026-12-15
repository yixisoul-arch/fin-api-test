import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createApp, nextTick } from 'vue'

vi.mock('@/api', () => ({
  logApi: { list: vi.fn() },
  userApi: { simple: vi.fn(async () => []) },
}))

import ElementPlus from 'element-plus'
import { logApi } from '@/api'
import OperationLog from '../OperationLog.vue'

describe('OperationLog loading error', () => {
  let app: ReturnType<typeof createApp> | undefined
  let host: HTMLDivElement

  beforeEach(() => {
    ;(globalThis as any).ResizeObserver = class {
      observe() {}
      unobserve() {}
      disconnect() {}
    }
    vi.mocked(logApi.list).mockRejectedValue(new Error('Network Error'))
    host = document.createElement('div')
    document.body.appendChild(host)
  })

  afterEach(() => {
    app?.unmount()
    app = undefined
    document.body.innerHTML = ''
    vi.clearAllMocks()
  })

  it('shows a user-facing retry message without exposing the transport error', async () => {
    app = createApp(OperationLog as any)
    app.use(ElementPlus)
    app.mount(host)
    await new Promise((resolve) => setTimeout(resolve, 0))
    await nextTick()

    const error = host.querySelector('.app-load-error')?.textContent ?? ''
    expect(error).toContain('操作日志暂时无法加载，请稍后重试。')
    expect(error).not.toContain('Network Error')
    expect(error).toContain('重试')
  })

  it('allows an immediate retry after a request failure', async () => {
    vi.mocked(logApi.list)
      .mockRejectedValueOnce(new Error('Network Error'))
      .mockResolvedValueOnce([
        {
          id: 1,
          username: 'admin',
          action: 'update',
          target_type: 'testcase',
          target_id: 1,
          target_name: '示例用例',
          detail: null,
          created_at: '2026-12-11T20:00:00',
        } as any,
      ])

    app = createApp(OperationLog as any)
    app.use(ElementPlus)
    app.mount(host)
    await new Promise((resolve) => setTimeout(resolve, 0))
    await nextTick()

    const retry = [...host.querySelectorAll<HTMLButtonElement>('.el-button')]
      .find((button) => button.textContent?.trim() === '重试')
    expect(retry).toBeDefined()
    retry!.click()
    await new Promise((resolve) => setTimeout(resolve, 0))
    await nextTick()

    expect(host.querySelector('.app-load-error')).toBeNull()
    expect(host.textContent).toContain('示例用例')
    expect(logApi.list).toHaveBeenCalledTimes(2)
  })
})
