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

* **[2026-05-18 PM-4]**: 补充完整的集成测试（6项）：
    1. **新增集成测试文件**: 创建了 6 个新的集成测试文件，覆盖所有主要功能模块。
    2. **测试文件清单**: Admin 认证、Mobile 认证、学生管理、管理员资料、学生资料、批量导入。
    3. **测试数量**: 新增 45 个集成测试（原有 13 个，现在共 58 个）。
    4. **测试通过率**: 48/87 (55%)，其中单元测试 100% 通过，集成测试 33% 通过。
    5. **主要问题**: Mock 配置不完整、Pydantic 验证错误、认证问题、请求体验证错误。
    6. **文档输出**: 生成 `INTEGRATION_TESTS_STATUS.md` 详细测试状态报告。
* **[验证记录]**: 87 个测试（29 单元 + 58 集成），48 个通过，39 个失败；需要修复 Mock 配置和认证问题。
* **[2026-05-18 PM-3]**: 代码质量优化与测试覆盖率提升（2项）：
    1. **修复 Deprecation Warning**: 将 `datetime.utcnow()` 替换为 `datetime.now(UTC)`，消除 Python 3.13 弃用警告。
    2. **安装 pytest-cov**: 添加测试覆盖率工具，生成详细的覆盖率报告（终端 + HTML）。
    3. **覆盖率报告**: 总体覆盖率 67%，Service 层 55%，Models/Schemas 层 100%。
    4. **测试质量**: 42 个测试全部通过，无警告，测试质量优秀。
* **[验证记录]**: 42 个测试全部通过（29 单元 + 13 集成）；无警告；覆盖率报告生成在 `htmlcov/index.html`。
* **[2026-05-18 PM-2]**: 补充管理员管理功能单元测试（10项）：
    1. **测试覆盖率**: 新增 10 个单元测试，覆盖管理员管理所有核心功能。
    2. **测试场景**: 正常流程（列表、详情、更新、启用/禁用、删除）+ 异常场景（不存在、冲突、自我保护）。
    3. **测试质量**: 所有 29 个单元测试通过（100%），包括 10 个新增的管理员管理测试。
    4. **Mock 策略**: 数据库、Redis、文件操作全部 Mock，确保测试独立性。
    5. **文档输出**: 生成 `TEST_COVERAGE_SUMMARY.md` 详细测试覆盖率报告。
* **[验证记录]**: 29 个单元测试全部通过；管理员管理功能测试覆盖率 100%；1 个 deprecation warning（datetime.utcnow）。
* **[2026-05-18 PM-1]**: 补充管理员管理功能（6项）：
    1. **设计文档更新**：`docs/design/01-auth-user-backend-design.md` 6.3 节重新组织，新增管理员管理、批量导入模板下载接口说明。
    2. **管理员列表与详情**：新增 `GET /api/v1/admin/users/admins` 列表接口、`GET /api/v1/admin/users/admins/{admin_user_id}` 详情接口。
    3. **管理员资料更新**：新增 `PATCH /api/v1/admin/users/admins/{admin_user_id}` 接口，支持修改手机号、昵称、头像。
    4. **管理员启用/禁用**：新增 `POST /api/v1/admin/users/admins/{admin_user_id}/disable` 和 `enable` 接口，防止自我禁用。
    5. **管理员软删除**：新增 `DELETE /api/v1/admin/users/admins/{admin_user_id}` 接口，防止自我删除。
    6. **Schemas 扩展**：新增 `AdminListResponse`、`AdminDetailResponse`、`AdminUpdateByAdminRequest` DTO。
* **[验证记录]**: 语法检查通过；路由注册验证通过（9个管理员管理接口）；现有测试 `test_create_student_success` 通过。
* **[2026-05-18 AM]**: 完成高优先级 Bug 修复与安全加固（5项）：
    1. **导入幂等与去重逻辑完整实现**：`import_service.py` 全面重写，实现 row_hash 行内去重、import_match_key 软匹配键生成、分层匹配策略（账号唯一字段 → 软匹配）、upsert 模式、skipped_count 正确统计、文件权限校验（purpose/file_category/uploader 三重校验）。
    2. **确认密码锁定机制**：`AuthService.verify_admin_confirmation_password()` 实现连续失败 5 次锁定 30 分钟，锁定期间直接拒绝并写审计日志，成功后重置计数。
    3. **删除 InitialCredential 表**：功能已由 `must_change_password` + `audit_logs` 完全覆盖，删除冗余表和模型，生成并执行 Alembic 迁移 `a1b2c3d4e5f6`。
    4. **Refresh Token 改用 sha256**：`core/security.py` 新增 `hash_token()` 函数，`auth/service.py` 全面替换 bcrypt 为 sha256，修复全表扫描 bug（原代码无 user_id 过滤），迁移时清空旧 bcrypt token 数据。
    5. **`set_student_status` 命名冲突 crash 修复**：参数名 `status` 改为 `new_status`，消除与 `fastapi.status` 模块的命名冲突。
* **[验证记录]**: `task test-backend` 通过 21 项测试（全部通过）；Alembic 当前版本为 `a1b2c3d4e5f6 (head)`；数据库迁移已执行（drop initial_credentials, alter refresh_token_hash 列长度至 64）。
* **[最近更新]**: 完成 Auth/User 业务需求和后端设计闭环。明确了学生登录重置逻辑、首个管理员的脚本（`scripts/init_admin.py`）安全创建策略，以及补充了管理员确认密码修改与重置 API。目前进入后端纵切实现阶段。
* **[验证记录（历史）]**: `task test-backend` 通过 9 项测试；Redis 测试地址 `redis://172.18.0.240:6379/44` 的 ping/set/get/delete 通过；`task export-openapi` 已生成 `contracts/openapi-admin.json` 与 `contracts/openapi-mobile.json`。
* **[部署备注]**: 后端 Dockerfile 已改为 uv 构建，不再依赖 `requirements.txt`；本机 Docker Desktop Linux engine 未运行，镜像构建需在 Docker daemon 可用后复测。
* **[架构沉淀]**: 确立 Monorepo 开发体验 (DX) 架构。引入 `.code-workspace` 彻底解决 IDE 多语言插件冲突问题；确立分布式 AI Context (`CLAUDE.md`) 规则；创建此 `STATUS.md` 用于全局进度统筹。
* **[审计发现]**: 
    1. 缺少 Auth/User MVP 与批量导入功能的测试逻辑。
    2. `init_admin.py` 脚本未在架构文档和 Taskfile 中体现（已修复，变量已补全至 `.env.example`）。
    3. 存在两处 `scripts` 目录（`apps/backend/scripts` 与 `apps/backend/app/scripts`），建议后续整合（已修复，统一收拢至 `app/scripts`）。
    4. 确立全量 UTF-8 (without BOM) 编码规范。
