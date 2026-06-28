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
  | 'upload'
export type DealJsonShape = 'raw-json' | 'tag-list' | 'key-value-list' | 'object-list' | 'condition-builder'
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
  jsonShape?: DealJsonShape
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
const upload = (field: string, label: string): DealFieldConfig => p(field, label, 'upload')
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
  requirements: {
    resource: 'requirements',
    apiModule: 'data',
    title: '需求管理',
    module: dataModule,
    description: '沉淀需求卡片、甲方画像字段和后续模型分析证据。',
    keywordPlaceholder: '搜索需求、甲方、场景、摘要',
    columns: [
      p('requirement_title', '需求标题', 'text', 240),
      p('buyer_name', '甲方名称', 'text', 160),
      p('business_scenario', '业务场景', 'text', 160),
      p('priority', '优先级', 'text', 100),
      p('requirement_status', '需求状态', 'text', 110),
      ...baseColumns
    ],
    formFields: [
      n('project_id', '项目/机会ID'),
      p('requirement_code', '需求编号'),
      p('requirement_title', '需求标题'),
      p('buyer_name', '甲方名称'),
      p('business_scenario', '业务场景'),
      p('budget_range', '预算范围'),
      p('priority', '优先级'),
      p('requirement_status', '需求状态'),
      p('summary', '摘要', 'textarea'),
      tags('scope_json', '需求范围'),
      tags('pain_points_json', '痛点'),
      objects('stakeholders_json', '干系人', [
        p('role', '角色'),
        p('name', '姓名'),
        p('influence', '影响')
      ]),
      tags('tags_json', '标签')
    ]
  },
  materials: {
    resource: 'materials',
    apiModule: 'data',
    title: '需求材料管理',
    module: dataModule,
    description: '管理需求文件、标书和沟通记录，保留解析状态与证据引用。',
    keywordPlaceholder: '搜索标题、摘要、来源',
    columns: [
      p('title', '标题', 'text', 220),
      n('requirement_id', '需求ID'),
      p('material_category', '材料分类', 'text', 120),
      p('material_type', '类型', 'text', 120),
      p('parse_status', '解析状态', 'text', 120),
      p('file_url', '文件地址'),
      ...baseColumns
    ],
    formFields: [
      n('project_id', '项目ID'),
      n('requirement_id', '需求ID'),
      {
        ...p('material_category', '材料分类', 'select'),
        options: [
          { label: '需求文件', value: 'requirement_file' },
          { label: '标书', value: 'bid_file' },
          { label: '沟通记录', value: 'communication_record' }
        ]
      },
      p('material_type', '材料类型'),
      p('title', '标题'),
      p('source_type', '来源类型'),
      p('source_url', '来源URL'),
      p('communication_channel', '沟通渠道'),
      p('occurred_at', '发生时间'),
      objects('participants_json', '参与人', [
        p('name', '姓名'),
        p('role', '角色'),
        p('organization', '组织')
      ]),
      objects('evidence_json', '证据', [
        p('field', '字段'),
        p('quote', '原文/摘要'),
        p('source', '来源')
      ]),
      p('bucket', 'Bucket'),
      p('object_name', '对象名'),
      upload('file_url', '文件地址'),
      p('summary', '摘要', 'textarea'),
      p('parse_status', '解析状态'),
      p('parsed_text_id', '解析文本ID'),
      tags('tags_json', '标签')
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
      p('buyer_keyword', '甲方关键词'),
      p('search_scope', '搜索范围'),
      p('provider', '搜索适配器'),
      n('crawl_depth', '采集深度'),
      { ...p('use_model_extract', '模型抽取', 'switch') },
      p('schedule_type', '调度类型'),
      { ...p('task_status', '任务状态', 'select'), options: taskStatusOptions },
      n('result_count', '结果数')
    ]
  },
  'crawler-results': {
    resource: 'crawler-results',
    apiModule: 'data',
    title: '采集结果',
    module: dataModule,
    description: '保存搜索和采集结果、结构化抽取、置信度与来源引用。',
    keywordPlaceholder: '搜索甲方、标题、摘要、URL',
    columns: [
      p('title', '标题', 'text', 260),
      p('buyer_keyword', '甲方关键词', 'text', 150),
      p('source_category', '来源类型', 'text', 120),
      p('ingest_status', '入库状态', 'text', 110),
      p('url', 'URL'),
      ...baseColumns
    ],
    formFields: [
      n('task_id', '任务ID'),
      p('buyer_keyword', '甲方关键词'),
      p('source_category', '来源类型'),
      p('title', '标题'),
      p('url', 'URL'),
      p('publish_time', '发布时间'),
      p('summary', '摘要', 'textarea'),
      p('content_markdown', '正文/Markdown', 'textarea'),
      j('extracted_json', '抽取 JSON'),
      n('confidence_score', '置信度'),
      p('ingest_status', '入库状态'),
      p('raw_ref', '原始引用'),
      tags('matched_tags_json', '命中标签')
    ]
  },
  'buyer-intel-records': {
    resource: 'buyer-intel-records',
    apiModule: 'data',
    title: '甲方情报记录',
    module: dataModule,
    description: '沉淀公司基础信息、公开成交、新闻公告和结构化画像字段。',
    keywordPlaceholder: '搜索甲方、公司、标题、URL',
    columns: [
      p('title', '标题', 'text', 260),
      p('company_name', '公司名称', 'text', 160),
      p('info_type', '情报类型', 'text', 130),
      n('confidence_score', '置信度'),
      p('source_url', '来源URL'),
      ...baseColumns
    ],
    formFields: [
      n('task_id', '任务ID'),
      p('buyer_keyword', '甲方关键词'),
      p('company_name', '公司名称'),
      p('info_type', '情报类型'),
      p('title', '标题'),
      p('source_url', '来源URL'),
      p('publish_time', '发布时间'),
      p('summary', '摘要', 'textarea'),
      j('extracted_json', '抽取 JSON'),
      n('confidence_score', '置信度'),
      j('evidence_json', '证据 JSON')
    ]
  },
  'history-projects': {
    resource: 'history-projects',
    apiModule: 'data',
    title: '历史项目库',
    module: dataModule,
    description: '沉淀甲方历史成交、采购偏好、金额、供应商和证据引用。',
    columns: [
      p('buyer_name', '甲方名称', 'text', 160),
      p('project_name', '项目/标的名称', 'text', 220),
      p('customer_industry', '行业', 'text', 120),
      p('procurement_method', '采购方式', 'text', 120),
      n('winning_amount', '成交金额'),
      p('winning_vendor', '成交供应商', 'text', 160),
      p('result', '结果', 'text', 120),
      ...baseColumns
    ],
    formFields: [
      p('buyer_name', '甲方名称'),
      p('project_name', '项目/标的名称'),
      p('tender_title', '招标/公告标题'),
      p('customer_industry', '行业'),
      p('customer_type', '客户类型'),
      p('region', '地区'),
      p('procurement_method', '采购方式'),
      n('project_amount', '项目金额'),
      n('quoted_amount', '报价金额'),
      n('final_amount', '最终金额'),
      p('winning_vendor', '中标/成交供应商'),
      n('winning_amount', '中标/成交金额'),
      p('publish_time', '发布时间'),
      p('source_url', '来源URL'),
      n('gross_margin', '毛利'),
      n('delivery_days', '交付周期'),
      p('result', '项目结果'),
      tags('risk_tags_json', '风险标签'),
      kv('scoring_criteria_json', '评分规则'),
      tags('key_requirements_json', '核心需求'),
      objects('competitors_json', '竞争对手', [
        p('name', '名称'),
        p('strategy', '策略'),
        p('price', '价格')
      ]),
      objects('evidence_json', '证据引用', [
        p('title', '标题'),
        p('url', 'URL'),
        p('summary', '摘要')
      ]),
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
  'vector-documents': {
    resource: 'vector-documents',
    apiModule: 'data',
    title: '文档入库管理',
    module: dataModule,
    description: '管理进入向量集合的材料、采集结果和历史项目文档。',
    keywordPlaceholder: '搜索标题、来源类型、入库状态',
    columns: [
      p('title', '文档标题', 'text', 240),
      n('collection_id', '集合ID'),
      p('source_type', '来源类型', 'text', 120),
      n('chunk_count', '切块数'),
      p('ingest_status', '入库状态', 'text', 120),
      ...baseColumns
    ],
    formFields: [
      n('collection_id', '集合ID'),
      p('source_type', '来源类型'),
      n('source_id', '来源ID'),
      p('title', '文档标题'),
      n('material_id', '材料ID'),
      p('content_hash', '内容 Hash'),
      n('chunk_count', '切块数'),
      p('ingest_status', '入库状态'),
      p('last_ingest_at', '最近入库时间')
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
  'field-mapping-rules': {
    resource: 'field-mapping-rules',
    apiModule: 'data',
    title: '字段映射规则',
    module: dataModule,
    description: '维护公开数据到画像字段的映射、默认值和必填规则。',
    keywordPlaceholder: '搜索来源字段、目标字段、转换类型',
    columns: [
      n('rule_id', '规则ID'),
      p('source_field', '来源字段', 'text', 180),
      p('target_field', '目标字段', 'text', 180),
      p('transform_type', '转换类型', 'text', 130),
      n('required', '必填'),
      ...baseColumns
    ],
    formFields: [
      n('rule_id', '规则ID'),
      p('source_field', '来源字段'),
      p('target_field', '目标字段'),
      p('transform_type', '转换类型'),
      p('default_value', '默认值'),
      { ...p('required', '必填', 'switch') }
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
