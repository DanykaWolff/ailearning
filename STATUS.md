# 📈 EduPlay 项目开发进度 (STATUS)

> **核心作用**：本文件是 EduPlay 项目开发进度的 **唯一真实来源 (Single Source of Truth)**。无论人类开发者还是 AI 助手，在开始新的开发周期前，**必须首先阅读**此文件以同步当前上下文。在一个开发里程碑完成后，也应**及时更新**此文件。

## 🎯 当前所处阶段

- [x] **阶段零：项目骨架与规范确立 (Monorepo 架构、Taskfile、AI Context)**
- [x] **阶段一：各端框架初始化与基础设施打通**
- [x] **阶段二：核心业务 API 与数据库表设计** (完成 Auth/User MVP 与批量导入)
- [ ] **阶段三：管理后台与移动端 UI 基础实现**
- [ ] **阶段四：人工审核优化阶段** 👈 **我们在这里**
- [ ] **阶段五：全链路跨端联调与功能完善**

---

## 📊 各模块详细进度

### ⚙️ 后端服务 (Backend - Python FastAPI)
- [x] 目录骨架与规范文档 (`docs/README.md`) 创建
- [x] Python 依赖配置 (全面拥抱极速 `uv` 与 `pyproject.toml`) 已就绪
- [x] FastAPI 项目入口文件初始化
- [x] 后端轻量模块化单体基础架构破坏性重构完成
- [x] 数据库模型 (Models) 初始化
- [x] 第一个健康检查 (Health Check) 接口开发
- [x] 日志、Trace、统一响应、Redis 工具、ARQ Worker、OpenAI Client 封装完成
- [x] Alembic 基础迁移生成并执行至 head
- [x] Auth/User 跨端业务需求确认（首期简化为学生与管理员两类账号，PRD 草案持续补充：`docs/requirements/01-user-system.prd.md`）
- [x] Auth/User 数据模型与 API 契约设计
- [x] Auth/User 后端纵切实现与测试 (含密码状态流转、高危确认密码等)
- [x] User 学生账号 Excel 批量导入功能 (基于 openpyxl 同步解析方案)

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
- [x] 首次生成并导出双端契约：`contracts/openapi-admin.json` 与 `contracts/openapi-mobile.json`
- [x] 双契约文档与测试路径对齐完成
- [ ] 首次跨端生成前端和移动端代码模型 (`task gen-types`, `task gen-dart`)

---

## 📝 最近日志与备忘 (Changelog / Notes)

* **[最近更新]**: 完成 Auth/User 业务需求和后端设计闭环。明确了学生登录重置逻辑、首个管理员的脚本（`scripts/init_admin.py`）安全创建策略，以及补充了管理员确认密码修改与重置 API。目前进入后端纵切实现阶段。
* **[验证记录]**: `task test-backend` 通过 9 项测试；Redis 测试地址 `redis://172.18.0.240:6379/44` 的 ping/set/get/delete 通过；Alembic 当前版本为 `c4e5eaee2cd0 (head)`；`task export-openapi` 已生成 `contracts/openapi-admin.json` 与 `contracts/openapi-mobile.json`。
* **[部署备注]**: 后端 Dockerfile 已改为 uv 构建，不再依赖 `requirements.txt`；本机 Docker Desktop Linux engine 未运行，镜像构建需在 Docker daemon 可用后复测。
* **[架构沉淀]**: 确立 Monorepo 开发体验 (DX) 架构。引入 `.code-workspace` 彻底解决 IDE 多语言插件冲突问题；确立分布式 AI Context (`CLAUDE.md`) 规则；创建此 `STATUS.md` 用于全局进度统筹。
* **[审计发现]**: 
    1. 缺少 Auth/User MVP 与批量导入功能的测试逻辑。
    2. `init_admin.py` 脚本未在架构文档和 Taskfile 中体现（已修复，变量已补全至 `.env.example`）。
    3. 存在两处 `scripts` 目录（`apps/backend/scripts` 与 `apps/backend/app/scripts`），建议后续整合（已修复，统一收拢至 `app/scripts`）。
    4. 确立全量 UTF-8 (without BOM) 编码规范。
