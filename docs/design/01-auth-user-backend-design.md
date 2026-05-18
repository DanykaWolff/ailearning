# 01 Auth/User 后端设计

## 1. 文档信息

- 对应 PRD：`docs/requirements/01-user-system.prd.md`
- 文档状态：草案
- 适用范围：Auth/User 的数据库模型、API 契约、权限校验、批量导入、审计和实现边界

## 2. 设计目标

首期只实现学生和管理员两类账号，支撑：

- 管理员登录后台。
- 学生登录移动端。
- 管理员创建、导入、启用、禁用、重置学生账号。
- 管理员创建其他管理员账号。
- 学生首次登录强制修改初始密码。
- 同一账号同一 client type 多设备在线。
- 管理员确认密码用于高风险操作确认。
- 登录日志、审计日志、导入批次和导入明细可追踪。

首期不建设家长、老师、班级、学校、任课关系、RBAC、菜单权限和按钮权限。

## 3. 关键设计原则

### 3.1 Code First

数据库结构以 SQLAlchemy models 为唯一真实来源，通过 Alembic 生成迁移。

禁止直接手写 SQL 修改业务表结构。所有表结构变更必须先修改 SQLAlchemy models，再通过 Alembic 生成迁移。

### 3.2 不使用数据库外键

本项目业务表之间不建立物理外键约束。

原因：
- 降低迁移、批量导入、数据修复和后续模块拆分的耦合。
- 避免复杂业务删除、软删除、历史数据保留时被数据库外键阻塞。
- 保持所有跨表完整性规则集中在 service/repository 层，便于测试和审计。

工程要求：
- 所有关联字段仍使用明确命名，例如 `user_id`、`student_user_id`、`operator_user_id`。
- 关联字段必须建立普通索引。
- 写入子表前，service 必须显式检查主记录存在且状态允许。
- 删除采用软删除或状态变更，不依赖级联删除。
- repository 不做跨业务决策，跨表一致性由 service 在事务中编排。
- 定期数据巡检可检查孤儿记录，但不作为首期阻塞项。

### 3.3 固定账号类型，不做 RBAC

首期使用 `account_type` 判断访问权限：

| account_type | 入口 | 说明 |
|--------------|------|------|
| `student` | mobile | 学生学习流程，只能访问自己的业务数据 |
| `admin` | admin | 后台管理流程 |

不建设 `roles`、`user_roles`、`permissions`、`role_permissions`、`menus`。

### 3.4 学生身份规则

系统内身份使用不可变的系统学生编号：

- `student_code`：系统生成，全局唯一，不随真实学号、班级、学校变化而变化。
- `real_student_no`：真实学号，可为空、可重复、可变化，仅用于展示、导入参考和人工检索。
- `school_text`、`class_text`：首期只作为文本备注，不建设学校表和班级表。

不要使用“学校 + 班级 + 真实学号”拼接值作为系统主身份。

## 4. 数据表设计

### 4.1 `users`

用户主体表，保存登录账号、账号类型和登录密码。

建议字段：

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | bigint | PK | 用户 ID |
| `account_type` | varchar(32) | not null, index | `student` / `admin` |
| `username` | varchar(64) | not null, unique | 登录用户名 |
| `phone` | varchar(20) | nullable, unique | 可选联系方式 |
| `password_hash` | varchar(255) | not null | 登录密码哈希 |
| `nickname` | varchar(64) | nullable | 昵称 |
| `avatar_url` | varchar(500) | nullable | 头像访问 URL |
| `avatar_file_id` | bigint | nullable, index | 头像文件 ID，无外键 |
| `status` | varchar(32) | not null, index | `active` / `disabled` / `deleted` |
| `must_change_password` | bool | not null | 是否必须先修改初始密码 |
| `last_login_at` | datetime | nullable | 最后登录时间 |
| `created_by` | bigint | nullable, index | 创建人用户 ID，无外键 |
| `deleted_at` | datetime | nullable, index | 软删除时间 |
| `created_at` | datetime | not null | 创建时间 |
| `updated_at` | datetime | not null | 更新时间 |

