<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import {
  ElDialog,
  ElEmpty,
  ElForm,
  ElFormItem,
  ElInput,
  ElInputNumber,
  ElMessage,
  ElOption,
  ElRadioButton,
  ElRadioGroup,
  ElSelect,
  ElSwitch,
  ElTag
} from 'element-plus'
import { ContentWrap } from '@/components/ContentWrap'
import { BaseButton } from '@/components/Button'
import {
  bindAgentRuntimeProfileApi,
  dealAgentConfigApi,
  getDealWorkflowOptionsApi
} from '@/api/deal/agentConfig'
import DealJsonFieldEditor from '../components/DealJsonFieldEditor.vue'

defineOptions({ name: 'DealAgentOrchestration' })

type AgentCamp = 'vendor' | 'buyer' | 'review'

interface AgentSpec {
  camp: AgentCamp
  title: string
  subtitle: string
  resource: string
  listKey: string
  accent: string
  jsonField?: string
  jsonLabel?: string
}

type RuntimeOptionFieldType = 'text' | 'textarea' | 'json' | 'number' | 'switch' | 'select'

interface RuntimeOptionField {
  field: string
  label: string
  type?: RuntimeOptionFieldType
  optionSource?: string
  labelFields?: string[]
  options?: Array<{ label: string; value: any }>
}

interface RuntimeOptionConfig {
  title: string
  resource: string
  bindField: string
  defaults: Record<string, any>
  fields: RuntimeOptionField[]
}

const agentSpecs: Record<AgentCamp, AgentSpec> = {
  vendor: {
    camp: 'vendor',
    title: '乙方顾问 Agent',
    subtitle: '技术、交付、财务、法务、销售、总经理等多顾问协同支撑乙方用户。',
    resource: 'vendor-advisor-agents',
    listKey: 'vendorAgents',
    accent: '#00E5FF'
  },
  buyer: {
    camp: 'buyer',
    title: '甲方对抗 Agent',
    subtitle: '模拟压价、压周期、扩范围、卡验收、压付款和质疑报价。',
    resource: 'buyer-opponent-agents',
    listKey: 'buyerAgents',
    accent: '#FF3B6B',
    jsonField: 'pressure_types_json',
    jsonLabel: '压力类型 JSON'
  },
  review: {
    camp: 'review',
    title: '裁判复盘 Agent',
    subtitle: '复盘利润、交付、法务、现金流、成单概率和沟通质量。',
    resource: 'review-agents',
    listKey: 'reviewAgents',
    accent: '#B253FF',
    jsonField: 'review_dimensions_json',
    jsonLabel: '复盘维度 JSON'
  }
}

const campFieldOptions = [
  { label: '乙方', value: 'vendor' },
  { label: '甲方', value: 'buyer' },
  { label: '裁判', value: 'review' },
  { label: '通用', value: 'shared' }
]

const scenarioFieldOptions = [
  { label: '通用', value: 'general' },
  { label: '乙方初评', value: 'vendor_assessment' },
  { label: '甲方压力测试', value: 'pressure_test' },
  { label: '决策报告', value: 'decision_report' }
]

const riskFieldOptions = [
  { label: '低', value: 'low' },
  { label: '中', value: 'medium' },
  { label: '高', value: 'high' }
]

const loading = ref(false)
const saveLoading = ref(false)
const profileSaveLoading = ref(false)
const profileBindingLoading = ref(false)
const runtimeBindingLoading = ref(false)
const primaryAgentLoading = ref(false)
const modelDeploymentBindingLoading = ref(false)
const optionSaveLoading = ref(false)
const activeCamp = ref<AgentCamp>('vendor')
const selectedAgentId = ref<number>()
const selectedRuntimeProfileId = ref<number>()
const selectedModelProviderId = ref<string>()
const selectedModelDeploymentId = ref<number>()
const agentDialogVisible = ref(false)
const profileDialogVisible = ref(false)
const optionDialogVisible = ref(false)
const profileBindAfterSave = ref(false)
const agentDialogTitle = ref('编辑 Agent')
const profileDialogTitle = ref('编辑运行配置档案')
const optionDialogTitle = ref('编辑运行选项')
const options = ref<any>({
  vendorAgents: [],
  buyerAgents: [],
  reviewAgents: [],
  runtimeProfiles: [],
  modelProviders: [],
  modelApiKeys: [],
  modelDeployments: [],
  modelParams: [],
  prompts: [],
  schemas: [],
  skillDags: [],
  ragProfiles: [],
  mcpPolicies: [],
  campProfiles: [],
  roleProfiles: [],
  orchestrationBindings: [],
  orchestrationHealth: {
    vendor: { valid: false, primaryAgent: null, primaryCount: 0 },
    buyer: { valid: false, primaryAgent: null, primaryCount: 0 }
  }
})

const agentForm = reactive<Record<string, any>>({})
const profileForm = reactive<Record<string, any>>({})
const optionForm = reactive<Record<string, any>>({})
const selectedCampProfileIds = reactive<Record<string, number | undefined>>({
  vendor: undefined,
  buyer: undefined
})
const optionResource = ref('')
const optionBindField = ref('')

