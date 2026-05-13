# Changelog — EduPlay Backend

## [Unreleased]

### 架构设计完成
- ✅ 确立轻量级模块化单体架构（Modular Monolith）
- ✅ 明确四层分层职责：models → repository → service → routers
- ✅ 统一响应结构与游标分页规范
- ✅ 全链路追踪（trace_id）设计
- ✅ 依赖注入模式（core/dependencies.py）
- ✅ AI 业务特殊规范（Prompt 版本管理、重试策略、监控埋点）
- ✅ 测试体系设计（unit/integration/fixtures）

### 技术栈确认
- FastAPI（Web 框架）
- SQLAlchemy 2.x async（ORM）
- asyncmy（MySQL 异步驱动）
- Alembic（数据库迁移）
- Pydantic v2（数据校验）
- PyJWT + bcrypt（认证加密）
- uv（包管理）
- loguru（日志）
- arq（异步任务队列）
- tenacity（重试机制）

### 待开发
- 数据库连接配置（MySQL 8.0+）
- 用户认证 API（JWT）
- 学习功能 API
- AI 功能模块实现
- 单元测试与集成测试

---

*格式参考 [Keep a Changelog](https://keepachangelog.com/)*
