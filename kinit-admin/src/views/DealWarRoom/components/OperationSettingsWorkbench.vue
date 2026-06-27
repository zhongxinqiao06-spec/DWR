<script setup lang="ts">
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import type { EChartsOption } from 'echarts'
import {
  ElDialog,
  ElEmpty,
  ElForm,
  ElFormItem,
  ElInput,
  ElInputNumber,
  ElOption,
  ElProgress,
  ElSelect,
  ElSlider,
  ElSwitch,
  ElTable,
  ElTableColumn,
  ElTabPane,
  ElTabs,
  ElTag,
  ElMessage
} from 'element-plus'
import { ContentWrap } from '@/components/ContentWrap'
import { BaseButton } from '@/components/Button'
import { Echart } from '@/components/Echart'
import { dealBuyerConfigApi } from '@/api/deal/buyerConfig'
import { dealVendorConfigApi } from '@/api/deal/vendorConfig'

defineOptions({ name: 'OperationSettingsWorkbench' })

type Camp = 'vendor' | 'buyer'
type FieldType =
  | 'text'
  | 'textarea'
  | 'number'
  | 'switch'
  | 'select'
  | 'tag-list'
  | 'key-value-list'
  | 'object-list'
  | 'condition-builder'
  | 'weighted-metrics'

interface FieldConfig {
  field: string
  label: string
  type?: FieldType
  options?: Array<{ label: string; value: any }>
  objectFields?: FieldConfig[]
  metrics?: Array<{ field: string; label: string }>
}

interface ColumnConfig {
  field: string
  label: string
  width?: number | string
}

interface ResourceConfig {
  resource: string
  contextKey: string
  title: string
  accent: string
  nameField: string
  columns: ColumnConfig[]
  fields: FieldConfig[]
  defaults: Record<string, any>
}

const props = defineProps<{ camp: Camp }>()

const statusFields: FieldConfig[] = [
  { field: 'status', label: '状态', type: 'switch' },
  { field: 'sort', label: '排序', type: 'number' }
]

const enabledStatusFields: FieldConfig[] = [
  { field: 'enabled', label: '启用', type: 'switch' },
  ...statusFields
]

const severityOptions = [
  { label: '硬红线', value: 'hard' },
  { label: '软红线', value: 'soft' },
  { label: '提醒', value: 'notice' }
]

const riskOptions = [
  { label: '低', value: 'low' },
  { label: '中', value: 'medium' },
  { label: '高', value: 'high' },
  { label: '关键', value: 'critical' }
]

const conditionOperators = [
  { label: '=', value: '=' },
  { label: '>', value: '>' },
  { label: '<', value: '<' },
  { label: '包含', value: 'contains' },
  { label: '等于空', value: 'is_empty' },
  { label: '自定义', value: 'custom' }
]

