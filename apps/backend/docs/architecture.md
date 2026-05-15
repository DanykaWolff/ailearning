# EduPlay Backend 最终推荐架构（当前阶段最佳实践）

本文档详述 EduPlay 后端项目（FastAPI）的技术架构设计。本项目采用 **轻量级模块化单体 (Modular Monolith)** 理念，通过明确的分层职责和标准化的开发规范，实现高性能、易测试且适合 AI 业务长期演进的架构形态。

---

## 技术栈

| 库 | 版本 | 用途 |
|----|------|------|
| FastAPI | 最新 | Web 框架 |
| SQLAlchemy | 2.x (async) | ORM |
| asyncmy | 最新 | MySQL 异步高性能驱动 |
| Alembic | 最新 | 数据库迁移 |
| Pydantic | v2 | 数据校验和 Schema |
| PyJWT | 最新 | JWT 认证 |
| bcrypt | 最新 | 密码哈希 |
| pydantic-settings | 最新 | 环境变量配置 |
| uv | 最新 | 下一代极速包与环境管理 |
| loguru | 最新 | 工业级异步日志 |
| arq | 最新 | 基于 Redis 的异步任务队列（当前业务预置，暂不强依赖） |
| tenacity | 最新 | 重试机制 |

---

## 1. 项目目录结构 (Project Structure)

### 1.1 根目录视图
```text
. (Backend Root)
├── app/                           # 🚀 后端核心代码 (见下方详细树状图)
├── tests/                         # 🧪 自动化测试 (按测试类型组织)
├── alembic/                       # 📦 Alembic 数据库迁移文件
├── docs/                          # � 架构文档
├── .venv/                         # Python 虚拟环境 (uv 管理)
├── alembic.ini                    # Alembic 配置文件
├── pyproject.toml                 # uv 项目配置与依赖管理
├── uv.lock                        # uv 锁定文件
├── Dockerfile                     # Docker 镜像构建
├── .env.example                   # 环境变量模板
└── CLAUDE.md                      # AI 开发上下文
```

**说明**：
- 本项目使用 **uv** 作为包管理工具，不再使用 `requirements.txt`
- 数据库迁移文件存放在 `alembic/` 目录（由 Alembic 自动管理）
- 部署相关任务通过 Monorepo 根目录的 `Taskfile.yml` 统一执行
- Redis 当前作为基础设施能力预置，开发测试地址为 `redis://172.18.0.240:6379/44`，当前业务功能不强依赖 Redis 在线。

### 1.2 App 内部树状图
```text
app/
├── core/                          # 🚦 全局基础设施（无业务逻辑）
│   ├── config.py                  # 环境变量配置 (pydantic-settings)
│   ├── database.py                # SQLAlchemy Async Session & 引擎池
│   ├── redis.py                   # Redis 连接池
│   ├── security.py                # JWT / Password Hash / 加密工具
│   ├── logger.py                  # Loguru 日志配置
│   ├── exceptions.py              # 全局异常定义 (BusinessException)
│   ├── responses.py               # 统一标准响应结构
│   ├── pagination.py              # Cursor (游标) 分页标准
│   └── dependencies.py            # FastAPI 依赖注入工厂函数
│
├── clients/                       # 🔌 第三方服务封装 (对外集成)
│   ├── openai_client.py           # AI 核心调用 (Retry, Timeout, Fallback)
│   ├── storage_client.py          # OSS/S3 存储
│   ├── sms_client.py              # 短信服务
│   └── email_client.py            # 邮件服务
│
├── shared/                        # 📦 跨模块共享的业务代码
│   ├── constants/                 # 全局常量
│   ├── enums/                     # 跨模块共享枚举 (如用户角色、订单状态)
│   └── utils/                     # 杂项工具 (时间、格式转换)
│
├── middleware/                    # 🛡️ HTTP 中间件
│   ├── trace.py                   # 全链路 trace_id 注入
│   ├── logging.py                 # 请求/响应日志记录
│   ├── auth.py                    # 登录态校验与注入
│   └── cors.py                    # 跨域配置
│
├── workers/                       # ⚙️ 异步任务 (推荐使用 ARQ)
│   ├── ai_tasks.py                # 耗时的 AI 文本/语音处理任务
│   ├── email_tasks.py             # 邮件发送异步任务
│   └── cron.py                    # 定时任务 (清理、汇总)
│
├── modules/                       # ⭐ 业务模块核心 (垂直切片)
│   ├── auth/                      # 认证模块
│   ├── user/                      # 用户模块
│   ├── ai/                        # AI 核心模块 (Prompts, Tools)
│   ├── learning/                  # 学习业务模块
│   └── pet/                       # 宠物游戏模块
│
├── scripts/                       # 🛠️ 独立运行的辅助工具脚本
│   ├── export_openapi.py          # 导出 OpenAPI 契约 JSON
│   ├── redis_check.py             # 验证 Redis 连接状态
│   └── init_admin.py              # 初始化首个管理员账号 (含高危确认码)
│
└── main.py                        # 🚀 FastAPI 入口 (App 实例化、中间件挂载、路由聚合)
```