const runtimeOptionConfigs: Record<string, RuntimeOptionConfig> = {
  'model-params': {
    title: '模型参数',
    resource: 'model-params',
    bindField: 'model_param_id',
    defaults: {
      config_name: '',
      model_name: '',
      temperature: 0.3,
      max_tokens: 2048,
      timeout_seconds: 60,
      retry_count: 1,
      extra_json: '{}',
      status: 1,
      sort: 0
    },
    fields: [
      { field: 'config_name', label: '配置名称' },
      { field: 'model_name', label: '模型名称' },
      {
        field: 'model_deployment_id',
        label: '供应商 / 模型',
        type: 'select',
        optionSource: 'modelDeployments',
        labelFields: ['model_name', 'model_code']
      },
      { field: 'temperature', label: 'Temperature', type: 'number' },
      { field: 'max_tokens', label: 'Max Tokens', type: 'number' },
      { field: 'timeout_seconds', label: '超时时间', type: 'number' },
      { field: 'retry_count', label: '重试次数', type: 'number' },
      { field: 'extra_json', label: '扩展 JSON', type: 'json' },
      { field: 'status', label: '状态', type: 'switch' },
      { field: 'sort', label: '排序', type: 'number' }
    ]
  },
  'prompt-templates': {
    title: 'Prompt',
    resource: 'prompt-templates',
    bindField: 'prompt_template_id',
    defaults: {
      template_name: '',
      template_type: 'runtime',
      version: 'v1',
      content: '',
      variables_json: '{}',
      enabled: 1,
      status: 1,
      sort: 0
    },
    fields: [
      { field: 'template_name', label: '模板名称' },
      { field: 'template_type', label: '模板类型' },
      { field: 'version', label: '版本' },
      { field: 'content', label: 'Prompt 内容', type: 'textarea' },
      { field: 'variables_json', label: '变量 JSON', type: 'json' },
      { field: 'enabled', label: '启用', type: 'switch' },
      { field: 'status', label: '状态', type: 'switch' },
      { field: 'sort', label: '排序', type: 'number' }
    ]
  },
  'output-schemas': {
    title: 'Schema',
    resource: 'output-schemas',
    bindField: 'output_schema_id',
    defaults: {
      schema_name: '',
      schema_type: 'json',
      version: 'v1',
      schema_json: '{\n  "type": "object",\n  "properties": {}\n}',
      example_json: '{}',
      enabled: 1,
      status: 1,
      sort: 0
    },
    fields: [
      { field: 'schema_name', label: 'Schema 名称' },
      { field: 'schema_type', label: 'Schema 类型' },
      { field: 'version', label: '版本' },
      { field: 'schema_json', label: 'Schema JSON', type: 'json' },
      { field: 'example_json', label: '示例 JSON', type: 'json' },
      { field: 'enabled', label: '启用', type: 'switch' },
      { field: 'status', label: '状态', type: 'switch' },
      { field: 'sort', label: '排序', type: 'number' }
    ]
  },
  'skill-dags': {
    title: 'Skill DAG',
    resource: 'skill-dags',
    bindField: 'skill_dag_id',
    defaults: {
      dag_code: '',
      dag_name: '',
      agent_camp: 'shared',
      scenario: 'general',
      graph_json: '{\n  "nodes": [],\n  "edges": []\n}',
      version: 'v1',
      enabled: 1,
      status: 1,
      sort: 0
    },
    fields: [
      { field: 'dag_code', label: 'DAG 编码' },
      { field: 'dag_name', label: 'DAG 名称' },
      { field: 'agent_camp', label: '适用阵营', type: 'select', options: campFieldOptions },
      { field: 'scenario', label: '场景', type: 'select', options: scenarioFieldOptions },
      { field: 'graph_json', label: '图 JSON', type: 'json' },
      { field: 'version', label: '版本' },
      { field: 'enabled', label: '启用', type: 'switch' },
      { field: 'status', label: '状态', type: 'switch' },
      { field: 'sort', label: '排序', type: 'number' }
    ]
  },
  'rag-profiles': {
    title: 'RAG',
    resource: 'rag-profiles',
    bindField: 'rag_profile_id',
    defaults: {
      profile_code: '',
      profile_name: '',
      collection_ids_json: '[]',
      top_k: 5,
      query_rewrite_model_id: undefined,
      rerank_model_id: undefined,
      prompt_template: '',
      enabled: 1,
      status: 1,
      sort: 0
    },
    fields: [
      { field: 'profile_code', label: 'RAG 编码' },
      { field: 'profile_name', label: 'RAG 名称' },
      { field: 'collection_ids_json', label: '集合 ID JSON', type: 'json' },
      { field: 'top_k', label: 'Top K', type: 'number' },
      {
        field: 'query_rewrite_model_id',
        label: 'Query Rewrite 模型',
        type: 'select',
        optionSource: 'modelParams',
        labelFields: ['config_name', 'model_name']
      },
      {
        field: 'rerank_model_id',
        label: 'Rerank 模型',
        type: 'select',
        optionSource: 'modelParams',
        labelFields: ['config_name', 'model_name']
      },
      { field: 'prompt_template', label: '检索 Prompt', type: 'textarea' },
      { field: 'enabled', label: '启用', type: 'switch' },
      { field: 'status', label: '状态', type: 'switch' },
      { field: 'sort', label: '排序', type: 'number' }
    ]
  },
  'mcp-policies': {
    title: 'MCP',
    resource: 'mcp-policies',
    bindField: 'mcp_policy_id',
    defaults: {
      policy_code: '',
      policy_name: '',
      agent_camp: 'shared',
      allowed_tool_codes_json: '[]',
      denied_tool_codes_json: '[]',
      max_risk_level: 'medium',
      enabled: 1,
      status: 1,
      sort: 0
    },
    fields: [
      { field: 'policy_code', label: '策略编码' },
      { field: 'policy_name', label: '策略名称' },
      { field: 'agent_camp', label: '适用阵营', type: 'select', options: campFieldOptions },
      { field: 'allowed_tool_codes_json', label: '允许工具 JSON', type: 'json' },
      { field: 'denied_tool_codes_json', label: '拒绝工具 JSON', type: 'json' },
      { field: 'max_risk_level', label: '最高风险等级', type: 'select', options: riskFieldOptions },
      { field: 'enabled', label: '启用', type: 'switch' },
      { field: 'status', label: '状态', type: 'switch' },
      { field: 'sort', label: '排序', type: 'number' }
    ]
  }
}

const activeSpec = computed(() => agentSpecs[activeCamp.value])
const activeAgents = computed(() =>
  [...(options.value[activeSpec.value.listKey] || [])].sort((a, b) => {
    const primaryDiff = Number(b.is_primary === 1) - Number(a.is_primary === 1)
    if (primaryDiff !== 0) return primaryDiff
    return (a.sort ?? 0) - (b.sort ?? 0) || (a.id ?? 0) - (b.id ?? 0)
  })
)
const selectedAgent = computed(() =>
  activeAgents.value.find((item) => item.id === selectedAgentId.value)
)
const runtimeProfiles = computed(() => options.value.runtimeProfiles || [])
const enabledRuntimeProfiles = computed(() =>
  runtimeProfiles.value.filter((item) => item.enabled === 1 && item.status === 1)
)

const providerMap = computed(() => buildMap(options.value.modelProviders))
const currentRuntimeProfile = computed(
  () =>
    runtimeProfiles.value.find((item) => item.id === selectedRuntimeProfileId.value) ||
    effectiveProfile(selectedAgent.value)
)
const activeCampRequiresPrimary = computed(() => ['vendor', 'buyer'].includes(activeCamp.value))
const primaryHealthItems = computed(() =>
  [
    { camp: 'vendor', label: '乙方主 Agent' },
    { camp: 'buyer', label: '甲方主 Agent' }
  ].map((item) => {
    const health = options.value.orchestrationHealth?.[item.camp] || {}
    return {
      ...item,
      valid: health.valid === true,
      primaryAgent: health.primaryAgent,
      primaryCount: health.primaryCount || 0
    }
  })
)
const optionFields = computed(() => runtimeOptionConfigs[optionResource.value]?.fields || [])
const providerNameById = (providerId: number | string | undefined, deployment?: any) => {
  if (!providerId) return deployment?.provider_name || deployment?.provider_code || '未绑定供应商'
  const provider = deployment?.provider || providerMap.value[Number(providerId)] || {}
  return (
    provider.provider_name ||
    deployment?.provider_name ||
    provider.provider_code ||
    deployment?.provider_code ||
    String(providerId)
  )
}

const modelDeploymentFullLabel = (deployment: any) => {
  if (!deployment) return '-'
  const providerName = providerNameById(deployment.provider_id, deployment)
  const modelName = deployment.model_name || deployment.model_code || deployment.id
  return `${providerName} / ${modelName}`
}

const modelProviderOptions = computed(() => {
  const providerOptions = new Map<string, any>()
  ;(options.value.modelProviders || []).forEach((provider) => {
    const providerId = String(provider.id)
    providerOptions.set(providerId, {
      id: providerId,
      provider_name: provider.provider_name || provider.provider_code || providerId,
      provider_code: provider.provider_code || providerId,
      model_count: 0
    })
  })
  ;(options.value.modelDeployments || []).forEach((deployment) => {
    if (!deployment.provider_id) return
    const providerId = String(deployment.provider_id)
    const current = providerOptions.get(providerId)
    providerOptions.set(providerId, {
      id: providerId,
      provider_name: current?.provider_name || providerNameById(providerId, deployment),
      provider_code: current?.provider_code || deployment.provider_code || providerId,
      model_count: (current?.model_count || 0) + 1
    })
  })
  return Array.from(providerOptions.values()).filter((provider) => provider.model_count > 0)
})
const modelDeploymentOptions = computed(() =>
  selectedModelProviderId.value
    ? (options.value.modelDeployments || []).filter(
        (item) => String(item.provider_id) === selectedModelProviderId.value
      )
    : []
)

