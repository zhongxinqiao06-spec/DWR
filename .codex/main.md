# DealWarRoom Codex 协作入口

本目录用于沉淀 Codex 在本仓库里的长期上下文：工程边界、代码规范、常用技能和按需求拆分的开发计划。每次进入新任务时，先读本文件，再按任务类型跳转到 `rules/`、`skills/` 或 `plan/`。

## 项目定位

DealWarRoom 是 ToB 软件项目签约前的合同红蓝攻防 Agent 工作台。核心目标是帮助企业在正式对外谈判或签署前，看清楚：

- 哪些条款不能让。
- 哪些条款可以让，但必须交换对价。
- 哪些风险需要销售、法务、交付、总经理共同拍板。
- 当前合同是否值得签，以及下一轮谈判应该怎么打。

## 当前技术底座

- 后端：`kinit-api`，FastAPI + Pydantic + SQLAlchemy 2.0 + MySQL，并已有认证、权限、日志、文件、CRUD 生成等基础能力。
- 前端：`kinit-admin`，Vue3 + TypeScript + Vite + Element Plus，用于 PC 合同作战室。
- 任务服务：`kinit-task`，APScheduler + Redis + MongoDB，可承载异步解析、长流程 Agent 回合、报告生成等任务。
- 移动端：`kinit-uni`，UniApp 骨架，暂列 P2。
- 基础设施：`docker-compose.yml` 管理 API、Admin、Task、Redis、MongoDB、MySQL。

## 推荐业务落点

- 后端业务包：`kinit-api/apps/deal/`
- Agent 运行时：`kinit-api/apps/deal/agent/`
- 条款识别：`kinit-api/apps/deal/clause/`
- 角色画像：`kinit-api/apps/deal/roles/`
- 谈判回合：`kinit-api/apps/deal/negotiation/`
- 裁判审计：`kinit-api/apps/deal/judge/`
- 报告生成：`kinit-api/apps/deal/report/`
- 前端页面：`kinit-admin/src/views/DealWarRoom/`
- 前端 API：`kinit-admin/src/api/deal/`
- 本地样本：`data/contracts/`
- 角色画像：`data/role_profiles/`
- 企业红线：`data/redlines/`
- Demo 案例：`data/demo_cases/`

## 工作顺序

1. 涉及工程改动时，先读 `rules/code-style.md` 与 `rules/architecture.md`。
2. 涉及合同、Agent、Demo、报告时，读 `skills/contract-agent-workflow.md`。
3. 涉及前端工作台时，读 `skills/frontend-workbench.md`。
4. 涉及后端 FastAPI 或 kinit 迁移时，读 `skills/kinit-development.md`。
5. 拆任务或排优先级时，读 `plan/00-product-scope.md` 与 `plan/01-48h-mvp.md`。

## 关键边界

- 不提供最终法律意见，所有输出都是“供法务/管理层审核”。
- 不自动对外发送谈判内容，不代表企业承诺，不自动签署合同。
- 真实合同必须脱敏，敏感数据不得进入可公开仓库。
- Agent 每轮必须保留 Trace：合同片段、角色意见、让步项、红线触发、裁判评分、最终建议。
