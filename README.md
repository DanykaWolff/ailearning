# AI 趣学系统 / EduPlay

> 智学，趣学，快乐成长。

AI 趣学系统是一个面向 K12 学生的 AI 学习产品 Monorepo。

## 产品矩阵

| 端 | 品牌名 | 技术栈 | 目标用户 |
|----|--------|--------|---------|
| 移动端 | 趣学 EduPlay | Flutter + Riverpod | K12 学生 |
| 管理后台 | 朵快乐教学辅助系统 | Next.js 14 + TypeScript | 教师、管理员 |
| 后端服务 | — | Python FastAPI + MySQL 8.0+ | — |

## 项目结构

```
ai_learning/
├── apps/
│   ├── mobile/          # 移动端 Flutter 应用 (EduPlay)
│   ├── admin-web/       # 管理后台 Next.js
│   └── backend/         # 后端服务 Python FastAPI
├── contracts/           # API 接口契约（由后端自动生成）
├── docs/                # 跨端全局文档
├── infra/               # 运维资产
├── scripts/             # 工具脚本
├── Taskfile.yml         # 统一跨平台命令入口
├── STATUS.md            # 📈 项目开发进度追踪 (唯一真实来源)
└── CLAUDE.md            # AI 开发上下文
```

## 🛠 环境要求与基础开发工具

本项目的顺畅开发依赖于以下跨平台基础工具，请确保它们已在你的开发环境中全局安装：

- **[Task (go-task)](https://taskfile.dev/)**: 统一的跨平台任务运行器。用来取代杂乱的 `Makefile` 或各端的独立脚本。全局安装后即可使用 `task <命令>`。
- **[uv](https://docs.astral.sh/uv/)**: 极速的 Python 包管理与虚拟环境管理工具。后端项目核心基建，必须使用它来安装依赖和运行服务。
- **[OpenAPI Generator CLI](https://openapi-generator.tech/)**: 接口代码自动生成工具。用于前后端接口契约全自动打通（运行依赖 Java 与 Node.js）。详细安装与使用说明请参考 [OpenAPI 客户端代码生成指南](docs/help/openapi.md)。

## 快速开始

```bash
# 启动后端（需先配置 apps/backend/.env）
task dev-backend

# 启动管理后台
task dev-web

# 数据库迁移
task migrate

# 同步接口契约 → 生成前端类型
task export-openapi && task gen-types && task gen-dart
```

## 开发文档

- [项目开发进度 (STATUS)](STATUS.md)
- [系统架构](docs/architecture.md)
- [数据库迁移 (Alembic) 指南](docs/help/database_migration.md)
- [OpenAPI 客户端代码生成指南](docs/help/openapi.md)
- [业务术语表](docs/glossary.md)
- [架构决策记录](docs/adr/)
- [AI 开发上下文](CLAUDE.md)