const campStats = computed(() =>
  Object.values(agentSpecs).map((spec) => {
    const rows = options.value[spec.listKey] || []
    return {
      ...spec,
      total: rows.length,
      enabled: rows.filter((item) => item.enabled === 1 && item.status === 1).length
    }
  })
)

const buildMap = (rows: any[] = []) =>
  rows.reduce<Record<number, any>>((map, item) => {
    map[item.id] = item
    return map
  }, {})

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

const optionLabel = (row: any, nameField: string, codeField?: string) => {
  if (!row) return '-'
  const name = row[nameField] || row.name || row.title || row.id
  return codeField && row[codeField] ? `${name} / ${row[codeField]}` : name
}

const effectiveProfile = (agent: any) => agent?.effective_runtime_profile
const profileSourceLabel = (agent: any) => {
  const source = agent?.effective_runtime_profile_source
  const sourceLabels: Record<string, string> = {
    'agent.runtime_profile_id': 'Agent 绑定运行配置',
    'camp.default_runtime_profile': '阵营默认运行配置',
    'agent.legacy_fields': '兼容旧配置'
  }
  return sourceLabels[source] || '未解析'
}

const effectiveProfileMeta = computed<any[]>(() => {
  const profile = currentRuntimeProfile.value
  if (!profile) return []
  return [
    {
      label: '模型与参数',
      value: modelDeploymentFullLabel(profile.model_deployment),
      detail: optionLabel(profile.model_param, 'config_name', 'model_name'),
      resource: 'model-params',
      bindField: 'model_param_id',
      row: profile.model_param
    },
    {
      label: 'Prompt',
      value: optionLabel(profile.prompt_template, 'template_name', 'version'),
      resource: 'prompt-templates',
      bindField: 'prompt_template_id',
      row: profile.prompt_template
    },
    {
      label: 'Schema',
      value: optionLabel(profile.output_schema, 'schema_name', 'version'),
      resource: 'output-schemas',
      bindField: 'output_schema_id',
      row: profile.output_schema
    },
    {
      label: 'Skill DAG',
      value: optionLabel(profile.skill_dag, 'dag_name', 'dag_code'),
      resource: 'skill-dags',
      bindField: 'skill_dag_id',
      row: profile.skill_dag
    },
    {
      label: 'RAG',
      value: optionLabel(profile.rag_profile, 'profile_name', 'profile_code'),
      resource: 'rag-profiles',
      bindField: 'rag_profile_id',
      row: profile.rag_profile
    },
    {
      label: 'MCP',
      value: optionLabel(profile.mcp_policy, 'policy_name', 'policy_code'),
      resource: 'mcp-policies',
      bindField: 'mcp_policy_id',
      row: profile.mcp_policy
    }
  ]
})

const profileOptionsForCamp = computed(() =>
  enabledRuntimeProfiles.value.filter((item) =>
    [activeCamp.value, 'shared'].includes(item.agent_camp || 'shared')
  )
)

const campProfileOptions = (camp: 'vendor' | 'buyer') =>
  (options.value.campProfiles || []).filter(
    (item) => item.camp === camp && item.enabled === 1 && item.status === 1
  )

const activeCampProfileBinding = (camp: 'vendor' | 'buyer') =>
  (options.value.orchestrationBindings || []).find(
    (item) => item.camp === camp && item.enabled === 1 && item.status === 1
  )

const activeCampProfileName = (camp: 'vendor' | 'buyer') =>
  activeCampProfileBinding(camp)?.camp_profile?.profile_name || '未绑定画像'

const optionSourceRows = (field: RuntimeOptionField) =>
  field.optionSource ? options.value[field.optionSource] || [] : []

const optionSourceLabel = (row: any, fields: string[] = ['name']) => {
  if (row?.provider_id && fields.includes('model_name')) return modelDeploymentFullLabel(row)
  const values = fields.map((field) => row?.[field]).filter(Boolean)
  return values.length ? values.join(' / ') : row?.id
}

const findModelDeployment = (deploymentId?: number) =>
  (options.value.modelDeployments || []).find((item) => item.id === deploymentId)

const modelDeploymentLabel = (deployment: any) => {
  const name = deployment.model_name || deployment.model_code || deployment.id
  return deployment.model_code && deployment.model_code !== name
    ? `${name} / ${deployment.model_code}`
    : name
}

const syncCampProfileBindingIds = () => {
  ;(['vendor', 'buyer'] as const).forEach((camp) => {
    selectedCampProfileIds[camp] = activeCampProfileBinding(camp)?.camp_profile_id
  })
}

const loadOptions = async () => {
  loading.value = true
  try {
    const res = await getDealWorkflowOptionsApi()
    options.value = res.data || options.value
    syncCampProfileBindingIds()
    if (
      !selectedAgentId.value ||
      !activeAgents.value.some((item) => item.id === selectedAgentId.value)
    ) {
      selectedAgentId.value = activeAgents.value[0]?.id
    }
  } finally {
    loading.value = false
  }
}

const selectCamp = (camp: AgentCamp) => {
  activeCamp.value = camp
  selectedAgentId.value = undefined
}

const saveCampProfileBinding = async (camp: 'vendor' | 'buyer') => {
  const campProfileId = selectedCampProfileIds[camp]
  if (!campProfileId) {
    ElMessage.warning('请选择已发布的阵营画像')
    return
  }
  profileBindingLoading.value = true
  try {
    const current = activeCampProfileBinding(camp)
    const payload = {
      id: current?.id,
      camp,
      camp_profile_id: campProfileId,
      enabled: 1,
      status: 1,
      sort: current?.sort ?? (camp === 'vendor' ? 1 : 2)
    }
    if (payload.id) {
      await dealAgentConfigApi.update('orchestration-bindings', payload)
    } else {
      await dealAgentConfigApi.create('orchestration-bindings', payload)
    }
    ElMessage.success('阵营画像绑定已保存')
    await loadOptions()
  } finally {
    profileBindingLoading.value = false
  }
}

const openAgentDialog = (agent?: any) => {
  Object.keys(agentForm).forEach((key) => delete agentForm[key])
  const spec = activeSpec.value
  const base = agent || {}
  Object.assign(agentForm, {
    id: base.id,
    agent_name: base.agent_name || '',
    advisor_type: base.advisor_type || '',
    prompt_template_id: base.prompt_template_id,
    model_param_id: base.model_param_id,
    output_schema_id: base.output_schema_id,
    runtime_profile_id: base.runtime_profile_id,
    is_primary: base.is_primary ?? 0,
    enabled: base.enabled ?? 1,
    status: base.status ?? 1,
    sort: base.sort ?? 0
  })
  if (spec.jsonField) {
    agentForm[spec.jsonField] = normalizeJson(base[spec.jsonField])
  }
  agentDialogTitle.value = `${agent ? '编辑' : '新增'}${spec.title}`
  agentDialogVisible.value = true
}

