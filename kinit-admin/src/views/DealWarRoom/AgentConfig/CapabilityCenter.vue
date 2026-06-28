<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import * as echarts from 'echarts'
import {
  ElDialog,
  ElEmpty,
  ElForm,
  ElFormItem,
  ElInput,
  ElInputNumber,
  ElMessage,
  ElOption,
  ElSelect,
  ElSwitch,
  ElTag
} from 'element-plus'
import { ContentWrap } from '@/components/ContentWrap'
import { BaseButton } from '@/components/Button'
import { dealAgentConfigApi } from '@/api/deal/agentConfig'
import DealJsonFieldEditor from '../components/DealJsonFieldEditor.vue'

defineOptions({ name: 'DealCapabilityCenter' })

type FieldType = 'text' | 'textarea' | 'json' | 'number' | 'switch' | 'select'

interface FieldConfig {
  field: string
  label: string
  type?: FieldType
  options?: Array<{ label: string; value: any }>
  optionSource?: string
}

interface ResourceMeta {
  resource: string
  title: string
  category: string
  nameField: string
  codeField?: string
  fields: FieldConfig[]
}

const commonStatusFields: FieldConfig[] = [
  { field: 'enabled', label: '启用', type: 'switch' },
  { field: 'status', label: '状态', type: 'switch' },
  { field: 'sort', label: '排序', type: 'number' }
]

const campOptions = [
  { label: '乙方', value: 'vendor' },
  { label: '甲方', value: 'buyer' },
  { label: '裁判', value: 'review' },
  { label: '通用', value: 'shared' }
]

const scenarioOptions = [
  { label: '乙方初评', value: 'vendor_assessment' },
  { label: '甲方压力测试', value: 'pressure_test' },
  { label: '决策报告', value: 'decision_report' },
  { label: '通用', value: 'general' }
]

const riskOptions = [
  { label: 'Low', value: 'low' },
  { label: 'Medium', value: 'medium' },
  { label: 'High', value: 'high' },
  { label: 'Critical', value: 'critical' }
]

const campVisuals: Record<
  string,
  { label: string; category: string; color: string; borderColor: string }
> = {
  vendor: { label: '乙方', category: '乙方运行配置', color: '#00E5FF', borderColor: '#7AF4FF' },
  buyer: { label: '甲方', category: '甲方运行配置', color: '#FF3B6B', borderColor: '#FF91AD' },
  review: { label: '裁判', category: '裁判运行配置', color: '#B253FF', borderColor: '#FF4AFF' },
  shared: { label: '通用', category: '通用运行配置', color: '#20F0C6', borderColor: '#8CF7E4' }
}

const getCampVisual = (camp?: string) => campVisuals[camp || 'shared'] || campVisuals.shared