规则：
- `username` 全局唯一。
- `phone` 可空；填写时全局唯一。
- 学生和管理员共用此表，通过 `account_type` 区分。
- 首个管理员由专门的初始化脚本（如 `scripts/init_admin.py`）创建。作为最佳实践，该脚本在系统首次部署时运行，通过读取环境变量（如 `INIT_ADMIN_USERNAME`, `INIT_ADMIN_PASSWORD`, `INIT_ADMIN_CONFIRM_PASSWORD`）安全注入凭证；若未配置环境变量，则由脚本自动生成强随机密码并仅输出在安全控制台日志中，严禁硬编码。当系统唯一的主管理员遗忘密码时，也可在服务器后台通过执行该运维脚本作为兜底恢复手段。

### 4.2 `student_profiles`

学生档案表。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | bigint | PK | 学生档案 ID |
| `user_id` | bigint | not null, unique | 学生用户 ID，无外键 |
| `student_code` | varchar(64) | not null, unique | 系统学生编号 |
| `real_name` | varchar(64) | not null | 真实姓名 |
| `nickname` | varchar(64) | nullable | 昵称 |
| `real_student_no` | varchar(64) | nullable, index | 真实学号，不唯一 |
| `grade` | int | not null, index | 年级，使用1-12代表小一至高三 |
| `learning_stage` | varchar(32) | nullable | 学习阶段 |
| `enrollment_at` | date | nullable | 入学时间 |
| `school_text` | varchar(128) | nullable, index | 学校文本备注 |
| `class_text` | varchar(128) | nullable, index | 班级文本备注 |
| `import_match_key` | varchar(128) | nullable, index | 导入软匹配键 |
| `status` | varchar(32) | not null, index | `active` / `inactive` / `deleted` |
| `remark` | varchar(500) | nullable | 备注 |
| `created_at` | datetime | not null | 创建时间 |
| `updated_at` | datetime | not null | 更新时间 |
| `deleted_at` | datetime | nullable, index | 软删除时间 |

规则：
- 一个学生账号必须有且只有一个学生档案。
- `student_code` 由系统生成，用于系统内强身份。
- `real_student_no` 不做唯一约束。
- `import_match_key` 只用于辅助重复导入识别，不作为学生主身份。

### 4.3 `admin_security_settings`

管理员确认密码设置表。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | bigint | PK | 设置 ID |
| `user_id` | bigint | not null, unique | 管理员用户 ID，无外键 |
| `confirmation_password_hash` | varchar(255) | not null | 管理员确认密码哈希 |
| `failed_attempt_count` | int | not null | 连续失败次数 |
| `locked_until` | datetime | nullable | 锁定到期时间 |
| `password_updated_at` | datetime | nullable | 确认密码更新时间 |
| `created_at` | datetime | not null | 创建时间 |
| `updated_at` | datetime | not null | 更新时间 |

规则：
- 管理员确认密码独立于登录密码。
- 创建其他管理员、重置账号、审核通过并发放激励时需要校验。
- 确认密码失败必须写审计日志。
- **锁定机制**：连续失败 5 次后锁定 30 分钟（`locked_until` 字段记录解锁时间）。锁定期间任何校验请求直接拒绝并写审计日志。校验成功后重置 `failed_attempt_count = 0` 和 `locked_until = null`。修改确认密码成功后同样重置锁定状态。

### 4.4 `refresh_tokens`

Refresh token 会话表，支持同端多设备在线。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | bigint | PK | Token ID |
| `user_id` | bigint | not null, index | 用户 ID，无外键 |
| `client_type` | varchar(32) | not null, index | `mobile` / `admin` |
| `refresh_token_hash` | varchar(64) | not null, unique | refresh token 的 sha256 哈希（hex，64字符） |
| `device_id` | varchar(128) | nullable, index | 设备 ID |
| `device_name` | varchar(128) | nullable | 设备名称 |
| `platform` | varchar(32) | nullable | 平台 |
| `app_version` | varchar(64) | nullable | App/Web 版本 |
| `ip_address` | varchar(64) | nullable | IP |
| `user_agent` | varchar(500) | nullable | UA |
| `expires_at` | datetime | not null, index | 过期时间 |
| `revoked_at` | datetime | nullable, index | 吊销时间 |
| `created_at` | datetime | not null | 创建时间 |
| `updated_at` | datetime | not null | 更新时间 |

