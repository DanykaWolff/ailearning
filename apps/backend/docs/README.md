# Backend 开发文档

## 快速启动

```powershell
# Windows PowerShell / Linux (在 apps/backend 目录下)
# 推荐使用根目录的: task dev-backend
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

访问：
- API 文档：http://localhost:8000/docs
- 健康检查：http://localhost:8000/health

## 数据库迁移

```powershell
# 创建迁移文件（检测 Model 变更自动生成）
# 推荐使用根目录的: task migrate-create -- "描述"
uv run alembic revision --autogenerate -m "描述"

# 执行迁移
# 推荐使用根目录的: task migrate
uv run alembic upgrade head

# 回滚
# 推荐使用根目录的: task migrate-down
uv run alembic downgrade -1
```

## 新增功能的标准流程

```
1. 在 app/models/ 定义 SQLAlchemy Model
2. 在 app/models/__init__.py 中导入（Alembic 需要）
3. 运行 alembic revision --autogenerate 生成迁移
4. 在 app/schemas/ 定义 Pydantic Schema（请求/响应）
5. 在 app/services/ 实现业务逻辑
6. 在 app/api/v1/ 创建路由，调用 service
7. 在 app/api/v1/__init__.py 注册路由
8. 运行 task export-openapi 同步接口契约
```

## 目录说明

| 目录/文件 | 职责 |
|-----------|------|
| `app/main.py` | FastAPI 应用入口 |
| `app/core/config.py` | 环境变量配置（pydantic-settings） |
| `app/core/database.py` | 数据库连接、Session、Base |
| `app/core/security.py` | JWT、密码哈希 |
| `app/core/deps.py` | FastAPI 公共依赖（DbSession、CurrentUserId） |
| `app/api/v1/` | 路由层（薄层，只调用 service） |
| `app/services/` | 业务逻辑层 |
| `app/models/` | SQLAlchemy ORM 模型（对应数据库表） |
| `app/schemas/` | Pydantic v2 Schema（接口数据定义） |
| `app/ai/` | AI 功能模块 |
| `alembic/` | 数据库迁移文件 |
