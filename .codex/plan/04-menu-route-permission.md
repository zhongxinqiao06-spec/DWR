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
| 乙方作战配置 | 乙方角色画像 | `/deal/vendor/role-profiles` | `deal:vendor:role-profile:view` | P0 |
| 乙方作战配置 | 技术能力配置 | `/deal/vendor/technical-capabilities` | `deal:vendor:technical-capability:view` | P0 |
| 乙方作战配置 | 交付能力配置 | `/deal/vendor/delivery-capabilities` | `deal:vendor:delivery-capability:view` | P0 |
| 乙方作战配置 | 成本报价模型 | `/deal/vendor/cost-pricing-models` | `deal:vendor:cost-pricing:view` | P0 |
| 乙方作战配置 | 法务红线配置 | `/deal/vendor/legal-redlines` | `deal:vendor:legal-redline:view` | P0 |
| 乙方作战配置 | 销售让步策略 | `/deal/vendor/sales-concessions` | `deal:vendor:sales-concession:view` | P0 |
| 乙方作战配置 | 总经理决策偏好 | `/deal/vendor/executive-preferences` | `deal:vendor:executive-preference:view` | P0 |
| 甲方对抗配置 | 甲方画像模板 | `/deal/buyer/profile-templates` | `deal:buyer:profile-template:view` | P0 |
| 甲方对抗配置 | 压价策略配置 | `/deal/buyer/price-pressure-strategies` | `deal:buyer:price-pressure:view` | P0 |
| 甲方对抗配置 | 压周期策略配置 | `/deal/buyer/schedule-pressure-strategies` | `deal:buyer:schedule-pressure:view` | P0 |
| 甲方对抗配置 | 扩范围策略配置 | `/deal/buyer/scope-expansion-strategies` | `deal:buyer:scope-expansion:view` | P0 |
| 甲方对抗配置 | 验收施压策略 | `/deal/buyer/acceptance-pressure-strategies` | `deal:buyer:acceptance-pressure:view` | P0 |
| 甲方对抗配置 | 付款施压策略 | `/deal/buyer/payment-pressure-strategies` | `deal:buyer:payment-pressure:view` | P0 |
| 甲方对抗配置 | 质疑话术库 | `/deal/buyer/challenge-scripts` | `deal:buyer:challenge-script:view` | P0 |
| Agent 角色配置 | 乙方顾问 Agent | `/deal/agent-config/vendor-advisors` | `deal:agent-config:vendor-advisor:view` | P0 |
| Agent 角色配置 | 甲方对抗 Agent | `/deal/agent-config/buyer-opponents` | `deal:agent-config:buyer-opponent:view` | P0 |
| Agent 角色配置 | 裁判复盘 Agent | `/deal/agent-config/review-agents` | `deal:agent-config:review-agent:view` | P0 |
| Agent 角色配置 | Prompt 模板管理 | `/deal/agent-config/prompts` | `deal:agent-config:prompt:view` | P0 |
| Agent 角色配置 | 工具权限配置 | `/deal/agent-config/tool-permissions` | `deal:agent-config:tool-permission:view` | P0 |
| Agent 角色配置 | 模型参数配置 | `/deal/agent-config/model-params` | `deal:agent-config:model-param:view` | P0 |
| Agent 角色配置 | 输出 Schema 配置 | `/deal/agent-config/output-schemas` | `deal:agent-config:output-schema:view` | P0 |
| 对抗工作台 | 项目导入 | `/deal/workbench/project-import` | `deal:workbench:project-import:view` | P0 |
| 对抗工作台 | 乙方初评 | `/deal/workbench/vendor-assessment` | `deal:workbench:vendor-assessment:view` | P0 |
| 对抗工作台 | 甲方压力测试 | `/deal/workbench/pressure-test` | `deal:workbench:pressure-test:view` | P0 |
| 对抗工作台 | 用户介入面板 | `/deal/workbench/intervention-panel` | `deal:workbench:intervention:view` | P0 |
| 对抗工作台 | 对抗回合记录 | `/deal/workbench/round-records` | `deal:workbench:round-record:view` | P0 |
| 对抗工作台 | 方案与底线管理 | `/deal/workbench/solution-baselines` | `deal:workbench:solution-baseline:view` | P0 |
| 对抗工作台 | 最终沟通话术 | `/deal/workbench/final-scripts` | `deal:workbench:final-script:view` | P0 |
| 对抗工作台 | 决策报告 | `/deal/workbench/decision-reports` | `deal:workbench:decision-report:view` | P0 |

## 操作权限补充

每个页面默认保留 5 类操作权限，具体可按业务裁剪。

| 操作 | 后缀 | 示例 |
| --- | --- | --- |
| 查看 | `view` | `deal:workbench:project-import:view` |
| 新增 | `create` | `deal:vendor:role-profile:create` |
| 编辑 | `update` | `deal:vendor:legal-redline:update` |
| 删除 | `delete` | `deal:buyer:challenge-script:delete` |
| 执行 | `execute` | `deal:workbench:pressure-test:execute` |

## 第一阶段开发顺序

1. 菜单、路由、权限码。
2. 对抗工作台页面骨架和项目状态流转。
3. 乙方作战配置基础模型和页面骨架。
4. 甲方对抗配置基础模型和页面骨架。
5. Agent 角色配置基础模型和接口占位。
6. 数据管理的项目材料库和历史项目库。
7. 爬虫、向量库、清洗规则保留空态和模型占位。