const vendorResources: ResourceConfig[] = [
  {
    resource: 'technical-capabilities',
    contextKey: 'technical_capabilities',
    title: '技术能力',
    accent: '#2563eb',
    nameField: 'capability_name',
    columns: [
      { field: 'capability_name', label: '能力名称', width: 220 },
      { field: 'level', label: '等级', width: 120 },
      { field: 'risk_notes', label: '风险提示' }
    ],
    defaults: { level: 'strong', status: 1, sort: 0 },
    fields: [
      { field: 'capability_name', label: '能力名称' },
      { field: 'level', label: '能力等级', type: 'select', options: [
        { label: '强', value: 'strong' },
        { label: '中', value: 'medium' },
        { label: '弱', value: 'weak' }
      ] },
      { field: 'tech_stack_json', label: '技术栈', type: 'tag-list' },
      { field: 'supported_scope_json', label: '可承接范围', type: 'tag-list' },
      { field: 'unsupported_scope_json', label: '不可承接范围', type: 'tag-list' },
      { field: 'risk_notes', label: '风险提示', type: 'textarea' },
      ...statusFields
    ]
  },
  {
    resource: 'delivery-capabilities',
    contextKey: 'delivery_capabilities',
    title: '交付能力',
    accent: '#059669',
    nameField: 'team_type',
    columns: [
      { field: 'team_type', label: '团队类型', width: 180 },
      { field: 'available_people', label: '可用人数', width: 100 },
      { field: 'standard_cycle_days', label: '标准周期', width: 110 },
      { field: 'capacity_status', label: '产能状态', width: 140 }
    ],
    defaults: { available_people: 0, parallel_project_limit: 1, status: 1, sort: 0 },
    fields: [
      { field: 'team_type', label: '团队类型' },
      { field: 'available_people', label: '可用人数', type: 'number' },
      { field: 'parallel_project_limit', label: '并发项目上限', type: 'number' },
      { field: 'standard_cycle_days', label: '标准周期', type: 'number' },
      { field: 'capacity_status', label: '产能状态' },
      { field: 'acceptance_support_json', label: '验收支持', type: 'key-value-list' },
      ...statusFields
    ]
  },
  {
    resource: 'cost-pricing-models',
    contextKey: 'cost_pricing_models',
    title: '成本报价',
    accent: '#0f766e',
    nameField: 'model_name',
    columns: [
      { field: 'model_name', label: '模型名称', width: 220 },
      { field: 'person_day_cost', label: '人天成本', width: 120 },
      { field: 'risk_factor', label: '风险系数', width: 110 },
      { field: 'min_margin_rate', label: '毛利底线', width: 110 }
    ],
    defaults: { risk_factor: 1.1, min_margin_rate: 0.25, enabled: 1, status: 1, sort: 0 },
    fields: [
      { field: 'model_name', label: '模型名称' },
      { field: 'cost_items_json', label: '成本项', type: 'key-value-list' },
      { field: 'person_day_cost', label: '人天成本', type: 'number' },
      { field: 'risk_factor', label: '风险系数', type: 'number' },
      { field: 'min_margin_rate', label: '最低毛利率', type: 'number' },
      { field: 'quote_formula_json', label: '报价公式', type: 'key-value-list' },
      ...enabledStatusFields
    ]
  },
  {
    resource: 'legal-redlines',
    contextKey: 'legal_redlines',
    title: '法务红线',
    accent: '#dc2626',
    nameField: 'redline_name',
    columns: [
      { field: 'redline_name', label: '红线名称', width: 220 },
      { field: 'redline_type', label: '类型', width: 120 },
      { field: 'severity', label: '级别', width: 100 },
      { field: 'must_escalate', label: '升级', width: 90 }
    ],
    defaults: { severity: 'hard', must_escalate: 1, status: 1, sort: 0 },
    fields: [
      { field: 'redline_name', label: '红线名称' },
      { field: 'redline_type', label: '红线类型' },
      { field: 'severity', label: '严重程度', type: 'select', options: severityOptions },
      { field: 'trigger_condition_json', label: '触发条件', type: 'condition-builder' },
      { field: 'exchange_condition_json', label: '交换条件', type: 'condition-builder' },
      { field: 'must_escalate', label: '必须升级', type: 'switch' },
      ...statusFields
    ]
  },
  {
    resource: 'sales-concessions',
    contextKey: 'sales_concessions',
    title: '销售让步',
    accent: '#ea580c',
    nameField: 'strategy_name',
    columns: [
      { field: 'strategy_name', label: '策略名称', width: 220 },
      { field: 'scenario', label: '场景', width: 170 },
      { field: 'concession_type', label: '类型', width: 120 },
      { field: 'approval_level', label: '审批层级', width: 130 }
    ],
    defaults: { status: 1, sort: 0 },
    fields: [
      { field: 'strategy_name', label: '策略名称' },
      { field: 'scenario', label: '适用场景' },
      { field: 'concession_type', label: '让步类型' },
      { field: 'max_concession_value', label: '最大让步', type: 'number' },
      { field: 'required_exchange_json', label: '交换条件', type: 'condition-builder' },
      { field: 'approval_level', label: '审批层级' },
      ...statusFields
    ]
  },
  {
    resource: 'executive-preferences',
    contextKey: 'executive_preferences',
    title: '决策偏好',
    accent: '#7c3aed',
    nameField: 'preference_name',
    columns: [
      { field: 'preference_name', label: '偏好名称', width: 220 },
      { field: 'profit_weight', label: '利润', width: 90 },
      { field: 'strategic_customer_weight', label: '战略客户', width: 100 },
      { field: 'delivery_risk_weight', label: '交付风险', width: 100 }
    ],
    defaults: { profit_weight: 0.3, strategic_customer_weight: 0.2, cashflow_weight: 0.2, delivery_risk_weight: 0.2, brand_weight: 0.1, status: 1, sort: 0 },
    fields: [
      { field: 'preference_name', label: '偏好名称' },
      {
        field: '__weights',
        label: '决策权重',
        type: 'weighted-metrics',
        metrics: [
          { field: 'profit_weight', label: '利润' },
          { field: 'strategic_customer_weight', label: '战略客户' },
          { field: 'cashflow_weight', label: '现金流' },
          { field: 'delivery_risk_weight', label: '交付风险' },
          { field: 'brand_weight', label: '品牌影响' }
        ]
      },
      { field: 'decision_rule_json', label: '决策规则', type: 'condition-builder' },
      ...statusFields
    ]
  }
]

