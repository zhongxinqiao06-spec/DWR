# 表结构实体与插件设计

## 设计原则

- 第一阶段以 MySQL 保存业务元数据，SQLAlchemy 模型统一放在 `kinit-api/apps/deal/**/models.py`。
- 大字段、文件、解析正文、Agent 原始输出不直接塞业务主表；文件走 MinIO，长文本可走 MongoDB 或独立详情表。
- 所有表默认保留 kinit 通用审计字段：`id`、`create_datetime`、`update_datetime`、`delete_datetime`、`is_deleted`、`creator_id`、`modifier_id`、`sort`、`status`。
- JSON 配置字段统一使用 `JSON` 类型或文本 JSON，Schema 由 Pydantic 校验。
- Agent 逻辑第一阶段只预留接口，运行结果可以返回 `mocked` 状态。
- 向量库第一阶段不用 Milvus、pgvector、RedisSearch，先用普通 RedisKV 适配器替代，后续通过接口替换真实向量库。

## 基础插件与适配器

| 能力 | 第一阶段插件/组件 | 用途 | 备注 |
| --- | --- | --- | --- |
| ORM | SQLAlchemy 2.0 | MySQL 表模型、CRUD | 沿用 kinit 现有模式 |
| API Schema | Pydantic | 请求、响应、输出 Schema 校验 | Agent 输出也走 Schema |
| 文件存储 | MinIO | 项目材料、附件、报告文件 | 端口 `127.0.0.1:9000` |
| 缓存/KV | RedisKV | 向量库临时替代、任务状态、轻量缓存 | 不使用专用向量能力 |
| 异步任务 | APScheduler + Redis | 解析、压力测试、报告生成占位任务 | 复用 `kinit-task` |
| 长 Trace | MongoDB | Agent 原始输入输出、长文本 Trace | MySQL 保存索引和摘要 |
| 文档解析 | parser adapter | DOCX/PDF/TXT 解析接口占位 | 后续接 `python-docx`、`pypdf` |
| 爬虫采集 | crawler adapter | 数据挖掘接口占位 | 后续接 Playwright/requests |
| 权限菜单 | kinit vadmin | 菜单、角色、权限码 | 权限码来自 `04-menu-route-permission.md` |
| 前端 UI | Vue3 + Element Plus | 页面骨架、表单、表格、抽屉 | 第一阶段不做复杂可视化 |

## RedisKV 向量替代方案

第一阶段的“向量库管理”实际是 `RedisKVVectorAdapter`，只做入库、查找、检索占位和后续替换边界。

### MySQL 元数据表

| 表名 | 实体 | 关键字段 |
| --- | --- | --- |
| `deal_vector_collection` | `VectorCollection` | `name`、`code`、`description`、`embedding_model`、`dimension`、`storage_backend=redis_kv`、`redis_prefix`、`doc_count`、`chunk_count`、`status` |
| `deal_vector_document` | `VectorDocument` | `collection_id`、`source_type`、`source_id`、`title`、`material_id`、`content_hash`、`chunk_count`、`ingest_status`、`last_ingest_at` |
| `deal_vector_chunk_meta` | `VectorChunkMeta` | `collection_id`、`document_id`、`chunk_key`、`chunk_index`、`text_preview`、`token_count`、`metadata_json` |
| `deal_vector_retrieval_test` | `VectorRetrievalTest` | `collection_id`、`query_text`、`top_k`、`filter_json`、`result_json`、`latency_ms`、`status` |

### Redis Key 设计

| Key | 类型 | 内容 |
| --- | --- | --- |
| `deal:vector:{collection_code}:chunk:{chunk_id}` | Hash | `text`、`metadata_json`、`embedding_json`、`content_hash` |
| `deal:vector:{collection_code}:doc:{document_id}:chunks` | List | 文档下所有 `chunk_id` |
| `deal:vector:{collection_code}:token:{token}` | Set | 简易关键词倒排索引，保存 `chunk_id` |
| `deal:vector:{collection_code}:meta` | Hash | collection 摘要、更新时间、计数 |

### 检索能力边界

- 第一阶段只支持关键词、标签、来源类型、项目 ID 等过滤检索。
- `embedding_json` 可保存占位数组，但不做真实向量相似度计算。
- 对外接口命名保持 `VectorStore`，避免后续替换 Milvus/pgvector 时影响业务层。
- Agent 调用知识库时必须标注 `retrieval_backend=redis_kv_mock`，避免误以为是真实向量召回。

## 数据管理实体

### 项目材料库