const saveAgent = async () => {
  if (!agentForm.agent_name) {
    ElMessage.warning('请填写 Agent 名称')
    return
  }
  saveLoading.value = true
  try {
    const spec = activeSpec.value
    const payload: Record<string, any> = { ...agentForm }
    delete payload.role_profile_id
    delete payload.buyer_profile_template_id
    if (spec.camp === 'vendor') {
      delete payload.buyer_profile_template_id
      if (!payload.advisor_type) payload.advisor_type = 'general'
    } else {
      delete payload.role_profile_id
      delete payload.advisor_type
    }
    delete payload.prompt_template_id
    delete payload.model_param_id
    delete payload.output_schema_id
    if (!activeCampRequiresPrimary.value) delete payload.is_primary
    if (spec.jsonField) payload[spec.jsonField] = parseJson(payload[spec.jsonField])
    if (payload.id) {
      await dealAgentConfigApi.update(spec.resource, payload)
    } else {
      await dealAgentConfigApi.create(spec.resource, payload)
    }
    ElMessage.success('Agent 配置已保存')
    agentDialogVisible.value = false
    await loadOptions()
  } finally {
    saveLoading.value = false
  }
}

const openProfileDialog = (profile?: any, bindAfterSave = false) => {
  Object.keys(profileForm).forEach((key) => delete profileForm[key])
  profileBindAfterSave.value = bindAfterSave
  Object.assign(profileForm, {
    id: profile?.id,
    profile_code: profile?.profile_code || '',
    profile_name: profile?.profile_name || '',
    agent_camp: profile?.agent_camp || activeCamp.value,
    model_param_id: profile?.model_param_id,
    prompt_template_id: profile?.prompt_template_id,
    output_schema_id: profile?.output_schema_id,
    skill_dag_id: profile?.skill_dag_id,
    rag_profile_id: profile?.rag_profile_id,
    mcp_policy_id: profile?.mcp_policy_id,
    runtime_config_json: normalizeJson(profile?.runtime_config_json || { stream: true }),
    enabled: profile?.enabled ?? 1,
    status: profile?.status ?? 1,
    sort: profile?.sort ?? 0
  })
  profileDialogTitle.value = `${profile ? '编辑' : '新增'}运行配置档案`
  profileDialogVisible.value = true
}

const saveProfile = async () => {
  if (!profileForm.profile_code || !profileForm.profile_name) {
    ElMessage.warning('请填写运行档案编码和名称')
    return
  }
  profileSaveLoading.value = true
  try {
    const payload: Record<string, any> = {
      ...profileForm,
      runtime_config_json: parseJson(profileForm.runtime_config_json)
    }
    let res: any
    if (payload.id) {
      res = await dealAgentConfigApi.update('runtime-profiles', payload)
    } else {
      res = await dealAgentConfigApi.create('runtime-profiles', payload)
    }
    const savedProfileId = res?.data?.id || payload.id
    if (profileBindAfterSave.value && selectedAgent.value && savedProfileId) {
      await bindAgentRuntimeProfileApi(activeCamp.value, selectedAgent.value.id, savedProfileId)
      selectedRuntimeProfileId.value = savedProfileId
    }
    ElMessage.success('运行配置档案已保存')
    profileDialogVisible.value = false
    await loadOptions()
  } finally {
    profileSaveLoading.value = false
  }
}

const bindSelectedRuntimeProfile = async () => {
  if (!selectedAgent.value) {
    ElMessage.warning('请先选择 Agent')
    return
  }
  runtimeBindingLoading.value = true
  try {
    await bindAgentRuntimeProfileApi(
      activeCamp.value,
      selectedAgent.value.id,
      selectedRuntimeProfileId.value
    )
    ElMessage.success('运行配置档案已绑定')
    await loadOptions()
  } finally {
    runtimeBindingLoading.value = false
  }
}

const setSelectedAgentAsPrimary = async () => {
  if (!selectedAgent.value || !activeCampRequiresPrimary.value) return
  primaryAgentLoading.value = true
  try {
    await dealAgentConfigApi.update(activeSpec.value.resource, {
      id: selectedAgent.value.id,
      is_primary: 1
    })
    ElMessage.success('已设为主 Agent')
    await loadOptions()
  } finally {
    primaryAgentLoading.value = false
  }
}

const bindSelectedModelDeployment = async () => {
  if (!currentRuntimeProfile.value?.model_param?.id) {
    ElMessage.warning('请先新增并绑定模型参数')
    return
  }
  if (!selectedModelProviderId.value) {
    ElMessage.warning('请先选择模型供应商')
    return
  }
  if (!selectedModelDeploymentId.value) {
    ElMessage.warning('请选择供应商下的模型')
    return
  }
  modelDeploymentBindingLoading.value = true
  try {
    await dealAgentConfigApi.update('model-params', {
      id: currentRuntimeProfile.value.model_param.id,
      model_deployment_id: selectedModelDeploymentId.value
    })
    ElMessage.success('模型已绑定')
    await loadOptions()
  } finally {
    modelDeploymentBindingLoading.value = false
  }
}

const openRuntimeOptionDialog = (item: any, createNew = false) => {
  if (!item.resource || item.readonly) return
  const config = runtimeOptionConfigs[item.resource]
  if (!config) return
  if (!currentRuntimeProfile.value) {
    ElMessage.warning('请先绑定或新增运行配置档案')
    return
  }
  Object.keys(optionForm).forEach((key) => delete optionForm[key])
  const base = createNew ? {} : item.row || {}
  Object.assign(optionForm, config.defaults, base)
  if (config.resource === 'model-params') {
    const selectedDeployment = findModelDeployment(selectedModelDeploymentId.value)
    if (!optionForm.model_deployment_id && selectedModelDeploymentId.value) {
      optionForm.model_deployment_id = selectedModelDeploymentId.value
    }
    if (createNew && selectedDeployment) {
      optionForm.model_name = optionForm.model_name || selectedDeployment.model_name
      optionForm.config_name =
        optionForm.config_name || `${selectedDeployment.model_name || selectedDeployment.model_code} 参数`
    }
  }
  config.fields
    .filter((field) => field.type === 'json')
    .forEach((field) => {
      optionForm[field.field] = normalizeJson(optionForm[field.field])
    })
  optionResource.value = item.resource
  optionBindField.value = item.bindField || config.bindField
  optionDialogTitle.value = `${createNew || !item.row ? '新增并绑定' : '编辑'} ${config.title}`
  optionDialogVisible.value = true
}

const saveRuntimeOption = async () => {
  const config = runtimeOptionConfigs[optionResource.value]
  if (!config) return
  optionSaveLoading.value = true
  try {
    const payload: Record<string, any> = { id: optionForm.id }
    config.fields.forEach((field) => {
      const value = optionForm[field.field]
      payload[field.field] = field.type === 'json' ? parseJson(value) : value
    })
    const res: any = payload.id
      ? await dealAgentConfigApi.update(config.resource, payload)
      : await dealAgentConfigApi.create(config.resource, payload)
    const savedId = res?.data?.id || payload.id
    if (!payload.id && savedId && currentRuntimeProfile.value?.id && optionBindField.value) {
      await dealAgentConfigApi.update('runtime-profiles', {
        id: currentRuntimeProfile.value.id,
        [optionBindField.value]: savedId
      })
    }
    ElMessage.success('运行选项已保存')
    optionDialogVisible.value = false
    await loadOptions()
  } finally {
    optionSaveLoading.value = false
  }
}

