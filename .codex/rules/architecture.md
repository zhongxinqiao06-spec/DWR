# 架构规则

## 分层边界

DealWarRoom 业务层建立在 kinit 基础能力之上：

- `vadmin`：保留为后台基础能力，包括用户、角色、菜单、日志、系统配置、文件等。
- `deal`：新增业务域，承载合同作战室、条款、角色、谈判、审计、报告。
- `core`：保留通用框架能力，除非确有跨业务需要，不在这里放业务规则。
- `utils`：只放无业务状态的工具函数；Agent 编排不放在 `utils`。

## 后端推荐模块

```text
kinit-api/apps/deal/
├─ contract/       # 合同导入、文本抽取、样本管理
├─ clause/         # 条款识别、冲突等级、条款类型
├─ roles/          # 红蓝角色画像、KPI、红线、权重
├─ meeting/        # 阵营内部会议
├─ negotiation/    # 红蓝主 Agent 回合、让步轨迹
├─ judge/          # 裁判审计、风险评分、成交概率
├─ report/         # 决策报告、条款草案、纪要
├─ agent/          # Agent Runtime、工具调用、Trace
└─ views.py        # 路由聚合或分路由导出
```

## 前端推荐页面

```text
kinit-admin/src/views/DealWarRoom/
├─ Dashboard.vue
├─ ContractImport.vue
├─ ClauseMap.vue
├─ RoleProfile.vue
├─ InternalMeeting.vue
├─ NegotiationBattle.vue
├─ JudgeAudit.vue
└─ DecisionReport.vue
```

## 状态机

每个案例至少包含以下状态：

1. `imported`：合同已导入，原文或样本可读取。
2. `clauses_identified`：争议条款已识别。
3. `roles_loaded`：红蓝角色画像已加载。
4. `internal_meeting_done`：双方内部意见已生成。
5. `negotiating`：主 Agent 正在多轮攻防。
6. `judged`：裁判审计完成。
7. `reported`：最终报告生成。

状态迁移必须写入 Trace，失败时可回放和重试。

## Agent 编排规则

- 角色 Agent 只在阵营内部发言，不直接对外谈判。
- 红方主 Agent 汇总甲方采购、法务、技术、总经理意见后对外谈判。
- 蓝方主 Agent 汇总乙方销售、法务、开发/交付、总经理意见后对外谈判。
- 裁判 Agent 不站队，只做红线校验、条款清晰度、风险评分、成交概率和下一轮策略。
- 报告 Agent 只整理过程和结论，不新增未经 Trace 支撑的承诺。