规则：
- 只保存 refresh token 的 **sha256 哈希**（非 bcrypt）。sha256 是确定性哈希，支持数据库直查（`WHERE refresh_token_hash = sha256(token)`），且 token 本身为 `secrets.token_urlsafe(32)` 生成的高熵随机值（~256 位），无需慢哈希保护。
- access token 使用 JWT，不入库。
- refresh token 轮换时旧 token 标记为 revoked，新建一条记录。
- **部署注意**：从 bcrypt 迁移到 sha256 时，需清空旧 refresh_tokens 数据，强制所有用户重新登录（迁移脚本已包含此步骤）。

### 4.5 `login_logs`

登录日志表。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | bigint | PK | 日志 ID |
| `user_id` | bigint | nullable, index | 用户 ID，无外键；登录失败时可为空 |
| `username` | varchar(64) | nullable, index | 登录提交用户名 |
| `client_type` | varchar(32) | nullable, index | 登录端 |
| `result` | varchar(32) | not null, index | `success` / `failed` |
| `failure_reason` | varchar(255) | nullable | 失败原因 |
| `ip_address` | varchar(64) | nullable | IP |
| `user_agent` | varchar(500) | nullable | UA |
| `created_at` | datetime | not null, index | 创建时间 |

### 4.6 `audit_logs`

后台审计日志表。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | bigint | PK | 审计 ID |
| `operator_user_id` | bigint | nullable, index | 操作人，无外键 |
| `action` | varchar(64) | not null, index | 操作编码 |
| `target_type` | varchar(64) | nullable, index | 目标类型 |
| `target_id` | bigint | nullable, index | 目标 ID |
| `result` | varchar(32) | not null, index | `success` / `failed` |
| `reason` | varchar(255) | nullable | 失败原因或备注 |
| `metadata` | json | nullable | 扩展数据 |
| `ip_address` | varchar(64) | nullable | IP |
| `user_agent` | varchar(500) | nullable | UA |
| `created_at` | datetime | not null, index | 创建时间 |

### 4.7 `user_import_batches`

导入批次表。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | bigint | PK | 批次 ID |
| `file_id` | bigint | not null, index | 上传文件 ID，无外键 |
| `file_name` | varchar(255) | not null | 原始文件名 |
| `file_hash` | varchar(128) | not null, index | 文件内容 hash |
| `operator_user_id` | bigint | not null, index | 操作人，无外键 |
| `status` | varchar(32) | not null, index | `pending` / `processing` / `completed` / `failed` |
| `total_count` | int | not null | 总行数 |
| `success_count` | int | not null | 成功行数 |
| `failed_count` | int | not null | 失败行数 |
| `skipped_count` | int | not null | 跳过行数 |
| `result_file_path` | varchar(500) | nullable | 结果文件路径 |
| `created_at` | datetime | not null, index | 创建时间 |
| `updated_at` | datetime | not null | 更新时间 |

规则：
- 同一文件重复上传不直接拒绝，但要提示可能重复。
- 真正的幂等判断在导入行级执行。

### 4.8 `user_import_rows`

导入明细表。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | bigint | PK | 明细 ID |
| `batch_id` | bigint | not null, index | 批次 ID，无外键 |
| `row_no` | int | not null | Excel 行号 |
| `row_hash` | varchar(128) | not null, index | 标准化后的行 hash |
| `raw_data` | json | nullable | 原始行数据 |
| `normalized_data` | json | nullable | 标准化数据 |
| `import_match_key` | varchar(128) | nullable, index | 软匹配键 |
| `matched_user_id` | bigint | nullable, index | 匹配到的用户 ID，无外键 |
| `created_user_id` | bigint | nullable, index | 创建的用户 ID，无外键 |
| `created_profile_id` | bigint | nullable, index | 创建的档案 ID，无外键 |
| `status` | varchar(32) | not null, index | `success` / `failed` / `skipped` / `updated` |
| `message` | varchar(500) | nullable | 处理说明 |
| `created_at` | datetime | not null | 创建时间 |
| `updated_at` | datetime | not null | 更新时间 |