const buyerResources: ResourceConfig[] = [
  {
    resource: 'price-pressure-strategies',
    contextKey: 'price_pressure_strategies',
    title: '压价策略',
    accent: '#dc2626',
    nameField: 'strategy_name',
    columns: [
      { field: 'strategy_name', label: '策略名称', width: 220 },
      { field: 'target_discount_rate', label: '目标降幅', width: 110 },
      { field: 'pressure_script', label: '施压话术' }
    ],
    defaults: { target_discount_rate: 0.1, status: 1, sort: 0 },
    fields: [
      { field: 'strategy_name', label: '策略名称' },
      { field: 'target_discount_rate', label: '目标降幅', type: 'number' },
      { field: 'pressure_script', label: '施压话术', type: 'textarea' },
      { field: 'objection_points_json', label: '异议点', type: 'tag-list' },
      { field: 'vendor_counter_hint', label: '乙方反制提示', type: 'textarea' },
      ...statusFields
    ]
  },
  {
    resource: 'schedule-pressure-strategies',
    contextKey: 'schedule_pressure_strategies',
    title: '压周期策略',
    accent: '#ea580c',
    nameField: 'strategy_name',
    columns: [
      { field: 'strategy_name', label: '策略名称', width: 220 },
      { field: 'target_days', label: '目标天数', width: 100 },
      { field: 'risk_hint', label: '风险提示' }
    ],
    defaults: { target_days: 60, status: 1, sort: 0 },
    fields: [
      { field: 'strategy_name', label: '策略名称' },
      { field: 'target_days', label: '目标天数', type: 'number' },
      { field: 'compression_method_json', label: '压缩手段', type: 'tag-list' },
      { field: 'risk_hint', label: '风险提示', type: 'textarea' },
      { field: 'counter_condition_json', label: '反制条件', type: 'condition-builder' },
      ...statusFields
    ]
  },
  {
    resource: 'scope-expansion-strategies',
    contextKey: 'scope_expansion_strategies',
    title: '扩范围策略',
    accent: '#7c3aed',
    nameField: 'strategy_name',
    columns: [
      { field: 'strategy_name', label: '策略名称', width: 220 },
      { field: 'hidden_requirement_pattern', label: '隐藏需求' },
      { field: 'boundary_conflict_hint', label: '边界冲突' }
    ],
    defaults: { status: 1, sort: 0 },
    fields: [
      { field: 'strategy_name', label: '策略名称' },
      { field: 'scope_items_json', label: '范围项', type: 'tag-list' },
      { field: 'hidden_requirement_pattern', label: '隐藏需求模式', type: 'textarea' },
      { field: 'boundary_conflict_hint', label: '边界冲突提示', type: 'textarea' },
      { field: 'counter_condition_json', label: '反制条件', type: 'condition-builder' },
      ...statusFields
    ]
  },
  {
    resource: 'acceptance-pressure-strategies',
    contextKey: 'acceptance_pressure_strategies',
    title: '验收施压',
    accent: '#0891b2',
    nameField: 'strategy_name',
    columns: [
      { field: 'strategy_name', label: '策略名称', width: 220 },
      { field: 'acceptance_risk_type', label: '验收风险', width: 150 },
      { field: 'pressure_script', label: '施压话术' }
    ],
    defaults: { acceptance_risk_type: 'overall_acceptance', status: 1, sort: 0 },
    fields: [
      { field: 'strategy_name', label: '策略名称' },
      { field: 'acceptance_risk_type', label: '验收风险类型' },
      { field: 'pressure_script', label: '施压话术', type: 'textarea' },
      { field: 'risk_hint', label: '风险提示', type: 'textarea' },
      { field: 'counter_condition_json', label: '反制条件', type: 'condition-builder' },
      ...statusFields
    ]
  },
  {
    resource: 'payment-pressure-strategies',
    contextKey: 'payment_pressure_strategies',
    title: '付款施压',
    accent: '#0f766e',
    nameField: 'strategy_name',
    columns: [
      { field: 'strategy_name', label: '策略名称', width: 220 },
      { field: 'payment_term_type', label: '付款类型', width: 150 },
      { field: 'target_days', label: '账期', width: 90 },
      { field: 'tail_payment_rate', label: '尾款', width: 90 }
    ],
    defaults: { target_days: 90, tail_payment_rate: 0.3, status: 1, sort: 0 },
    fields: [
      { field: 'strategy_name', label: '策略名称' },
      { field: 'payment_term_type', label: '付款条件类型' },
      { field: 'target_days', label: '目标账期', type: 'number' },
      { field: 'tail_payment_rate', label: '尾款比例', type: 'number' },
      { field: 'cashflow_risk_hint', label: '现金流风险提示', type: 'textarea' },
      { field: 'counter_condition_json', label: '反制条件', type: 'condition-builder' },
      ...statusFields
    ]
  },
  {
    resource: 'challenge-scripts',
    contextKey: 'challenge_scripts',
    title: '质疑话术',
    accent: '#475569',
    nameField: 'challenge_type',
    columns: [
      { field: 'challenge_type', label: '质疑类型', width: 150 },
      { field: 'question_text', label: '质疑话术' },
      { field: 'risk_level', label: '风险', width: 90 }
    ],
    defaults: { risk_level: 'medium', status: 1, sort: 0 },
    fields: [
      { field: 'challenge_type', label: '质疑类型' },
      { field: 'question_text', label: '质疑话术', type: 'textarea' },
      { field: 'buyer_intent', label: '甲方意图' },
      { field: 'vendor_reply_hint', label: '乙方回复建议', type: 'textarea' },
      { field: 'risk_level', label: '风险等级', type: 'select', options: riskOptions },
      { field: 'tags_json', label: '标签', type: 'tag-list' },
      ...statusFields
    ]
  }
]

