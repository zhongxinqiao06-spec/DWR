export type DealFieldType =
  | 'text'
  | 'textarea'
  | 'number'
  | 'select'
  | 'switch'
  | 'json'
  | 'tag-list'
  | 'key-value-list'
  | 'object-list'
  | 'weighted-metrics'
  | 'condition-builder'
export type DealApiModule =
  | 'data'
  | 'vendorConfig'
  | 'buyerConfig'
  | 'agentConfig'
  | 'workbench'
  | 'system'

export interface DealOption {
  label: string
  value: any
}

export interface DealFieldConfig {
  field: string
  label: string
  type?: DealFieldType
  width?: number | string
  options?: DealOption[]
  objectFields?: DealFieldConfig[]
  metrics?: Array<{ field: string; label: string }>
  required?: boolean
}

export interface DealPageConfig {
  resource: string
  apiModule: DealApiModule
  title: string
  module: string
  description: string
  keywordPlaceholder?: string
  columns: DealFieldConfig[]
  formFields: DealFieldConfig[]
}

const statusOptions: DealOption[] = [
  { label: '启用', value: 1 },
  { label: '停用', value: 0 }
]

const taskStatusOptions: DealOption[] = [
  { label: '草稿', value: 'draft' },
  { label: '运行中', value: 'running' },
  { label: '已完成', value: 'succeeded' },
  { label: '失败', value: 'failed' }
]

const p = (
  field: string,
  label: string,
  type: DealFieldType = 'text',
  width?: number | string
): DealFieldConfig => ({
  field,
  label,
  type,
  width
})

const j = (field: string, label: string): DealFieldConfig => p(field, label, 'json')
const tags = (field: string, label: string): DealFieldConfig => p(field, label, 'tag-list')
const kv = (field: string, label: string): DealFieldConfig => p(field, label, 'key-value-list')
const objects = (
  field: string,
  label: string,
  objectFields: DealFieldConfig[]
): DealFieldConfig => ({
  field,
  label,
  type: 'object-list',
  objectFields
})
const n = (field: string, label: string): DealFieldConfig => p(field, label, 'number', 120)

const baseColumns = [p('id', 'ID', 'number', 80), p('create_datetime', '创建时间', 'text', 180)]
const statusField: DealFieldConfig = {
  field: 'status',
  label: '状态',
  type: 'select',
  options: statusOptions,
  width: 90
}
const enabledField = { ...statusField, field: 'enabled', label: '启用' }

const dataModule = '数据管理'
const vendorModule = '乙方作战配置'
const buyerModule = '甲方对抗配置'
const agentModule = 'Agent 角色配置'

