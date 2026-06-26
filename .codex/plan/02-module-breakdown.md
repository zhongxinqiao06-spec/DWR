# 工程模块拆分

## 后端模块

| 模块 | 目录建议 | P0 目标 |
| --- | --- | --- |
| 案例管理 | `apps/deal/case` | 创建案例、读取案例状态、流程推进 |
| 合同导入 | `apps/deal/contract` | 样本选择、文本保存、段落编号 |
| 条款识别 | `apps/deal/clause` | 识别付款/验收/违约/IP，生成冲突地图 |
| 角色画像 | `apps/deal/roles` | 加载红蓝 8 角色，支持参数调整 |
| 内部会议 | `apps/deal/meeting` | 角色输出立场、风险、建议、交换条件 |
| 谈判回合 | `apps/deal/negotiation` | 2-3 轮攻防，保存让步轨迹 |
| 裁判审计 | `apps/deal/judge` | 红线校验、风险评分、成交概率 |
| 决策报告 | `apps/deal/report` | 生成总经理建议、条款草案、纪要 |

## 前端模块

| 页面 | P0 目标 |
| --- | --- |
| Dashboard | 案例列表、最近风险、进入作战室 |
| ContractImport | 选择样本、显示合同摘要、触发识别 |
| ClauseMap | 高冲突条款卡片、冲突等级、角色参与 |
| RoleProfile | 红蓝角色画像、KPI、红线、可让步项 |
| InternalMeeting | 阵营内部意见对照 |
| NegotiationBattle | 多轮攻防时间线、让步交换轨迹 |
| JudgeAudit | 风险评分、红线触发、成交概率、下一轮策略 |
| DecisionReport | 总经理建议、条款草案、法务清单、导出入口 |

## 数据文件

| 目录 | 内容 |
| --- | --- |
| `data/contracts` | 脱敏合同样本与公开模板 |
| `data/role_profiles` | 红蓝角色画像 |
| `data/redlines` | 企业红线与触发规则 |
| `data/demo_cases` | 可复现 Demo 输入和预期输出摘要 |

## 测试重点

- 条款识别规则是否覆盖四类 P0 条款。
- 红线触发是否准确，不被战略客户参数直接覆盖。
- 谈判回合是否可回放。
- 报告内容是否全部来自 Trace。
- 前端刷新后是否能恢复案例状态。
