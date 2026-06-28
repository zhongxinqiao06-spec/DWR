# 架构规则

## 分层边界

DealWarRoom 业务层建立在 kinit 基础能力之上：

- `vadmin`：保留为后台基础能力，包括用户、角色、菜单、日志、系统配置、文件等。
- `deal`：新增业务域，承载乙方项目接单、甲方对抗推演、Agent 配置、用户介入、回合记录和决策报告。
- `core`：保留通用框架能力，除非确有跨业务需要，不在这里放业务规则。
- `utils`：只放无业务状态的工具函数；Agent 编排不放在 `utils`。

## 后端推荐模块

```text
kinit-api/apps/deal/
├─ data/             # 项目材料、历史项目、爬虫数据、向量库、清洗规则等事实资产
├─ vendor_config/    # 乙方画像配置入口：数据范围、整体画像、角色画像
├─ buyer_config/     # 甲方画像配置入口：数据范围、整体画像、角色画像
├─ agent_config/     # Agent、Runtime Profile、模型、Prompt、SkillDAG、MCP、RAG、阵营画像绑定
├─ agent_runtime/    # 模型调度、Skill/MCP/RAG 执行、SSE 事件、画像上下文装配
├─ workbench/        # 项目导入、对抗会话、用户审批、回合、存档、报告
└─ views.py          # 路由聚合或分路由导出
```

## 前端推荐页面

```text
kinit-admin/src/views/DealWarRoom/
├─ Data/                                # 数据资产管理
├─ VendorConfig/OperationSettings.vue   # 乙方画像配置
├─ BuyerConfig/OperationSettings.vue    # 甲方画像配置
├─ AgentConfig/                         # 编排中心、模型与密钥、能力编排中心
└─ Workbench/Workbench.vue              # 单页对抗工作台
```

## 画像上下文边界

- 数据管理只提供事实资产，不直接决定 Agent 行为。
- 甲乙方画像配置是一级叶子菜单，只负责选择哪些数据可被模型、MCP、RAG 使用，并生成可编辑、可发布的整体画像和角色画像。
- Agent 编排中心只按阵营绑定一套已发布画像；单个 Agent 不再单独选择画像。
- Runtime 根据 Agent 阵营和角色类型自动匹配角色画像，并把 `camp_profile_id`、`role_profile_id`、`data_scope` 写入事件。
- 旧的技术能力、报价、红线、让步、压价、周期、验收、付款、质疑话术等规则表不再作为作战配置入口。

## 状态机

每个项目至少包含以下状态：

1. `draft`：项目已创建，材料可继续补充。
2. `assessing`：乙方初评中或已有占位结果。
3. `pressure_testing`：甲方压力测试中或已有压力项。
4. `intervening`：用户正在修改底线、补充反馈或编辑回复。
5. `negotiating`：对抗回合进行中。
6. `script_ready`：最终沟通话术已生成或已编辑。
7. `reported`：接单决策报告已生成。
8. `archived`：项目归档。

状态迁移必须写入 Trace，失败时可回放和重试。

## Agent 编排规则

- 乙方顾问 Agent 只提供建议，不直接对甲方作出承诺。
- 甲方对抗 Agent 只模拟压力和质疑，不代表真实甲方意见。
- 用户介入必须独立保存，不能覆盖 Agent 原始输出。
- 裁判复盘 Agent 不站队，只评估利润、交付风险、法务风险、成交概率、红线突破和沟通质量。
- 报告 Agent 只整理过程和结论，不新增未经 Trace 支撑的承诺。