watch(
  activeAgents,
  (rows) => {
    if (!rows.some((item) => item.id === selectedAgentId.value)) {
      selectedAgentId.value = rows[0]?.id
    }
  },
  { deep: true }
)

watch(
  selectedAgent,
  (agent) => {
    selectedRuntimeProfileId.value = effectiveProfile(agent)?.id || agent?.runtime_profile_id
  },
  { immediate: true }
)

watch(
  currentRuntimeProfile,
  (profile) => {
    const deploymentId = profile?.model_param?.model_deployment_id || profile?.model_deployment?.id
    const deployment = (options.value.modelDeployments || []).find(
      (item) => item.id === deploymentId
    )
    selectedModelProviderId.value = deployment?.provider_id
      ? String(deployment.provider_id)
      : undefined
    selectedModelDeploymentId.value = deploymentId
  },
  { immediate: true }
)

watch(selectedModelProviderId, (providerId) => {
  const deployment = (options.value.modelDeployments || []).find(
    (item) => item.id === selectedModelDeploymentId.value
  )
  if (!providerId || (deployment && String(deployment.provider_id) !== providerId)) {
    selectedModelDeploymentId.value = undefined
  }
})

onMounted(loadOptions)
</script>

<template>
  <ContentWrap>
    <div class="orchestration-page" v-loading="loading">
      <div class="orchestration-header">
        <div>
          <div class="deal-page-kicker">Agent 角色配置</div>
          <h2>Agent 编排中心</h2>
          <p
            >三类 Agent 统一配置，运行时会按已启用 Agent 顺序接入
            Prompt、模型、Schema、SkillDAG、RAG 和 MCP。</p
          >
        </div>
        <div class="header-actions">
          <BaseButton @click="openProfileDialog()">新增运行配置档案</BaseButton>
          <BaseButton type="primary" :loading="loading" @click="loadOptions">刷新</BaseButton>
        </div>
      </div>

      <div class="primary-health-row">
        <div
          v-for="item in primaryHealthItems"
          :key="item.camp"
          class="primary-health-item"
          :class="{ invalid: !item.valid }"
        >
          <strong>{{ item.label }}</strong>
          <span>{{ item.valid ? item.primaryAgent?.agent_name : '缺少启用主 Agent' }}</span>
        </div>
      </div>

      <div class="camp-profile-bindings">
        <div class="camp-profile-binding">
          <div>
            <strong>乙方整体画像</strong>
            <span>{{ activeCampProfileName('vendor') }}</span>
          </div>
          <ElSelect
            v-model="selectedCampProfileIds.vendor"
            filterable
            clearable
            placeholder="选择已发布乙方画像"
          >
            <ElOption
              v-for="profile in campProfileOptions('vendor')"
              :key="profile.id"
              :label="`${profile.profile_name} / ${profile.version}`"
              :value="profile.id"
            />
          </ElSelect>
          <BaseButton
            type="primary"
            :loading="profileBindingLoading"
            @click="saveCampProfileBinding('vendor')"
          >
            保存
          </BaseButton>
        </div>
        <div class="camp-profile-binding">
          <div>
            <strong>甲方整体画像</strong>
            <span>{{ activeCampProfileName('buyer') }}</span>
          </div>
          <ElSelect
            v-model="selectedCampProfileIds.buyer"
            filterable
            clearable
            placeholder="选择已发布甲方画像"
          >
            <ElOption
              v-for="profile in campProfileOptions('buyer')"
              :key="profile.id"
              :label="`${profile.profile_name} / ${profile.version}`"
              :value="profile.id"
            />
          </ElSelect>
          <BaseButton
            type="primary"
            :loading="profileBindingLoading"
            @click="saveCampProfileBinding('buyer')"
          >
            保存
          </BaseButton>
        </div>
      </div>

      <div class="camp-switch">
        <button
          v-for="stat in campStats"
          :key="stat.camp"
          class="camp-button"
          :class="{ active: activeCamp === stat.camp }"
          :style="{ '--accent': stat.accent }"
          @click="selectCamp(stat.camp)"
        >
          <span>{{ stat.title }}</span>
          <strong>{{ stat.enabled }}/{{ stat.total }}</strong>
        </button>
      </div>

      <div class="orchestration-grid">
        <section class="agent-lane">
          <div class="panel-title">
            <div>
              <strong>{{ activeSpec.title }}</strong>
              <p>{{ activeSpec.subtitle }}</p>
            </div>
            <BaseButton type="primary" @click="openAgentDialog()">新增 Agent</BaseButton>
          </div>

          <div v-if="activeAgents.length" class="agent-card-list">
            <article
              v-for="agent in activeAgents"
              :key="agent.id"
              class="agent-card"
              :class="{ selected: agent.id === selectedAgentId }"
              @click="selectedAgentId = agent.id"
            >
              <div class="agent-card-top">
                <div>
                  <h3>{{ agent.agent_name }}</h3>
                  <p>{{ agent.advisor_type || agent.id }}</p>
                </div>
                <div class="agent-card-tags">
                  <ElTag v-if="agent.is_primary === 1" type="warning">主 Agent</ElTag>
                  <ElTag :type="agent.enabled === 1 && agent.status === 1 ? 'success' : 'info'">
                    {{ agent.enabled === 1 && agent.status === 1 ? '启用' : '停用' }}
                  </ElTag>
                </div>
              </div>
              <div class="runtime-pill">
                {{ effectiveProfile(agent)?.profile_name || '未绑定运行配置档案' }}
              </div>
              <div class="agent-card-meta">
                <span>来源：{{ profileSourceLabel(agent) }}</span>
                <span>排序：{{ agent.sort ?? '-' }}</span>
              </div>
            </article>
          </div>
          <ElEmpty v-else description="暂无 Agent 配置" />
        </section>

        <section class="runtime-detail">
          <div class="panel-title compact">
            <div>
              <strong>生效运行链路</strong>
              <p>{{ selectedAgent?.agent_name || '请选择 Agent' }}</p>
            </div>
            <div v-if="selectedAgent" class="runtime-title-actions">
              <ElTag type="success">{{ profileSourceLabel(selectedAgent) }}</ElTag>
              <BaseButton
                v-if="activeCampRequiresPrimary && selectedAgent.is_primary !== 1"
                type="primary"
                :loading="primaryAgentLoading"
                @click="setSelectedAgentAsPrimary"
              >
                设为主 Agent
              </BaseButton>
              <BaseButton @click="openAgentDialog(selectedAgent)">编辑 Agent</BaseButton>
            </div>
          </div>

          <div v-if="selectedAgent" class="runtime-flow">
            <div class="runtime-toolbar">
              <ElSelect
                v-model="selectedRuntimeProfileId"
                clearable
                filterable
                placeholder="选择运行配置档案"
                class="runtime-select"
              >
                <ElOption
                  v-for="profile in profileOptionsForCamp"
                  :key="profile.id"
                  :label="`${profile.profile_name} / ${profile.agent_camp}`"
                  :value="profile.id"
                />
              </ElSelect>
              <BaseButton
                type="primary"
                :loading="runtimeBindingLoading"
                @click="bindSelectedRuntimeProfile"
              >
                保存绑定
              </BaseButton>
              <BaseButton @click="openProfileDialog(undefined, true)">新增运行配置</BaseButton>
              <BaseButton
                :disabled="!currentRuntimeProfile?.id"
                @click="openProfileDialog(currentRuntimeProfile)"
              >
                编辑运行配置
              </BaseButton>
            </div>
            <div class="runtime-cap-grid">
              <div
                v-for="item in effectiveProfileMeta"
                :key="item.label"
                class="runtime-cap"
                :class="{ 'runtime-cap-model': item.resource === 'model-params' }"
              >
                <div class="runtime-cap-top">
                  <span>{{ item.label }}</span>
                  <ElTag v-if="item.readonly" size="small" type="info">只读</ElTag>
                </div>
                <strong>{{ item.value }}</strong>
                <small v-if="item.detail && item.detail !== '-'">{{ item.detail }}</small>
                <div v-if="item.resource === 'model-params'" class="model-pool-picker">
                  <ElSelect
                    v-model="selectedModelProviderId"
                    clearable
                    filterable
                    placeholder="选择供应商"
                    class="model-pool-select"
                    no-data-text="请先在模型与密钥配置模型"
                  >
                    <ElOption
                      v-for="provider in modelProviderOptions"
                      :key="provider.id"
                      :label="`${provider.provider_name || provider.provider_code}（${provider.model_count}）`"
                      :value="provider.id"
                    />
                  </ElSelect>
                  <ElSelect
                    v-model="selectedModelDeploymentId"
                    :disabled="!selectedModelProviderId"
                    clearable
                    filterable
                    placeholder="选择模型"
                    class="model-pool-select"
                    no-data-text="该供应商下暂无模型"
                  >
                    <ElOption
                      v-for="deployment in modelDeploymentOptions"
                      :key="deployment.id"
                      :label="modelDeploymentLabel(deployment)"
                      :value="deployment.id"
                    />
                  </ElSelect>
                  <BaseButton
                    type="primary"
                    :loading="modelDeploymentBindingLoading"
                    @click="bindSelectedModelDeployment"
                  >
                    保存模型
                  </BaseButton>
                  <div class="runtime-cap-actions model-param-actions">
                    <BaseButton
                      link
                      type="primary"
                      :disabled="!item.row"
                      @click="openRuntimeOptionDialog(item)"
                    >
                      编辑参数
                    </BaseButton>
                    <BaseButton link type="primary" @click="openRuntimeOptionDialog(item, true)">
                      新增并绑定
                    </BaseButton>
                  </div>
                </div>
                <div v-else-if="!item.readonly" class="runtime-cap-actions">
                  <BaseButton
                    link
                    type="primary"
                    :disabled="!item.row"
                    @click="openRuntimeOptionDialog(item)"
                  >
                    编辑
                  </BaseButton>
                  <BaseButton link type="primary" @click="openRuntimeOptionDialog(item, true)">
                    新增并绑定
                  </BaseButton>
                </div>
              </div>
            </div>
          </div>
          <ElEmpty v-else description="请选择左侧 Agent" />
        </section>
      </div>
    </div>
  </ContentWrap>

  <ElDialog
    v-model="agentDialogVisible"
    :title="agentDialogTitle"
    width="960px"
    class="deal-wide-dialog"
    destroy-on-close
  >
    <ElForm label-position="top" class="edit-form-grid">
      <ElFormItem label="Agent 名称">
        <ElInput v-model="agentForm.agent_name" clearable />
      </ElFormItem>
      <ElFormItem v-if="activeCamp === 'vendor'" label="顾问类型">
        <ElSelect v-model="agentForm.advisor_type" filterable allow-create class="form-full">
          <ElOption label="技术" value="technical" />
          <ElOption label="交付" value="delivery" />
          <ElOption label="财务" value="finance" />
          <ElOption label="法务" value="legal" />
          <ElOption label="销售" value="sales" />
          <ElOption label="总经理" value="executive" />
          <ElOption label="综合" value="general" />
        </ElSelect>
      </ElFormItem>
      <ElFormItem label="运行配置档案">
        <ElSelect v-model="agentForm.runtime_profile_id" clearable filterable class="form-full">
          <ElOption
            v-for="profile in profileOptionsForCamp"
            :key="profile.id"
            :label="`${profile.profile_name} / ${profile.agent_camp}`"
            :value="profile.id"
          />
        </ElSelect>
      </ElFormItem>
      <ElFormItem v-if="activeCampRequiresPrimary" label="主 Agent">
        <ElSwitch v-model="agentForm.is_primary" :active-value="1" :inactive-value="0" />
      </ElFormItem>
      <ElFormItem v-if="activeSpec.jsonField" :label="activeSpec.jsonLabel">
        <DealJsonFieldEditor v-model="agentForm[activeSpec.jsonField]" kind="tag-list" />
      </ElFormItem>
      <ElFormItem label="排序">
        <ElInputNumber v-model="agentForm.sort" class="form-full" controls-position="right" />
      </ElFormItem>
      <ElFormItem label="启用">
        <ElSwitch v-model="agentForm.enabled" :active-value="1" :inactive-value="0" />
      </ElFormItem>
      <ElFormItem label="状态">
        <ElSwitch v-model="agentForm.status" :active-value="1" :inactive-value="0" />
      </ElFormItem>
    </ElForm>
    <template #footer>
      <BaseButton @click="agentDialogVisible = false">取消</BaseButton>
      <BaseButton type="primary" :loading="saveLoading" @click="saveAgent">保存</BaseButton>
    </template>
  </ElDialog>

  <ElDialog
    v-model="profileDialogVisible"
    :title="profileDialogTitle"
    width="1080px"
    class="deal-wide-dialog"
    destroy-on-close
  >
    <ElForm label-position="top" class="edit-form-grid">
      <ElFormItem label="运行档案编码">
        <ElInput v-model="profileForm.profile_code" clearable />
      </ElFormItem>
      <ElFormItem label="运行档案名称">
        <ElInput v-model="profileForm.profile_name" clearable />
      </ElFormItem>
      <ElFormItem label="适用阵营">
        <ElRadioGroup v-model="profileForm.agent_camp">
          <ElRadioButton label="vendor">乙方</ElRadioButton>
          <ElRadioButton label="buyer">甲方</ElRadioButton>
          <ElRadioButton label="review">裁判</ElRadioButton>
          <ElRadioButton label="shared">通用</ElRadioButton>
        </ElRadioGroup>
      </ElFormItem>
      <ElFormItem label="模型参数">
        <ElSelect v-model="profileForm.model_param_id" clearable filterable class="form-full">
          <ElOption
            v-for="param in options.modelParams || []"
            :key="param.id"
            :label="optionLabel(param, 'config_name', 'model_name')"
            :value="param.id"
          />
        </ElSelect>
      </ElFormItem>
      <ElFormItem label="Prompt 模板">
        <ElSelect v-model="profileForm.prompt_template_id" clearable filterable class="form-full">
          <ElOption
            v-for="prompt in options.prompts || []"
            :key="prompt.id"
            :label="optionLabel(prompt, 'template_name', 'version')"
            :value="prompt.id"
          />
        </ElSelect>
      </ElFormItem>
      <ElFormItem label="输出 Schema">
        <ElSelect v-model="profileForm.output_schema_id" clearable filterable class="form-full">
          <ElOption
            v-for="schema in options.schemas || []"
            :key="schema.id"
            :label="optionLabel(schema, 'schema_name', 'version')"
            :value="schema.id"
          />
        </ElSelect>
      </ElFormItem>
      <ElFormItem label="Skill DAG">
        <ElSelect v-model="profileForm.skill_dag_id" clearable filterable class="form-full">
          <ElOption
            v-for="dag in options.skillDags || []"
            :key="dag.id"
            :label="optionLabel(dag, 'dag_name', 'dag_code')"
            :value="dag.id"
          />
        </ElSelect>
      </ElFormItem>
      <ElFormItem label="RAG 调度">
        <ElSelect v-model="profileForm.rag_profile_id" clearable filterable class="form-full">
          <ElOption
            v-for="rag in options.ragProfiles || []"
            :key="rag.id"
            :label="optionLabel(rag, 'profile_name', 'profile_code')"
            :value="rag.id"
          />
        </ElSelect>
      </ElFormItem>
      <ElFormItem label="MCP 策略">
        <ElSelect v-model="profileForm.mcp_policy_id" clearable filterable class="form-full">
          <ElOption
            v-for="policy in options.mcpPolicies || []"
            :key="policy.id"
            :label="optionLabel(policy, 'policy_name', 'policy_code')"
            :value="policy.id"
          />
        </ElSelect>
      </ElFormItem>
      <ElFormItem label="运行配置 JSON">
        <DealJsonFieldEditor
          v-model="profileForm.runtime_config_json"
          kind="raw-json"
          :raw-rows="6"
        />
      </ElFormItem>
      <ElFormItem label="排序">
        <ElInputNumber v-model="profileForm.sort" class="form-full" controls-position="right" />
      </ElFormItem>
      <ElFormItem label="启用">
        <ElSwitch v-model="profileForm.enabled" :active-value="1" :inactive-value="0" />
      </ElFormItem>
      <ElFormItem label="状态">
        <ElSwitch v-model="profileForm.status" :active-value="1" :inactive-value="0" />
      </ElFormItem>
    </ElForm>
    <template #footer>
      <BaseButton @click="profileDialogVisible = false">取消</BaseButton>
      <BaseButton type="primary" :loading="profileSaveLoading" @click="saveProfile"
        >保存</BaseButton
      >
    </template>
  </ElDialog>

  <ElDialog
    v-model="optionDialogVisible"
    :title="optionDialogTitle"
    width="1080px"
    class="deal-wide-dialog"
    destroy-on-close
  >
    <ElForm label-position="top" class="edit-form-grid option-form-grid">
      <ElFormItem v-for="field in optionFields" :key="field.field" :label="field.label">
        <ElSwitch
          v-if="field.type === 'switch'"
          v-model="optionForm[field.field]"
          :active-value="1"
          :inactive-value="0"
        />
        <ElInputNumber
          v-else-if="field.type === 'number'"
          v-model="optionForm[field.field]"
          class="form-full"
          controls-position="right"
        />
        <ElSelect
          v-else-if="field.type === 'select'"
          v-model="optionForm[field.field]"
          clearable
          filterable
          class="form-full"
        >
          <ElOption
            v-for="option in field.options || []"
            :key="option.value"
            :label="option.label"
            :value="option.value"
          />
          <ElOption
            v-for="row in optionSourceRows(field)"
            :key="row.id"
            :label="optionSourceLabel(row, field.labelFields)"
            :value="row.id"
          />
        </ElSelect>
        <DealJsonFieldEditor
          v-else-if="field.type === 'json'"
          v-model="optionForm[field.field]"
          kind="raw-json"
          :raw-rows="8"
        />
        <ElInput
          v-else-if="field.type === 'textarea'"
          v-model="optionForm[field.field]"
          type="textarea"
          :rows="6"
        />
        <ElInput v-else v-model="optionForm[field.field]" clearable />
      </ElFormItem>
    </ElForm>
    <template #footer>
      <BaseButton @click="optionDialogVisible = false">取消</BaseButton>
      <BaseButton type="primary" :loading="optionSaveLoading" @click="saveRuntimeOption"
        >保存</BaseButton
      >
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

