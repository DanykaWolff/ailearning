# EduPlay Backend — AI 开发上下文

## 项目定位

AI 趣学系统后端服务，提供 RESTful API，由 Flutter 移动端和 Next.js 管理后台共同调用。
**本项目是 `contracts/openapi.json` 的来源**，接口定义以本项目的 Pydantic Schema 为准。

## 整体架构参考

- Monorepo 根目录：`../../`
- 接口契约输出：`../../contracts/openapi.json`（由本项目自动生成）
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
| arq | 最新 | 基于 Redis 的异步任务队列 |

## 目录结构

```
app/
├── api/                     # 路由层（薄层，只做参数校验 + 调用 service）
│   └── v1/
│       ├── __init__.py      # 注册所有路由
│       ├── auth.py
│       └── [其他路由...]
├── services/                # 业务逻辑层（所有业务逻辑在这里）
│   ├── auth_service.py
│   └── [其他服务...]
├── models/                  # SQLAlchemy ORM 模型（对应数据库表）
│   ├── base.py
│   └── [其他模型...]
├── schemas/                 # Pydantic v2 Schema（接口请求/响应定义）
│   ├── auth.py
│   └── [其他 Schema...]
├── core/                    # 核心配置
│   ├── config.py            # pydantic-settings 配置
│   ├── database.py          # 异步数据库连接
│   └── security.py          # JWT、密码哈希工具
├── ai/                      # AI 功能模块
│   ├── agents/
│   └── prompts/
└── main.py                  # FastAPI 应用入口
```

## 编码规范

1. **路由层 `api/`**：只校验参数、调用 service，返回响应。不写业务逻辑
2. **服务层 `services/`**：所有业务逻辑，不直接操作 SQLAlchemy Model
3. **模型层 `models/`**：SQLAlchemy 2.0 async 风格，表定义
4. **Schema层 `schemas/`**：Pydantic v2（使用 `model_config`，不用 `class Config`）
5. 所有 DB 操作使用 **async/await**
6. 数据库字符集必须 **utf8mb4**

## 接口规范

FastAPI 自动生成文档：
- Swagger：http://localhost:8000/docs
- OpenAPI JSON：http://localhost:8000/openapi.json

运行 `task export-openapi` 将接口同步到 `../../contracts/openapi.json`

## 环境变量

复制 `.env.example` 为 `.env` 并填入实际值，⚠️ 绝不提交 `.env` 到 Git