---

## 2. 单个业务模块内部结构 (Module Structure)

每个模块内部严格隔离，遵循以下标准结构（以 `user` 模块为例）：

```text
modules/user/
├── models.py                      # 🏛️ 基础设施层：SQLAlchemy ORM 数据库模型
├── repository.py                  # 🗄️ 数据访问层：封装所有 DB CRUD 操作
├── service.py                     # 🧠 业务逻辑层：核心逻辑编排、调用 Clients/Workers
├── schemas/                       # 📜 契约层 (DTO)：API Request/Response 结构
│   ├── common.py                  # 共享 Schema
│   ├── app.py                     # 移动端专用 DTO
│   ├── admin.py                   # 后台管理专用 DTO
│   └── internal.py                # 内部系统调用 DTO
├── routers/                       # 🔌 接口层：按客户端拆分的 FastAPI 路由
│   ├── app.py                     # 移动端路由（导出 router 对象）
│   ├── web.py                     # Web 端路由
│   └── admin.py                   # 管理后台路由
└── prompts/                       # 🤖 AI 模块特有：Prompt 模版目录 (支持版本管理)
    ├── v1/
    │   ├── chat.txt
    │   └── summarize.txt
    ├── v2/
    │   └── chat.txt
    └── active.json                # 当前激活的 Prompt 版本配置
```

**路由导出规范**：
- 每个 `routers/*.py` 文件必须导出一个 `router` 对象（`APIRouter` 实例）
- 在 `main.py` 中通过 `app.include_router()` 聚合所有模块路由
- FastAPI 会自动扫描所有路由和 Schema，生成完整的 OpenAPI 文档

**示例**：
```python
# modules/user/routers/app.py
from fastapi import APIRouter, Depends
from app.modules.user.schemas.app import UserResponse
from app.modules.user.service import UserService
from app.core.dependencies import get_user_service

router = APIRouter()  # 必须导出 router 对象

@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: int,
    service: UserService = Depends(get_user_service)
):
    return await service.get_user(user_id)
```

---

## 3. 核心分层职责 (Layer Responsibilities)

### 3.1 数据库世界 (`models.py`)
- **职责**：仅负责 SQLAlchemy ORM 表映射和模型间关系定义。
- **禁止**：包含业务逻辑、调用 Redis、调用第三方 API。

### 3.1.1 数据库关联与完整性规则

本项目业务表之间不建立数据库物理外键约束。

**模型规则**：
- SQLAlchemy 模型中不要使用 `ForeignKey`。
- 不依赖数据库级 `ON DELETE CASCADE` 或级联更新。
- 关联字段使用普通列表达，例如 `user_id`、`student_user_id`、`operator_user_id`。
- 所有关联字段必须建立普通索引。
- 字段注释需要明确说明“无外键”。

**业务完整性规则**：
- Service 层在写入子记录前必须显式校验主记录存在且状态允许。
- 跨表写入必须在同一个数据库事务中完成。
- 删除优先使用软删除或状态变更，不做物理级联删除。
- Repository 只封装数据访问，不承担跨表业务决策。
- 高价值操作需要写审计日志，便于追踪没有外键约束时的数据变化来源。
- 后续可增加数据巡检任务，用于发现孤儿记录或状态不一致数据。

**设计取舍**：
- 这样做可以降低迁移、批量导入、数据修复和后续模块拆分的耦合。
- 代价是业务层必须承担更严格的存在性校验、事务编排、测试覆盖和审计责任。

### 3.2 DB 访问世界 (`repository.py`)
- **职责**：封装所有数据库底层操作（select, insert, update, delete）。
- **原则**：Service 不允许直接操作 `db_session`，必须通过 Repository。

### 3.3 业务世界 (`service.py`)
- **职责**：**核心逻辑编排层**。聚合 Repository、Redis、OpenAI Clients 和异步任务。
- **原则**：这是唯一可以写复杂 `if/else`、计算逻辑和跨服务调用的地方。

