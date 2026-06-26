# 代码规范

## 通用原则

- 优先沿用 kinit 现有分层、命名和工具链，避免在同一仓库里出现第二套框架习惯。
- 每个业务函数要能说明输入、输出和失败路径；Agent 逻辑尤其要保留可审计状态。
- 新增业务代码只放在 DealWarRoom 相关目录，不直接污染 `vadmin` 基础能力。
- 敏感配置必须来自环境变量或本地配置文件，不写入仓库。

## Python / FastAPI

- 业务模块放入 `kinit-api/apps/deal/`，按 `models`、`schemas`、`params`、`crud`、`views`、`services`、`agent` 拆分。
- API 入参和出参使用 Pydantic Schema；不要直接返回 ORM 对象或裸字典堆叠。
- 数据库访问集中在 `crud.py` 或明确的 repository/service 层，路由函数只做鉴权、参数转换和调用编排。
- Agent 回合状态必须持久化，不能只依赖内存上下文。
- 对外部 LLM、解析器、向量库等依赖做 adapter 封装，便于 Demo fallback 和私有化替换。
- 异常使用统一响应结构，避免在接口中直接抛出未处理异常。

## TypeScript / Vue

- 新页面放入 `kinit-admin/src/views/DealWarRoom/`，新接口放入 `kinit-admin/src/api/deal/`。
- 页面状态优先本地组合式函数或 Pinia；不要把长流程状态塞进零散组件 props。
- 复杂页面按工作流拆：导入、条款、画像、内部会议、谈判、审计、报告。
- 表格、表单、状态标签优先复用现有组件和 Element Plus 模式。
- TypeScript 类型放在对应 API 或页面 `types.ts` 中，核心数据结构与后端 schema 保持字段语义一致。

## 数据与样本

- `data/contracts/` 只放脱敏合同、公开模板或短样本。
- `data/role_profiles/` 使用 JSON/YAML 表达角色目标、KPI、红线、让步空间、风险敏感度和输出格式。
- `data/redlines/` 放企业红线策略，必须能映射到条款类型和触发条件。
- `data/demo_cases/` 放可复现 Demo 输入与期望输出摘要。

## 提交前检查

- 后端：至少运行目标模块的 import/compile 检查；有测试时运行相关测试。
- 前端：改动页面或类型时运行 `pnpm ts:check`，样式/组件改动运行对应 lint。
- 文档：README、`.codex/plan` 与实际目录或命令保持一致。