### 4.9 `uploaded_files`

上传文件记录表。上传模块是 common 能力，供头像、导入文件、任务附件、奖励素材、学习音视频等业务复用。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `id` | bigint | PK | 文件 ID |
| `uploader_user_id` | bigint | not null, index | 上传人用户 ID，无外键 |
| `client_type` | varchar(32) | not null, index | `mobile` / `admin` |
| `purpose` | varchar(64) | not null, index | 用途，例如 `avatar` / `student_import` / `task_attachment` / `reward_asset` / `learning_media` |
| `file_category` | varchar(32) | not null, index | `image` / `video` / `audio` / `document` / `other` |
| `original_name` | varchar(255) | not null | 原始文件名 |
| `object_key` | varchar(500) | not null, unique | 存储对象 key |
| `url` | varchar(1000) | nullable | 可访问 URL 或相对路径 |
| `mime_type` | varchar(128) | not null | MIME 类型 |
| `extension` | varchar(32) | nullable | 扩展名 |
| `size_bytes` | bigint | not null | 文件大小 |
| `sha256` | varchar(128) | nullable, index | 文件内容 hash |
| `status` | varchar(32) | not null, index | `uploaded` / `linked` / `deleted` / `rejected` |
| `scan_status` | varchar(32) | not null, index | `pending` / `passed` / `failed` / `skipped` |
| `metadata` | json | nullable | 图片宽高、音视频时长等扩展信息 |
| `created_at` | datetime | not null | 创建时间 |
| `updated_at` | datetime | not null | 更新时间 |
| `deleted_at` | datetime | nullable, index | 软删除时间 |

规则：
- 上传接口只负责接收、校验、落盘或写入对象存储，并返回文件记录。
- 业务接口负责把文件绑定到具体业务，例如用户头像、学生导入批次、任务附件。
- 文件表不使用外键；业务表保存 `file_id` 或业务需要的 URL。
- 同一个文件可通过 `sha256` 做重复上传提示，但不强制全局去重。
- 首期可以先使用后端直传 multipart；后续如接入 OSS/S3，可演进为预签名上传。
- 图片、视频、音频、文档分别限制 MIME 类型、扩展名和大小。
- 文件安全审核能力先预留 `scan_status`，首期可设置为 `skipped` 或 `passed`。

建议存储路径：

| purpose | file_category | 路径前缀 |
|---------|---------------|----------|
| `avatar` | `image` | `uploads/avatars/{yyyy}/{mm}/` |
| `student_import` | `document` | `uploads/imports/students/{yyyy}/{mm}/` |
| `task_attachment` | `image` / `video` / `audio` / `document` | `uploads/tasks/{yyyy}/{mm}/` |
| `reward_asset` | `image` / `video` | `uploads/rewards/{yyyy}/{mm}/` |
| `learning_media` | `image` / `video` / `audio` / `document` | `uploads/learning/{yyyy}/{mm}/` |

### 4.10 ~~`initial_credentials`~~（已移除）

> **决策记录**：`initial_credentials` 表已于 2026-05-18 移除。
>
> 原设计意图是记录初始密码哈希以便首次改密时校验，并追踪凭证是否已使用。经评估，该功能已被以下机制完全覆盖：
> - `users.password_hash`：直接存储初始密码哈希，`change_initial_password` 接口直接校验即可。
> - `users.must_change_password`：精确追踪"初始密码是否已被修改"状态。
> - `audit_logs`：记录 `change_initial_password` 操作，可追溯改密时间。
>
> 保留该表只会增加维护成本而无额外收益，故删除。

## 5. 批量导入幂等与去重策略

### 5.1 设计判断

重复导入不能简单依赖真实学号，因为真实学号可能重复、缺失或变化。