### 3.4 接口世界 (`schemas/` & `routers/`)
- **Schemas**：定义 API 的输入输出契约。
- **Routers**：仅负责接收请求、参数初筛、调用 Service、并返回 Schema。
  - **端隔离规则**：路由注册必须包含物理前缀以区分目标端：
    - 管理后台：`/api/v1/admin/...`
    - 移动端：`/api/v1/mobile/...`
    - 双端公共：`/api/v1/common/...`
- **禁止**：在 Router 中写任何 SQL 或复杂的业务判断。

### 3.5 依赖注入层 (`core/dependencies.py`)
- **职责**：提供 FastAPI 的 `Depends()` 工厂函数，负责实例化 Service、Repository 和 Clients。
- **作用**：解耦路由层与具体实现，提升可测试性（测试时可轻松 Mock 依赖）。
- **示例**：
  ```python
  # core/dependencies.py
  from fastapi import Depends
  from sqlalchemy.ext.asyncio import AsyncSession
  from redis.asyncio import Redis
  
  async def get_db() -> AsyncSession:
      async with async_session_maker() as session:
          yield session
  
  async def get_redis() -> Redis:
      return redis_client
  
  def get_user_service(
      db: AsyncSession = Depends(get_db),
      redis: Redis = Depends(get_redis)
  ) -> UserService:
      repo = UserRepository(db)
      return UserService(repo, redis)
  
  # modules/user/routers/app.py
  @router.get("/users/{user_id}")
  async def get_user(
      user_id: int,
      service: UserService = Depends(get_user_service)
  ):
      return await service.get_user(user_id)
  ```

### 3.6 路由聚合 (`main.py`)
- **职责**：在 `main.py` 中直接聚合所有业务模块的路由，统一挂载路由前缀（如 `/api/v1`）。
- **原则**：保持简洁，避免额外的路由中间层，除非需要管理多个 API 版本。
- **OpenAPI 自动生成**：FastAPI 会自动扫描所有注册的路由，生成完整的 OpenAPI 文档。

**示例**：
```python
# app/main.py
from fastapi import FastAPI
from app.modules.auth.routers.app import router as auth_app_router
from app.modules.user.routers.app import router as user_app_router
from app.modules.ai.routers.app import router as ai_app_router

app = FastAPI(
    title="EduPlay API",
    description="AI 趣学系统后端服务",
    version="1.0.0",
)

# 聚合所有模块的路由
# ⚠️ tags 必须使用英文小写，与 modules/ 目录名一致（影响客户端代码生成的类名）
app.include_router(auth_app_router,     prefix="/api/v1/auth",     tags=["auth"])
app.include_router(user_app_router,     prefix="/api/v1/users",    tags=["user"])
app.include_router(ai_app_router,       prefix="/api/v1/ai",       tags=["ai"])
app.include_router(learning_app_router, prefix="/api/v1/learning", tags=["learning"])
app.include_router(pet_app_router,      prefix="/api/v1/pets",     tags=["pet"])

# FastAPI 自动生成 OpenAPI 文档
# 访问 http://localhost:8000/docs 查看 Swagger UI
# 访问 http://localhost:8000/openapi.json 获取 OpenAPI JSON
```

**契约生成流程**：
1. 各模块在 `routers/` 中定义路由，用 `tags=["模块名"]` 标记（英文小写）
2. `main.py` 通过 `include_router()` 聚合所有模块路由
3. FastAPI 自动扫描所有路由和 Schema，生成 `/openapi.json`
4. 运行 `task export-openapi` 导出双端契约：`contracts/openapi-admin.json` 与 `contracts/openapi-mobile.json`
5. 全量生成：`task gen-all`（TypeScript + Dart 同时生成）
6. 按模块生成：`task gen-types-module -- auth` / `task gen-dart-module -- auth`

---

## 4. 核心设计规范 (Core Guidelines)

### 4.1 统一响应与分页规范 (Standard Responses)
- **统一 JSON 结构**：确保所有 API 返回格式一致，便于前端封装。
  ```json
  {
    "code": 0,
    "msg": "success",
    "data": { ... },
    "trace_id": "req-8cf3..."
  }
  ```
- **游标分页 (Cursor Pagination)**：对于列表接口，统一采用游标分页而非 `offset/limit`，以支撑 App 端无限滚动的极致性能。

