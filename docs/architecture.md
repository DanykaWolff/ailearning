# 系统架构

## 总体架构

```
[Flutter Mobile] ──┐
                   ├──► [FastAPI Backend] ──► [MySQL 8.0+]
[Next.js Admin]  ──┘
```

## 各端职责

| 端 | 职责 |
|----|------|
| Mobile (Flutter) | 学生端：学习、游戏、进度查看 |
| Admin Web (Next.js) | 管理后台：账号、内容、任务、奖励与数据管理 |
| Backend (FastAPI) | 统一 API、业务逻辑、数据持久化 |

## 接口契约

- 后端使用 Pydantic v2 定义 Schema
- FastAPI 自动生成完整 OpenAPI 文档（`/openapi.json`）
- 通过 `task export-openapi` 按路由前缀导出双端契约：`contracts/openapi-admin.json` 与 `contracts/openapi-mobile.json`
- `/api/v1/common/...` 会同时进入两份契约，前端通过代码生成获得类型安全的接口定义

## 部署架构

- 后端：Docker 容器
- 数据库：独立 MySQL 8.0+ 实例（开发连远端，生产独立部署）
- Admin Web：Docker 容器（Next.js standalone）
- Mobile：App Store / Google Play

## 相关文档

- [业务术语表](glossary.md)
- [架构决策记录](adr/)
