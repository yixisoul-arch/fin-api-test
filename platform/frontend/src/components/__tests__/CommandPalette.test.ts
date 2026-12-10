import { createApp, nextTick } from 'vue'
import { afterEach, describe, expect, it, vi } from 'vitest'

const push = vi.fn()
const projectStore = { currentProjectId: 7, user: { role: 'admin' }, setProject: vi.fn() }
let unmount: (() => void) | undefined

vi.mock('vue-router', () => ({ useRouter: () => ({ push }) }))
vi.mock('@/stores', () => ({ useAppStore: () => projectStore }))
vi.mock('@/constants/tools', () => ({ TOOLS: [] }))
vi.mock('@/api', () => ({
  caseApi: { list: vi.fn().mockResolvedValue([{ id: 1, name: '支付订单' }]) },
  apiApi: { list: vi.fn().mockResolvedValue([{ id: 2, name: '订单查询', method: 'GET', code: 'order.query', path: '/orders' }]) },
  projectApi: { list: vi.fn().mockResolvedValue([{ id: 3, name: '支付项目' }]) },
  datasetApi: { list: vi.fn().mockResolvedValue([{ id: 4, name: '支付数据' }]) },
  envApi: { list: vi.fn().mockResolvedValue([{ id: 5, name: '测试环境' }]) },
  fileApi: { list: vi.fn().mockResolvedValue([{ id: 6, name: '支付契约' }]) },
  dictApi: { list: vi.fn().mockResolvedValue([{ id: 7, key: 'currency', label: '币种' }]) },
}))

async function mountPalette() {
  const { default: CommandPalette } = await import('../CommandPalette.vue')
  const app = createApp(CommandPalette)
  app.component('el-dialog', {
    props: { modelValue: Boolean },
    template: '<div v-if="modelValue"><slot /></div>',
  })
  app.component('el-icon', { template: '<span><slot /></span>' })
  app.component('el-tag', { template: '<span><slot /></span>' })
  app.component('el-tooltip', { template: '<div><slot /></div>' })
  app.component('EmptyState', { template: '<div><slot /></div>' })
  const host = document.createElement('div')
  document.body.appendChild(host)
  app.mount(host)
  unmount = () => app.unmount()
  window.dispatchEvent(new KeyboardEvent('keydown', { key: 'k', ctrlKey: true }))
  await nextTick()
  await Promise.resolve()
  await nextTick()
  return host
}

describe('CommandPalette 搜索结果', () => {
  afterEach(() => {
    unmount?.()
    unmount = undefined
    document.body.innerHTML = ''
    vi.clearAllMocks()
  })

  it('汇总多类资源，按搜索评分排序并保留管理员导航', async () => {
    const host = await mountPalette()
    expect(host.textContent).toContain('前往 用户管理')
    const input = host.querySelector<HTMLInputElement>('.cmd-input')!
    input.value = '支付'
    input.dispatchEvent(new Event('input', { bubbles: true }))
    await nextTick()

    const items = Array.from(host.querySelectorAll('.cmd-item'))
    expect(items.length).toBeGreaterThanOrEqual(4)
    expect(items[0].textContent).toContain('支付')
    expect(items.some((item) => item.textContent?.includes('用例'))).toBe(true)
    expect(items.some((item) => item.textContent?.includes('数据集'))).toBe(true)
  })

  it('Ctrl+K 打开后 Enter 选择首项并执行其导航动作', async () => {
    const host = await mountPalette()
    const input = host.querySelector<HTMLInputElement>('.cmd-input')!
    input.value = '订单查询'
    input.dispatchEvent(new Event('input', { bubbles: true }))
    await nextTick()
    input.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }))
    expect(push).toHaveBeenCalledWith('/apis/edit/2')
  })
})
