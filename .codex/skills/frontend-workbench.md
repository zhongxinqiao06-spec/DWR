# Skill: 前端合同作战室

## 适用场景

当任务涉及 Vue 工作台页面、合同导入流程、谈判可视化、裁判审计面板或决策报告页面时使用本技能。

## 页面拆分

- `Dashboard`：案例列表、风险概览、最近谈判、待决策事项。
- `ContractImport`：上传/选择样本、展示解析状态和合同基础信息。
- `ClauseMap`：付款、验收、违约、IP 条款卡片和冲突等级。
- `RoleProfile`：红方/蓝方角色画像、KPI、红线、让步空间。
- `InternalMeeting`：双方内部会议结构化输出。
- `NegotiationBattle`：2-3 轮攻防、让步轨迹、关键话术。
- `JudgeAudit`：红线触发、风险评分、成交概率、下一轮策略。
- `DecisionReport`：总经理建议、条款草案、谈判纪要、法务审核清单。

## 设计原则

- 这是业务工作台，不做营销首页。
- 信息密度要高，但保持清晰扫描：左侧流程导航，中间主工作区，右侧状态/风险摘要。
- 风险、红线、成交概率、让步交换条件要有统一视觉语言。
- 操作按钮使用明确命令：导入、识别、开始会议、开始谈判、裁判审计、生成报告。

## 前端状态

最小状态包括：

```ts
type CaseStage =
  | 'imported'
  | 'clauses_identified'
  | 'roles_loaded'
  | 'internal_meeting_done'
  | 'negotiating'
  | 'judged'
  | 'reported'
```

页面必须从后端案例状态恢复，不把关键业务状态只存在 Pinia 或 localStorage。
