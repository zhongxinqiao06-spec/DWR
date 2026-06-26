# DealWarRoom

DealWarRoom 是面向 ToB 软件项目签约前的合同红蓝攻防 Agent 工作台。它不是单点合同审查器，而是把销售、法务、交付、总经理等角色放进同一份合同上下文里，提前推演付款、验收、违约、知识产权、需求变更等高冲突条款，输出让步路径、红线风险、成交概率和总经理决策建议。

当前仓库已迁入 [vvandk/kinit](https://github.com/vvandk/kinit) 的工程骨架，作为后台管理、权限、文件、日志、任务调度和 Docker 环境的启动模板。后续 DealWarRoom 业务模块将在这个骨架上增量建设。

## 当前架构

```text
deal-war-room/
├─ kinit-api/          # FastAPI 后端：认证、权限、文件、日志、CRUD、后续 Agent API
├─ kinit-admin/        # Vue3 + TypeScript + Vite + Element Plus 管理端
├─ kinit-task/         # APScheduler 任务服务，依赖 Redis 队列与 MongoDB 记录
├─ kinit-uni/          # UniApp 移动端骨架，当前先作为后续移动端预留
├─ docker_env/         # Dockerfile、Nginx、Redis、MongoDB、MySQL 配置
├─ images/             # kinit 原始演示图片资源
├─ data/               # DealWarRoom 本地样本、画像、红线、Demo 数据
├─ .codex/             # Codex 协作规范、常用技能、开发计划
├─ docker-compose.yml  # API/Admin/Task/Redis/Mongo/MySQL 编排
└─ README.md
```

## 业务目标

MVP 主链路：

```text
合同导入 -> 争议条款识别 -> 红蓝角色画像 -> 阵营内部会议
        -> 红蓝主 Agent 多轮谈判 -> 裁判审计 -> 决策报告
```

P0 优先聚焦 4 类条款：付款、验收、违约责任、知识产权/IP。角色侧先落地甲方采购/法务/技术/总经理与乙方销售/法务/开发交付/总经理。

## 启动命令

### 1. Docker 一键启动基础设施

```bash
docker compose up -d kinit-redis kinit-mongo kinit-mysql kinit-minio
```

如需连同后端、前端 Nginx、任务服务一起启动：

```bash
docker compose up -d
```

默认端口：

- 后端 API：`http://127.0.0.1:9090`
- API 文档：`http://127.0.0.1:9090/docs`
- 前端 Nginx：`http://127.0.0.1`
- MySQL：`3306`
- Redis：`6379`，本地开发默认无密码
- MongoDB：`27017`
- MinIO S3 API：`http://127.0.0.1:9000`
- MinIO Console：`http://127.0.0.1:9002`
- MinIO 默认账号/密码：`minioadmin` / `minioadmin`

### 2. 后端本地开发

```bash
cd kinit-api
python -m venv .venv
.venv\Scripts\activate
pip3 install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple/
python main.py run --host 0.0.0.0 --port 9090
```

初始化数据或迁移：

```bash
cd kinit-api
python main.py init --env dev
python main.py migrate --env dev
```

注意：执行初始化/迁移前确认 `kinit-api/application/settings.py` 的 `DEBUG` 与目标环境一致。

### 3. 管理端本地开发

```bash
cd kinit-admin
pnpm install
pnpm dev
```

常用检查与构建：

```bash
pnpm ts:check
pnpm lint:eslint
pnpm build:pro
pnpm serve:pro
```

### 4. 任务服务

```bash
cd kinit-task
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### 5. 移动端骨架

`kinit-uni` 为 UniApp 项目，建议用 HBuilderX 打开运行。当前 DealWarRoom MVP 先以 PC 工作台为主，移动端暂列 P2。

## Codex 协作入口

- `.codex/main.md`：项目协作总入口
- `.codex/rules/`：代码规范、架构边界、安全与数据规则
- `.codex/skills/`：常用开发技能卡
- `.codex/plan/`：按需求拆分的产品与工程计划

## 开发约定

- 先沿用 kinit 的 `apps/vadmin`、`core`、`utils`、`scripts` 分层，不在业务代码里重复造框架层。
- DealWarRoom 新业务建议放入 `kinit-api/apps/deal/`，前端页面建议放入 `kinit-admin/src/views/DealWarRoom/`。
- 合同原文、脱敏样本、角色画像、红线策略和 Demo 案例放入 `data/`，敏感真实合同只保留脱敏版本。
- Agent 输出必须可追溯：每轮保存输入、角色意见、红线触发、让步项、裁判评分和最终报告。
- 文件上传默认使用 MinIO，配置位于 `kinit-api/application/config/development.py` 与 `production.py` 的 `MINIO_STORAGE`。

## MVP 验收口径

1. 可导入或选择一份脱敏 ToB 软件合同样本。
2. 系统识别付款、验收、违约、IP 四类高冲突条款。
3. 红蓝双方各 4 个角色展示 KPI、红线、可让步项与否决权。
4. 阵营内部会议输出结构化立场、风险、建议和交换条件。
5. 红蓝主 Agent 完成 2-3 轮攻防并记录让步轨迹。
6. 裁判 Agent 输出红线校验、风险评分、成交概率和下一轮策略。
7. 生成总经理决策建议、条款草案、谈判纪要和法务审核清单。