const pageMeta = computed(() =>
  props.camp === 'vendor'
    ? {
        module: '乙方作战配置',
        title: '乙方作战参数',
        subtitle: '技术、交付、报价、法务、销售和决策偏好集中配置',
        resources: vendorResources,
        api: dealVendorConfigApi,
        accent: '#2563eb'
      }
    : {
        module: '甲方对抗配置',
        title: '甲方施压策略',
        subtitle: '压价、周期、范围、验收、付款和质疑话术集中配置',
        resources: buyerResources,
        api: dealBuyerConfigApi,
        accent: '#dc2626'
      }
)

const loading = ref(false)
const saveLoading = ref(false)
const activeResource = ref(pageMeta.value.resources[0].resource)
const dialogVisible = ref(false)
const dialogTitle = ref('')
const editResource = ref('')
const runtimeContext = ref<any>({})
const resourceRows = reactive<Record<string, any[]>>({})
const editForm = reactive<Record<string, any>>({})

const activeConfig = computed(
  () => pageMeta.value.resources.find((item) => item.resource === activeResource.value) || pageMeta.value.resources[0]
)
const activeRows = computed(() => resourceRows[activeConfig.value.resource] || [])
const completenessItems = computed(() => runtimeContext.value?.completeness?.items || [])
const completenessScore = computed(() => runtimeContext.value?.completeness?.score || 0)
const previewRules = computed(() => runtimeContext.value?.applied_rules_preview || [])

const radarOptions = computed<EChartsOption>(() => {
  const metrics = runtimeContext.value?.radar_metrics || []
  const indicators = metrics.map((item) => ({ name: item.label, max: 100 }))
  return {
    color: [pageMeta.value.accent],
    tooltip: {},
    radar: {
      radius: '68%',
      indicator: indicators,
      splitNumber: 4,
      axisName: { color: '#64748b', fontSize: 12 }
    },
    series: [
      {
        type: 'radar',
        areaStyle: { opacity: 0.18 },
        lineStyle: { width: 2 },
        data: [{ value: metrics.map((item) => item.value), name: pageMeta.value.title }]
      }
    ]
  }
})

