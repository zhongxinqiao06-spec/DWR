# Skill: kinit 骨架开发

## 适用场景

当任务涉及 kinit-api、kinit-admin、kinit-task、docker-compose、后台权限或 CRUD 骨架改造时使用本技能。

## 后端操作

- 新业务不要改 `apps/vadmin`，除非是在接入菜单、权限或后台系统能力。
- 先在 `kinit-api/apps/deal/` 创建业务模块，再在 `application/urls.py` 注册路由。
- Schema 放 `schemas/`，查询参数放 `params/`，数据库模型放 `models/`，数据库访问放 `crud.py`。
- 需要长任务时，优先考虑 `kinit-task` 与 Redis/MongoDB，而不是在 HTTP 请求里阻塞等待。

## 前端操作

- 业务页面放 `kinit-admin/src/views/DealWarRoom/`。
- API 封装放 `kinit-admin/src/api/deal/`。
- 路由与菜单优先走 kinit 原有动态菜单/权限体系；Demo 阶段可先用静态路由验证页面。
- 工作流页面必须能从案例 ID 恢复状态，不要只依赖当前浏览器内存。

## 常用命令

```bash
cd kinit-api
python main.py run --host 0.0.0.0 --port 9090
python main.py init --env dev
python main.py migrate --env dev
```

```bash
cd kinit-admin
pnpm install
pnpm dev
pnpm ts:check
pnpm build:pro
```

```bash
docker compose up -d kinit-redis kinit-mongo kinit-mysql
docker compose up -d
```

## 注意点

- kinit 默认配置里存在本地演示账号、默认密钥和默认数据库密码，生产前必须替换。
- 当前 Docker service 名仍沿用 `kinit-*`，短期保留以降低迁移风险。
- 迁移业务名时先改 README/文档和新增业务模块，不急于大范围重命名基础框架。