.ao-card-3d() {
  border: 1px solid var(--ao-card-border);
  border-radius: 10px;
  background: var(--ao-card-bg);
  box-shadow: var(--ao-card-shadow);
  transition:
    border-color 0.18s ease,
    box-shadow 0.18s ease,
    transform 0.18s ease;
}

.ao-card-3d-hover() {
  &:hover {
    border-color: var(--ao-border-strong);
    box-shadow: var(--ao-card-shadow-hover);
    transform: translateY(-1px);
  }
}

.orchestration-page {
  --ao-card-bg: var(--dw-card-bg, linear-gradient(180deg, rgba(46, 53, 68, 0.96) 0%, rgba(32, 38, 50, 0.98) 100%));
  --ao-card-border: var(--dw-card-border, rgba(148, 162, 194, 0.16));
  --ao-card-shadow: var(--dw-card-shadow);
  --ao-card-shadow-hover: var(--dw-card-shadow-hover);
  --ao-surface-active: rgba(var(--dw-electric-purple-rgb), 0.2);
  --ao-border: rgba(148, 162, 194, 0.18);
  --ao-border-strong: rgba(var(--dw-laser-pink-rgb), 0.36);
  --ao-text-sub: #b8aed4;
  --ao-success-bg: rgba(var(--dw-neon-cyan-rgb), 0.1);
  --ao-success-border: rgba(var(--dw-neon-cyan-rgb), 0.28);
  --ao-warn-bg: rgba(var(--dw-energy-yellow-rgb), 0.08);
  --ao-warn-border: rgba(var(--dw-energy-yellow-rgb), 0.28);

  display: flex;
  flex: 1;
  flex-direction: column;
  height: calc(100vh - 128px);
  min-height: 620px;
  overflow: hidden;
}

