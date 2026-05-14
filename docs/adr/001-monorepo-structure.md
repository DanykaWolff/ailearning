# ADR-001: Monorepo 项目结构

- **状态**：已采纳
- **日期**：2026-05-12

## 背景

项目包含三个子应用（Flutter Mobile、Next.js Admin、Python Backend），需要决定仓库组织方式。

## 决策

使用单一 Git 仓库（Monorepo），三个应用共存于 `apps/` 目录下。

## 原因

1. **AI 工具上下文**：AI 可在需要时看到全局，生成更一致的代码
2. **契约共享**：`contracts/openapi-admin.json` 与 `contracts/openapi-mobile.json` 在一处，前后端同步
3. **1人维护友好**：无需切换仓库，统一文档和脚本
4. **文档集中**：全局架构决策在根 `docs/`，各端文档在 `apps/xxx/docs/`

## 工作模式

日常开发时，在 AI 工具中**单独打开子目录**（如 `apps/mobile/`），每个子目录有自己的 `CLAUDE.md` 提供上下文。
