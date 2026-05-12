# ADR-002: 技术栈选型

- **状态**：已采纳
- **日期**：2026-05-12

## 决策与原因

### Mobile：Flutter + Riverpod

- Flutter：跨平台（Android/iOS）单一代码库
- Riverpod 2.x：编译时类型安全，与 AI 代码生成兼容性好，支持代码生成（@riverpod）

### Admin Web：Next.js 14 (App Router)

- Server Components 减少客户端 JS 体积
- App Router 是 Next.js 官方推荐的现代路由方案
- TypeScript 严格模式保证类型安全

### Backend：Python FastAPI

- 自动生成 OpenAPI 文档（契约来源）
- 原生支持 async/await
- Pydantic v2 数据校验

### 数据库：MySQL 8.0+

- 现有运维经验和基础设施支持
- MySQL 8.0 支持 JSON、窗口函数、CTE，功能完备
- charset=utf8mb4 支持中文和 emoji

### 不使用 Redis

- 当前阶段复杂度不需要
- 如未来需要缓存或 Session 存储，再引入