.orchestration-header,
.panel-title,
.agent-card-top {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-start;
}

.orchestration-header {
  flex: 0 0 auto;
  margin-bottom: 16px;

  h2 {
    margin: 2px 0 6px;
    font-size: 22px;
    font-weight: 700;
  }

  p {
    max-width: 760px;
    margin: 0;
    color: var(--el-text-color-secondary);
    line-height: 1.5;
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

.primary-health-row {
  display: grid;
  flex: 0 0 auto;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
  margin-bottom: 8px;
}

.primary-health-item {
  .ao-card-3d();
  display: flex;
  min-height: 34px;
  padding: 7px 11px;
  border-color: var(--ao-success-border);
  background:
    linear-gradient(165deg, rgba(var(--dw-neon-cyan-rgb), 0.12) 0%, rgba(32, 38, 50, 0.76) 100%);
  box-shadow:
    0 4px 12px rgba(4, 6, 12, 0.4),
    inset 0 1px 0 rgba(var(--dw-neon-cyan-rgb), 0.14),
    inset 0 -2px 6px rgba(0, 0, 0, 0.22);
  gap: 10px;
  align-items: center;
  justify-content: space-between;

  strong {
    flex: 0 0 auto;
    font-size: 13px;
    color: #dceee4;
  }

  span {
    min-width: 0;
    color: var(--ao-text-sub);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  &.invalid {
    border-color: var(--ao-warn-border);
    background:
      linear-gradient(165deg, rgba(var(--dw-energy-yellow-rgb), 0.1) 0%, rgba(32, 38, 50, 0.76) 100%);

    strong {
      color: #f0e4c8;
    }
  }
}

.camp-profile-bindings {
  display: grid;
  flex: 0 0 auto;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
  margin-bottom: 8px;
}

.camp-profile-binding {
  display: grid;
  grid-template-columns: minmax(150px, 220px) minmax(0, 1fr) auto;
  gap: 8px;
  align-items: center;
  min-height: 42px;
  padding: 7px 10px;
  border: 1px solid var(--el-border-color);
  border-radius: 8px;
  background: rgba(var(--dw-star-blue-rgb), 0.62);

  strong,
  span {
    display: block;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  strong {
    color: var(--el-text-color-primary);
    font-size: 13px;
  }

  span {
    margin-top: 2px;
    color: var(--el-text-color-secondary);
    font-size: 12px;
  }
}

.camp-switch {
  flex: 0 0 auto;
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
  margin-bottom: 10px;
}

.camp-button {
  .ao-card-3d();
  .ao-card-3d-hover();
  display: flex;
  min-height: 44px;
  padding: 8px 12px;
  text-align: left;
  cursor: pointer;
  align-items: center;
  justify-content: space-between;
  gap: 12px;

  span {
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    color: var(--ao-text-sub);
  }

  strong {
    flex: 0 0 auto;
    color: var(--accent);
    font-size: 16px;
  }

  &.active {
    border-color: color-mix(in srgb, var(--accent) 60%, var(--ao-border-strong));
    background:
      linear-gradient(165deg, color-mix(in srgb, var(--accent) 18%, transparent) 0%, rgba(32, 38, 50, 0.97) 100%);
    box-shadow:
      0 6px 16px rgba(4, 6, 12, 0.46),
      inset 0 1px 0 color-mix(in srgb, var(--accent) 24%, transparent),
      inset 0 -2px 6px rgba(0, 0, 0, 0.24),
      0 0 14px color-mix(in srgb, var(--accent) 16%, transparent);

    span {
      color: var(--dw-text-main, #eef1f8);
    }
  }
}

.orchestration-grid {
  display: grid;
  flex: 1 1 auto;
  grid-template-columns: minmax(0, 0.95fr) minmax(0, 1.05fr);
  gap: 14px;
  min-height: 0;
  overflow: hidden;
}

.agent-lane,
.runtime-detail {
  .ao-card-3d();
  min-width: 0;
  min-height: 0;
  padding: 14px;
}

.agent-lane,
.runtime-detail {
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.panel-title {
  flex: 0 0 auto;
  margin-bottom: 12px;

  &.compact {
    align-items: center;
  }

  strong {
    font-size: 16px;
  }

  p {
    margin: 4px 0 0;
    color: var(--el-text-color-secondary);
    line-height: 1.45;
  }
}

.agent-card-list {
  display: grid;
  flex: 1 1 auto;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  align-content: start;
  gap: 10px;
  min-height: 0;
  overflow: auto;
  padding-right: 4px;
}

.agent-card {
  .ao-card-3d();
  .ao-card-3d-hover();
  min-width: 0;
  padding: 10px;
  cursor: pointer;

  &:hover {
    border-color: rgba(var(--dw-electric-purple-rgb), 0.32);
  }

  &.selected {
    border-color: rgba(var(--dw-laser-pink-rgb), 0.5);
    background:
      linear-gradient(180deg, rgba(var(--dw-electric-purple-rgb), 0.16) 0%, rgba(24, 13, 63, 0.97) 40%, rgba(11, 6, 33, 0.98) 100%);
    box-shadow:
      0 8px 22px rgba(4, 6, 12, 0.5),
      inset 0 1px 0 rgba(200, 210, 230, 0.14),
      inset 0 -2px 8px rgba(0, 0, 0, 0.24),
      0 0 14px rgba(var(--dw-electric-purple-rgb), 0.16);

    h3 {
      color: #f2eef8;
    }

    p,
    .agent-card-meta {
      color: #c4bdd4;
    }
  }

  h3,
  p {
    margin: 0;
  }

  h3 {
    font-size: 14px;
    font-weight: 700;
  }

  p,
  .agent-card-meta {
    color: var(--el-text-color-secondary);
  }
}

.runtime-pill {
  margin-top: 8px;
  padding: 7px 9px;
  border-radius: 6px;
  border: 1px solid rgba(var(--dw-electric-purple-rgb), 0.2);
  background: rgba(var(--dw-electric-purple-rgb), 0.1);
  color: #ddd6f0;
  font-weight: 600;
  line-height: 1.35;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.agent-card-meta,
.agent-card-tags {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  align-items: center;
}

.agent-card-meta {
  margin-top: 7px;
  font-size: 12px;
}

.agent-card-tags {
  justify-content: flex-end;
}

.runtime-flow {
  flex: 1 1 auto;
  min-height: 0;
  overflow: auto;
  padding-right: 4px;
  position: relative;
}

.runtime-title-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
}

.runtime-toolbar {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  align-items: center;
  margin-bottom: 10px;
}

.runtime-select {
  flex: 1 1 220px;
  min-width: 220px;
}

.runtime-cap-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  margin-top: 0;
}

.runtime-cap {
  .ao-card-3d();
  .ao-card-3d-hover();
  min-height: 74px;
  padding: 10px;

  strong {
    display: block;
    margin-top: 6px;
    color: #ece8f0;
    line-height: 1.35;
  }

  small {
    display: block;
    margin-top: 4px;
    color: var(--el-text-color-secondary);
    line-height: 1.4;
  }
}

.runtime-cap-model {
  grid-column: span 2;
}

.runtime-cap-top,
.runtime-cap-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  align-items: center;
}

.runtime-cap-top {
  justify-content: space-between;

  span {
    color: var(--el-text-color-secondary);
    font-size: 12px;
  }
}

.runtime-cap-actions {
  justify-content: flex-end;
  margin-top: 8px;
}

.model-pool-picker {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  align-items: center;
}

.model-pool-picker {
  margin-top: 10px;
}

.model-pool-select {
  flex: 1 1 140px;
  min-width: 140px;
}

.model-param-actions {
  flex: 1 0 100%;
}

.edit-form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 14px;
  padding-right: 6px;
}

.option-form-grid {
  align-items: flex-start;
}

.form-full {
  width: 100%;
}

@media (max-width: 1180px) {
  .orchestration-page {
    height: auto;
    overflow: visible;
  }

  .orchestration-grid {
    grid-template-columns: 1fr;
  }

  .orchestration-grid,
  .agent-card-list,
  .runtime-flow {
    overflow: visible;
  }
}

@media (max-width: 760px) {
  .orchestration-header,
  .panel-title,
  .agent-card-top {
    flex-direction: column;
  }

  .camp-switch,
  .primary-health-row,
  .agent-card-list,
  .runtime-cap-grid,
  .edit-form-grid {
    grid-template-columns: 1fr;
  }

  .runtime-cap-model {
    grid-column: auto;
  }
}
</style>