export const dealPageConfigs: Record<string, DealPageConfig> = {
  materials: {
    resource: 'materials',
    apiModule: 'data',
    title: '项目材料库',
    module: dataModule,
    description: '管理项目需求、招标文件、报价依据和解析状态。',
    keywordPlaceholder: '搜索标题、摘要、来源',
    columns: [
      p('title', '标题', 'text', 220),
      p('material_type', '类型', 'text', 120),
      p('parse_status', '解析状态', 'text', 120),
      p('file_url', '文件地址'),
      ...baseColumns
    ],
    formFields: [
      n('project_id', '项目ID'),
      p('material_type', '材料类型'),
      p('title', '标题'),
      p('source_type', '来源类型'),
      p('source_url', '来源URL'),
      p('bucket', 'Bucket'),
      p('object_name', '对象名'),
      p('file_url', '文件地址'),
      p('summary', '摘要', 'textarea'),
      p('parse_status', '解析状态'),
      p('parsed_text_id', '解析文本ID'),
      j('tags_json', '标签 JSON')
    ]
  },
  'crawler-tasks': {
    resource: 'crawler-tasks',
    apiModule: 'data',
    title: '爬虫数据挖掘',
    module: dataModule,
    description: '配置外部数据源采集任务，后续接真实爬虫执行器。',
    columns: [
      p('task_name', '任务名称', 'text', 220),
      n('source_id', '数据源ID'),
      p('task_status', '任务状态', 'text', 120),
      n('result_count', '结果数'),
      ...baseColumns
    ],
    formFields: [
      n('source_id', '数据源ID'),
      p('task_name', '任务名称'),
      j('keywords_json', '关键词 JSON'),
      p('schedule_type', '调度类型'),
      { ...p('task_status', '任务状态', 'select'), options: taskStatusOptions },
      n('result_count', '结果数')
    ]
  },
  'history-projects': {
    resource: 'history-projects',
    apiModule: 'data',
    title: '历史项目库',
    module: dataModule,
    description: '沉淀过往项目金额、毛利、周期、结果和复盘经验。',
    columns: [
      p('project_name', '项目名称', 'text', 220),
      p('customer_industry', '行业', 'text', 120),
      n('project_amount', '项目金额'),
      n('gross_margin', '毛利'),
      p('result', '结果', 'text', 120),
      ...baseColumns
    ],
    formFields: [
      p('project_name', '项目名称'),
      p('customer_industry', '行业'),
      p('customer_type', '客户类型'),
      n('project_amount', '项目金额'),
      n('quoted_amount', '报价金额'),
      n('final_amount', '最终金额'),
      n('gross_margin', '毛利'),
      n('delivery_days', '交付周期'),
      p('result', '项目结果'),
      j('risk_tags_json', '风险标签 JSON'),
      p('review_summary', '复盘摘要', 'textarea')
    ]
  },
  'vector-collections': {
    resource: 'vector-collections',
    apiModule: 'data',
    title: '向量库管理',
    module: dataModule,
    description: '第一阶段用 RedisKV 元数据代替真实向量库。',
    columns: [
      p('name', '集合名称', 'text', 220),
      p('code', '集合编码', 'text', 160),
      p('storage_backend', '存储', 'text', 120),
      n('doc_count', '文档数'),
      n('chunk_count', '切块数'),
      ...baseColumns
    ],
    formFields: [
      p('name', '集合名称'),
      p('code', '集合编码'),
      p('description', '说明', 'textarea'),
      p('embedding_model', 'Embedding 模型'),
      n('dimension', '维度'),
      p('storage_backend', '存储类型'),
      p('redis_prefix', 'Redis 前缀'),
      n('doc_count', '文档数'),
      n('chunk_count', '切块数')
    ]
  },
  'cleaning-rules': {
    resource: 'cleaning-rules',
    apiModule: 'data',
    title: '数据清洗规则',
    module: dataModule,
    description: '维护字段映射、文本切块、去重和清洗规则版本。',
    columns: [
      p('rule_name', '规则名称', 'text', 220),
      p('rule_type', '类型', 'text', 120),
      p('target_type', '目标类型', 'text', 140),
      p('version', '版本', 'text', 100),
      enabledField,
      ...baseColumns
    ],
    formFields: [
      p('rule_name', '规则名称'),
      p('rule_type', '规则类型'),
      p('target_type', '目标类型'),
      j('config_json', '规则配置 JSON'),
      p('version', '版本'),
      { ...enabledField, type: 'switch' },
      p('description', '说明', 'textarea')
    ]
  },
  'vendor-role-profiles': {
    resource: 'vendor-role-profiles',
    apiModule: 'vendorConfig',
    title: '乙方角色画像',
    module: vendorModule,
    description: '配置技术、交付、财务、法务、销售、总经理等乙方顾问角色。',
    columns: [
      p('role_name', '角色名称', 'text', 180),
      p('role_type', '角色类型', 'text', 140),
      p('responsibility', '职责'),
      enabledField,
      ...baseColumns
    ],
    formFields: [
      p('role_type', '角色类型'),
      p('role_name', '角色名称'),
      p('responsibility', '职责', 'textarea'),
      kv('kpi_json', 'KPI 指标'),
      tags('risk_focus_json', '风险关注'),
      p('speech_style', '话术风格'),
      { ...enabledField, type: 'switch' }
    ]
  },
  'technical-capabilities': {
    resource: 'technical-capabilities',
    apiModule: 'vendorConfig',
    title: '技术能力配置',
    module: vendorModule,
    description: '配置可承接技术栈、不可承接范围和关键技术风险。',
    columns: [
      p('capability_name', '能力名称', 'text', 220),
      p('level', '能力等级', 'text', 120),
      p('risk_notes', '风险提示'),
      ...baseColumns
    ],
    formFields: [
      p('capability_name', '能力名称'),
      j('tech_stack_json', '技术栈 JSON'),
      j('supported_scope_json', '可承接范围 JSON'),
      j('unsupported_scope_json', '不可承接范围 JSON'),
      p('risk_notes', '风险提示', 'textarea'),
      p('level', '能力等级')
    ]
  },
  'delivery-capabilities': {
    resource: 'delivery-capabilities',
    apiModule: 'vendorConfig',
    title: '交付能力配置',
    module: vendorModule,
    description: '维护团队类型、可用人数、标准周期、并发项目和验收支持能力。',
    columns: [
      p('team_type', '团队类型', 'text', 180),
      n('available_people', '可用人数'),
      n('standard_cycle_days', '标准周期'),
      p('capacity_status', '产能状态', 'text', 120),
      ...baseColumns
    ],
    formFields: [
      p('team_type', '团队类型'),
      n('available_people', '可用人数'),
      n('parallel_project_limit', '并发项目上限'),
      n('standard_cycle_days', '标准周期'),
      j('acceptance_support_json', '验收支持 JSON'),
      p('capacity_status', '产能状态')
    ]
  },
  'cost-pricing-models': {
    resource: 'cost-pricing-models',
    apiModule: 'vendorConfig',
    title: '成本报价模型',
    module: vendorModule,
    description: '维护人天成本、风险系数、毛利底线和报价公式。',
    columns: [
      p('model_name', '模型名称', 'text', 220),
      n('person_day_cost', '人天成本'),
      n('risk_factor', '风险系数'),
      n('min_margin_rate', '毛利底线'),
      enabledField,
      ...baseColumns
    ],
    formFields: [
      p('model_name', '模型名称'),
      j('cost_items_json', '成本项 JSON'),
      n('person_day_cost', '人天成本'),
      n('risk_factor', '风险系数'),
      n('min_margin_rate', '毛利底线'),
      j('quote_formula_json', '报价公式 JSON'),
      { ...enabledField, type: 'switch' }
    ]
  },
  'legal-redlines': {
    resource: 'legal-redlines',
    apiModule: 'vendorConfig',
    title: '法务红线配置',
    module: vendorModule,
    description: '维护责任、付款、验收、知识产权等合同红线。',
    columns: [
      p('redline_name', '红线名称', 'text', 220),
      p('redline_type', '类型', 'text', 120),
      p('severity', '级别', 'text', 100),
      n('must_escalate', '升级'),
      ...baseColumns
    ],
    formFields: [
      p('redline_name', '红线名称'),
      p('redline_type', '红线类型'),
      p('severity', '严重程度'),
      j('trigger_condition_json', '触发条件 JSON'),
      j('exchange_condition_json', '交换条件 JSON'),
      n('must_escalate', '是否必须升级')
    ]
  },
  'sales-concessions': {
    resource: 'sales-concessions',
    apiModule: 'vendorConfig',
    title: '销售让步策略',
    module: vendorModule,
    description: '维护降价、范围、周期、付款等让步动作和交换条件。',
    columns: [
      p('strategy_name', '策略名称', 'text', 220),
      p('scenario', '场景', 'text', 160),
      p('concession_type', '让步类型', 'text', 120),
      n('max_concession_value', '最大让步'),
      ...baseColumns
    ],
    formFields: [
      p('strategy_name', '策略名称'),
      p('scenario', '适用场景'),
      p('concession_type', '让步类型'),
      n('max_concession_value', '最大让步'),
      j('required_exchange_json', '交换对价 JSON'),
      p('approval_level', '审批层级')
    ]
  },
  'executive-preferences': {
    resource: 'executive-preferences',
    apiModule: 'vendorConfig',
    title: '总经理决策偏好',
    module: vendorModule,
    description: '配置利润、战略客户、现金流、交付风险、品牌影响的决策权重。',
    columns: [
      p('preference_name', '偏好名称', 'text', 220),
      n('profit_weight', '利润'),
      n('strategic_customer_weight', '战略客户'),
      n('cashflow_weight', '现金流'),
      ...baseColumns
    ],
    formFields: [
      p('preference_name', '偏好名称'),
      n('profit_weight', '利润权重'),
      n('strategic_customer_weight', '战略客户权重'),
      n('cashflow_weight', '现金流权重'),
      n('delivery_risk_weight', '交付风险权重'),
      n('brand_weight', '品牌权重'),
      j('decision_rule_json', '决策规则 JSON')
    ]
  },
  'buyer-profile-templates': {
    resource: 'buyer-profile-templates',
    apiModule: 'buyerConfig',
    title: '甲方画像模板',
    module: buyerModule,
    description: '配置采购风格、预算压力、决策链和常见施压偏好。',
    columns: [
      p('template_name', '模板名称', 'text', 220),
      p('customer_type', '客户类型', 'text', 120),
      p('budget_pressure', '预算压力', 'text', 120),
      p('procurement_style', '采购风格'),
      ...baseColumns
    ],
    formFields: [
      p('template_name', '模板名称'),
      p('customer_type', '客户类型'),
      p('budget_pressure', '预算压力'),
      p('procurement_style', '采购风格'),
      objects('decision_chain_json', '决策链', [
        p('role', '决策角色'),
        p('influence', '影响权重'),
        p('concern', '关注点')
      ]),
      tags('pressure_preferences_json', '施压偏好')
    ]
  },
  'price-pressure-strategies': {
    resource: 'price-pressure-strategies',
    apiModule: 'buyerConfig',
    title: '压价策略配置',
    module: buyerModule,
    description: '配置甲方压价目标、话术、异议点和乙方反制提示。',
    columns: [
      p('strategy_name', '策略名称', 'text', 220),
      n('target_discount_rate', '目标降幅'),
      p('pressure_script', '施压话术'),
      ...baseColumns
    ],
    formFields: [
      p('strategy_name', '策略名称'),
      n('target_discount_rate', '目标降幅'),
      p('pressure_script', '施压话术', 'textarea'),
      j('objection_points_json', '异议点 JSON'),
      p('vendor_counter_hint', '乙方反制提示', 'textarea')
    ]
  },
  'schedule-pressure-strategies': {
    resource: 'schedule-pressure-strategies',
    apiModule: 'buyerConfig',
    title: '压周期策略配置',
    module: buyerModule,
    description: '配置上线时间倒逼、压缩手段和交付风险提示。',
    columns: [
      p('strategy_name', '策略名称', 'text', 220),
      n('target_days', '目标天数'),
      p('risk_hint', '风险提示'),
      ...baseColumns
    ],
    formFields: [
      p('strategy_name', '策略名称'),
      n('target_days', '目标天数'),
      j('compression_method_json', '压缩手段 JSON'),
      p('risk_hint', '风险提示', 'textarea'),
      j('counter_condition_json', '反制条件 JSON')
    ]
  },
  'scope-expansion-strategies': {
    resource: 'scope-expansion-strategies',
    apiModule: 'buyerConfig',
    title: '扩范围策略配置',
    module: buyerModule,
    description: '配置甲方新增需求、隐藏范围和边界冲突提示。',
    columns: [
      p('strategy_name', '策略名称', 'text', 220),
      p('hidden_requirement_pattern', '隐藏需求'),
      p('boundary_conflict_hint', '边界冲突'),
      ...baseColumns
    ],
    formFields: [
      p('strategy_name', '策略名称'),
      j('scope_items_json', '范围项 JSON'),
      p('hidden_requirement_pattern', '隐藏需求模式', 'textarea'),
      p('boundary_conflict_hint', '边界冲突提示', 'textarea'),
      j('counter_condition_json', '反制条件 JSON')
    ]
  },
  'acceptance-pressure-strategies': {
    resource: 'acceptance-pressure-strategies',
    apiModule: 'buyerConfig',
    title: '验收施压策略',
    module: buyerModule,
    description: '配置验收标准模糊、拖延验收、整体验收等施压方式。',
    columns: [
      p('strategy_name', '策略名称', 'text', 220),
      p('acceptance_risk_type', '验收风险', 'text', 140),
      p('pressure_script', '施压话术'),
      ...baseColumns
    ],
    formFields: [
      p('strategy_name', '策略名称'),
      p('acceptance_risk_type', '验收风险类型'),
      p('pressure_script', '施压话术', 'textarea'),
      p('risk_hint', '风险提示', 'textarea'),
      j('counter_condition_json', '反制条件 JSON')
    ]
  },
  'payment-pressure-strategies': {
    resource: 'payment-pressure-strategies',
    apiModule: 'buyerConfig',
    title: '付款施压策略',
    module: buyerModule,
    description: '配置账期、尾款比例和付款条件施压。',
    columns: [
      p('strategy_name', '策略名称', 'text', 220),
      p('payment_term_type', '付款类型', 'text', 140),
      n('target_days', '目标账期'),
      n('tail_payment_rate', '尾款比例'),
      ...baseColumns
    ],
    formFields: [
      p('strategy_name', '策略名称'),
      p('payment_term_type', '付款类型'),
      n('target_days', '目标账期'),
      n('tail_payment_rate', '尾款比例'),
      p('cashflow_risk_hint', '现金流风险提示', 'textarea'),
      j('counter_condition_json', '反制条件 JSON')
    ]
  },
  'challenge-scripts': {
    resource: 'challenge-scripts',
    apiModule: 'buyerConfig',
    title: '质疑话术库',
    module: buyerModule,
    description: '沉淀报价、团队、案例、技术路线等甲方质疑模板。',
    columns: [
      p('challenge_type', '质疑类型', 'text', 140),
      p('question_text', '质疑话术'),
      p('risk_level', '风险等级', 'text', 100),
      ...baseColumns
    ],
    formFields: [
      p('challenge_type', '质疑类型'),
      p('question_text', '质疑话术', 'textarea'),
      p('buyer_intent', '甲方意图'),
      p('vendor_reply_hint', '乙方回应提示', 'textarea'),
      p('risk_level', '风险等级'),
      j('tags_json', '标签 JSON')
    ]
  },
  'vendor-advisor-agents': {
    resource: 'vendor-advisor-agents',
    apiModule: 'agentConfig',
    title: '乙方顾问 Agent',
    module: agentModule,
    description: '绑定乙方角色、Prompt、模型参数和输出 Schema。',
    columns: [
      p('agent_name', 'Agent 名称', 'text', 220),
      p('advisor_type', '顾问类型', 'text', 140),
      n('is_primary', '主Agent'),
      n('prompt_template_id', 'Prompt'),
      n('model_param_id', '模型'),
      n('runtime_profile_id', '运行配置档案'),
      enabledField,
      ...baseColumns
    ],
    formFields: [
      p('agent_name', 'Agent 名称'),
      p('advisor_type', '顾问类型'),
      n('role_profile_id', '角色画像ID'),
      n('prompt_template_id', 'Prompt 模板ID'),
      n('model_param_id', '模型参数ID'),
      n('output_schema_id', '输出 Schema ID'),
      n('runtime_profile_id', '运行配置档案ID'),
      p('is_primary', '主Agent', 'switch'),
      { ...enabledField, type: 'switch' }
    ]
  },
  'buyer-opponent-agents': {
    resource: 'buyer-opponent-agents',
    apiModule: 'agentConfig',
    title: '甲方对抗 Agent',
    module: agentModule,
    description: '绑定甲方画像、压力类型、Prompt、模型参数和输出 Schema。',
    columns: [
      p('agent_name', 'Agent 名称', 'text', 220),
      n('buyer_profile_template_id', '甲方画像'),
      n('is_primary', '主Agent'),
      n('prompt_template_id', 'Prompt'),
      n('runtime_profile_id', '运行配置档案'),
      enabledField,
      ...baseColumns
    ],
    formFields: [
      p('agent_name', 'Agent 名称'),
      n('buyer_profile_template_id', '甲方画像模板ID'),
      j('pressure_types_json', '压力类型 JSON'),
      n('prompt_template_id', 'Prompt 模板ID'),
      n('model_param_id', '模型参数ID'),
      n('output_schema_id', '输出 Schema ID'),
      n('runtime_profile_id', '运行配置档案ID'),
      p('is_primary', '主Agent', 'switch'),
      { ...enabledField, type: 'switch' }
    ]
  },
  'review-agents': {
    resource: 'review-agents',
    apiModule: 'agentConfig',
    title: '裁判复盘 Agent',
    module: agentModule,
    description: '配置利润、风险、成交概率、红线突破和沟通质量复盘维度。',
    columns: [
      p('agent_name', 'Agent 名称', 'text', 220),
      n('prompt_template_id', 'Prompt'),
      n('model_param_id', '模型'),
      n('runtime_profile_id', '运行配置档案'),
      enabledField,
      ...baseColumns
    ],
    formFields: [
      p('agent_name', 'Agent 名称'),
      j('review_dimensions_json', '复盘维度 JSON'),
      n('prompt_template_id', 'Prompt 模板ID'),
      n('model_param_id', '模型参数ID'),
      n('output_schema_id', '输出 Schema ID'),
      n('runtime_profile_id', '运行配置档案ID'),
      { ...enabledField, type: 'switch' }
    ]
  },
  'prompt-templates': {
    resource: 'prompt-templates',
    apiModule: 'agentConfig',
    title: 'Prompt 模板管理',
    module: agentModule,
    description: '维护 Agent Prompt 模板、版本和变量结构。',
    columns: [
      p('template_name', '模板名称', 'text', 220),
      p('template_type', '类型', 'text', 140),
      p('version', '版本', 'text', 100),
      enabledField,
      ...baseColumns
    ],
    formFields: [
      p('template_name', '模板名称'),
      p('template_type', '模板类型'),
      p('version', '版本'),
      p('content', 'Prompt 内容', 'textarea'),
      j('variables_json', '变量 JSON'),
      { ...enabledField, type: 'switch' }
    ]
  },
  'tool-permissions': {
    resource: 'tool-permissions',
    apiModule: 'agentConfig',
    title: '工具权限配置',
    module: agentModule,
    description: '配置 Agent 可读写的业务表、文件和外部工具。',
    columns: [
      p('tool_name', '工具名称', 'text', 180),
      p('tool_type', '工具类型', 'text', 140),
      p('permission_scope', '权限范围', 'text', 180),
      enabledField,
      ...baseColumns
    ],
    formFields: [
      p('tool_name', '工具名称'),
      p('tool_type', '工具类型'),
      p('permission_scope', '权限范围'),
      j('config_json', '配置 JSON'),
      { ...enabledField, type: 'switch' }
    ]
  },
  'model-params': {
    resource: 'model-params',
    apiModule: 'agentConfig',
    title: '模型参数配置',
    module: agentModule,
    description: '预留模型名称、温度、最大输出、超时和重试次数。',
    columns: [
      p('config_name', '配置名称', 'text', 220),
      p('model_name', '模型名', 'text', 160),
      n('model_deployment_id', '部署ID'),
      n('temperature', '温度'),
      n('max_tokens', '输出'),
      ...baseColumns
    ],
    formFields: [
      p('config_name', '配置名称'),
      p('model_name', '模型名'),
      n('model_deployment_id', '模型部署ID'),
      n('temperature', '温度'),
      n('max_tokens', '最大输出'),
      n('timeout_seconds', '超时秒数'),
      n('retry_count', '重试次数'),
      j('extra_json', '扩展 JSON')
    ]
  },
  'model-providers': {
    resource: 'model-providers',
    apiModule: 'agentConfig',
    title: '模型与密钥',
    module: agentModule,
    description: '配置 DeepSeek、GLM、通义兼容模式、本地 vLLM/Ollama 和 mock provider。',
    columns: [
      p('provider_code', '供应商编码', 'text', 160),
      p('provider_name', '供应商名称', 'text', 180),
      p('provider_type', '类型', 'text', 120),
      p('base_url', 'Base URL'),
      p('health_status', '健康', 'text', 100),
      enabledField,
      ...baseColumns
    ],
    formFields: [
      p('provider_code', '供应商编码'),
      p('provider_name', '供应商名称'),
      p('provider_type', '供应商类型'),
      p('base_url', 'Base URL'),
      p('auth_type', '认证类型'),
      { ...enabledField, type: 'switch' },
      p('health_status', '健康状态')
    ]
  },
  'model-api-keys': {
    resource: 'model-api-keys',
    apiModule: 'agentConfig',
    title: '模型 API Key',
    module: agentModule,
    description: 'API Key 加密存储，只回显前缀和脱敏值；也可配置环境变量名。',
    columns: [
      n('provider_id', '供应商ID'),
      p('key_name', '密钥名称', 'text', 180),
      p('key_prefix', '前缀', 'text', 100),
      p('env_var_name', '环境变量', 'text', 180),
      statusField,
      ...baseColumns
    ],
    formFields: [
      n('provider_id', '供应商ID'),
      p('key_name', '密钥名称'),
      p('api_key', 'API Key'),
      p('env_var_name', '环境变量名'),
      { ...statusField, type: 'switch' }
    ]
  },
  'model-deployments': {
    resource: 'model-deployments',
    apiModule: 'agentConfig',
    title: '模型部署配置',
    module: agentModule,
    description: '绑定供应商、API Key、真实模型名和流式/工具/JSON 模式能力。',
    columns: [
      p('model_code', '部署编码', 'text', 180),
      n('provider_id', '供应商ID'),
      p('model_icon_url', '模型图片', 'text', 220),
      p('model_name', '模型名', 'text', 180),
      p('model_type', '类型', 'text', 100),
      n('supports_stream', '流式'),
      statusField,
      ...baseColumns
    ],
    formFields: [
      p('model_code', '部署编码'),
      n('provider_id', '供应商ID'),
      n('api_key_id', 'API Key ID'),
      p('model_name', '模型名'),
      p('model_type', '模型类型'),
      p('model_icon_url', '模型图片 URL'),
      n('supports_stream', '支持流式'),
      n('supports_tool_call', '支持工具调用'),
      n('supports_json_mode', '支持 JSON 模式'),
      n('context_window', '上下文窗口'),
      { ...statusField, type: 'switch' }
    ]
  },
  'runtime-profiles': {
    resource: 'runtime-profiles',
    apiModule: 'agentConfig',
    title: '运行配置档案',
    module: agentModule,
    description: '统一绑定模型参数、Prompt、输出 Schema、SkillDAG、RAG 和 MCP 策略。',
    columns: [
      p('profile_code', '运行档案编码', 'text', 180),
      p('profile_name', '名称', 'text', 180),
      p('agent_camp', '阵营', 'text', 100),
      n('model_param_id', '模型参数'),
      n('skill_dag_id', 'DAG'),
      enabledField,
      ...baseColumns
    ],
    formFields: [
      p('profile_code', '运行档案编码'),
      p('profile_name', '名称'),
      p('agent_camp', '适用阵营'),
      n('model_param_id', '模型参数ID'),
      n('prompt_template_id', 'Prompt 模板ID'),
      n('output_schema_id', '输出 Schema ID'),
      n('skill_dag_id', 'Skill DAG ID'),
      n('rag_profile_id', 'RAG 调度ID'),
      n('mcp_policy_id', 'MCP 策略ID'),
      j('runtime_config_json', '运行配置 JSON'),
      { ...enabledField, type: 'switch' }
    ]
  },
  skills: {
    resource: 'skills',
    apiModule: 'agentConfig',
    title: 'Skill 定义',
    module: agentModule,
    description: '配置可被 SkillDAG 引用的业务 Skill。',
    columns: [
      p('skill_code', 'Skill编码', 'text', 180),
      p('skill_name', '名称', 'text', 180),
      p('skill_type', '类型', 'text', 120),
      enabledField,
      ...baseColumns
    ],
    formFields: [
      p('skill_code', 'Skill编码'),
      p('skill_name', '名称'),
      p('skill_type', '类型'),
      p('description', '说明', 'textarea'),
      j('input_schema_json', '输入 Schema JSON'),
      j('output_schema_json', '输出 Schema JSON'),
      j('config_json', '配置 JSON'),
      { ...enabledField, type: 'switch' }
    ]
  },
  'skill-dags': {
    resource: 'skill-dags',
    apiModule: 'agentConfig',
    title: 'Skill DAG 编排',
    module: agentModule,
    description: '用 llm、rag、mcp_tool、skill、condition、human_gate、output 组织运行流程。',
    columns: [
      p('dag_code', 'DAG编码', 'text', 180),
      p('dag_name', '名称', 'text', 180),
      p('agent_camp', '阵营', 'text', 100),
      p('scenario', '场景', 'text', 140),
      enabledField,
      ...baseColumns
    ],
    formFields: [
      p('dag_code', 'DAG编码'),
      p('dag_name', '名称'),
      p('agent_camp', '适用阵营'),
      p('scenario', '业务场景'),
      j('graph_json', 'DAG 图 JSON'),
      p('version', '版本'),
      { ...enabledField, type: 'switch' }
    ]
  },
  'mcp-servers': {
    resource: 'mcp-servers',
    apiModule: 'agentConfig',
    title: 'MCP Server',
    module: agentModule,
    description: '注册内置、HTTP、stdio MCP Server。',
    columns: [
      p('server_code', 'Server编码', 'text', 180),
      p('server_name', '名称', 'text', 180),
      p('transport', '传输', 'text', 100),
      p('health_status', '健康', 'text', 100),
      enabledField,
      ...baseColumns
    ],
    formFields: [
      p('server_code', 'Server编码'),
      p('server_name', '名称'),
      p('transport', '传输方式'),
      p('endpoint', 'HTTP Endpoint'),
      p('command', 'stdio 命令'),
      j('env_json', '环境变量 JSON'),
      j('auth_json', '认证 JSON'),
      { ...enabledField, type: 'switch' }
    ]
  },
  'mcp-tools': {
    resource: 'mcp-tools',
    apiModule: 'agentConfig',
    title: 'MCP Tool',
    module: agentModule,
    description: '注册 MCP 工具、schema 和风险等级。',
    columns: [
      p('tool_code', 'Tool编码', 'text', 180),
      p('tool_name', '名称', 'text', 180),
      p('tool_type', '类型', 'text', 100),
      p('risk_level', '风险', 'text', 100),
      enabledField,
      ...baseColumns
    ],
    formFields: [
      n('server_id', 'Server ID'),
      p('tool_code', 'Tool编码'),
      p('tool_name', '名称'),
      p('tool_type', '类型'),
      p('risk_level', '风险等级'),
      j('input_schema_json', '输入 Schema JSON'),
      j('output_schema_json', '输出 Schema JSON'),
      { ...enabledField, type: 'switch' }
    ]
  },
  'mcp-policies': {
    resource: 'mcp-policies',
    apiModule: 'agentConfig',
    title: 'MCP 权限策略',
    module: agentModule,
    description: '按阵营过滤可用工具、拒绝工具和最高风险等级。',
    columns: [
      p('policy_code', '策略编码', 'text', 180),
      p('policy_name', '名称', 'text', 180),
      p('agent_camp', '阵营', 'text', 100),
      p('max_risk_level', '最高风险', 'text', 120),
      enabledField,
      ...baseColumns
    ],
    formFields: [
      p('policy_code', '策略编码'),
      p('policy_name', '名称'),
      p('agent_camp', '适用阵营'),
      j('allowed_tool_codes_json', '允许工具 JSON'),
      j('denied_tool_codes_json', '拒绝工具 JSON'),
      p('max_risk_level', '最高风险等级'),
      { ...enabledField, type: 'switch' }
    ]
  },
  'rag-profiles': {
    resource: 'rag-profiles',
    apiModule: 'agentConfig',
    title: 'RAG 调度配置',
    module: agentModule,
    description: '配置 RedisKV RAG 集合、topK、Query 改写/Rerank 预留和上下文模板。',
    columns: [
      p('profile_code', 'Profile编码', 'text', 180),
      p('profile_name', '名称', 'text', 180),
      n('top_k', 'TopK'),
      enabledField,
      ...baseColumns
    ],
    formFields: [
      p('profile_code', 'Profile编码'),
      p('profile_name', '名称'),
      j('collection_ids_json', '集合ID JSON'),
      n('top_k', 'TopK'),
      n('query_rewrite_model_id', 'Query 改写模型ID'),
      n('rerank_model_id', 'Rerank 模型ID'),
      p('prompt_template', '上下文模板', 'textarea'),
      { ...enabledField, type: 'switch' }
    ]
  },
  'output-schemas': {
    resource: 'output-schemas',
    apiModule: 'agentConfig',
    title: '输出 Schema 配置',
    module: agentModule,
    description: '配置 Agent 结构化输出字段和示例。',
    columns: [
      p('schema_name', 'Schema 名称', 'text', 220),
      p('schema_type', '类型', 'text', 140),
      p('version', '版本', 'text', 100),
      enabledField,
      ...baseColumns
    ],
    formFields: [
      p('schema_name', 'Schema 名称'),
      p('schema_type', 'Schema 类型'),
      p('version', '版本'),
      j('schema_json', 'Schema JSON'),
      j('example_json', '示例 JSON'),
      { ...enabledField, type: 'switch' }
    ]
  }
}

export const getDealPageConfig = (resource: string): DealPageConfig => {
  return (
    dealPageConfigs[resource] || {
      resource,
      apiModule: 'data',
      title: resource,
      module: 'DealWarRoom',
      description: 'DealWarRoom 资源页',
      columns: [p('id', 'ID', 'number', 80), p('create_datetime', '创建时间', 'text', 180)],
      formFields: []
    }
  )
}