const resetForm = () => Object.keys(editForm).forEach((key) => delete editForm[key])

const loadData = async () => {
  loading.value = true
  try {
    const [contextRes, ...listResults] = await Promise.all([
      pageMeta.value.api.runtimeContext(),
      ...pageMeta.value.resources.map((resource) =>
        pageMeta.value.api.list(resource.resource, { page: 1, limit: 300, v_order_field: 'sort' })
      )
    ])
    runtimeContext.value = contextRes.data || {}
    pageMeta.value.resources.forEach((resource, index) => {
      resourceRows[resource.resource] = listResults[index]?.data || []
    })
  } finally {
    loading.value = false
  }
}

const displayValue = (row: any, column: ColumnConfig) => {
  const value = row[column.field]
  if (value === null || value === undefined || value === '') return '-'
  if (typeof value === 'object') {
    if (Array.isArray(value)) return value.join('、') || '-'
    return Object.entries(value)
      .slice(0, 3)
      .map(([key, val]) => `${key}:${formatScalar(val)}`)
      .join('；')
  }
  if (column.field.includes('rate') || column.field.includes('weight')) {
    const numeric = Number(value)
    return Number.isFinite(numeric) && numeric <= 1 ? `${Math.round(numeric * 100)}%` : value
  }
  return value
}

const formatScalar = (value: any) => {
  if (value === null || value === undefined) return ''
  if (typeof value === 'object') return JSON.stringify(value)
  return String(value)
}

const parseScalar = (value: any) => {
  if (value === '' || value === undefined) return null
  if (typeof value !== 'string') return value
  const trimmed = value.trim()
  if (trimmed === '') return null
  if (trimmed.includes('、') || trimmed.includes(',')) {
    return trimmed
      .split(/[、,]/)
      .map((item) => item.trim())
      .filter(Boolean)
  }
  if (trimmed === 'true') return true
  if (trimmed === 'false') return false
  const numeric = Number(trimmed)
  return Number.isFinite(numeric) && String(numeric) === trimmed ? numeric : trimmed
}

const toList = (value: any): string[] => {
  if (!value) return []
  if (Array.isArray(value)) return value.map((item) => String(item))
  if (typeof value === 'object') return Object.values(value).map((item) => formatScalar(item))
  return String(value)
    .split(/[、,]/)
    .map((item) => item.trim())
    .filter(Boolean)
}

const toKeyValueRows = (value: any) => {
  if (!value) return [{ key: '', value: '' }]
  if (Array.isArray(value)) {
    return value.map((item, index) => ({ key: String(index + 1), value: formatScalar(item) }))
  }
  if (typeof value === 'object') {
    return Object.entries(value).map(([key, val]) => ({ key, value: formatScalar(val) }))
  }
  return [{ key: 'value', value: String(value) }]
}

const toConditionRows = (value: any) => {
  if (!value || typeof value !== 'object') return [{ key: '', operator: '=', value: '' }]
  return Object.entries(value).flatMap(([key, val]) => {
    if (val && typeof val === 'object' && !Array.isArray(val)) {
      const inner = Object.entries(val)
      if (inner.length === 1) {
        return inner.map(([operator, conditionValue]) => ({ key, operator, value: formatScalar(conditionValue) }))
      }
    }
    return [{ key, operator: '=', value: formatScalar(val) }]
  })
}

const fromKeyValueRows = (rows: Array<{ key: string; value: any }>) =>
  rows.reduce<Record<string, any>>((result, row) => {
    if (!row.key) return result
    result[row.key] = parseScalar(row.value)
    return result
  }, {})

const fromConditionRows = (rows: Array<{ key: string; operator: string; value: any }>) =>
  rows.reduce<Record<string, any>>((result, row) => {
    if (!row.key) return result
    const parsed = parseScalar(row.value)
    if (row.operator && row.operator !== '=') {
      result[row.key] = { [row.operator]: parsed }
    } else {
      result[row.key] = parsed
    }
    return result
  }, {})