const resourceMetas: ResourceMeta[] = [
  {
    resource: 'prompt-templates',
    title: 'Prompt 模板',
    category: 'Prompt',
    nameField: 'template_name',
    codeField: 'version',
    fields: [
      { field: 'template_name', label: '模板名称' },
      { field: 'template_type', label: '模板类型' },
      { field: 'version', label: '版本' },
      { field: 'content', label: 'Prompt 内容', type: 'textarea' },
      { field: 'variables_json', label: '变量 JSON', type: 'json' },
      ...commonStatusFields
    ]
  },
  {
    resource: 'output-schemas',
    title: '输出 Schema',
    category: 'Schema',
    nameField: 'schema_name',
    codeField: 'version',
    fields: [
      { field: 'schema_name', label: 'Schema 名称' },
      { field: 'schema_type', label: 'Schema 类型' },
      { field: 'version', label: '版本' },
      { field: 'schema_json', label: 'Schema JSON', type: 'json' },
      { field: 'example_json', label: '示例 JSON', type: 'json' },
      ...commonStatusFields
    ]
  },
  {
    resource: 'skills',
    title: 'Skill 定义',
    category: 'Skill',
    nameField: 'skill_name',
    codeField: 'skill_code',
    fields: [
      { field: 'skill_code', label: 'Skill 编码' },
      { field: 'skill_name', label: 'Skill 名称' },
      { field: 'skill_type', label: 'Skill 类型' },
      { field: 'description', label: '说明', type: 'textarea' },
      { field: 'input_schema_json', label: '输入 Schema JSON', type: 'json' },
      { field: 'output_schema_json', label: '输出 Schema JSON', type: 'json' },
      { field: 'config_json', label: '配置 JSON', type: 'json' },
      ...commonStatusFields
    ]
  },
  {
    resource: 'skill-dags',
    title: 'Skill DAG',
    category: 'SkillDAG',
    nameField: 'dag_name',
    codeField: 'dag_code',
    fields: [
      { field: 'dag_code', label: 'DAG 编码' },
      { field: 'dag_name', label: 'DAG 名称' },
      { field: 'agent_camp', label: '适用阵营', type: 'select', options: campOptions },
      { field: 'scenario', label: '业务场景', type: 'select', options: scenarioOptions },
      { field: 'graph_json', label: 'DAG 图 JSON', type: 'json' },
      { field: 'version', label: '版本' },
      ...commonStatusFields
    ]
  },
  {
    resource: 'tool-permissions',
    title: '基础工具权限',
    category: 'Permission',
    nameField: 'tool_name',
    codeField: 'permission_scope',
    fields: [
      { field: 'tool_name', label: '工具名称' },
      { field: 'tool_type', label: '工具类型' },
      { field: 'permission_scope', label: '权限范围' },
      { field: 'config_json', label: '配置 JSON', type: 'json' },
      ...commonStatusFields
    ]
  },
  {
    resource: 'mcp-servers',
    title: 'MCP Server',
    category: 'MCP',
    nameField: 'server_name',
    codeField: 'server_code',
    fields: [
      { field: 'server_code', label: 'Server 编码' },
      { field: 'server_name', label: 'Server 名称' },
      { field: 'transport', label: '传输方式' },
      { field: 'endpoint', label: 'HTTP Endpoint' },
      { field: 'command', label: 'stdio 命令' },
      { field: 'env_json', label: '环境变量 JSON', type: 'json' },
      { field: 'auth_json', label: '认证 JSON', type: 'json' },
      ...commonStatusFields
    ]
  },
  {
    resource: 'mcp-tools',
    title: 'MCP Tool',
    category: 'MCP',
    nameField: 'tool_name',
    codeField: 'tool_code',
    fields: [
      { field: 'server_id', label: 'Server', type: 'select', optionSource: 'mcp-servers' },
      { field: 'tool_code', label: 'Tool 编码' },
      { field: 'tool_name', label: 'Tool 名称' },
      { field: 'tool_type', label: 'Tool 类型' },
      { field: 'risk_level', label: '风险等级', type: 'select', options: riskOptions },
      { field: 'input_schema_json', label: '输入 Schema JSON', type: 'json' },
      { field: 'output_schema_json', label: '输出 Schema JSON', type: 'json' },
      ...commonStatusFields
    ]
  },
  {
    resource: 'mcp-policies',
    title: 'MCP 权限策略',
    category: 'MCP',
    nameField: 'policy_name',
    codeField: 'policy_code',
    fields: [
      { field: 'policy_code', label: '策略编码' },
      { field: 'policy_name', label: '策略名称' },
      { field: 'agent_camp', label: '适用阵营', type: 'select', options: campOptions },
      { field: 'allowed_tool_codes_json', label: '允许工具 JSON', type: 'json' },
      { field: 'denied_tool_codes_json', label: '拒绝工具 JSON', type: 'json' },
      { field: 'max_risk_level', label: '最高风险', type: 'select', options: riskOptions },
      ...commonStatusFields
    ]
  },
  {
    resource: 'rag-profiles',
    title: 'RAG 调度',
    category: 'RAG',
    nameField: 'profile_name',
    codeField: 'profile_code',
    fields: [
      { field: 'profile_code', label: 'RAG配置编码' },
      { field: 'profile_name', label: 'RAG配置名称' },
      { field: 'collection_ids_json', label: '集合 ID JSON', type: 'json' },
      { field: 'top_k', label: 'Top K', type: 'number' },
      {
        field: 'query_rewrite_model_id',
        label: 'Query 改写模型参数',
        type: 'select',
        optionSource: 'model-params'
      },
      {
        field: 'rerank_model_id',
        label: 'Rerank 模型参数',
        type: 'select',
        optionSource: 'model-params'
      },
      { field: 'prompt_template', label: '上下文模板', type: 'textarea' },
      ...commonStatusFields
    ]
  },
  {
    resource: 'runtime-profiles',
    title: '运行配置档案',
    category: '运行配置',
    nameField: 'profile_name',
    codeField: 'profile_code',
    fields: [
      { field: 'profile_code', label: '运行档案编码' },
      { field: 'profile_name', label: '运行档案名称' },
      { field: 'agent_camp', label: '适用阵营', type: 'select', options: campOptions },
      { field: 'model_param_id', label: '模型参数', type: 'select', optionSource: 'model-params' },
      {
        field: 'prompt_template_id',
        label: 'Prompt',
        type: 'select',
        optionSource: 'prompt-templates'
      },
      {
        field: 'output_schema_id',
        label: 'Schema',
        type: 'select',
        optionSource: 'output-schemas'
      },
      { field: 'skill_dag_id', label: 'Skill DAG', type: 'select', optionSource: 'skill-dags' },
      { field: 'rag_profile_id', label: 'RAG 调度', type: 'select', optionSource: 'rag-profiles' },
      { field: 'mcp_policy_id', label: 'MCP 策略', type: 'select', optionSource: 'mcp-policies' },
      { field: 'runtime_config_json', label: '运行配置 JSON', type: 'json' },
      ...commonStatusFields
    ]
  }
]

