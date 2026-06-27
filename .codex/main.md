# DealWarRoom Codex 协作入口

本目录用于沉淀 Codex 在本仓库里的长期上下文：工程边界、代码规范、常用技能和按需求拆分的开发计划。每次进入新任务时，先读本文件，再按任务类型跳转到 `rules/`、`skills/` 或 `plan/`。

## 项目定位

DealWarRoom 是面向乙方的软件项目接单与甲方对抗推演 Agent。真实用户属于乙方阵营，系统模拟甲方压价、压周期、扩范围、卡验收、压付款、质疑报价等对抗动作，并由乙方顾问 Agent 支持接单决策。

核心目标是帮助乙方在正式报价、投标、谈判或签约前看清楚：

- 这个项目能不能接，是否有条件接。
- 报价底线、周期底线、范围边界、付款底线和法务红线在哪里。
- 面对甲方施压时，技术、交付、财务、法务、销售和总经理分别怎么看。
- 下一轮对甲方怎么回复，哪些让步必须交换对价。

## 当前技术底座

- 后端：`kinit-api`，FastAPI + Pydantic + SQLAlchemy 2.0 + MySQL，并已有认证、权限、日志、文件、CRUD 生成等基础能力。
- 前端：`kinit-admin`，Vue3 + TypeScript + Vite + Element Plus，用于 PC 对抗工作台。
- 任务服务：`kinit-task`，APScheduler + Redis + MongoDB，可承载异步解析、长流程 Agent 回合、报告生成等任务。
- 移动端：`kinit-uni`，UniApp 骨架，暂列 P2。
- 基础设施：`docker-compose.yml` 管理 API、Admin、Task、Redis、MongoDB、MySQL。

## 推荐业务落点

- 后端业务包：`kinit-api/apps/deal/`
- 数据管理：`kinit-api/apps/deal/data/`
- 乙方作战配置：`kinit-api/apps/deal/vendor_config/`
- 甲方对抗配置：`kinit-api/apps/deal/buyer_config/`
- Agent 角色配置：`kinit-api/apps/deal/agent_config/`
- 对抗工作台：`kinit-api/apps/deal/workbench/`
- Agent 运行时：`kinit-api/apps/deal/agent/`
- 前端页面：`kinit-admin/src/views/DealWarRoom/`
- 前端 API：`kinit-admin/src/api/deal/`
- 项目材料样本：`data/project_materials/`
- 乙方画像与底线：`data/vendor_profiles/`
- 甲方画像与施压策略：`data/buyer_profiles/`
- 历史项目案例：`data/history_projects/`
- Demo 案例：`data/demo_cases/`

## 工作顺序

1. 涉及工程改动时，先读 `rules/code-style.md` 与 `rules/architecture.md`。
2. 涉及项目接单、甲方对抗、Agent、Demo、报告时，读 `skills/contract-agent-workflow.md`。
3. 涉及前端工作台时，读 `skills/frontend-workbench.md`。
4. 涉及后端 FastAPI 或 kinit 迁移时，读 `skills/kinit-development.md`。
5. 拆任务或排优先级时，读 `plan/00-product-scope.md`、`plan/01-48h-mvp.md`、`plan/02-module-breakdown.md`。
6. 涉及菜单、路由、权限码时，读 `plan/04-menu-route-permission.md`。
7. 涉及表结构、实体、插件或向量库替代方案时，读 `plan/05-entity-plugin-design.md`。

## 关键边界

- 不提供最终法律意见，所有输出都是供法务、财务、销售、交付和管理层审核的辅助建议。
- 不自动对外发送甲方沟通内容，不代表乙方承诺，不自动接受项目或签署合同。
- 真实项目材料、报价、客户信息必须脱敏，敏感数据不得进入可公开仓库。
- Agent 每轮必须保留 Trace：项目材料、甲方反馈、乙方顾问建议、用户介入、底线变化、裁判复盘和最终建议。
