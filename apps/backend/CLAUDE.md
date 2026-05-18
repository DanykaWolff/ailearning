# EduPlay Backend — AI 开发上下文

## 项目定位

AI 趣学系统后端服务，提供 RESTful API，由 Flutter 移动端和 Next.js 管理后台共同调用。
**本项目是双端 OpenAPI 契约的来源**，接口定义以本项目的 Pydantic Schema 为准。

## 整体架构参考

- **详细架构设计**：`docs/architecture.md`（必读）
- Monorepo 根目录：`../../`
- 接口契约输出：`../../contracts/openapi-admin.json` 与 `../../contracts/openapi-mobile.json`（由本项目自动生成）
- 全局架构：`../../docs/architecture.md`
- 业务术语：`../../docs/glossary.md`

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

## 目录结构（模块化单体架构）

```
app/
├── core/                    # 全局基础设施（无业务逻辑）
│   ├── config.py            # pydantic-settings 环境变量配置
│   ├── database.py          # SQLAlchemy Async Session & 引擎池
│   ├── redis.py             # Redis 连接池
│   ├── security.py          # JWT / Password Hash / 加密工具
│   ├── logger.py            # Loguru 日志配置
│   ├── exceptions.py        # 全局异常定义
│   ├── responses.py         # 统一标准响应结构
│   ├── pagination.py        # Cursor (游标) 分页标准
│   └── dependencies.py      # FastAPI 依赖注入工厂函数
│
├── clients/                 # 第三方服务封装
│   ├── openai_client.py     # AI 核心调用 (Retry, Timeout, Fallback)
│   ├── storage_client.py    # OSS/S3 存储
│   ├── sms_client.py        # 短信服务
│   └── email_client.py      # 邮件服务
│
├── shared/                  # 跨模块共享的业务代码
│   ├── constants/           # 全局常量
│   ├── enums/               # 跨模块共享枚举
│   └── utils/               # 杂项工具
│
├── middleware/              # HTTP 中间件
│   ├── trace.py             # 全链路 trace_id 注入
│   ├── logging.py           # 请求/响应日志记录
│   └── cors.py              # 跨域配置（当前由 FastAPI CORSMiddleware 处理）
│                            # 注：鉴权逻辑在 core/dependencies.py，不在 middleware 层
│
├── workers/                 # 异步任务 (ARQ，当前业务暂不强依赖)
│   ├── ai_tasks.py          # 耗时的 AI 文本/语音处理任务
│   ├── email_tasks.py       # 邮件发送异步任务
│   └── cron.py              # 定时任务
│
├── modules/                 # 业务模块核心（垂直切片）
│   ├── auth/                # 认证模块
│   │   ├── models.py        # SQLAlchemy ORM 模型
│   │   ├── repository.py    # 数据访问层
│   │   ├── service.py       # 业务逻辑层
│   │   ├── schemas/         # Pydantic Schema (DTO)
│   │   └── routers/         # FastAPI 路由
│   ├── user/                # 用户模块
│   ├── ai/                  # AI 核心模块
│   │   └── prompts/         # Prompt 模版（按版本管理）
│   ├── learning/            # 学习业务模块
│   └── pet/                 # 宠物游戏模块
│
├── scripts/                 # 独立运行的辅助工具脚本
│   ├── export_openapi.py    # 导出 OpenAPI 契约 JSON
│   └── redis_check.py       # 验证 Redis 连接状态
│
└── main.py                  # FastAPI 入口（App 实例化、中间件挂载、路由聚合）
```

## 核心编码规范