| 表名 | 实体 | 关键字段 |
| --- | --- | --- |
| `deal_project_material` | `ProjectMaterial` | `project_id`、`material_type`、`title`、`source_type`、`source_url`、`bucket`、`object_name`、`file_url`、`file_hash`、`file_size`、`content_type`、`summary`、`parse_status`、`parsed_text_id`、`tags_json` |
| `deal_material_parse_record` | `MaterialParseRecord` | `material_id`、`parser_type`、`parse_status`、`paragraph_count`、`text_length`、`error_message`、`started_at`、`finished_at`、`result_ref` |

### 爬虫数据挖掘

| 表名 | 实体 | 关键字段 |
| --- | --- | --- |
| `deal_crawler_source` | `CrawlerSource` | `name`、`source_type`、`base_url`、`auth_type`、`config_json`、`enabled` |
| `deal_crawler_mining_task` | `CrawlerMiningTask` | `source_id`、`task_name`、`keywords_json`、`schedule_type`、`task_status`、`last_run_at`、`next_run_at`、`result_count` |
| `deal_crawler_result` | `CrawlerResult` | `task_id`、`title`、`url`、`publish_time`、`content_hash`、`summary`、`raw_ref`、`matched_tags_json` |
| `deal_crawler_log` | `CrawlerLog` | `task_id`、`run_id`、`level`、`message`、`detail_json`、`happened_at` |

### 历史项目库

| 表名 | 实体 | 关键字段 |
| --- | --- | --- |
| `deal_history_project` | `HistoryProject` | `project_name`、`customer_industry`、`customer_type`、`project_amount`、`quoted_amount`、`final_amount`、`gross_margin`、`delivery_days`、`result`、`risk_tags_json`、`review_summary` |
| `deal_history_project_lesson` | `HistoryProjectLesson` | `history_project_id`、`lesson_type`、`title`、`description`、`impact`、`suggestion` |

### 数据清洗规则

| 表名 | 实体 | 关键字段 |
| --- | --- | --- |
| `deal_data_cleaning_rule` | `DataCleaningRule` | `rule_name`、`rule_type`、`target_type`、`config_json`、`version`、`enabled`、`description` |
| `deal_field_mapping_rule` | `FieldMappingRule` | `rule_id`、`source_field`、`target_field`、`transform_type`、`default_value`、`required` |

## 乙方作战配置实体

| 菜单 | 表名 | 实体 | 关键字段 |
| --- | --- | --- | --- |
| 乙方角色画像 | `deal_vendor_role_profile` | `VendorRoleProfile` | `role_type`、`role_name`、`responsibility`、`kpi_json`、`risk_focus_json`、`speech_style`、`enabled` |
| 技术能力配置 | `deal_technical_capability` | `TechnicalCapability` | `capability_name`、`tech_stack_json`、`supported_scope_json`、`unsupported_scope_json`、`risk_notes`、`level` |
| 交付能力配置 | `deal_delivery_capability` | `DeliveryCapability` | `team_type`、`available_people`、`parallel_project_limit`、`standard_cycle_days`、`acceptance_support_json`、`capacity_status` |
| 成本报价模型 | `deal_cost_pricing_model` | `CostPricingModel` | `model_name`、`cost_items_json`、`person_day_cost`、`risk_factor`、`min_margin_rate`、`quote_formula_json`、`enabled` |
| 法务红线配置 | `deal_legal_redline` | `LegalRedline` | `redline_name`、`redline_type`、`severity`、`trigger_condition_json`、`exchange_condition_json`、`must_escalate` |
| 销售让步策略 | `deal_sales_concession_strategy` | `SalesConcessionStrategy` | `strategy_name`、`scenario`、`concession_type`、`max_concession_value`、`required_exchange_json`、`approval_level` |
| 总经理决策偏好 | `deal_executive_decision_preference` | `ExecutiveDecisionPreference` | `preference_name`、`profit_weight`、`strategic_customer_weight`、`cashflow_weight`、`delivery_risk_weight`、`brand_weight`、`decision_rule_json` |

## 甲方对抗配置实体