也不能把“学校 + 班级 + 真实学号 + 姓名”作为系统主身份，因为学校和班级当前不是结构化实体，且学生换班、转学、改名后都会改变该组合。

因此采用分层匹配：

1. 强身份匹配：系统学生编号。
2. 账号唯一字段匹配：用户名、手机号。
3. 软匹配：学校文本 + 班级文本 + 真实学号 + 真实姓名。
4. 无法明确匹配时创建新学生或标记失败，取决于导入模式。

### 5.2 标准化规则

导入前先对字段标准化：

- 去除前后空格。
- 全角数字转半角数字。
- 连续空白合并为单空格。
- 学校、班级、真实学号、姓名统一大小写或中文原样保留。
- 空字符串视为 null。

`import_match_key = sha256(normalized_school_text + '|' + normalized_class_text + '|' + normalized_real_student_no + '|' + normalized_real_name)`

只有四个字段都存在时才生成 `import_match_key`。

### 5.3 行内去重

同一个文件内：

- 如果 `row_hash` 完全重复，后续行标记为 `skipped`，原因是重复行。
- 如果 `import_match_key` 重复，后续行标记为 `failed`，原因是同文件疑似重复学生，需要人工确认。
- 如果用户名或手机号在同文件重复，后续行标记为 `failed`。

### 5.4 与存量数据匹配

处理每一行时按顺序匹配：

1. 如果提供 `student_code`，查找未删除学生档案。
   - 找到 1 条：按导入模式更新或跳过。
   - 找到 0 条：新建学生时不允许使用外部提供的 `student_code`，标记失败；后续可单独开放“按系统编号更新”导入模式。
2. 如果提供用户名，查找用户。
   - 找到同一个学生：更新或跳过。
   - 找到管理员或其他账号：标记失败。
3. 如果提供手机号，查找用户。
   - 找到同一个学生：更新或跳过。
   - 找到管理员或其他账号：标记失败。
4. 如果生成了 `import_match_key`，查找未删除学生档案。
   - 找到 1 条：认为是重复导入，默认跳过；如果导入模式为 update，则更新可变档案字段。
   - 找到多条：标记失败，原因是软匹配不唯一。
   - 找到 0 条：创建新学生。
5. 如果没有任何可匹配字段：创建新学生，但结果中提示匹配信息不足。

### 5.5 导入模式

首期建议支持两种模式：

| 模式 | 行为 |
|------|------|
| `create_only` | 发现已有学生时跳过，不更新 |
| `upsert` | 发现唯一匹配学生时更新可变档案字段 |

默认使用 `create_only`，更安全。

可变档案字段：`real_name`、`nickname`、`real_student_no`、`grade`、`learning_stage`、`enrollment_at`、`school_text`、`class_text`、`remark`。

不可变字段：`user_id`、`student_code`。

## 6. API 契约清单

### 6.1 Common

- `GET /api/v1/common/health`：健康检查。
- `POST /api/v1/common/uploads`：通用文件上传，multipart 直传，需登录。
- `GET /api/v1/common/uploads/{file_id}`：查询上传文件信息，需登录且按权限过滤。

上传参数：`purpose`、`file_category`、`file`。

上传返回：`file_id`、`url`、`object_key`、`mime_type`、`size_bytes`、`sha256`、`scan_status`。

### 6.2 Mobile Auth/User

- `POST /api/v1/mobile/auth/login`：学生登录。
- `POST /api/v1/mobile/auth/refresh`：刷新 token。
- `POST /api/v1/mobile/auth/logout`：退出登录。
- `GET /api/v1/mobile/users/me`：当前学生用户信息。
- `PATCH /api/v1/mobile/users/me`：更新当前学生资料，例如昵称、头像。
- `POST /api/v1/mobile/auth/change-initial-password`：首次修改初始密码。
- `POST /api/v1/mobile/auth/change-password`：修改登录密码。

规则：
- mobile 登录只允许 `student`。
- `must_change_password = true` 时只允许访问只读接口和改密接口。

### 6.3 Admin Auth/User

