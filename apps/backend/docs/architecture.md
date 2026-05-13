# EduPlay Backend 最终推荐架构（当前阶段最佳实践）

本文档详述 EduPlay 后端项目（FastAPI）的技术架构设计。本项目采用 **轻量级模块化单体 (Modular Monolith)** 理念，通过明确的分层职责和标准化的开发规范，实现高性能、易测试且适合 AI 业务长期演进的架构形态。

---

## 1. 项目目录结构 (Project Structure)

### 1.1 根目录视图
```text
. (Project Root)
├── app/                           # 🚀 后端核心代码 (见下方详细树状图)
├── tests/                         # 🧪 自动化测试 (目录结构与 app/ 保持 1:1)
├── migrations/                    # 📦 Alembic 数据库迁移文件
├── scripts/                       # 🛠️ 开发/部署工具脚本 (Makefile, Dockerfile)
└── pyproject.toml / requirements.txt
```

### 1.2 App 内部树状图
```text
app/
├── core/                          # 🚦 全局基础设施（无业务）
│   ├── config.py                  # 环境变量配置
│   ├── database.py                # SQLAlchemy Async Session & 引擎池
│   ├── redis.py                   # Redis 连接池
│   ├── security.py                # JWT / Password Hash / 加密工具
│   ├── logger.py                  # Loguru 日志配置
│   └── exceptions.py              # 全局异常定义 (BusinessException)
│
├── clients/                       # 🔌 第三方服务封装 (对外集成)
│   ├── openai_client.py           # AI 核心调用 (Retry, Timeout, Fallback)
│   ├── storage_client.py          # OSS/S3 存储
│   ├── sms_client.py              # 短信服务
│   └── email_client.py            # 邮件服务
│
├── shared/                        # 📦 全局共享代码
│   ├── responses/
│   │   ├── response.py            # 统一标准响应结构
│   │   └── pagination.py          # Cursor (游标) 分页标准
│   ├── constants/                 # 全局常量
│   ├── enums/                     # 跨模块共享枚举
│   └── utils/                     # 杂项工具 (时间、格式转换)
│
├── middleware/                    # 🛡️ HTTP 中间件
│   ├── trace.py                   # 全链路 trace_id 注入
│   ├── logging.py                 # 请求/响应日志记录
│   ├── auth.py                    # 登录态校验与注入
│   └── cors.py                    # 跨域配置
│
├── workers/                       # ⚙️ 异步任务 (ARQ/Celery)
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
├── router.py                      # 🛤️ 全局路由聚合 (所有业务模块路由的统一汇集点)
└── main.py                        # 🚀 FastAPI 入口 (App 实例化与中间件挂载)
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
│   ├── app.py
│   ├── web.py
│   └── admin.py
└── prompts/                       # 🤖 AI 模块特有：Prompt 模版目录
```

---

## 3. 核心分层职责 (Layer Responsibilities)

### 3.1 数据库世界 (`models.py`)
- **职责**：仅负责 SQLAlchemy ORM 表映射和模型间关系定义。
- **禁止**：包含业务逻辑、调用 Redis、调用第三方 API。

### 3.2 DB 访问世界 (`repository.py`)
- **职责**：封装所有数据库底层操作（select, insert, update, delete）。
- **原则**：Service 不允许直接操作 `db_session`，必须通过 Repository。

### 3.3 业务世界 (`service.py`)
- **职责**：**核心逻辑编排层**。聚合 Repository、Redis、OpenAI Clients 和异步任务。
- **原则**：这是唯一可以写复杂 `if/else`、计算逻辑和跨服务调用的地方。

### 3.4 接口世界 (`schemas/` & `routers/`)
- **Schemas**：定义 API 的输入输出契约。
- **Routers**：仅负责接收请求、参数初筛、调用 Service、并返回 Schema。
- **禁止**：在 Router 中写任何 SQL 或复杂的业务判断。

### 3.5 全局路由聚合 (`app/router.py`)
- **职责**：作为所有业务模块接口的“总闸”。
- **作用**：解耦 `main.py` 与各模块，统一挂载路由前缀（如 `/api/v1`），管理接口版本。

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
- **目录对齐**：`tests/` 目录结构必须与 `app/` 保持 1:1 映射。
- **测试分级**：
  - **Unit Tests**：主要测试 `service.py`。使用 Mock 掉的 Repository 和 Clients，不连数据库，极速运行。
  - **Integration Tests**：测试 `repository.py` 和 `routers/`。连接临时测试数据库，验证真实的数据存储与接口链路。

---

## 5. AI 业务特殊规范

- **Clients 封装**：禁止在 Service 中直接 `import openai`。必须使用 `app.clients.openai_client`，该 Client 负责处理重试、超时、Provider 切换及监控。
- **Prompt 管理**：所有的 Prompt 文本必须存放在模块下的 `prompts/*.txt` 文件中，严禁硬编码在 Python 代码里。

---

## 6. 总结原则

1.  **分层隔离**：`models` (数据库) ↔ `service` (业务) ↔ `schemas` (接口) 三者互不干扰。
2.  **依赖注入**：Service 依赖 Repository 的抽象接口，提升可测试性。
3.  **模块化单体**：模块间尽量通过 Service 调用或异步消息通信，为未来可能的微服务拆分预留空间。

**EduPlay Backend 架构设计旨在为“个人/小团队 AI 产品”提供最健康、最平衡的开发模型。**
