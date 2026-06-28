# 甲乙方画像配置中心重构

## 核心口径

- 数据管理保存事实资产：项目材料、爬虫结果、历史项目、向量集合、清洗规则。
- 画像配置只选择哪些事实资产可被模型、MCP、RAG 使用，并基于这些数据生成整体画像和角色画像。
- Agent 编排中心只按阵营绑定一套已发布画像；Agent 运行时按自己的角色自动取角色画像。
- 旧的作战规则配置表和菜单不再作为运行上下文来源。

## 菜单

| 一级菜单 | 子页面 | 路由 |
| --- | --- | --- |
| 乙方画像配置 | 乙方画像配置 | `/deal/vendor/profile-settings` |
| 甲方画像配置 | 甲方画像配置 | `/deal/buyer/profile-settings` |
| Agent 角色配置 | Agent 编排中心 | `/deal/agent-config/orchestration` |

## 表结构

- `deal_camp_profile`：阵营整体画像版本。
- `deal_camp_profile_data_scope`：画像可用数据源范围。
- `deal_role_profile_snapshot`：基于整体画像生成并可编辑的角色画像快照。
- `deal_profile_generation_run`：画像生成记录。
- `deal_agent_orchestration_binding`：乙方/甲方当前启用画像绑定。

## Runtime 流程

1. 根据场景确定阵营：乙方分析使用 vendor，甲方回应使用 buyer。
2. 读取 `deal_agent_orchestration_binding` 当前启用画像。
3. 按 Agent 的 `advisor_type` 或甲方角色匹配角色画像。
4. 将整体画像、角色画像、data scope 注入 Prompt、MCP run_context 和 RAG collection 过滤。
5. 在 SSE 事件写入 `camp_profile_id`、`role_profile_id`、`data_scope`，方便工作台追踪。

## 清理项

- 删除旧 operation profile 相关表、接口、页面文案。
- 删除旧乙方能力/报价/红线/让步和甲方压价/周期/范围/验收/付款/质疑菜单入口。
- 乙方画像配置和甲方画像配置升为一级叶子菜单，不再套同名子菜单。
- 保留 seed 顶部 DROP 旧表，只用于清理历史本地库，不再创建旧表。