#### 认证相关
- `POST /api/v1/admin/auth/login`：管理员登录。
- `POST /api/v1/admin/auth/refresh`：刷新 token。
- `POST /api/v1/admin/auth/logout`：退出登录。
- `POST /api/v1/admin/auth/confirmation-password/verify`：校验管理员确认密码。
- `POST /api/v1/admin/auth/confirmation-password/change`：管理员修改自己的确认密码。

#### 当前管理员资料
- `GET /api/v1/admin/users/me`：当前管理员信息。
- `PATCH /api/v1/admin/users/me`：更新当前管理员资料，例如昵称、头像。

#### 学生管理
- `POST /api/v1/admin/users/students`：创建学生。
- `GET /api/v1/admin/users/students`：学生列表。
- `GET /api/v1/admin/users/students/{student_user_id}`：学生详情。
- `PATCH /api/v1/admin/users/students/{student_user_id}`：更新学生档案。
- `POST /api/v1/admin/users/students/{student_user_id}/disable`：禁用学生。
- `POST /api/v1/admin/users/students/{student_user_id}/enable`：启用学生。
- `POST /api/v1/admin/users/students/{student_user_id}/reset-password`：重置学生登录密码。重置后，该学生的 `must_change_password` 状态将被重新置为 `true`，下次登录必须强制改密。

#### 管理员管理
- `POST /api/v1/admin/users/admins`：创建管理员，需要管理员确认密码。
- `GET /api/v1/admin/users/admins`：管理员列表。
- `GET /api/v1/admin/users/admins/{admin_user_id}`：管理员详情。
- `PATCH /api/v1/admin/users/admins/{admin_user_id}`：更新管理员资料（昵称、头像等）。
- `POST /api/v1/admin/users/admins/{admin_user_id}/disable`：禁用管理员。
- `POST /api/v1/admin/users/admins/{admin_user_id}/enable`：启用管理员。
- `DELETE /api/v1/admin/users/admins/{admin_user_id}`：删除管理员（软删除）。
- `POST /api/v1/admin/users/admins/{admin_user_id}/reset-password`：重置管理员登录密码，需要管理员确认密码。
- `POST /api/v1/admin/users/admins/{admin_user_id}/reset-confirmation-password`：重置其他管理员的确认密码，需要当前管理员校验自己的确认密码。

#### 批量导入
- `GET /api/v1/admin/imports/students/template`：下载学生批量导入 Excel 模板。
- `POST /api/v1/admin/imports/students`：基于已上传的导入文件创建学生导入批次。
- `GET /api/v1/admin/imports/students/{batch_id}`：导入批次详情。
- `GET /api/v1/admin/imports/students/{batch_id}/rows`：导入明细列表。

## 7. 关键流程

### 7.1 登录

1. 根据用户名查找用户。
2. 校验账号状态。
3. 校验端侧入口：mobile 只允许学生，admin 只允许管理员。
4. 校验登录密码。
5. 写登录日志。
6. 生成 access token 和 refresh token。
7. refresh token 哈希入库。
8. 返回 token 和用户摘要。

### 7.2 首次修改密码

1. 校验学生登录态。
2. 校验 `must_change_password = true`。
3. 校验旧密码或初始密码（直接与 `users.password_hash` 比对）。
4. 更新 `password_hash`。
5. 设置 `must_change_password = false`。
6. 写审计日志（action: `change_initial_password`）。

### 7.3 创建管理员

1. 校验当前用户是管理员。
2. 校验当前管理员确认密码。
3. 校验新管理员用户名、手机号唯一。
4. 创建 `users(account_type=admin)`。
5. 创建 `admin_security_settings`。
6. 写审计日志。
7. 返回初始登录密码和初始确认密码，或提供一次性结果文件。

### 7.4 导入学生

