<template>
  <el-drawer
    :model-value="visible"
    @update:model-value="$emit('update:visible', $event)"
    title="节点配置"
    size="min(780px, 92vw)"
    direction="rtl"
    class="node-config-drawer"
    destroy-on-close
  >
    <el-tabs v-if="draft" v-model="activeTab" class="node-config-tabs">
      <el-tab-pane label="基础配置" name="basic">
        <el-form label-width="100px">
          <el-form-item label="节点ID">
            <el-input :model-value="draft.node_id" disabled />
          </el-form-item>
          <el-form-item label="绑定来源">
            <el-radio-group v-model="bindMode" @change="onBindModeChange">
              <el-radio-button value="api">绑接口</el-radio-button>
              <el-radio-button value="ref">引用接口用例</el-radio-button>
            </el-radio-group>
          </el-form-item>
          <el-form-item v-if="!isRef" label="绑定接口" required>
            <el-select v-model="draft.api_id" placeholder="选择接口（必选）" filterable style="width: 100%">
              <el-option-group
                v-for="g in apiGroupsByProject"
                :key="g.projectId"
                :label="g.label"
              >
                <el-option
                  v-for="a in g.apis"
                  :key="a.id"
                  :label="`${a.name} (${a.method} ${a.path})`"
                  :value="a.id"
                />
              </el-option-group>
            </el-select>
          </el-form-item>
          <el-form-item v-else label="接口用例" required>
            <el-select v-model="draft.referenced_case_id" placeholder="选择接口用例（单节点用例）" filterable style="width: 100%">
              <el-option v-for="c in apiCaseOptions" :key="c.id" :label="c.label" :value="c.id" />
            </el-select>
            <div class="readonly-note">🔒 完全接管：断言与后置提取来自接口用例，本节点不可编辑；修改请前往接口用例本身，改动将同步到所有引用点。</div>
          </el-form-item>
          <!-- 节点级环境绑定：默认跟随（跨项目=项目绑定/该项目默认环境；原生=用例环境） -->
          <el-form-item>
            <template #label>执行环境<HintTip content="节点级环境例外：默认跟随即可——跨项目节点用该项目在用例列表「执行环境」列所选环境（无绑定时用该项目默认环境），原生项目节点用用例绑定环境。仅当本节点需要不同于上述默认的环境时才在此显式指定" /></template>
            <el-select
              v-model="nodeEnvId"
              placeholder="跟随项目/用例环境"
              clearable
              style="width: 100%"
              :disabled="isRef"
            >
              <el-option
                v-for="e in nodeEnvOptions"
                :key="e.id"
                :label="e.name + (e.is_default ? '（默认）' : '')"
                :value="e.id"
              />
            </el-select>
            <div v-if="crossNodeWithoutEnv" class="env-warn">所属项目未配置任何环境：执行时该节点会明确失败，请先在环境管理中为该项目配置环境</div>
          </el-form-item>
          <el-form-item label="等待时间">
            <el-input-number
              v-model="waitAfterMs"
              :min="0"
              :step="500"
              :step-strict="false"
              controls-position="right"
              style="width: 180px"
              :disabled="isRef"
            />
            <span class="wait-unit">ms</span>
          </el-form-item>
          <!-- 契约模板问号保留：绑定后校验口径翻转（模板外=契约外），删了会误用 -->
          <el-form-item>
            <template #label>契约模板<HintTip content="契约校验口径：绑定后只校验模板内字段（模板内全 must、模板外参数算契约外）；同接口多入参形态（如 check/submit）各节点可绑不同模板。模板在接口编辑页维护" /></template>
            <el-select
              v-model="contractTemplateId"
              placeholder="全量字段（未绑定）"
              clearable
              style="width: 100%"
              :disabled="isRef || !draft.api_id"
            >
              <el-option
                v-for="t in templates"
                :key="t.id"
                :label="`${t.name}（${t.field_keys.length} 字段）`"
                :value="t.id"
              />
            </el-select>
          </el-form-item>
        </el-form>
      </el-tab-pane>

      <el-tab-pane label="后置提取" name="extract" :disabled="isRef">
        <PostExtractTable v-model="draft.post_extract" :ref-groups="refGroups" />
      </el-tab-pane>

      <el-tab-pane label="断言规则" name="assert" :disabled="isRef">
        <AssertionTable v-model="draft.assertions" :ref-groups="refGroups" />
        <div class="tip-with-help">
          <el-button text size="small" class="help-link" @click="store.openCoreCapability('assertion')">
            <el-icon><QuestionFilled /></el-icon> 查看断言规则
          </el-button>
        </div>
      </el-tab-pane>
    </el-tabs>

    <template #footer>
      <el-button @click="$emit('update:visible', false)">取消</el-button>
      <!-- 双层保存语义：此处仅应用到画布，持久化需再点画布右上「保存用例」 -->
      <el-button type="primary" @click="onSave">应用配置</el-button>
    </template>
  </el-drawer>
</template>