| 菜单 | 表名 | 实体 | 关键字段 |
| --- | --- | --- | --- |
| 甲方画像模板 | `deal_buyer_profile_template` | `BuyerProfileTemplate` | `template_name`、`customer_type`、`budget_pressure`、`procurement_style`、`decision_chain_json`、`pressure_preferences_json` |
| 压价策略配置 | `deal_price_pressure_strategy` | `PricePressureStrategy` | `strategy_name`、`target_discount_rate`、`pressure_script`、`objection_points_json`、`vendor_counter_hint` |
| 压周期策略配置 | `deal_schedule_pressure_strategy` | `SchedulePressureStrategy` | `strategy_name`、`target_days`、`compression_method_json`、`risk_hint`、`counter_condition_json` |
| 扩范围策略配置 | `deal_scope_expansion_strategy` | `ScopeExpansionStrategy` | `strategy_name`、`scope_items_json`、`hidden_requirement_pattern`、`boundary_conflict_hint`、`counter_condition_json` |
| 验收施压策略 | `deal_acceptance_pressure_strategy` | `AcceptancePressureStrategy` | `strategy_name`、`acceptance_risk_type`、`pressure_script`、`risk_hint`、`counter_condition_json` |
| 付款施压策略 | `deal_payment_pressure_strategy` | `PaymentPressureStrategy` | `strategy_name`、`payment_term_type`、`target_days`、`tail_payment_rate`、`cashflow_risk_hint`、`counter_condition_json` |
| 质疑话术库 | `deal_challenge_script` | `ChallengeScript` | `challenge_type`、`question_text`、`buyer_intent`、`vendor_reply_hint`、`risk_level`、`tags_json` |

## Agent 角色配置实体

| 菜单 | 表名 | 实体 | 关键字段 |
| --- | --- | --- | --- |
| 乙方顾问 Agent | `deal_vendor_advisor_agent` | `VendorAdvisorAgent` | `agent_name`、`advisor_type`、`role_profile_id`、`prompt_template_id`、`model_param_id`、`output_schema_id`、`enabled` |
| 甲方对抗 Agent | `deal_buyer_opponent_agent` | `BuyerOpponentAgent` | `agent_name`、`buyer_profile_template_id`、`pressure_types_json`、`prompt_template_id`、`model_param_id`、`output_schema_id`、`enabled` |
| 裁判复盘 Agent | `deal_review_agent` | `ReviewAgent` | `agent_name`、`review_dimensions_json`、`prompt_template_id`、`model_param_id`、`output_schema_id`、`enabled` |
| Prompt 模板管理 | `deal_prompt_template` | `PromptTemplate` | `template_name`、`template_type`、`version`、`content`、`variables_json`、`enabled` |
| 工具权限配置 | `deal_tool_permission` | `ToolPermission` | `tool_name`、`tool_type`、`permission_scope`、`config_json`、`enabled` |
| 模型参数配置 | `deal_model_param_config` | `ModelParamConfig` | `config_name`、`model_name`、`temperature`、`max_tokens`、`timeout_seconds`、`retry_count`、`extra_json` |
| 输出 Schema 配置 | `deal_output_schema_config` | `OutputSchemaConfig` | `schema_name`、`schema_type`、`version`、`schema_json`、`example_json`、`enabled` |
| Agent 运行任务 | `deal_agent_run_task` | `AgentRunTask` | `project_id`、`agent_type`、`agent_id`、`task_status`、`input_ref`、`output_ref`、`mock_result_json`、`started_at`、`finished_at` |

## 对抗工作台实体

| 菜单 | 表名 | 实体 | 关键字段 |
| --- | --- | --- | --- |
| 项目导入 | `deal_opportunity_project` | `OpportunityProject` | `project_name`、`customer_name`、`customer_industry`、`customer_type`、`budget_range`、`expected_amount`、`expected_cycle_days`、`project_stage`、`source_channel`、`summary` |
| 乙方初评 | `deal_vendor_initial_assessment` | `VendorInitialAssessment` | `project_id`、`technical_result_json`、`delivery_result_json`、`finance_result_json`、`legal_result_json`、`sales_result_json`、`executive_result_json`、`overall_score`、`assessment_status` |
| 甲方压力测试 | `deal_buyer_pressure_test` | `BuyerPressureTest` | `project_id`、`buyer_profile_template_id`、`pressure_types_json`、`pressure_result_json`、`risk_level`、`test_status` |
| 用户介入面板 | `deal_user_intervention` | `UserIntervention` | `project_id`、`round_id`、`intervention_type`、`buyer_feedback`、`baseline_changes_json`、`selected_strategy`、`edited_reply`、`operator_id` |
| 对抗回合记录 | `deal_confrontation_round` | `ConfrontationRound` | `project_id`、`round_no`、`pressure_type`、`buyer_action`、`advisor_suggestion_json`、`user_strategy`、`external_reply`、`round_result`、`risk_delta_json` |
| 方案与底线管理 | `deal_solution_baseline` | `SolutionBaseline` | `project_id`、`quote_floor`、`quote_target`、`cycle_floor_days`、`scope_boundary_json`、`payment_baseline_json`、`acceptance_baseline_json`、`legal_redline_json`、`version` |
| 最终沟通话术 | `deal_final_communication_script` | `FinalCommunicationScript` | `project_id`、`script_type`、`content`、`tone`、`must_not_commit_json`、`alternative_scripts_json`、`version` |
| 决策报告 | `deal_intake_decision_report` | `IntakeDecisionReport` | `project_id`、`decision`、`decision_score`、`pricing_strategy_json`、`concession_path_json`、`risk_redlines_json`、`communication_summary`、`report_ref` |
| Trace 索引 | `deal_agent_trace_index` | `AgentTraceIndex` | `project_id`、`round_id`、`agent_run_task_id`、`trace_type`、`summary`、`mongo_ref`、`related_entity_type`、`related_entity_id` |