const supportMetas: ResourceMeta[] = [
  {
    resource: 'model-params',
    title: '模型参数',
    category: 'Model',
    nameField: 'config_name',
    codeField: 'model_name',
    fields: []
  }
]

const resourceMetaMap = resourceMetas.reduce<Record<string, ResourceMeta>>((map, meta) => {
  map[meta.resource] = meta
  return map
}, {})
supportMetas.forEach((meta) => {
  resourceMetaMap[meta.resource] = meta
})

const loading = ref(false)
const saveLoading = ref(false)
const activeResource = ref('runtime-profiles')
const selectedNode = ref<any>()
const graphRef = ref<HTMLElement>()
const resourceRows = reactive<Record<string, any[]>>({})
const editDialogVisible = ref(false)
const editDialogTitle = ref('')
const editResource = ref('runtime-profiles')
const editForm = reactive<Record<string, any>>({})
let graphChart: echarts.ECharts | undefined

const activeMeta = computed(() => resourceMetaMap[activeResource.value])
const activeRows = computed(() => resourceRows[activeResource.value] || [])
const runtimeProfiles = computed(() => resourceRows['runtime-profiles'] || [])
const ragRows = computed(() => resourceRows['rag-profiles'] || [])
const promptMap = computed(() => buildMap(resourceRows['prompt-templates']))
const schemaMap = computed(() => buildMap(resourceRows['output-schemas']))
const dagMap = computed(() => buildMap(resourceRows['skill-dags']))
const ragMap = computed(() => buildMap(resourceRows['rag-profiles']))
const policyMap = computed(() => buildMap(resourceRows['mcp-policies']))
const skillCodeMap = computed(() =>
  (resourceRows.skills || []).reduce<Record<string, any>>((map, item) => {
    map[item.skill_code] = item
    return map
  }, {})
)
const toolCodeMap = computed(() =>
  (resourceRows['mcp-tools'] || []).reduce<Record<string, any>>((map, item) => {
    map[item.tool_code] = item
    return map
  }, {})
)

const visibleResourceMetas = computed(() =>
  resourceMetas.filter((item) => item.resource !== 'model-params')
)

const categoryStats = computed(() =>
  visibleResourceMetas.value.map((meta) => ({
    ...meta,
    count: resourceRows[meta.resource]?.length || 0,
    enabled: (resourceRows[meta.resource] || []).filter(
      (item) => item.enabled === 1 && item.status === 1
    ).length
  }))
)

