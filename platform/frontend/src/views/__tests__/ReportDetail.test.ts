import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createApp, nextTick } from 'vue'

const { report } = vi.hoisted(() => ({ report: vi.fn() }))

vi.mock('vue-router', () => ({
  useRoute: () => ({ params: { id: '404' }, name: 'ReportDetail' }),
  useRouter: () => ({ back: vi.fn(), push: vi.fn(), replace: vi.fn() }),
}))

vi.mock('@/api', () => ({
  execApi: { report },
  caseApi: { get: vi.fn(), execute: vi.fn(), batchExecute: vi.fn() },
}))

vi.mock('@/composables/useExecutionRunner', () => ({
  useExecutionRunner: () => ({ refreshWhileRunning: vi.fn(() => vi.fn()) }),
}))

import ElementPlus from 'element-plus'
import ReportDetail from '../ReportDetail.vue'

describe('ReportDetail loading error state', () => {
  let app: ReturnType<typeof createApp> | undefined
  let host: HTMLDivElement

  beforeEach(() => {
    report.mockRejectedValue(new Error('报告暂时无法加载'))
    host = document.createElement('div')
    document.body.appendChild(host)
  })

  afterEach(() => {
    app?.unmount()
    app = undefined
    document.body.innerHTML = ''
    vi.clearAllMocks()
  })

  it('shows a clear report identity while the record is unavailable', async () => {
    app = createApp(ReportDetail as any)
    app.use(ElementPlus)
    app.mount(host)
    await new Promise((resolve) => setTimeout(resolve, 0))
    await nextTick()

    expect(host.querySelector('.app-load-error')?.textContent).toContain('报告暂时无法加载')
    expect(host.querySelector('.summary-case-name')?.textContent?.trim()).toBe('执行报告')
    expect(host.querySelector('.summary-case-name')?.getAttribute('title')).toBe('执行报告')
    expect(host.querySelector('.summary-meta')?.getAttribute('title')).not.toContain('undefined')
  })
})