1. 管理员先调用通用上传接口上传 Excel 文件，`purpose=student_import`，`file_category=document`。
2. 上传接口校验文件类型、大小和 hash，返回 `file_id`。
3. 管理员调用学生导入接口，传入 `file_id` 和导入模式。
4. Service 校验文件存在、上传人为当前管理员或当前管理员有权限访问，且文件用途为 `student_import`。
5. 创建导入批次。
6. 解析 Excel。
7. 标准化字段并计算 `row_hash`、`import_match_key`。
8. 执行行内去重。
9. 按强身份、账号唯一字段、软匹配顺序匹配存量学生。
10. 按导入模式创建、跳过或更新。
11. 每行写入导入明细。
12. 更新批次统计。
13. 生成结果文件。
14. 写审计日志。

## 8. 测试清单

- 管理员可登录 admin，学生不能登录 admin。
- 学生可登录 mobile，管理员不能登录 mobile。
- 禁用账号不能登录。
- 登录成功写 refresh token 和登录日志。
- refresh token 轮换后旧 token 不可用。
- 学生首次登录必须改密，改密前写操作被拒绝。
- 管理员创建学生后学生有唯一 `student_code`。
- 真实学号重复时允许创建不同学生。
- 管理员创建管理员时必须校验确认密码。
- 确认密码错误写审计日志。
- 导入同一文件重复行会跳过或失败。
- 重复导入同一学生时不重复创建账号。
- 软匹配命中多条时导入行失败。
- 导入结果批次和明细可查询。
- 上传头像后可更新当前用户头像。
- 非图片文件不能用于头像。
- 学生导入必须引用已上传的 `student_import` 文件。
- 非 Excel 文件不能创建学生导入批次。
## 9. Token 认证与安全策略

### 9.1 JWT 结构

系统采用双 Token 机制（Access Token + Refresh Token）：

- **Access Token**：
  - 类型：无状态 JWT。
  - Payload：包含 `sub` (user_id), `jti` (唯一标识), `exp` (过期时间), `type` (端类型)。
  - 存储：前端内存或加密存储。
- **Refresh Token**：
  - 类型：随机安全字符串（`secrets.token_urlsafe(32)`，~256 位熵）。
  - 存储：数据库 `refresh_tokens` 表，存储 **sha256 哈希**（hex，64字符）。sha256 是确定性哈希，支持数据库直查；token 本身高熵，无需 bcrypt 慢哈希保护。
  - 作用：用于在 Access Token 过期后静默获取新 Token。

### 9.2 差异化过期策略

根据端侧安全等级和用户体验需求，设置不同的过期时间：

| 端侧类型 | Access Token 有效期 | Refresh Token 有效期 | 说明 |
| :--- | :--- | :--- | :--- |
| **Admin (Web)** | 2 小时 | 7 天 | 高权限，需较频繁刷新 |
| **Mobile (Flutter)** | 30 天 | 60 天 | 追求用户体验，减少登录频率 |

### 9.3 Token 轮换与回收 (Rotation & Revocation)

1.  **Refresh Token 轮换**：
    - 每次调用 `/refresh` 接口时，旧的 Refresh Token 立即在数据库中标记为 `revoked_at`。
    - 接口返回一对全新的 Access Token 和 Refresh Token。
2.  **Access Token 黑名单**：
    - 在以下情况，Access Token 会被加入内存黑名单（`token_blacklist`）：
      - 用户显式调用 `/logout`。
      - 用户成功执行 `/refresh` 操作（可选严苛模式）。
    - 黑名单记录在内存中，过期时间与 Token 本身 `exp` 一致，过期后自动释放。

### 9.4 开发环境助手 (Debug Bypass)

为了提升开发效率，在开发环境下提供鉴权绕过机制：

- **配置项**：`DEBUG_SKIP_AUTH = true` 且 `ENV = development`。
- **行为**：
  - `get_current_user` 依赖项将跳过 JWT 签名和过期校验。
  - 系统默认以数据库中 ID=1 的用户身份（主管理员）作为当前操作者。
  - `/me` 接口将返回调试用户的固定 Payload。

### 9.5 公开接口定义规则

- **不带鉴权的接口**：路由函数参数中不包含 `Depends(get_current_user)` 或其派生依赖。
- **强制鉴权的接口**：必须包含 `CurrentAdmin` 或 `CurrentStudent` 依赖，否则 FastAPI 将自动返回 `401 Unauthorized`。