const openEditor = (row?: any) => {
  const config = activeConfig.value
  editResource.value = config.resource
  resetForm()
  editForm.id = row?.id
  config.fields.forEach((field) => {
    if (field.type === 'weighted-metrics') {
      field.metrics?.forEach((metric) => {
        editForm[metric.field] = row?.[metric.field] ?? config.defaults[metric.field] ?? 0
      })
      return
    }
    const value = row?.[field.field] ?? config.defaults[field.field]
    if (field.type === 'tag-list') {
      editForm[field.field] = toList(value)
    } else if (field.type === 'key-value-list') {
      editForm[field.field] = toKeyValueRows(value)
    } else if (field.type === 'condition-builder') {
      editForm[field.field] = toConditionRows(value)
    } else if (field.type === 'switch') {
      editForm[field.field] = value ?? 1
    } else {
      editForm[field.field] = value ?? (field.type === 'number' ? undefined : '')
    }
  })
  dialogTitle.value = `${row ? '编辑' : '新增'}${config.title}`
  dialogVisible.value = true
}

const payloadForSave = () => {
  const config = pageMeta.value.resources.find((item) => item.resource === editResource.value)
  if (!config) return {}
  const payload: Record<string, any> = { id: editForm.id }
  config.fields.forEach((field) => {
    if (field.type === 'weighted-metrics') {
      field.metrics?.forEach((metric) => {
        payload[metric.field] = editForm[metric.field]
      })
      return
    }
    if (field.type === 'tag-list') {
      payload[field.field] = (editForm[field.field] || []).filter(Boolean)
    } else if (field.type === 'key-value-list') {
      payload[field.field] = fromKeyValueRows(editForm[field.field] || [])
    } else if (field.type === 'condition-builder') {
      payload[field.field] = fromConditionRows(editForm[field.field] || [])
    } else {
      payload[field.field] = editForm[field.field]
    }
  })
  return payload
}

const saveEditor = async () => {
  const payload = payloadForSave()
  saveLoading.value = true
  try {
    if (payload.id) {
      await pageMeta.value.api.update(editResource.value, payload)
    } else {
      await pageMeta.value.api.create(editResource.value, payload)
    }
    ElMessage.success('保存成功')
    dialogVisible.value = false
    await loadData()
  } finally {
    saveLoading.value = false
  }
}

const addTag = (field: FieldConfig) => {
  editForm[field.field] = editForm[field.field] || []
  editForm[field.field].push('')
}

const removeArrayItem = (field: FieldConfig, index: number) => {
  editForm[field.field].splice(index, 1)
}

const addKeyValueRow = (field: FieldConfig) => {
  editForm[field.field] = editForm[field.field] || []
  editForm[field.field].push({ key: '', value: '' })
}

const addConditionRow = (field: FieldConfig) => {
  editForm[field.field] = editForm[field.field] || []
  editForm[field.field].push({ key: '', operator: '=', value: '' })
}

watch(
  () => props.camp,
  async () => {
    activeResource.value = pageMeta.value.resources[0].resource
    await nextTick()
    loadData()
  }
)

onMounted(loadData)
</script>

