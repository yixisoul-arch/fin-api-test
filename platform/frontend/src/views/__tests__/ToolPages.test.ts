import { afterEach, describe, expect, it } from 'vitest'
import { createApp, nextTick } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'
import ElementPlus from 'element-plus'
import { TOOLS } from '@/constants/tools'

const mounted: Array<{ app: ReturnType<typeof createApp>; element: HTMLDivElement }> = []

async function mountPage(component: Parameters<typeof createApp>[0]) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/:pathMatch(.*)*', component: { render: () => null } }],
  })
  const app = createApp(component)
  app.use(ElementPlus)
  app.use(router)
  const element = document.createElement('div')
  document.body.appendChild(element)
  app.mount(element)
  mounted.push({ app, element })
  await nextTick()
  return { element, router }
}

afterEach(() => {
  mounted.splice(0).forEach(({ app, element }) => {
    app.unmount()
    element.remove()
  })
})

describe('工具箱页面', () => {
  it('为每个工具提供可键盘访问的真实路由链接', async () => {
    const { element } = await mountPage((await import('../tools/Toolbox.vue')).default)
    const links = [...element.querySelectorAll<HTMLAnchorElement>('.tool-card')]

    expect(links).toHaveLength(TOOLS.length)
    expect(links.map((link) => link.getAttribute('href'))).toEqual(TOOLS.map((tool) => tool.path))
    expect(links.map((link) => link.querySelector('.tool-name')?.textContent?.trim()))
      .toEqual(TOOLS.map((tool) => tool.name))
  })
})

describe('JWT 解码页面', () => {
  it('清空输入后移除上一次解码结果', async () => {
    const { element } = await mountPage((await import('../tools/JwtTool.vue')).default)
    const input = element.querySelector<HTMLTextAreaElement>('.el-textarea__inner')
    expect(input).not.toBeNull()

    input!.value = 'eyJhbGciOiJub25lIn0.eyJzdWIiOiIxIn0.'
    input!.dispatchEvent(new Event('input', { bubbles: true }))
    await nextTick()
    expect(element.querySelector('.jwt-grid')).not.toBeNull()

    input!.value = ''
    input!.dispatchEvent(new Event('input', { bubbles: true }))
    await nextTick()
    expect(element.querySelector('.jwt-grid')).toBeNull()
    expect(element.querySelector('.empty-state')).not.toBeNull()
  })
})