const graphData = computed(() => {
  const nodes: any[] = []
  const links: any[] = []
  const seen = new Set<string>()

  const addNode = (
    id: string,
    name: string,
    category: string,
    resource?: string,
    rowId?: number,
    value = 24,
    extra: Record<string, any> = {}
  ) => {
    if (seen.has(id)) return
    seen.add(id)
    nodes.push({ id, name, category, resource, rowId, value, symbolSize: value, ...extra })
  }
  const addLink = (source: string, target: string, label: string) => {
    if (!source || !target || source === target) return
    links.push({ source, target, label: { show: true, formatter: label } })
  }

  runtimeProfiles.value.forEach((profile) => {
    const profileId = `runtime:${profile.id}`
    const campVisual = getCampVisual(profile.agent_camp)
    addNode(
      profileId,
      `${campVisual.label}｜${profile.profile_name}`,
      campVisual.category,
      'runtime-profiles',
      profile.id,
      48,
      {
        camp: profile.agent_camp || 'shared',
        itemStyle: {
          color: campVisual.color,
          borderColor: campVisual.borderColor,
          borderWidth: 4
        },
        label: { fontWeight: 700 }
      }
    )

    const prompt = promptMap.value[profile.prompt_template_id]
    if (prompt) {
      const nodeId = `prompt:${prompt.id}`
      addNode(nodeId, prompt.template_name, 'Prompt', 'prompt-templates', prompt.id, 34)
      addLink(profileId, nodeId, 'prompt')
    }

    const schema = schemaMap.value[profile.output_schema_id]
    if (schema) {
      const nodeId = `schema:${schema.id}`
      addNode(nodeId, schema.schema_name, 'Schema', 'output-schemas', schema.id, 34)
      addLink(profileId, nodeId, 'schema')
    }

    const dag = dagMap.value[profile.skill_dag_id]
    if (dag) {
      const nodeId = `dag:${dag.id}`
      addNode(nodeId, dag.dag_name, 'SkillDAG', 'skill-dags', dag.id, 40)
      addLink(profileId, nodeId, 'dag')
    }

    const rag = ragMap.value[profile.rag_profile_id]
    if (rag) {
      const nodeId = `rag:${rag.id}`
      addNode(nodeId, rag.profile_name, 'RAG', 'rag-profiles', rag.id, 34)
      addLink(profileId, nodeId, 'rag')
    }

    const policy = policyMap.value[profile.mcp_policy_id]
    if (policy) {
      const nodeId = `policy:${policy.id}`
      addNode(nodeId, policy.policy_name, 'MCP', 'mcp-policies', policy.id, 34)
      addLink(profileId, nodeId, 'mcp')
    }
  })
  ;(resourceRows['tool-permissions'] || []).forEach((permission) => {
    const nodeId = `permission:${permission.id}`
    addNode(nodeId, permission.tool_name, 'Permission', 'tool-permissions', permission.id, 30)
  })
  ;(resourceRows['mcp-policies'] || []).forEach((policy) => {
    const policyId = `policy:${policy.id}`
    addNode(policyId, policy.policy_name, 'MCP', 'mcp-policies', policy.id, 34)
    const allowed = normalizeList(policy.allowed_tool_codes_json)
    allowed.forEach((toolCode) => {
      const tool = toolCodeMap.value[toolCode]
      if (!tool) return
      const toolId = `tool:${tool.id}`
      addNode(toolId, tool.tool_name, 'MCP', 'mcp-tools', tool.id, 32)
      addLink(policyId, toolId, 'allow')
    })
  })
  ;(resourceRows['skill-dags'] || []).forEach((dag) => {
    const dagId = `dag:${dag.id}`
    addNode(dagId, dag.dag_name, 'SkillDAG', 'skill-dags', dag.id, 40)
    const graph = typeof dag.graph_json === 'string' ? parseJson(dag.graph_json) : dag.graph_json
    const graphNodes = graph?.nodes || []
    graphNodes.forEach((node: any) => {
      const nodeId = `dag-node:${dag.id}:${node.id}`
      addNode(nodeId, node.label || node.id, 'DAG 节点', undefined, undefined, 26)
      addLink(dagId, nodeId, node.type)

      const skill = node.skill_code ? skillCodeMap.value[node.skill_code] : undefined
      if (skill) {
        const skillId = `skill:${skill.id}`
        addNode(skillId, skill.skill_name, 'Skill', 'skills', skill.id, 32)
        addLink(nodeId, skillId, 'uses')
      }

      const toolCode = node.tool_code || node.config?.tool_code
      const tool = toolCode ? toolCodeMap.value[toolCode] : undefined
      if (tool) {
        const toolId = `tool:${tool.id}`
        addNode(toolId, tool.tool_name, 'MCP', 'mcp-tools', tool.id, 32)
        addLink(nodeId, toolId, 'calls')
      }
    })
  })

  return { nodes, links }
})

const normalizeJson = (value: any) => {
  if (value === null || value === undefined || value === '') return ''
  if (typeof value === 'string') return value
  return JSON.stringify(value, null, 2)
}

const parseJson = (value: any) => {
  if (value === '' || value === undefined) return null
  if (typeof value !== 'string') return value
  try {
    return JSON.parse(value)
  } catch {
    return { raw: value }
  }
}

const buildMap = (rows: any[] = []) =>
  rows.reduce<Record<number, any>>((map, item) => {
    map[item.id] = item
    return map
  }, {})

const rowLabel = (meta: ResourceMeta, row: any) => {
  const name = row?.[meta.nameField] || row?.name || row?.id || '-'
  return meta.codeField && row?.[meta.codeField] ? `${name} / ${row[meta.codeField]}` : name
}

const nodeRow = computed(() => {
  if (!selectedNode.value?.resource || !selectedNode.value?.rowId) return undefined
  return (resourceRows[selectedNode.value.resource] || []).find(
    (item) => item.id === selectedNode.value.rowId
  )
})

const loadData = async () => {
  loading.value = true
  try {
    const metas = [...resourceMetas, ...supportMetas]
    const results = await Promise.all(
      metas.map((meta) =>
        dealAgentConfigApi.list(meta.resource, { page: 1, limit: 500, v_order_field: 'sort' })
      )
    )
    metas.forEach((meta, index) => {
      resourceRows[meta.resource] = results[index].data || []
    })
    await nextTick()
    renderGraph()
  } finally {
    loading.value = false
  }
}