<template>
  <ContentWrap>
    <div class="operation-page" v-loading="loading">
      <header class="operation-header">
        <div>
          <div class="deal-page-kicker">{{ pageMeta.module }}</div>
          <h2>{{ pageMeta.title }}</h2>
          <p>{{ pageMeta.subtitle }}</p>
        </div>
        <div class="operation-actions">
          <BaseButton type="primary" @click="openEditor()">新增当前配置</BaseButton>
          <BaseButton @click="loadData">刷新</BaseButton>
        </div>
      </header>

      <section class="overview-grid">
        <div class="radar-panel">
          <div class="panel-title">
            <strong>采纳强度</strong>
            <ElTag :type="completenessScore >= 80 ? 'success' : 'warning'">
              {{ completenessScore }}%
            </ElTag>
          </div>
          <Echart :options="radarOptions" height="260px" />
        </div>

        <div class="progress-panel">
          <div class="panel-title">
            <strong>配置完整度</strong>
            <ElProgress :percentage="completenessScore" :stroke-width="10" />
          </div>
          <div class="completion-list">
            <div v-for="item in completenessItems" :key="item.label" class="completion-row">
              <span>{{ item.label }}</span>
              <ElProgress :percentage="item.score" :show-text="false" />
              <strong>{{ item.count }}/{{ item.expected }}</strong>
            </div>
          </div>
        </div>

        <div class="preview-panel">
          <div class="panel-title">
            <strong>运行时采纳预览</strong>
            <ElTag>{{ previewRules.length }}</ElTag>
          </div>
          <div v-if="previewRules.length" class="preview-list">
            <p v-for="rule in previewRules" :key="rule">{{ rule }}</p>
          </div>
          <ElEmpty v-else description="暂无可采纳规则" />
        </div>
      </section>

      <ElTabs v-model="activeResource" class="resource-tabs">
        <ElTabPane
          v-for="resource in pageMeta.resources"
          :key="resource.resource"
          :label="resource.title"
          :name="resource.resource"
        />
      </ElTabs>

      <section class="resource-section">
        <div class="section-toolbar">
          <div>
            <strong>{{ activeConfig.title }}</strong>
            <span>{{ activeRows.length }} 条</span>
          </div>
          <BaseButton type="primary" @click="openEditor()">新增</BaseButton>
        </div>

        <ElTable :data="activeRows" border stripe class="settings-table">
          <ElTableColumn
            v-for="column in activeConfig.columns"
            :key="column.field"
            :prop="column.field"
            :label="column.label"
            :width="column.width"
            show-overflow-tooltip
          >
            <template #default="{ row }">
              <span>{{ displayValue(row, column) }}</span>
            </template>
          </ElTableColumn>
          <ElTableColumn label="状态" width="96">
            <template #default="{ row }">
              <ElTag :type="row.status === 1 && (row.enabled === undefined || row.enabled === 1) ? 'success' : 'info'">
                {{ row.status === 1 && (row.enabled === undefined || row.enabled === 1) ? '启用' : '停用' }}
              </ElTag>
            </template>
          </ElTableColumn>
          <ElTableColumn label="操作" fixed="right" width="100">
            <template #default="{ row }">
              <BaseButton link type="primary" @click="openEditor(row)">编辑</BaseButton>
            </template>
          </ElTableColumn>
        </ElTable>
      </section>
    </div>
  </ContentWrap>

  <ElDialog v-model="dialogVisible" :title="dialogTitle" width="880px" destroy-on-close>
    <ElForm label-position="top" class="settings-form">
      <ElFormItem
        v-for="field in pageMeta.resources.find((item) => item.resource === editResource)?.fields || []"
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
          clearable
          filterable
          allow-create
          class="form-full"
        >
          <ElOption
            v-for="option in field.options || []"
            :key="String(option.value)"
            :label="option.label"
            :value="option.value"
          />
        </ElSelect>
        <ElInput
          v-else-if="field.type === 'textarea'"
          v-model="editForm[field.field]"
          type="textarea"
          :rows="4"
          resize="vertical"
        />
        <div v-else-if="field.type === 'tag-list'" class="structured-list">
          <div v-for="(_, index) in editForm[field.field]" :key="index" class="structured-row">
            <ElInput v-model="editForm[field.field][index]" clearable />
            <BaseButton type="danger" link @click="removeArrayItem(field, index)">删除</BaseButton>
          </div>
          <BaseButton @click="addTag(field)">添加</BaseButton>
        </div>
        <div v-else-if="field.type === 'key-value-list'" class="structured-list">
          <div v-for="(row, index) in editForm[field.field]" :key="index" class="structured-row two-col">
            <ElInput v-model="row.key" placeholder="名称" clearable />
            <ElInput v-model="row.value" placeholder="值" clearable />
            <BaseButton type="danger" link @click="removeArrayItem(field, index)">删除</BaseButton>
          </div>
          <BaseButton @click="addKeyValueRow(field)">添加</BaseButton>
        </div>
        <div v-else-if="field.type === 'condition-builder'" class="structured-list">
          <div v-for="(row, index) in editForm[field.field]" :key="index" class="structured-row condition-row">
            <ElInput v-model="row.key" placeholder="字段/条件" clearable />
            <ElSelect v-model="row.operator" class="operator-select">
              <ElOption
                v-for="option in conditionOperators"
                :key="option.value"
                :label="option.label"
                :value="option.value"
              />
            </ElSelect>
            <ElInput v-model="row.value" placeholder="值" clearable />
            <BaseButton type="danger" link @click="removeArrayItem(field, index)">删除</BaseButton>
          </div>
          <BaseButton @click="addConditionRow(field)">添加</BaseButton>
        </div>
        <div v-else-if="field.type === 'weighted-metrics'" class="weight-grid">
          <div v-for="metric in field.metrics || []" :key="metric.field" class="weight-row">
            <span>{{ metric.label }}</span>
            <ElSlider
              v-model="editForm[metric.field]"
              :min="0"
              :max="1"
              :step="0.01"
              :format-tooltip="(value) => `${Math.round(Number(value) * 100)}%`"
            />
            <strong>{{ Math.round(Number(editForm[metric.field] || 0) * 100) }}%</strong>
          </div>
        </div>
        <ElInput v-else v-model="editForm[field.field]" clearable />
      </ElFormItem>
    </ElForm>
    <template #footer>
      <BaseButton @click="dialogVisible = false">取消</BaseButton>
      <BaseButton type="primary" :loading="saveLoading" @click="saveEditor">保存</BaseButton>
    </template>
  </ElDialog>
