# 菜单路由与权限规划

## 命名约定

- 前端根路由：`/deal`
- 前端页面目录：`kinit-admin/src/views/DealWarRoom/`
- 前端 API 目录：`kinit-admin/src/api/deal/`
- 后端 API 前缀：`/api/deal`
- 权限码前缀：`deal:`
- 第一阶段页面只要求菜单、路由、权限码、页面骨架和基础模型。

## 菜单树

| 一级菜单 | 二级菜单 | 路由 | 权限码 | 阶段 |
| --- | --- | --- | --- | --- |
| 数据管理 | 项目材料库 | `/deal/data/materials` | `deal:data:material:view` | P0 |
| 数据管理 | 爬虫数据挖掘 | `/deal/data/crawler-mining` | `deal:data:crawler-mining:view` | P1 |
| 数据管理 | 历史项目库 | `/deal/data/history-projects` | `deal:data:history-project:view` | P0 |
| 数据管理 | 向量库管理 | `/deal/data/vector-store` | `deal:data:vector-store:view` | P1 |
| 数据管理 | 数据清洗规则 | `/deal/data/cleaning-rules` | `deal:data:cleaning-rule:view` | P1 |
| 乙方画像配置 | 乙方画像配置 | `/deal/vendor/profile-settings` | `deal:vendor:profile:view` | P0 |
| 甲方画像配置 | 甲方画像配置 | `/deal/buyer/profile-settings` | `deal:buyer:profile:view` | P0 |
| Agent 角色配置 | 模型与密钥 | `/deal/agent-config/model-providers` | `deal:agent-config:model-provider:view` | P0 |
| Agent 角色配置 | 能力编排中心 | `/deal/agent-config/capabilities` | `deal:agent-config:capability:view` | P0 |
| Agent 角色配置 | Agent 编排中心 | `/deal/agent-config/orchestration` | `deal:agent-config:orchestration:view` | P0 |
| 对抗工作台 | 对抗工作台 | `/deal/workbench` | `deal:workbench:view` | P0 |

> 乙方画像配置和甲方画像配置是一级叶子菜单，点击后直接展示画像驾驶舱。旧的能力、报价、红线、让步、压价、周期、验收、付款、质疑话术不再作为菜单入口；这些能力由画像文本、角色画像、MCP 工具和 RAG 数据范围承载。

> 对抗工作台只作为一个独立页面进入。项目需求、乙方分析、用户审批、甲方回应、多轮对话、存档读档、裁判报告都作为页内状态机承载。

## 操作权限补充

每个页面默认保留 5 类操作权限，具体可按业务裁剪。

| 操作 | 后缀 | 示例 |
| --- | --- | --- |
| 查看 | `view` | `deal:workbench:view` |
| 新增 | `create` | `deal:vendor:profile:create` |
| 编辑 | `update` | `deal:vendor:profile:update` |
| 删除 | `delete` | `deal:buyer:profile:delete` |
| 执行 | `execute` | `deal:workbench:execute` |

## 第一阶段开发顺序

1. 菜单、路由、权限码。
2. 数据管理事实资产：项目材料、历史项目、爬虫结果、向量库、清洗规则。
3. 甲乙方画像配置：数据范围选择、整体画像编辑、角色画像编辑、生成记录。
4. Agent 编排中心：乙方/甲方阵营绑定已发布画像，Agent 绑定 Runtime Profile。
5. 对抗工作台读取画像上下文运行真实 Agent。
## Real Agent Runtime 增量

Agent 能力仍归在“Agent 角色配置”下，不新增一级菜单，避免和现有五个一级菜单重复。

| 菜单 | 路由 | 组件 | 权限码 |
| --- | --- | --- | --- |
| 模型与密钥 | `/deal/agent-config/model-providers` | `views/DealWarRoom/AgentConfig/ModelProvider` | `deal:agent-config:model-provider:view` |
| 能力编排中心 | `/deal/agent-config/capabilities` | `views/DealWarRoom/AgentConfig/CapabilityCenter` | `deal:agent-config:capability:view` |
| Agent 编排中心 | `/deal/agent-config/orchestration` | `views/DealWarRoom/AgentConfig/AgentOrchestration` | `deal:agent-config:orchestration:view` |

MCP Server、MCP Tool、MCP 权限策略、Skill DAG、RAG 调度、Prompt、Schema 都收敛到“能力编排中心”。阵营画像绑定收敛到“Agent 编排中心”。