const renderGraph = () => {
  if (!graphRef.value) return
  if (!graphChart) {
    graphChart = echarts.init(graphRef.value)
    graphChart.on('click', (params: any) => {
      if (params.dataType !== 'node') return
      selectedNode.value = params.data
      if (params.data.resource) {
        activeResource.value = params.data.resource
      }
    })
  }
  graphChart.setOption(
    {
      color: [
        '#00E5FF',
        '#FF3B6B',
        '#B253FF',
        '#20F0C6',
        '#FFC400',
        '#7C14E0',
        '#FF4AFF',
        '#6DF3FF',
        '#9D91C4',
        '#F5F7FF'
      ],
      tooltip: {
        formatter: (params: any) => params.data?.name || params.name
      },
      legend: {
        top: 0,
        left: 0,
        itemWidth: 10,
        itemHeight: 10
      },
      series: [
        {
          type: 'graph',
          layout: 'force',
          roam: true,
          draggable: true,
          top: 38,
          bottom: 4,
          categories: [
            { name: '乙方运行配置' },
            { name: '甲方运行配置' },
            { name: '裁判运行配置' },
            { name: '通用运行配置' },
            { name: 'Prompt' },
            { name: 'Schema' },
            { name: 'SkillDAG' },
            { name: 'DAG 节点' },
            { name: 'Skill' },
            { name: 'MCP' },
            { name: 'Permission' },
            { name: 'RAG' }
          ],
          data: graphData.value.nodes,
          links: graphData.value.links,
          label: {
            show: true,
            position: 'right',
            formatter: '{b}',
            overflow: 'truncate',
            width: 150
          },
          edgeLabel: {
            color: '#9D91C4',
            fontSize: 10
          },
          lineStyle: {
            color: 'source',
            curveness: 0.18,
            opacity: 0.55
          },
          force: {
            repulsion: 220,
            edgeLength: [70, 150],
            gravity: 0.08
          },
          emphasis: {
            focus: 'adjacency',
            lineStyle: {
              width: 3
            }
          }
        }
      ]
    },
    true
  )
}

const resizeGraph = () => graphChart?.resize()

const selectResource = (resource: string) => {
  activeResource.value = resource
}

const selectRagProfile = (rag: any) => {
  activeResource.value = 'rag-profiles'
  selectedNode.value = {
    id: `rag:${rag.id}`,
    name: rag.profile_name,
    category: 'RAG',
    resource: 'rag-profiles',
    rowId: rag.id
  }
}

const dynamicOptions = (field: FieldConfig) => {
  if (field.options) return field.options
  if (!field.optionSource) return []
  const meta = resourceMetaMap[field.optionSource]
  return (resourceRows[field.optionSource] || []).map((row) => ({
    label: meta ? rowLabel(meta, row) : row.name || row.id,
    value: row.id
  }))
}

const openEditor = (resource: string, row?: any) => {
  const meta = resourceMetaMap[resource]
  if (!meta) return
  editResource.value = resource
  Object.keys(editForm).forEach((key) => delete editForm[key])
  editForm.id = row?.id
  meta.fields.forEach((field) => {
    const value = row?.[field.field]
    if (field.type === 'json') {
      editForm[field.field] = normalizeJson(value)
    } else if (field.type === 'switch') {
      editForm[field.field] = value ?? 1
    } else if (field.type === 'select') {
      editForm[field.field] = value ?? undefined
    } else {
      editForm[field.field] = value ?? (field.type === 'number' ? undefined : '')
    }
  })
  editDialogTitle.value = `${row ? '编辑' : '新增'}${meta.title}`
  editDialogVisible.value = true
}

const editSelectedNode = () => {
  if (!selectedNode.value?.resource || !nodeRow.value) return
  openEditor(selectedNode.value.resource, nodeRow.value)
}

const saveResource = async () => {
  const meta = resourceMetaMap[editResource.value]
  if (!meta) return
  saveLoading.value = true
  try {
    const payload: Record<string, any> = { id: editForm.id }
    meta.fields.forEach((field) => {
      payload[field.field] =
        field.type === 'json' ? parseJson(editForm[field.field]) : editForm[field.field]
    })
    if (payload.id) {
      await dealAgentConfigApi.update(meta.resource, payload)
    } else {
      await dealAgentConfigApi.create(meta.resource, payload)
    }
    ElMessage.success(`${meta.title} 已保存`)
    editDialogVisible.value = false
    await loadData()
  } finally {
    saveLoading.value = false
  }
}

const normalizeList = (value: any) => {
  if (!value) return []
  if (typeof value === 'string') {
    try {
      value = JSON.parse(value)
    } catch {
      return value
        .split(',')
        .map((item) => item.trim())
        .filter(Boolean)
    }
  }
  if (Array.isArray(value)) return value.map(String)
  if (typeof value === 'object') {
    return (value.tools || value.allowed || value.values || []).map(String)
  }
  return []
}

watch(
  graphData,
  async () => {
    await nextTick()
    renderGraph()
  },
  { deep: true }
)

onMounted(() => {
  loadData()
  window.addEventListener('resize', resizeGraph)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', resizeGraph)
  graphChart?.dispose()
})
</script>

