# EduPlay — AI 开发上下文

> AI 开发工具上下文文件，开始工作前请仔细阅读。
> 🚨 **第一步要求：请务必优先查看 `STATUS.md` 了解项目当前进度！**

## 项目概述

AI 趣学系统 Monorepo，包含三个子应用：
- **mobile**：Flutter 移动端（趣学 EduPlay，K12 学生）
- **admin-web**：Next.js 管理后台（朵快乐，教师/管理员）
- **backend**：Python FastAPI 后端服务

## 技术栈

| 端 | 框架 | 关键依赖 |
|----|------|---------|
| Mobile | Flutter 3.x | Riverpod 2.x, GoRouter, Dio, freezed |
| Admin Web | Next.js 14 (App Router) | TypeScript, Tailwind CSS, shadcn/ui |
| Backend | Python FastAPI | SQLAlchemy 2.x async, asyncmy, Alembic, Pydantic v2, uv, arq, tenacity |
| 数据库 | MySQL 8.0+ | charset=utf8mb4 |
| 部署 | Docker | docker compose |
| 任务管理 | Taskfile | 统一跨平台命令入口 |

## Monorepo 规则

- 每个应用在 `apps/` 下独立，有自己的 `CLAUDE.md` 和 `docs/`
- **进度追踪**：任何新开发任务开始前必须读取根目录 `STATUS.md`，完成里程碑后主动更新进度。
- `contracts/openapi-admin.json` 与 `contracts/openapi-mobile.json` 由 **backend 自动生成**，不要手写
- 只影响单端的文档 → `apps/xxx/docs/`
- 影响多端的决策 → 根 `docs/adr/`

## 通用编码规范

- 变量命名用英文，禁止拼音
- 注释可用中文
- 每个功能模块必须有 `README.md`
- 不使用 `any` 类型（TypeScript）

## 接口契约工作流

```
backend FastAPI (按 /admin 和 /mobile 路由前缀分类，/common 同时进入双端契约)
  → task export-openapi 分别导出 → contracts/openapi-admin.json & contracts/openapi-mobile.json
  → task gen-types → admin-web/src/lib/api
  → task gen-dart  → mobile/packages/eduplay_api
```

⚠️ 不要手动修改 `contracts/` 下的任何契约文件

## 禁止事项

- ❌ 路由层写业务逻辑（backend 必须遵循 Router → Service → Repository → Model 分层）
- ❌ 手动修改 `contracts/` 文件
- ❌ 未确认就新增三方依赖
- ❌ 提交 `.env` 文件
- ❌ Flutter 用 setState 管理业务状态
- ❌ Backend 直接在 Service 中 import openai（必须使用 clients 封装）
- ❌ Backend 硬编码 Prompt 文本（必须使用 prompts/ 目录按版本管理）

## 各端详细上下文

- Mobile → `apps/mobile/CLAUDE.md`
- Admin Web → `apps/admin-web/CLAUDE.md`
- Backend → `apps/backend/CLAUDE.md`