### 4.2 全链路追踪 (Traceability)
- 每个请求在 `middleware/trace.py` 处生成唯一的 `trace_id`。
- 该 ID 会自动注入 `loguru` 上下文，并随异步任务下发至 `workers/`。
- 排查问题时，只需通过日志搜索 `trace_id` 即可串起该请求触发的所有操作。

### 4.3 自动化测试体系 (`tests/`)
- **目录结构**：按测试类型组织，而非严格 1:1 映射 `app/` 目录。
  ```text
  tests/
  ├── unit/                        # 单元测试（按模块组织）
  │   ├── test_user_service.py
  │   ├── test_ai_service.py
  │   └── test_learning_service.py
  ├── integration/                 # 集成测试（按场景组织）
  │   ├── test_auth_flow.py
  │   ├── test_ai_learning_flow.py
  │   └── test_payment_flow.py
  ├── fixtures/                    # 共享测试数据和 Mock 对象
  │   ├── user_fixtures.py
  │   └── ai_fixtures.py
  └── conftest.py                  # Pytest 全局配置
  ```
- **测试分级**：
  - **Unit Tests**：主要测试 `service.py`。使用 Mock 掉的 Repository 和 Clients，不连数据库，极速运行。
  - **Integration Tests**：测试 `repository.py` 和 `routers/`。连接临时测试数据库，验证真实的数据存储与接口链路。

---

## 5. AI 业务特殊规范

### 5.1 Clients 封装与错误处理
- **封装原则**：禁止在 Service 中直接 `import openai`。必须使用 `app.clients.openai_client`。
- **重试策略**：使用 `tenacity` 库实现指数退避重试。
  - **重试次数**：默认 3 次
  - **重试间隔**：指数退避（2s, 4s, 8s）
  - **可重试错误**：`Timeout`, `RateLimitError` (429), `InternalServerError` (500)
  - **不可重试错误**：`BadRequest` (400), `Unauthorized` (401), `Forbidden` (403)
- **示例**：
  ```python
  # clients/openai_client.py
  from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
  from openai import Timeout, RateLimitError, InternalServerError
  
  @retry(
      stop=stop_after_attempt(3),
      wait=wait_exponential(multiplier=1, min=2, max=10),
      retry=retry_if_exception_type((Timeout, RateLimitError, InternalServerError))
  )
  async def chat_completion(messages: list, model: str = "gpt-4"):
      # 调用 OpenAI API
      ...
  ```

### 5.2 Prompt 版本管理
- **目录结构**：所有 Prompt 文本必须存放在模块下的 `prompts/` 目录中，按版本号组织。
  ```text
  modules/ai/prompts/
  ├── v1/
  │   ├── chat.txt
  │   └── summarize.txt
  ├── v2/
  │   ├── chat.txt              # 迭代后的新版本
  │   └── summarize.txt
  └── active.json               # 当前激活的版本配置
  ```
- **版本切换**：通过 `active.json` 配置当前使用的 Prompt 版本，支持灰度发布和 A/B 测试。
  ```json
  {
    "chat": "v2",
    "summarize": "v1"
  }
  ```
- **禁止**：严禁在 Python 代码中硬编码 Prompt 文本。

### 5.3 监控与可观测性
- **API 响应时间监控**：在 `middleware/logging.py` 中记录每个请求的耗时。
  ```python
  # middleware/logging.py
  import time
  from loguru import logger
  
  @app.middleware("http")
  async def log_requests(request: Request, call_next):
      start_time = time.time()
      response = await call_next(request)
      duration = time.time() - start_time
      logger.info(f"path={request.url.path} duration={duration:.3f}s status={response.status_code}")
      return response
  ```
- **AI 调用监控**：在 `clients/openai_client.py` 中埋点记录：
  - 调用次数、成功率、失败率
  - 平均响应时间、P95/P99 延迟
  - Token 消耗量（输入/输出）
- **告警接入**：推荐接入 Sentry（异常监控）或 Prometheus + Grafana（指标监控）。

---

## 6. 环境配置与数据库迁移

### 6.1 环境变量管理
- **配置工具**：使用 `pydantic-settings` 管理环境变量，类型安全且支持自动校验。
- **环境区分**：通过 `ENV` 变量区分开发/测试/生产环境。
  ```python
  # core/config.py
  from pydantic_settings import BaseSettings
  
  class Settings(BaseSettings):
      ENV: str = "development"  # development, testing, production
      DATABASE_URL: str
      REDIS_URL: str
      OPENAI_API_KEY: str
      
      class Config:
          env_file = ".env"
          case_sensitive = True
  
  settings = Settings()
  ```