</template>

<style scoped lang="less">
.operation-page {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.operation-header,
.operation-actions,
.panel-title,
.section-toolbar {
  display: flex;
  gap: 12px;
  align-items: center;
  justify-content: space-between;
}

.operation-header {
  align-items: flex-start;

  h2 {
    margin: 2px 0 6px;
    font-size: 22px;
    font-weight: 700;
  }

  p {
    margin: 0;
    color: var(--el-text-color-secondary);
  }
}

.deal-page-kicker {
  color: var(--el-color-primary);
  font-size: 13px;
  font-weight: 600;
}

.operation-actions {
  flex-wrap: wrap;
  justify-content: flex-end;
}

.overview-grid {
  display: grid;
  grid-template-columns: 330px minmax(280px, 1fr) minmax(300px, 1fr);
  gap: 12px;
}

.radar-panel,
.progress-panel,
.preview-panel,
.resource-section {
  min-width: 0;
  padding: 12px;
  border: 1px solid var(--el-border-color);
  border-radius: 8px;
  background: var(--el-bg-color);
}

.panel-title {
  margin-bottom: 10px;

  strong {
    font-size: 15px;
  }
}

.completion-list,
.preview-list {
  display: grid;
  gap: 9px;
}

.completion-row {
  display: grid;
  grid-template-columns: 92px minmax(0, 1fr) 52px;
  gap: 8px;
  align-items: center;

  span {
    color: var(--el-text-color-secondary);
  }

  strong {
    text-align: right;
  }
}

.preview-list {
  max-height: 230px;
  overflow: auto;
  padding-right: 4px;

  p {
    margin: 0;
    padding: 8px 9px;
    border-radius: 8px;
    background: var(--el-fill-color-lighter);
    line-height: 1.45;
  }
}

.resource-tabs {
  margin-top: 2px;
}

.section-toolbar {
  margin-bottom: 12px;

  strong {
    margin-right: 8px;
    font-size: 16px;
  }

  span {
    color: var(--el-text-color-secondary);
  }
}

.settings-table {
  width: 100%;
}

.settings-form {
  display: grid;
  max-height: 68vh;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 14px;
  overflow: auto;
  padding-right: 6px;
}

.form-full {
  width: 100%;
}

.structured-list {
  display: grid;
  width: 100%;
  gap: 8px;
}

.structured-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 8px;
  align-items: center;
}

.two-col {
  grid-template-columns: minmax(110px, 0.45fr) minmax(0, 1fr) auto;
}

.condition-row {
  grid-template-columns: minmax(120px, 0.45fr) 96px minmax(0, 1fr) auto;
}

.operator-select {
  width: 96px;
}

.weight-grid {
  display: grid;
  width: 100%;
  gap: 10px;
}

.weight-row {
  display: grid;
  grid-template-columns: 88px minmax(0, 1fr) 46px;
  gap: 10px;
  align-items: center;

  span {
    color: var(--el-text-color-secondary);
  }
}

@media (max-width: 1180px) {
  .overview-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .operation-header,
  .operation-actions,
  .panel-title,
  .section-toolbar {
    align-items: stretch;
    flex-direction: column;
  }

  .settings-form,
  .structured-row,
  .two-col,
  .condition-row,
  .weight-row {
    grid-template-columns: 1fr;
  }

  .operator-select {
    width: 100%;
  }
}
</style>