## 模块插件映射

| 模块 | 必用插件/适配器 | 可选后续插件 |
| --- | --- | --- |
| 项目材料库 | MinIO、parser adapter、SQLAlchemy | OCR、文档版面解析 |
| 爬虫数据挖掘 | crawler adapter、APScheduler、Redis task state | Playwright、代理池、去重 Bloom |
| 历史项目库 | SQLAlchemy、Redis cache | BI 图表、Excel 导入 |
| 向量库管理 | RedisKVVectorAdapter、SQLAlchemy metadata | Milvus、pgvector、RedisSearch |
| 数据清洗规则 | rule engine adapter、Pydantic | 可视化规则编排 |
| 乙方作战配置 | SQLAlchemy、Pydantic | Excel 批量导入 |
| 甲方对抗配置 | SQLAlchemy、Pydantic | 话术生成器 |
| Agent 角色配置 | Prompt adapter、model adapter、Schema validator | OpenAI/本地模型网关 |
| 对抗工作台 | workbench state service、Mongo Trace、Redis task state | WebSocket/SSE 实时回合 |
| 决策报告 | report adapter、MinIO | DOCX/PDF 导出 |

## 第一阶段建模顺序

1. `deal_opportunity_project`、`deal_project_material`、`deal_solution_baseline`。
2. 乙方作战配置 7 张表。
3. 甲方对抗配置 7 张表。
4. Agent 配置 8 张表。
5. `deal_vendor_initial_assessment`、`deal_buyer_pressure_test`、`deal_user_intervention`、`deal_confrontation_round`。
6. `deal_final_communication_script`、`deal_intake_decision_report`、`deal_agent_trace_index`。
7. RedisKV 向量替代相关 4 张 MySQL 元数据表和 Redis key 适配器。
## Real Agent Runtime 实体增量

第一版真实 Agent Runtime 新增以下实体，三类 Agent 统一复用：

| 能力 | 表 | 说明 |
| --- | --- | --- |
| 模型供应商 | `deal_model_provider` | DeepSeek、GLM、通义兼容模式、本地 vLLM/Ollama、mock 的 base_url、认证类型、健康状态 |
| 模型密钥 | `deal_model_api_key` | 密文 API Key、hash、prefix、环境变量名；接口只回显脱敏值 |
| 模型部署 | `deal_model_deployment` | 真实模型名、供应商、API Key、stream/tool/json 能力 |
| 调用参数 | `deal_model_param_config.model_deployment_id` | 在旧参数配置上绑定模型部署，保留 temperature、max_tokens、timeout、retry |
| Runtime Profile | `deal_agent_runtime_profile` | 统一绑定 model_param、prompt、output_schema、skill_dag、rag_profile、mcp_policy |
| Skill | `deal_skill_definition` | 可被 DAG 节点引用的业务 Skill 定义 |
| SkillDAG | `deal_skill_dag` | `llm`、`rag`、`mcp_tool`、`skill`、`condition`、`human_gate`、`output` 图配置 |
| MCP | `deal_mcp_server`、`deal_mcp_tool`、`deal_mcp_policy` | Server/Tool/权限策略三层配置，工具权限页用 tabs 管理 |
| RAG | `deal_rag_profile`、`deal_rag_run` | RedisKV/关键词检索配置与每次检索记录 |
| 运行事件 | `deal_agent_run_event` | 保存 `run_started/node_started/retrieval/tool_call/token/node_done/done/error` |

乙方顾问 Agent、甲方对抗 Agent、裁判复盘 Agent 增加 `runtime_profile_id`，旧 `prompt_template_id/model_param_id/output_schema_id` 保留兼容。工作台旧 run 接口继续写业务结果表，内部改调 Runtime；新增 stream 接口用于实时输出面板。
