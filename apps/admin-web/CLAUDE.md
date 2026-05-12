# 朵快乐管理后台 — AI 开发上下文

## 项目定位

面向教师和管理员的教学辅助系统，提供教学管理、内容管理、数据分析功能。

## 整体架构参考

- Monorepo 根目录：`../../`
- API 接口契约：`../../contracts/openapi.json`（**以此为准，不要自行假设接口字段**）
- 全局架构：`../../docs/architecture.md`
- 业务术语：`../../docs/glossary.md`

## 技术栈

| 库 | 用途 |
|----|------|
| Next.js 14 (App Router) | 框架和路由 |
| TypeScript（严格模式） | 类型安全 |
| Tailwind CSS | 样式 |
| shadcn/ui | UI 组件库 |
| React Query (TanStack) | 服务端状态管理 |
| Zustand | 客户端状态管理 |
| axios | HTTP 请求（封装在 lib/api/） |

## 目录结构

```
src/
├── app/                     # Next.js App Router（路由 = 目录结构）
│   ├── layout.tsx           # 根布局
│   ├── page.tsx             # 仪表盘首页
│   ├── (auth)/              # 路由组：认证相关
│   │   └── login/page.tsx
│   ├── content/             # 内容管理
│   │   └── page.tsx
│   └── analytics/           # 数据分析
│       └── page.tsx
├── components/              # 全局复用 UI 组件
│   ├── ui/                  # shadcn/ui 基础组件
│   └── layout/              # Sidebar、Header、PageLayout
├── features/                # 功能模块（业务逻辑）
│   ├── dashboard/
│   ├── content-mgmt/
│   └── analytics/
├── lib/                     # 工具和配置
│   ├── api/                 # axios 封装的 API 客户端
│   └── utils/               # 工具函数
└── types/
    └── api.ts               # ← 由 make gen-types 自动生成，不要手改
```

## 编码规范

1. **Server Components 优先**，需要交互/状态时才加 `'use client'`
2. **API 调用封装在 `src/lib/api/`**，不在组件中直接写 fetch/axios
3. **类型来自 `src/types/api.ts`**（自动生成），不手写重复类型
4. **功能逻辑放在 `features/`**，page.tsx 保持简洁（只组合组件）
5. TypeScript 严格模式，**不使用 `any`**

## 新增页面流程

```
1. 在 src/app/ 下创建目录和 page.tsx
2. 在 src/features/ 下创建对应功能模块
3. API 调用通过 src/lib/api/ 的封装函数
4. 类型使用 src/types/api.ts 中的自动生成类型
```