<template>
  <ContentWrap>
    <div class="capability-page" v-loading="loading">
      <div class="capability-layout">
        <main class="capability-main">
          <div class="capability-header">
            <div>
              <div class="deal-page-kicker">Agent 角色配置</div>
              <h2>能力编排中心</h2>
              <p>把 Prompt、Schema、SkillDAG、MCP、RAG 和运行配置档案放在一张关系图里维护。</p>
            </div>
          </div>

          <div class="stats-strip">
            <button
              v-for="stat in categoryStats"
              :key="stat.resource"
              class="stat-chip"
              :class="{ active: activeResource === stat.resource }"
              @click="selectResource(stat.resource)"
            >
              <span>{{ stat.title }}</span>
              <strong>{{ stat.enabled }}/{{ stat.count }}</strong>
            </button>
          </div>

          <section class="graph-panel">
            <div class="panel-title">
              <div>
                <strong>能力关系图</strong>
                <p>拖动节点可调整视图，点击节点可定位到右侧资源并进入编辑。</p>
              </div>
            </div>
            <div ref="graphRef" class="graph-canvas"></div>
          </section>
        </main>

        <aside class="node-inspector">
          <div class="inspector-toolbar">
            <BaseButton @click="openEditor(activeResource)">新增当前资源</BaseButton>
            <BaseButton type="primary" :loading="loading" @click="loadData">刷新</BaseButton>
          </div>
          <div class="inspector-detail">
            <div class="panel-title compact">
              <div>
                <strong>节点详情</strong>
                <p>{{ selectedNode?.name || '点击图谱节点查看详情' }}</p>
              </div>
              <ElTag v-if="selectedNode?.category">{{ selectedNode.category }}</ElTag>
            </div>
            <template v-if="selectedNode">
              <div class="node-meta">
                <span>资源</span>
                <strong>{{
                  resourceMetaMap[selectedNode.resource]?.title || selectedNode.category
                }}</strong>
                <span>ID</span>
                <strong>{{ selectedNode.rowId || '-' }}</strong>
                <span>名称</span>
                <strong>{{ selectedNode.name }}</strong>
              </div>
              <pre v-if="nodeRow" class="node-json">{{ normalizeJson(nodeRow) }}</pre>
              <BaseButton
                v-if="selectedNode.resource && nodeRow"
                type="primary"
                class="inspector-action"
                @click="editSelectedNode"
              >
                编辑节点配置
              </BaseButton>
            </template>
            <ElEmpty v-else description="暂无选中节点" />
          </div>

          <div class="rag-sidebar-panel">
            <div class="side-section-title">
              <div>
                <strong>RAG 调度</strong>
                <p>点击 RAG 可查看节点详情，或直接编辑调度配置。</p>
              </div>
              <BaseButton link type="primary" @click="openEditor('rag-profiles')">新增</BaseButton>
            </div>
            <div v-if="ragRows.length" class="rag-compact-list">
              <article
                v-for="rag in ragRows"
                :key="rag.id"
                class="rag-compact-card"
                :class="{
                  active: selectedNode?.resource === 'rag-profiles' && selectedNode.rowId === rag.id
                }"
                @click="selectRagProfile(rag)"
              >
                <div>
                  <h3>{{ rowLabel(resourceMetaMap['rag-profiles'], rag) }}</h3>
                  <p>ID {{ rag.id }} / Top K {{ rag.top_k ?? '-' }}</p>
                </div>
                <ElTag
                  size="small"
                  :type="rag.enabled === 1 && rag.status === 1 ? 'success' : 'info'"
                >
                  {{ rag.enabled === 1 && rag.status === 1 ? '启用' : '停用' }}
                </ElTag>
              </article>
            </div>
            <ElEmpty v-else description="暂无 RAG 调度" />
          </div>

          <section class="resource-board">
            <div class="panel-title compact">
              <div>
                <strong>{{ activeMeta.title }}</strong>
                <p>{{ activeMeta.category }} 配置资源，保存后图谱自动刷新。</p>
              </div>
              <BaseButton type="primary" @click="openEditor(activeResource)">新增</BaseButton>
            </div>

            <div v-if="activeRows.length" class="resource-card-grid">
              <article v-for="row in activeRows" :key="row.id" class="resource-card">
                <div class="resource-card-top">
                  <div>
                    <h3>{{ rowLabel(activeMeta, row) }}</h3>
                    <p>ID {{ row.id }} / sort {{ row.sort ?? '-' }}</p>
                  </div>
                  <ElTag :type="row.enabled === 1 && row.status === 1 ? 'success' : 'info'">
                    {{ row.enabled === 1 && row.status === 1 ? '启用' : '停用' }}
                  </ElTag>
                </div>
                <pre class="resource-preview">{{ normalizeJson(row).slice(0, 260) }}</pre>
                <div class="resource-actions">
                  <BaseButton link type="primary" @click="openEditor(activeResource, row)"
                    >编辑</BaseButton
                  >
                </div>
              </article>
            </div>
            <ElEmpty v-else description="暂无资源配置" />
          </section>
        </aside>
      </div>
    </div>
  </ContentWrap>

  <ElDialog
    v-model="editDialogVisible"
    :title="editDialogTitle"
    width="1040px"
    class="deal-wide-dialog"
    destroy-on-close
  >
    <ElForm label-position="top" class="resource-form-grid">
      <ElFormItem
        v-for="field in resourceMetaMap[editResource]?.fields || []"
        :key="field.field"
        :label="field.label"
      >
        <ElInputNumber
          v-if="field.type === 'number'"
          v-model="editForm[field.field]"
          class="form-full"
          controls-position="right"
        />
        <ElSwitch
          v-else-if="field.type === 'switch'"
          v-model="editForm[field.field]"
          :active-value="1"
          :inactive-value="0"
        />
        <ElSelect
          v-else-if="field.type === 'select'"
          v-model="editForm[field.field]"
          filterable
          allow-create
          clearable
          class="form-full"
        >
          <ElOption
            v-for="option in dynamicOptions(field)"
            :key="String(option.value)"
            :label="option.label"
            :value="option.value"
          />
        </ElSelect>
        <DealJsonFieldEditor
          v-else-if="field.type === 'json'"
          v-model="editForm[field.field]"
          kind="raw-json"
          :raw-rows="7"
        />
        <ElInput
          v-else-if="field.type === 'textarea'"
          v-model="editForm[field.field]"
          type="textarea"
          :rows="5"
          resize="vertical"
        />
        <ElInput v-else v-model="editForm[field.field]" clearable />
      </ElFormItem>
    </ElForm>
    <template #footer>
      <BaseButton @click="editDialogVisible = false">取消</BaseButton>
      <BaseButton type="primary" :loading="saveLoading" @click="saveResource">保存</BaseButton>
    </template>
  </ElDialog>
