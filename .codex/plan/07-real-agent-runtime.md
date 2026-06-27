# DealWarRoom 真实 Agent Runtime 规划

## 目标

将 DealWarRoom 的 mock Agent 升级为可复用真实运行时，支撑“乙方项目接单与甲方对抗推演 Agent”闭环：乙方顾问、甲方对抗、裁判复盘三类 Agent 统一复用模型供应商、Prompt、输出 Schema、SkillDAG、MCP 策略和 RedisKV RAG 配置。

## 菜单

一级菜单保持不变，新增能力全部放在“Agent 角色配置”下：

- 保留：乙方顾问 Agent、甲方对抗 Agent、裁判复盘 Agent、Prompt 模板管理、工具权限配置、模型参数配置、输出 Schema 配置。
- 新增：模型供应商配置、Skill DAG 编排、RAG 调度配置。
- MCP 不新增独立菜单，合并到“工具权限配置”的 MCP Server / MCP Tool / 权限策略标签页。

新增权限码：

- `deal:agent-config:model-provider:view`
- `deal:agent-config:skill-dag:view`
- `deal:agent-config:rag-profile:view`
- `deal:agent-config:mcp:manage`

## 后端分层

`kinit-api/apps/deal/agent_runtime/` 第一版分层：

- `model_gateway/`：供应商、模型部署、API Key 加密、健康检查、OpenAI-compatible / Ollama 调用；mock 仅保留内部开发能力，不做默认 fallback。
- `planner/`：按业务场景选择配置 SkillDAG；无配置时生成默认短程 DAG。
- `skills/`：固定节点类型校验和拓扑排序，防止循环依赖。
- `mcp/`：MCP Server / Tool / Policy 注册，按策略过滤工具，内置项目摘要、历史项目检索、成本报价、法务红线、让步策略、RAG 检索工具。
- `rag/`：基于现有 RedisKV 元数据表，优先 Redis chunk 内容，兜底 MySQL `text_preview` 关键词检索。
- `runtime/`：AgentRun 生命周期、事件持久化、SSE event generator。

## 核心表

- 模型：`deal_model_provider`、`deal_model_api_key`、`deal_model_deployment`、`deal_model_param_config.model_deployment_id`
- Runtime：`deal_agent_runtime_profile`，三类 Agent 增加 `runtime_profile_id`
- SkillDAG：`deal_skill_definition`、`deal_skill_dag`
- MCP：`deal_mcp_server`、`deal_mcp_tool`、`deal_mcp_policy`
- RAG：`deal_rag_profile`、`deal_rag_run`
- 事件：`deal_agent_run_task`、`deal_agent_run_event`

## 调用流程

1. 工作台或 `/deal/agent-runtime/runs` 发起场景：`vendor_assessment`、`pressure_test`、`decision_report`。
2. Runtime 解析 `runtime_profile_id`，否则按阵营选择默认 profile。
3. Planner 读取绑定 SkillDAG；没有绑定时使用默认 DAG。
4. Runtime 依次执行 `rag`、`mcp_tool`、`llm`、`output` 等节点。
5. 每步写入 `deal_agent_run_event`，SSE 输出统一事件：`run_started`、`node_started`、`retrieval`、`tool_call`、`token`、`node_done`、`done`、`error`。
6. 工作台旧 run 接口继续生成业务结果表；新增 stream 接口用于实时输出和事件时间线。

## 模型策略

- DeepSeek、GLM、通义兼容模式、open-ainext、本地 vLLM 走 `/v1/chat/completions`。
- Ollama 走 `/api/chat`。
- 默认模型为 `deepseek-v4-pro`；未配置可用真实模型时返回明确错误，不静默回落 mock。
- API Key 支持密文存储和环境变量读取；列表/详情只返回前缀和脱敏值。

## 第一版边界

- RAG 先使用 RedisKV 元数据与关键词检索，不接 Milvus、pgvector、RedisSearch。
- MCP 外部 server 先支持 HTTP dispatch；stdio server 先注册配置，后续再接桥接进程和审批 UI。
- SkillDAG 节点执行先覆盖 DealWarRoom 闭环，不做通用工作流引擎。

## 模型配置 UX

- “模型供应商配置”是单页卡片控制台，业务用户先选供应商，再从可用模型下拉中选择模型、填写 API Key、发起聊天测试。
- Provider 的 `headers_json` 仅作为后端兼容字段保留，不再出现在常规前端表单。
- 每个模型部署增加 `model_icon_url`，图标通过现有 MinIO 上传接口保存，不再默认使用线上 favicon/logo。
- API Key 支持页面加密保存，也支持数据库引用本地环境变量；open-ainext 当前 Key 直接加密写入本地数据库。
- 新增 `/deal/agent-runtime/model-deployments/{deployment_id}/chat-test`，用于前端发一条简短聊天消息验证模型可用性。