<script setup lang="ts">
import { ref, watch, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { QuestionFilled } from '@element-plus/icons-vue'
import PostExtractTable from './PostExtractTable.vue'
import HintTip from './HintTip.vue'
import AssertionTable from './AssertionTable.vue'
import { useAppStore } from '@/stores'
import { apiApi, type ApiContractTemplate, type ApiDef, type Environment, type NodeConfig, type TestCase } from '@/api'
import type { RefVarGroup } from './VarRefSelect.vue'

const store = useAppStore()

const props = defineProps<{
  visible: boolean
  config: NodeConfig
  apis: ApiDef[]
  /** 各项目环境表（节点级环境绑定数据源）：projectId → 该项目环境列表 */
  envsByProject?: Record<number, Environment[]>
  refGroups?: RefVarGroup[]
  /** 可引用的接口用例列表（单节点用例；由设计器拉取，已排除当前用例自身） */
  apiCases?: TestCase[]
}>()
const emit = defineEmits<{
  (e: 'update:visible', v: boolean): void
  (e: 'save', config: NodeConfig): void
}>()

// 2026-11-05 干爽行动：提取/断言 tab 说明收进 tab 问号浮层，SQL_BRACE 常量随之无消费，删除

const activeTab = ref('basic')

// 编辑草稿：打开抽屉时深拷贝一份，避免直接 mutate 父组件引用导致
// 「关闭即生效、保存按钮无实义」的假保存语义；取消即丢弃草稿。
const draft = ref<NodeConfig | null>(null)
watch(
  () => props.visible,
  (v) => {
    if (v) {
      const d = JSON.parse(JSON.stringify(props.config))
      draft.value = d
    }
  },
  { immediate: true },
)

// 绑定来源：由草稿里是否带 referenced_case_id 推导；切换时清空另一侧的字段（完全接管）
const bindMode = ref<'api' | 'ref'>('api')
watch(
  () => draft.value,
  (d) => {
    if (d) bindMode.value = d.referenced_case_id ? 'ref' : 'api'
  },
  { immediate: true },
)
const isRef = computed(() => bindMode.value === 'ref')

function onBindModeChange(mode: 'api' | 'ref') {
  if (!draft.value) return
  if (mode === 'ref') {
    // 完全接管：清空节点自身结构字段，只留 referenced_case_id
    draft.value.api_id = null
    draft.value.post_extract = []
    draft.value.assertions = []
    draft.value.contract_template_id = null
    draft.value.env_id = null
  } else {
    draft.value.referenced_case_id = null
  }
}

// 接口用例选择项：名称 + 接口 method/path（供引用态展示）
const apiCaseOptions = computed(() => {
  return (props.apiCases || []).map((c) => {
    const nc = c.node_configs?.[0]
    const api = nc?.api_id ? props.apis.find((a) => a.id === nc.api_id) : null
    const apiLabel = api ? `${api.method} ${api.path}` : ''
    return { id: c.id, name: c.name, label: apiLabel ? `${c.name}（${apiLabel}）` : c.name }
  })
})

// 当前节点绑定接口的请求字段说明已随「入参来源/前置处理」两 tab 迁至数据集页（入参唯一收敛）

// 节点间等待时间（ms），默认 0；用 computed 兼容旧数据未携带该字段的情况
const waitAfterMs = computed<number>({
  get: () => draft.value?.wait_after_ms ?? 0,
  set: (v: number) => { if (draft.value) draft.value.wait_after_ms = v },
})

// ===== 接口选择按项目分组（跨系统编排）：本项目置顶，跨项目各组随后 =====
const apiGroupsByProject = computed(() => {
  const pid = store.currentProjectId
  const byProject = new Map<number, ApiDef[]>()
  for (const a of props.apis) {
    if (!byProject.has(a.project_id)) byProject.set(a.project_id, [])
    byProject.get(a.project_id)!.push(a)
  }
  const groups = [...byProject.entries()]
    .sort((x, y) => (x[0] === pid ? -1 : y[0] === pid ? 1 : x[0] - y[0]))
    .map(([projectId, apis]) => {
      const name = store.projects.find((p) => p.id === projectId)?.name || `项目#${projectId}`
      return { projectId, apis, label: projectId === pid ? `${name}（本项目）` : name }
    })
  return groups
})

/** 本节点绑定接口（未绑定时=本项目）：其所属项目的环境即「执行环境」可选项 */
const boundApi = computed<ApiDef | null>(() => {
  const id = draft.value?.api_id
  return id ? props.apis.find((a) => a.id === id) || null : null
})
const nodeEnvOptions = computed<Environment[]>(() => {
  const pid = boundApi.value?.project_id ?? store.currentProjectId ?? -1
  return props.envsByProject?.[pid] || []
})
const nodeEnvId = computed<number | null>({
  get: () => draft.value?.env_id ?? null,
  set: (v) => { if (draft.value) draft.value.env_id = v ?? null },
})
/** 跨项目节点留空环境已是常态（跟随项目绑定/默认环境）；只有所属项目一个环境
 *  都没有时才警示（执行期该节点会明确失败）。原生项目节点留空=用例环境，无警示。 */
const crossNodeWithoutEnv = computed(() =>
  !!boundApi.value
  && boundApi.value.project_id !== store.currentProjectId
  && nodeEnvOptions.value.length === 0,
)

// 契约模板绑定（随用例保存持久化；换绑接口时旧模板不属于新接口 → 清空）
const templates = ref<ApiContractTemplate[]>([])
const contractTemplateId = computed<number | null>({
  get: () => draft.value?.contract_template_id ?? null,
  set: (v: number | null) => { if (draft.value) draft.value.contract_template_id = v ?? null },
})
async function loadTemplates(apiId: number | null | undefined) {
  templates.value = []
  if (!apiId) return
  try {
    templates.value = await apiApi.contractTemplates(apiId)
  } catch {
    // 模板列表拉取失败不阻塞抽屉：留空即不可绑（保存校验兜底）
  }
  // 接口已切换：现绑模板不属于新接口时清空（服务端保存也会兜底拒绝）
  const cur = draft.value?.contract_template_id
  if (cur && !templates.value.some((t) => t.id === cur)) {
    draft.value!.contract_template_id = null
  }
}
watch(
  () => [props.visible, draft.value?.api_id] as const,
  ([visible]) => {
    if (visible && draft.value) {
      loadTemplates(draft.value.api_id)
      // 换绑接口：已绑环境不属于新接口所在项目 → 清空（后端保存也会拒绝，此处先行收口）
      const envId = draft.value.env_id
      if (envId) {
        const pid = props.apis.find((a) => a.id === draft.value!.api_id)?.project_id ?? store.currentProjectId ?? -1
        const envBelongs = (props.envsByProject?.[pid] || []).some((e: Environment) => e.id === envId)
        if (!envBelongs) draft.value.env_id = null
      }
    }
  },
  { immediate: true },
)

function onSave() {
  if (!draft.value) return
  if (isRef.value) {
    if (!draft.value.referenced_case_id) {
      ElMessage.warning('请先选择要引用的接口用例')
      return
    }
  } else if (!draft.value.api_id) {
    ElMessage.warning('请先绑定接口，未绑定接口的节点不会执行')
    return
  }
  emit('save', JSON.parse(JSON.stringify(draft.value)))
  emit('update:visible', false)
  ElMessage.success('已应用到画布；点右上角「保存用例」持久化')
}
</script>

<style scoped>
/* label 单行强制：4 字标签 + 问号图标（契约模板）不许折行 */
:deep(.el-form-item__label) {
  white-space: nowrap;
}
.tip {
  margin-top: 12px;
  font-size: 12px;
  color: var(--app-text-muted);
  line-height: 1.6;
}
.tip code {
  background: var(--app-hover);
  padding: 1px 5px;
  border-radius: var(--app-radius-xs);
}
.tip-with-help {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-top: 12px;
}
.tip-with-help .tip {
  margin-top: 0;
  flex: 1;
  min-width: 0;
}
.help-link {
  flex-shrink: 0;
  color: var(--app-primary);
  padding: 0;
  height: auto;
}
.help-link .el-icon {
  margin-right: 4px;
  font-size: 14px;
}
.help-link:hover {
  opacity: 0.8;
}
.wait-unit {
  margin-left: 8px;
  color: var(--app-text-muted);
  font-size: 13px;
}
/* 引用接口用例的完全接管提示（form-item 内） */
.readonly-note {
  margin-top: 8px;
  font-size: 12px;
  line-height: 1.6;
  color: var(--app-primary);
  background: var(--app-hover);
  border: 1px solid var(--app-border);
  border-radius: var(--app-radius-xs);
  padding: 6px 10px;
}
/* 跨项目节点未绑环境的内联警示（form-item 内，宽度自适应） */
.env-warn {
  width: 100%;
  margin-top: 4px;
  font-size: 12px;
  line-height: 1.5;
  color: var(--el-color-warning, #b88230);
}
.wait-tip {
  margin-top: 6px;
  margin-bottom: 0;
}
</style>

<!-- el-drawer teleport 到 body，scoped 无法命中外层元素，需用全局样式 -->
<style>
/* drawer body 改为 flex 布局：tabs header 固定，content 区域独立滚动 */
.node-config-drawer .el-drawer__body {
  display: flex;
  flex-direction: column;
  overflow: hidden;
  padding: 0;
}
/* tabs 占满 body 高度 */
.node-config-tabs {
  display: flex;
  flex-direction: column;
  flex: 1;
  min-height: 0;
}
/* tabs header 固定在顶部 */
.node-config-tabs > .el-tabs__header {
  flex-shrink: 0;
  margin-bottom: 0;
  padding: 0 20px;
}
/* tab content 区域独立滚动 */
.node-config-tabs > .el-tabs__content {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 16px 20px;
}
/* 自定义滚动条 */
.node-config-tabs > .el-tabs__content::-webkit-scrollbar {
  width: 8px;
}
.node-config-tabs > .el-tabs__content::-webkit-scrollbar-track {
  background: transparent;
}
.node-config-tabs > .el-tabs__content::-webkit-scrollbar-thumb {
  background: var(--app-border);
  border-radius: 4px;
}
.node-config-tabs > .el-tabs__content::-webkit-scrollbar-thumb:hover {
  background: var(--app-text-muted);
}
</style>
