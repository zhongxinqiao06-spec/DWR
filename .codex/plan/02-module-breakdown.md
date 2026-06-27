# 工程模块拆分

## 后端业务包

统一放在 `kinit-api/apps/deal/`。第一阶段先做模块、模型、Schema、CRUD 或接口占位，Agent 推理逻辑后续接入。

| 业务域 | 后端目录 | 职责 |
| --- | --- | --- |
| 数据管理 | `apps/deal/data/` | 项目材料、爬虫数据、历史项目、向量库、清洗规则 |
| 乙方作战配置 | `apps/deal/vendor_config/` | 乙方角色、能力、成本报价、红线、让步策略、总经理偏好 |
| 甲方对抗配置 | `apps/deal/buyer_config/` | 甲方画像、压价、压周期、扩范围、验收、付款、质疑话术 |
| Agent 角色配置 | `apps/deal/agent_config/` | 乙方顾问 Agent、甲方对抗 Agent、裁判复盘 Agent 和运行配置 |
| 对抗工作台 | `apps/deal/workbench/` | 项目导入、初评、压力测试、用户介入、回合、底线、话术、报告 |

## 数据管理模块

| 菜单 | 后端建议目录 | 前端建议目录 | 优先级 | 核心实体 |
| --- | --- | --- | --- | --- |
| 项目材料库 | `data/material` | `Data/MaterialLibrary` | P0 | `ProjectMaterial` |
| 爬虫数据挖掘 | `data/crawler_mining` | `Data/CrawlerMining` | P1 | `CrawlerMiningTask` |
| 历史项目库 | `data/history_project` | `Data/HistoryProject` | P0 | `HistoryProject` |
| 向量库管理 | `data/vector` | `Data/VectorStore` | P1 | `VectorCollection` |
| 数据清洗规则 | `data/cleaning_rule` | `Data/CleaningRule` | P1 | `DataCleaningRule` |

## 乙方作战配置模块

| 菜单 | 后端建议目录 | 前端建议目录 | 优先级 | 核心实体 |
| --- | --- | --- | --- | --- |
| 乙方角色画像 | `vendor_config/role_profile` | `VendorConfig/RoleProfile` | P0 | `VendorRoleProfile` |
| 技术能力配置 | `vendor_config/technical_capability` | `VendorConfig/TechnicalCapability` | P0 | `TechnicalCapability` |
| 交付能力配置 | `vendor_config/delivery_capability` | `VendorConfig/DeliveryCapability` | P0 | `DeliveryCapability` |
| 成本报价模型 | `vendor_config/cost_pricing` | `VendorConfig/CostPricingModel` | P0 | `CostPricingModel` |
| 法务红线配置 | `vendor_config/legal_redline` | `VendorConfig/LegalRedline` | P0 | `LegalRedline` |
| 销售让步策略 | `vendor_config/sales_concession` | `VendorConfig/SalesConcession` | P0 | `SalesConcessionStrategy` |
| 总经理决策偏好 | `vendor_config/executive_preference` | `VendorConfig/ExecutivePreference` | P0 | `ExecutiveDecisionPreference` |

## 甲方对抗配置模块

| 菜单 | 后端建议目录 | 前端建议目录 | 优先级 | 核心实体 |
| --- | --- | --- | --- | --- |
| 甲方画像模板 | `buyer_config/profile_template` | `BuyerConfig/ProfileTemplate` | P0 | `BuyerProfileTemplate` |
| 压价策略配置 | `buyer_config/price_pressure` | `BuyerConfig/PricePressure` | P0 | `PricePressureStrategy` |
| 压周期策略配置 | `buyer_config/schedule_pressure` | `BuyerConfig/SchedulePressure` | P0 | `SchedulePressureStrategy` |
| 扩范围策略配置 | `buyer_config/scope_expansion` | `BuyerConfig/ScopeExpansion` | P0 | `ScopeExpansionStrategy` |
| 验收施压策略 | `buyer_config/acceptance_pressure` | `BuyerConfig/AcceptancePressure` | P0 | `AcceptancePressureStrategy` |
| 付款施压策略 | `buyer_config/payment_pressure` | `BuyerConfig/PaymentPressure` | P0 | `PaymentPressureStrategy` |
| 质疑话术库 | `buyer_config/challenge_script` | `BuyerConfig/ChallengeScript` | P0 | `ChallengeScript` |

## Agent 角色配置模块