</template>

<style scoped lang="less">
:global(.deal-wide-dialog) {
  max-width: calc(100vw - 32px);
}

:global(.deal-wide-dialog .el-dialog__body) {
  max-height: calc(100vh - 180px);
  overflow-y: auto;
}

.capability-page {
  display: flex;
  flex: 1;
  flex-direction: column;
  height: calc(100vh - 118px);
  min-height: 580px;
  overflow: hidden;
}

.capability-layout {
  display: grid;
  flex: 1 1 auto;
  grid-template-columns: minmax(0, 1fr) minmax(0, 380px);
  gap: 12px;
  min-height: 0;
  overflow: hidden;
}

.capability-main {
  display: flex;
  min-width: 0;
  min-height: 0;
  flex-direction: column;
  overflow: hidden;
}

.capability-header,
.panel-title,
.resource-card-top {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-start;
}

.capability-header {
  flex: 0 0 auto;
  margin-bottom: 10px;

  h2 {
    margin: 1px 0 4px;
    font-size: 20px;
    font-weight: 700;
  }

  p {
    max-width: 760px;
    margin: 0;
    color: var(--el-text-color-secondary);
    line-height: 1.35;
  }
}

.deal-page-kicker {
  color: var(--el-color-primary);
  font-size: 13px;
  font-weight: 600;
}

.header-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.stats-strip {
  display: grid;
  flex: 0 0 auto;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 6px;
  margin-bottom: 10px;
}

.stat-chip {
  min-height: 48px;
  padding: 8px 12px;
  border: 1px solid var(--el-border-color);
  border-radius: 8px;
  background: var(--el-bg-color);
  color: var(--el-text-color-primary);
  text-align: left;
  cursor: pointer;

  span,
  strong {
    display: block;
  }

  strong {
    margin-top: 3px;
    color: var(--el-color-primary);
    font-size: 17px;
  }

  &.active {
    border-color: var(--el-color-primary);
    background: var(--el-color-primary-light-9);
  }
}

.graph-panel,
.node-inspector,
.resource-board {
  min-width: 0;
  min-height: 0;
  padding: 12px;
  border: 1px solid var(--el-border-color);
  border-radius: 8px;
  background: var(--el-bg-color);
}

