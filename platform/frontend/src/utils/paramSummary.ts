/** 四来源参数徽标的摘要（纯函数，ParamSourceBadge 用 v-html 渲染其返回值）。
 *
 *  返回值是 HTML 片段，因此所有来自用户的数据——常量值、节点名、变量路径、函数名、
 *  入参名与入参值——拼入前必须经 escapeHtml。2026-12-08 之前「函数」分支漏了转义：
 *  入参值里写一段 <img onerror>，任何打开该数据集页的人浏览器里都会执行它。 */
import { funcMeta } from '@/constants/funcRegistry'
import type { ParamSpec } from '@/api'

export interface ParamSummaryOptions {
  /** 字段类型为 file：常量摘要显示「文件#ID」 */
  fileField?: boolean
  /** 节点 id → 节点中文名（引用摘要用；查不到回退节点 id） */
  refLabels?: Record<string, string>
  /** 常量容器（对象/数组）的文本化；组件侧带缓存，避免全表重渲染时重复 stringify */
  containerText?: (value: object) => string
  /** 摘要最大字符数，超出截断并加省略号 */
  max?: number
}

const SUMMARY_MAX = 42

export function escapeHtml(s: string): string {
  return s
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}

function stringifyValue(v: unknown): string {
  if (v === undefined || v === null) return ''
  if (typeof v === 'object') {
    try {
      return JSON.stringify(v) ?? ''
    } catch {
      return String(v)
    }
  }
  return String(v)
}

function truncateHtml(text: string, max: number): string {
  return text.length > max ? escapeHtml(text.slice(0, max)) + '<i>…</i>' : escapeHtml(text)
}

const dim = (text: string): string => `<span class="psb-dim">${escapeHtml(text)}</span>`
const bold = (html: string): string => `<b>${html}</b>`

function renderConstant(spec: ParamSpec, opts: ParamSummaryOptions, max: number): string {
  const value = spec.value
  if (value === '' || value === null || value === undefined) return dim('（空）')
  const text = typeof value === 'object' && opts.containerText
    ? opts.containerText(value)
    : stringifyValue(value)
  const preview = truncateHtml(text, max)
  return opts.fileField ? `${dim('文件')}${bold('#' + preview)}` : preview
}

function renderReference(spec: ParamSpec, opts: ParamSummaryOptions, max: number): string {
  const node = opts.refLabels?.[spec.node_id || ''] || spec.node_id || '?'
  const path = spec.var_path || '?'
  const arrayLabel = spec.as_array ? ` ${dim('[包数组]')}` : ''
  return `${bold(truncateHtml(node, max) + dim('.') + truncateHtml(path, max))}${arrayLabel}`
}

function renderFunction(spec: ParamSpec, max: number): string {
  const label = funcMeta(spec.func || '')?.label || spec.func || '?'
  const args = (spec.args || [])
    .map((arg) => `${arg.name}=${arg.kind === 'ref' ? 'ref' : stringifyValue(arg.value)}`)
    .join(', ')
  return `${bold(truncateHtml(label, max))} ${dim(`(${args})`)}`
}

function renderSql(spec: ParamSpec, max: number): string {
  const column = spec.column ? ` → ${escapeHtml(spec.column)}` : ''
  const query = (spec.sql || '').replace(/\s+/g, ' ')
  // SQL 摘要历史上将截断后的片段再作为文本显示。
  return `${bold('SQL')}${column} ${dim(truncateHtml(query, max))}`
}

export function buildParamSummary(spec: ParamSpec, opts: ParamSummaryOptions = {}): string {
  const max = opts.max ?? SUMMARY_MAX
  switch (spec.source) {
    case 'constant': return renderConstant(spec, opts, max)
    case 'ref': return renderReference(spec, opts, max)
    case 'func': return renderFunction(spec, max)
    case 'sql': return renderSql(spec, max)
    default: return ''
  }
}
