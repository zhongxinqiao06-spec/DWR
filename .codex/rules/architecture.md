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
├─ data/             # 项目材料、历史项目、爬虫数据、向量库、清洗规则
├─ vendor_config/    # 乙方角色、技术能力、交付能力、成本报价、法务红线、销售让步、总经理偏好
├─ buyer_config/     # 甲方画像、压价、压周期、扩范围、验收施压、付款施压、质疑话术
├─ agent_config/     # 乙方顾问 Agent、甲方对抗 Agent、裁判复盘 Agent、Prompt、工具、模型、Schema
├─ workbench/        # 项目导入、乙方初评、甲方压力测试、用户介入、回合、底线、话术、报告
├─ agent/            # Agent Runtime、工具调用、Trace
└─ views.py          # 路由聚合或分路由导出
```

## 前端推荐页面

```text
kinit-admin/src/views/DealWarRoom/
├─ Data/
├─ VendorConfig/
├─ BuyerConfig/
├─ AgentConfig/
└─ Workbench/
   ├─ ProjectImport.vue
   ├─ VendorAssessment.vue
   ├─ PressureTest.vue
   ├─ InterventionPanel.vue
   ├─ RoundRecord.vue
   ├─ SolutionBaseline.vue
   ├─ FinalScript.vue
   └─ DecisionReport.vue
```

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