.graph-panel,
.node-inspector,
.resource-board {
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.graph-panel {
  flex: 1 1 auto;
  min-height: 0;
}

.node-inspector {
  align-self: stretch;
  gap: 12px;
}

.panel-title {
  flex: 0 0 auto;
  margin-bottom: 10px;

  &.compact {
    align-items: center;
  }

  strong {
    font-size: 16px;
  }

  p {
    margin: 4px 0 0;
    color: var(--el-text-color-secondary);
    line-height: 1.35;
  }
}

.graph-canvas {
  flex: 1 1 auto;
  width: 100%;
  min-height: 420px;
  border-radius: 8px;
  background: linear-gradient(90deg, rgba(148, 163, 184, 0.12) 1px, transparent 1px),
    linear-gradient(rgba(148, 163, 184, 0.12) 1px, transparent 1px);
  background-size: 24px 24px;
}

.inspector-toolbar {
  display: flex;
  flex: 0 0 auto;
  justify-content: flex-end;
  gap: 8px;
  margin-bottom: 12px;
}

.inspector-detail,
.rag-sidebar-panel {
  display: flex;
  min-height: 0;
  flex-direction: column;
}

.inspector-detail {
  flex: 0 0 auto;
}

.rag-sidebar-panel {
  flex: 0 0 auto;
  padding-top: 12px;
  border-top: 1px solid var(--el-border-color-lighter);
}

.side-section-title {
  display: flex;
  flex: 0 0 auto;
  justify-content: space-between;
  gap: 10px;
  align-items: flex-start;
  margin-bottom: 8px;

  strong {
    font-size: 15px;
  }

  p {
    margin: 4px 0 0;
    color: var(--el-text-color-secondary);
    font-size: 12px;
    line-height: 1.35;
  }
}

.node-meta {
  display: grid;
  grid-template-columns: 72px minmax(0, 1fr);
  gap: 8px 10px;
  padding: 10px;
  border-radius: 8px;
  background: var(--el-fill-color-lighter);

  span {
    color: var(--el-text-color-secondary);
  }

  strong {
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}

.node-json,
.resource-preview {
  margin: 10px 0 0;
  padding: 10px;
  overflow: auto;
  border-radius: 8px;
  background: var(--el-fill-color-lighter);
  color: var(--el-text-color-primary);
  line-height: 1.5;
  white-space: pre-wrap;
}

.node-json {
  flex: 0 0 auto;
  min-height: 0;
  max-height: 180px;
}

.inspector-action {
  width: 100%;
  margin-top: 12px;
}

.resource-board {
  flex: 1 1 auto;
  padding: 0;
  border: 0;
  margin-top: 0;
  min-height: 0;
  background: transparent;
}

.rag-compact-list {
  display: grid;
  gap: 8px;
  flex: 0 0 auto;
  max-height: 136px;
  overflow: auto;
  padding-right: 4px;
}

.rag-compact-card {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  align-items: flex-start;
  padding: 10px;
  border: 1px solid var(--el-border-color-light);
  border-radius: 8px;
  background: var(--el-fill-color-blank);
  cursor: pointer;
  transition:
    border-color 0.16s ease,
    background-color 0.16s ease;

  h3,
  p {
    margin: 0;
  }

  h3 {
    max-width: 220px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-size: 14px;
    font-weight: 700;
  }

  p {
    margin-top: 4px;
    color: var(--el-text-color-secondary);
    font-size: 12px;
  }

  &.active {
    border-color: var(--el-color-primary);
    background: var(--el-color-primary-light-9);
  }
}

.resource-card-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 8px;
  min-height: 0;
  overflow: auto;
  padding-right: 4px;
}

.resource-card {
  min-width: 0;
  padding: 10px;
  border: 1px solid var(--el-border-color-light);
  border-radius: 8px;
  background: var(--el-fill-color-blank);

  h3,
  p {
    margin: 0;
  }

  h3 {
    max-width: 260px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-size: 15px;
    font-weight: 700;
  }

  p {
    margin-top: 4px;
    color: var(--el-text-color-secondary);
  }
}

.resource-preview {
  height: 78px;
  font-size: 12px;
}

.resource-actions {
  display: flex;
  justify-content: flex-end;
  margin-top: 8px;
}

.resource-form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 14px;
  padding-right: 6px;
}

.form-full {
  width: 100%;
}

@media (max-width: 1180px) {
  .capability-page {
    height: auto;
    overflow: visible;
  }

  .capability-layout {
    grid-template-columns: 1fr;
    overflow: visible;
  }

  .capability-main {
    overflow: visible;
  }

  .stats-strip {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .resource-card-grid {
    grid-template-columns: 1fr;
  }

  .resource-card-grid,
  .graph-panel,
  .node-inspector,
  .resource-board {
    overflow: visible;
  }

  .resource-board {
    flex-basis: auto;
  }
}

@media (max-width: 760px) {
  .capability-header,
  .panel-title,
  .resource-card-top {
    flex-direction: column;
  }

  .stats-strip,
  .resource-form-grid {
    grid-template-columns: 1fr;
  }

  .graph-canvas {
    height: 420px;
  }
}
</style>
