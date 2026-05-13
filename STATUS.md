# 📈 EduPlay 项目开发进度 (STATUS)

> **核心作用**：本文件是 EduPlay 项目开发进度的 **唯一真实来源 (Single Source of Truth)**。无论人类开发者还是 AI 助手，在开始新的开发周期前，**必须首先阅读**此文件以同步当前上下文。在一个开发里程碑完成后，也应**及时更新**此文件。

## 🎯 当前所处阶段

- [x] **阶段零：项目骨架与规范确立 (Monorepo 架构、Taskfile、AI Context)**
- [ ] **阶段一：各端框架初始化与基础设施打通** 👈 **我们在这里**
- [ ] **阶段二：核心业务 API 与数据库表设计**
- [ ] **阶段三：管理后台与移动端 UI 基础实现**
- [ ] **阶段四：全链路跨端联调与功能完善**

---

## 📊 各模块详细进度

### ⚙️ 后端服务 (Backend - Python FastAPI)
- [x] 目录骨架与规范文档 (`docs/README.md`) 创建
- [x] Python 依赖配置 (全面拥抱极速 `uv` 与 `pyproject.toml`) 已就绪
- [x] FastAPI 项目入口文件初始化
- [ ] 数据库模型 (Models) 初始化
- [x] 第一个健康检查 (Health Check) 接口开发

### 💻 管理后台 (Admin Web - Next.js)
- [x] 目录骨架创建
- [ ] Next.js 14 App Router 初始化
- [ ] UI 依赖安装 (Tailwind, shadcn/ui 等)

### 📱 移动端 (Mobile - Flutter)
- [x] 目录骨架创建
- [ ] Flutter 3.x 项目结构初始化
- [ ] 引入核心包 (Riverpod, GoRouter, freezed 等)

### 🔗 契约与构建 (Contracts & Infra)
- [x] 统一跨平台命令入口 (`Taskfile.yml`) 搭建
- [x] IDE 多根工作区 (`eduplay.code-workspace`) 配置
- [ ] 首次生成并导出 `openapi.json` 契约
- [ ] 首次跨端生成前端和移动端代码模型 (`task gen-types`, `task gen-dart`)

---

## 📝 最近日志与备忘 (Changelog / Notes)

* **[最近更新]**: 后端全面转向 `uv` 作为包管理工具，废弃 `requirements.txt`；升级底层驱动为 `asyncmy`、`PyJWT`、`bcrypt` 等现代化库。后端首个 `/api/health` 接口成功跑通，基建跨入新阶段。
* **[架构沉淀]**: 确立 Monorepo 开发体验 (DX) 架构。引入 `.code-workspace` 彻底解决 IDE 多语言插件冲突问题；确立分布式 AI Context (`CLAUDE.md`) 规则；创建此 `STATUS.md` 用于全局进度统筹。