### 分层职责
1. **models.py**：仅负责 SQLAlchemy ORM 表映射，禁止包含业务逻辑
2. **repository.py**：封装所有数据库 CRUD 操作，Service 不允许直接操作 db_session
3. **service.py**：核心业务逻辑编排层，聚合 Repository、Redis、Clients 和异步任务
4. **schemas/**：定义 API 的输入输出契约（Pydantic v2，使用 `model_config`）
5. **routers/**：仅负责接收请求、参数初筛、调用 Service。**必须**使用 `ApiResponse[T]` 作为 `response_model`，并调用 `success_response()` 返回。禁止写业务逻辑。
6. **异常处理**：禁止直接 `raise HTTPException`。必须 `raise BusinessException(message="...", code=ErrorCode.XXX.value)`。

### 依赖注入
- 通过 `core/dependencies.py` 提供 `Depends()` 工厂函数
- 示例：
  ```python
  # core/dependencies.py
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

### AI 业务规范
- **禁止直接 import openai**，必须使用 `clients/openai_client.py`
- **Prompt 管理**：存放在 `modules/{模块}/prompts/` 目录，按版本组织（v1/, v2/, active.json）
- **重试策略**：使用 `tenacity` 实现指数退避重试（3次，2s/4s/8s）
- **监控埋点**：记录 AI 调用次数、成功率、延迟、Token 消耗

### 数据库规范
- 所有 DB 操作使用 **async/await**
- 数据库字符集必须 **utf8mb4**
- 通过 Alembic 管理迁移（`task migrate-create`, `task migrate`）

### 代码注释规范（Data Dictionary & API Contract）
为了保证代码的自描述性、数据库的可维护性以及双端接口契约的清晰性，必须严格遵守以下注释要求：
1. **枚举与常量**：枚举类及常量必须补充注释说明其业务含义。
2. **类与方法**：核心 Service 类和复杂的类上方必须写清楚该类的主要职责（Docstrings）。
3. **ORM Models**：所有 SQLAlchemy 表模型的字段必须通过 `mapped_column(..., comment="...")` 写入数据库级注释，作为数据字典。
4. **Pydantic Schemas**：所有暴露给客户端的 DTO 字段必须通过 `Field(..., description="...")` 编写接口注释，作为 OpenAPI 契约说明。
5. **复杂业务逻辑**：在 Service 层中，涉及到权限阻断、状态流转、核心算法的代码段，必须用内部注释（单行 `#` 或多行）解释“**为什么这么做**”，而不是“做了什么”。

## 接口规范

FastAPI 自动生成文档：
- Swagger：http://localhost:8000/docs
- OpenAPI JSON：http://localhost:8000/openapi.json

运行 `task export-openapi` 将接口分别同步到 `../../contracts/openapi-admin.json` 与 `../../contracts/openapi-mobile.json`。

导出规则：
- `/api/v1/admin/...` 进入管理后台契约
- `/api/v1/mobile/...` 进入移动端契约
- `/api/v1/common/...` 同时进入两份契约

Redis 基础设施已预置，开发测试地址为 `redis://172.18.0.240:6379/44`；当前业务功能不应假设 Redis 必须在线，除非对应功能明确需要缓存或后台任务。

### ⚠️ Router Tag 命名规则（影响客户端代码生成）

每个路由注册时**必须声明 `tags`**，且必须遭守以下规则：

```python
# app/main.py
app.include_router(auth_router,     prefix="/api/v1/auth",     tags=["auth"])
app.include_router(user_router,     prefix="/api/v1/users",    tags=["user"])
app.include_router(ai_router,       prefix="/api/v1/ai",       tags=["ai"])
app.include_router(learning_router, prefix="/api/v1/learning", tags=["learning"])
app.include_router(pet_router,      prefix="/api/v1/pets",     tags=["pet"])
```

- ✅ `tags` 必须使用英文小写，与 `modules/` 目录名一致
- ✅ `tag=auth` 自动生成 `AuthApi` 类（Pascal Case）
- ❌ 禁止中文 tag（如 `["认证"]`）——会导致生成类名乱码
- ❌ 禁止省略 `tags`——按模块生成无法过滤
- ❌ 每个路由必须使用 `response_model`，否则 OpenAPI 无法生成正确 Schema

### 客户端代码生成

```bash
task gen-all                          # 全量生成（TypeScript + Dart）
task gen-types-module -- {mod}        # 按模块生成 TypeScript，如: -- auth
task gen-dart-module -- {mod}         # 按模块生成 Dart，如: -- ai
```

生成代码放入 `generated/` 目录，禁止手动修改。

## 环境变量

复制 `.env.example` 为 `.env` 并填入实际值。

⚠️ **绝不提交 `.env` 到 Git**

## 开发工作流

1. 在 `modules/{模块}/models.py` 定义 Model
2. 在 `modules/{模块}/repository.py` 封装数据访问
3. 运行 `task migrate-create -- "描述"` 生成迁移
4. 在 `modules/{模块}/schemas/` 定义 Schema（Pydantic v2）。
5. 在 `modules/{模块}/service.py` 实现业务逻辑：
   - 业务错误通过 `raise BusinessException(..., code=ErrorCode.XXX.value)` 抛出。
6. 在 `modules/{模块}/routers/` 创建路由：
   - **必须**带有端隔离前缀：`/admin/`、`/mobile/` 或 `/common/`。
   - **必须**声明 `tags=["模块名"]`。
   - **必须**设置 `response_model=ApiResponse[YourDTO]`。
   - **必须**返回 `success_response(data)`。
7. 在 `main.py` 中注册路由
8. 运行 `task export-openapi` 分别同步 Web 与 Mobile 的契约
9. 运行 `task gen-types-module -- {模块}` 和 `task gen-dart-module -- {模块}` 更新客户端