- **安全原则**：`.env` 文件不得提交到 Git，仅提交 `.env.example` 作为模板。

### 6.2 数据库迁移最佳实践
- **自动生成迁移文件**（通过 Monorepo 根目录的 Taskfile）：
  ```bash
  # 在 Monorepo 根目录执行
  task migrate-create -- "Add user table"
  ```
  实际执行：`cd apps/backend && uv run alembic revision --autogenerate -m "Add user table"`

- **执行迁移**：
  ```bash
  # 在 Monorepo 根目录执行
  task migrate
  ```
  实际执行：`cd apps/backend && uv run alembic upgrade head`

- **回退迁移**：
  ```bash
  # 在 Monorepo 根目录执行
  task migrate-down
  ```
  实际执行：`cd apps/backend && uv run alembic downgrade -1`

- **CI/CD 集成**：在部署流程中通过 Taskfile 自动执行迁移。
  ```yaml
  # .github/workflows/deploy.yml
  - name: Run database migrations
    run: task migrate
  ```

### 6.3 OpenAPI 契约生成与同步

**生成工具**：统一使用 `openapi-generator-cli`，同时支持 TypeScript 和 Dart，支持全量和按模块生成。

**完整工作流**：
```bash
# 1. 导出 OpenAPI 契约
task export-openapi

# 2a. 全量生成所有客户端（初始化或大范围变更时）
task gen-all

# 2b. 按模块增量生成（日常开发推荐）
task gen-types-module -- auth     # 仅生成 TypeScript auth 模块
task gen-dart-module -- ai        # 仅生成 Dart ai 模块
```

**输出目录规范**：

| 命令 | 输出路径 |
|------|----------|
| `task gen-types` | `apps/admin-web/src/lib/api/`（全量） |
| `task gen-types-module -- {mod}` | `apps/admin-web/src/lib/api/{mod}/` |
| `task gen-dart` | `apps/mobile/lib/core/network/generated/`（全量） |
| `task gen-dart-module -- {mod}` | `apps/mobile/lib/core/network/generated/{mod}/` |

> ⚠️ **禁止手动修改 `generated/` 目录下的文件**，所有变更由工具链重新生成。

### 6.4 Router Tag 命名规范（契约生成前提）

按模块生成依赖 `--api-filter` 选项，该选项基于 OpenAPI tag 名称过滤。**每个路由注册时必须声明正确的 `tags`**：

```python
# app/main.py
app.include_router(auth_router,     prefix="/api/v1/auth",     tags=["auth"])
app.include_router(user_router,     prefix="/api/v1/users",    tags=["user"])
app.include_router(ai_router,       prefix="/api/v1/ai",       tags=["ai"])
app.include_router(learning_router, prefix="/api/v1/learning", tags=["learning"])
app.include_router(pet_router,      prefix="/api/v1/pets",     tags=["pet"])
```

**Tag 命名规则**：
- ✅ 使用**英文小写**，与 `modules/` 下的目录名一致（`auth` → `modules/auth/`）
- ✅ `tag=auth` 生成 `AuthApi` 类（Pascal Case 自动转换）
- ❌ 禁止使用中文 tag（如 `["认证"]`）——会导致生成的类名乱码
- ❌ 禁止省略 `tags`——按模块生成无法过滤

**工作原理**：
1. 各模块 `routers/` 用 `tags=["模块名"]` 标记，Schema 作为 `response_model`
2. `main.py` 聚合所有路由，FastAPI 生成 `/openapi.json`
3. `task export-openapi` 导出契约
4. `task gen-types-module -- {mod}` 过滤对应 tag，生成独立目录下的客户端
5. 客户端各功能模块从对应子目录导入（`src/lib/api/auth/`），实现模块隔离

**关键规范**：
- 每个路由必须使用 `response_model` 指定返回类型，否则 OpenAPI 无法生成正确 Schema
- Schema 必须使用 Pydantic v2 的 `model_config` 配置
- 生成代码放入 `generated/` 目录，禁止手动修改，统一由工具链维护

---

## 7. 总结原则

1.  **分层隔离**：`models` (数据库) ↔ `repository` (数据访问) ↔ `service` (业务) ↔ `schemas` (接口) 四者职责清晰。
2.  **依赖注入**：通过 `core/dependencies.py` 统一管理依赖，提升可测试性。
3.  **错误处理**：统一的重试策略和异常处理，确保系统稳定性。
4.  **监控可观测**：全链路追踪 + 性能监控 + 告警，快速定