| 菜单 | 后端建议目录 | 前端建议目录 | 优先级 | 核心实体 |
| --- | --- | --- | --- | --- |
| 乙方顾问 Agent | `agent_config/vendor_advisor` | `AgentConfig/VendorAdvisorAgent` | P0 | `VendorAdvisorAgent` |
| 甲方对抗 Agent | `agent_config/buyer_opponent` | `AgentConfig/BuyerOpponentAgent` | P0 | `BuyerOpponentAgent` |
| 裁判复盘 Agent | `agent_config/review_agent` | `AgentConfig/ReviewAgent` | P0 | `ReviewAgent` |
| Prompt 模板管理 | `agent_config/prompt` | `AgentConfig/PromptTemplate` | P0 | `PromptTemplate` |
| 工具权限配置 | `agent_config/tool_permission` | `AgentConfig/ToolPermission` | P0 | `ToolPermission` |
| 模型参数配置 | `agent_config/model_param` | `AgentConfig/ModelParam` | P0 | `ModelParamConfig` |
| 输出 Schema 配置 | `agent_config/output_schema` | `AgentConfig/OutputSchema` | P0 | `OutputSchemaConfig` |

## 对抗工作台模块

对抗工作台只有一个菜单和一个路由：`/deal/workbench`。下表是工作台页内模块和内部组件拆分，不生成独立菜单路由。

| 页内模块 | 后端建议目录 | 前端建议目录 | 优先级 | 核心实体 |
| --- | --- | --- | --- | --- |
| 项目导入 | `workbench/project_import` | `Workbench/ProjectImport` | P0 | `OpportunityProject` |
| 乙方初评 | `workbench/vendor_assessment` | `Workbench/VendorAssessment` | P0 | `VendorInitialAssessment` |
| 甲方压力测试 | `workbench/pressure_test` | `Workbench/PressureTest` | P0 | `BuyerPressureTest` |
| 用户介入面板 | `workbench/intervention` | `Workbench/InterventionPanel` | P0 | `UserIntervention` |
| 对抗回合记录 | `workbench/round` | `Workbench/RoundRecord` | P0 | `ConfrontationRound` |
| 方案与底线管理 | `workbench/solution_baseline` | `Workbench/SolutionBaseline` | P0 | `SolutionBaseline` |
| 最终沟通话术 | `workbench/final_script` | `Workbench/FinalScript` | P0 | `FinalCommunicationScript` |
| 决策报告 | `workbench/decision_report` | `Workbench/DecisionReport` | P0 | `IntakeDecisionReport` |

## API 约定

- 统一前缀：`/api/deal/...`，经 Vite 代理转发到后端 `9090`。
- 第一阶段所有 Agent 运行接口只做占位，返回 `jobId`、`status`、`message`、`mockResult`。
- 用户介入必须独立建模，不能覆盖原始 Agent 输出和甲方反馈。
- 每个对抗回合必须记录甲方压力类型、乙方顾问建议、用户选择、对外回复、底线变化和风险变化。
- 文件上传走 MinIO，业务记录只保存 bucket、objectName、url、hash、size、contentType。
- 向量库第一阶段先用 RedisKV 替代，实体和 key 设计见 `05-entity-plugin-design.md`。

## 基础状态枚举

| 枚举 | 建议值 |
| --- | --- |
| 项目状态 | `draft`、`assessing`、`pressure_testing`、`negotiating`、`decided`、`archived` |
| 压力类型 | `price`、`schedule`、`scope`、`acceptance`、`payment`、`quotation_challenge` |
| 乙方策略 | `hold_baseline`、`conditional_concession`、`trade_off`、`escalate`、`reject`、`custom` |
| 决策建议 | `accept`、`conditional_accept`、`pause`、`reject`、`need_executive_review` |
| Agent 状态 | `not_started`、`queued`、`running`、`succeeded`、`failed`、`mocked` |

## 数据文件

| 目录 | 内容 |
| --- | --- |
| `data/project_materials` | 项目材料样本、需求说明、招标文件、甲方反馈 |
| `data/history_projects` | 历史项目案例、报价、交付结果、复盘 |
| `data/vendor_profiles` | 乙方角色画像、能力配置、底线和偏好 |
| `data/buyer_profiles` | 甲方画像模板和对抗策略样本 |
| `data/prompts` | 乙方顾问、甲方对抗、裁判复盘 Prompt 模板 |
| `data/demo_cases` | 可复现 Demo 输入和预期输出摘要 |

## 测试重点

- 所有菜单、路由和权限码与 `04-menu-route-permission.md` 一致。
- 对抗工作台刷新后能恢复项目、回合、用户介入和底线状态。
- Agent 占位接口不会误导为真实推理结果。
- 用户编辑过的对外回复和底线调整有独立记录。
- 决策报告能追溯到项目材料、甲方压力、乙方建议、用户介入和回合记录。
