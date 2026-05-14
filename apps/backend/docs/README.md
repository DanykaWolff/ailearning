# Backend 开发文档

> 详细架构设计请参考：[architecture.md](./architecture.md)

## 快速启动

```bash
# 在 Monorepo 根目录执行（推荐）
task dev-backend

# 或在 apps/backend 目录下直接执行
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

访问：
- API 文档：http://localhost:8000/docs
- 健康检查：http://localhost:8000/health

## 数据库迁移

```bash
# 创建迁移文件（检测 Model 变更自动生成）
task migrate-create -- "描述"

# 执行迁移
task migrate

# 回滚一个版本
task migrate-down
```

## 新增功能的标准流程

```
1. 在 app/modules/{模块}/models.py 定义 SQLAlchemy Model
2. 在 app/modules/{模块}/repository.py 封装数据访问操作
3. 运行 task migrate-create -- "描述" 生成迁移文件
4. 在 app/modules/{模块}/schemas/ 定义 Pydantic Schema（请求/响应）
5. 在 app/modules/{模块}/service.py 实现业务逻辑
6. 在 app/modules/{模块}/routers/ 创建路由，通过依赖注入调用 service
7. 在 app/main.py 中注册路由
8. 运行 task export-openapi 同步接口契约到 contracts/openapi-admin.json 与 contracts/openapi-mobile.json
```

## 核心目录说明

| 目录/文件 | 职责 |
|-----------|------|
| `app/main.py` | FastAPI 应用入口、中间件挂载、路由聚合 |
| `app/core/` | 全局基础设施（config, database, redis, security, logger, exceptions, responses, pagination, dependencies） |
| `app/clients/` | 第三方服务封装（OpenAI, OSS, SMS, Email） |
| `app/shared/` | 跨模块共享代码（constants, enums, utils） |
| `app/middleware/` | HTTP 中间件（trace, logging, auth, cors） |
| `app/workers/` | 异步任务（ARQ）和定时任务 |
| `app/modules/` | 业务模块（垂直切片：models, repository, service, schemas, routers, prompts） |
| `alembic/` | 数据库迁移文件 |
| `tests/` | 自动化测试（unit, integration, fixtures） |

## 分层职责

- **models.py**：SQLAlchemy ORM 表映射，禁止包含业务逻辑
- **repository.py**：封装所有数据库 CRUD 操作
- **service.py**：核心业务逻辑编排层，聚合 Repository、Redis、Clients
- **schemas/**：Pydantic v2 Schema，定义 API 输入输出契约
- **routers/**：接口层，仅负责参数校验和调用 Service
- **prompts/**：AI 模块的 Prompt 模版（按版本管理）

## 技术栈

| 库 | 版本 | 用途 |
|----|------|------|
| FastAPI | 最新 | Web 框架 |
| SQLAlchemy | 2.x (async) | ORM |
| asyncmy | 最新 | MySQL 异步驱动 |
| Alembic | 最新 | 数据库迁移 |
| Pydantic | v2 | 数据校验和 Schema |
| PyJWT | 最新 | JWT 认证 |
| bcrypt | 最新 | 密码哈希 |
| pydantic-settings | 最新 | 环境变量配置 |
| uv | 最新 | 包与环境管理 |
| loguru | 最新 | 异步日志 |
| arq | 最新 | 异步任务队列 |
| tenacity | 最新 | 重试机制 |

## 开发规范

1. **严格分层**：Router → Service → Repository → Model
2. **依赖注入**：通过 `core/dependencies.py` 统一管理
3. **异步优先**：所有 DB 操作使用 async/await
4. **统一响应**：使用 `core/responses.py` 标准响应结构
5. **全链路追踪**：每个请求自动生成 trace_id
6. **错误处理**：使用 `tenacity` 实现重试策略
7. **Prompt 管理**：禁止硬编码，使用 `prompts/` 目录按版本管理
8. **测试覆盖**：单元测试（Mock）+ 集成测试（真实 DB）

## 当前基础设施状态

- Redis 当前业务暂不强依赖，但 `core/redis.py` 和 `workers/` 已预置，开发测试地址为 `redis://172.18.0.240:6379/44`。
- OpenAPI 契约通过 `task export-openapi` 直接从 FastAPI app 导出为双端契约：`contracts/openapi-admin.json` 与 `contracts/openapi-mobile.json`。
- Docker 构建基于 `uv`、`pyproject.toml` 和 `uv.lock`，不再使用 `requirements.txt`。

## 环境变量

复制 `.env.example` 为 `.env` 并填入实际值。

⚠️ **绝不提交 `.env` 到 Git**
