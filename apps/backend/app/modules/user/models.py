from datetime import datetime
from sqlalchemy import BigInteger, Boolean, Date, DateTime, String, func, JSON, Integer
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

class User(Base):
    """
    系统全局用户基础表。
    提供统一的认证凭据（密码）、核心身份识别与状态控制。
    无论是学生还是管理员，均对应此表中的一条记录。
    """
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="全局自增ID，用作主键")
    account_type: Mapped[str] = mapped_column(String(32), index=True, nullable=False, comment="账号类型(admin/student)")
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, comment="系统内唯一登录名")
    phone: Mapped[str | None] = mapped_column(String(20), unique=True, nullable=True, comment="绑定的手机号，必须唯一")
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False, comment="Bcrypt加密后的密码哈希")
    nickname: Mapped[str | None] = mapped_column(String(64), nullable=True, comment="用户基础昵称")
    avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True, comment="用户头像的直链地址")
    avatar_file_id: Mapped[int | None] = mapped_column(BigInteger, index=True, nullable=True, comment="关联的上传文件表ID(用于头像管理)")
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, comment="用户状态(active/disabled)")
    must_change_password: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, comment="强制改密标记，为True时拦截所有写操作")
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, comment="最后一次成功登录的时间")
    created_by: Mapped[int | None] = mapped_column(BigInteger, index=True, nullable=True, comment="账号创建者的用户ID")
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, index=True, nullable=True, comment="软删除时间标记")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False, comment="账号创建时间")
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False, comment="账号信息最后更新时间")

class StudentProfile(Base):
    """
    学生档案表。
    扩展自 User 表，存储与 K12 学习相关的全部业务资料，与 User 为 1:1 关系。
    """
    __tablename__ = "student_profiles"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键ID")
    user_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False, comment="关联的全局User ID")
    student_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, comment="不可变的内部防伪学号/系统标识")
    real_name: Mapped[str] = mapped_column(String(64), nullable=False, comment="学生真实姓名")
    nickname: Mapped[str | None] = mapped_column(String(64), nullable=True, comment="学生展示昵称")
    real_student_no: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True, comment="学校实际的学号(仅用于展示和检索)")
    grade: Mapped[str] = mapped_column(String(32), index=True, nullable=False, comment="当前就读年级(如: Grade_3)")
    learning_stage: Mapped[str | None] = mapped_column(String(32), nullable=True, comment="所处学习阶段标识")
    enrollment_at: Mapped[datetime | None] = mapped_column(Date, nullable=True, comment="入学或报到日期")
    school_text: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True, comment="所属学校文本名称")
    class_text: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True, comment="所属班级文本名称")
    import_match_key: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True, comment="通过Excel导入时的匹配唯一键")
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, comment="档案状态(active/archived)")
    remark: Mapped[str | None] = mapped_column(String(500), nullable=True, comment="系统内备注说明")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False, comment="档案创建时间")
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False, comment="档案更新时间")
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, index=True, nullable=True, comment="软删除标记")

class AdminSecuritySetting(Base):
    """
    管理员安全配置表。
    扩展自 User 表，用于存储管理员专有的安全设置，如：确认密码。
    """
    __tablename__ = "admin_security_settings"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键ID")
    user_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False, comment="关联的管理员User ID")
    confirmation_password_hash: Mapped[str] = mapped_column(String(255), nullable=False, comment="高危操作专用的确认密码哈希")
    failed_attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="连续失败的密码尝试次数")
    locked_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, comment="账号或操作被锁定的结束时间")
    password_updated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, comment="确认密码最后一次修改的时间")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False, comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False, comment="最后更新时间")

class InitialCredential(Base):
    """
    账号初始凭据发放表。
    用于记录管理员给学生批量生成的初始账号或动态分配的一次性凭据。
    """
    __tablename__ = "initial_credentials"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键ID")
    user_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=False, comment="关联的用户ID")
    credential_hash: Mapped[str] = mapped_column(String(255), nullable=False, comment="初始凭据哈希(避免明文存储)")
    credential_type: Mapped[str] = mapped_column(String(32), nullable=False, comment="凭据类型(password/ticket)")
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, comment="初始凭据的有效截止时间")
    used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, comment="凭据被使用/消耗的时间(为空代表未消费)")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False, comment="记录生成时间")

class UserImportBatch(Base):
    """
    用户批量导入批次表。
    记录由系统管理员发起的每一次Excel/CSV导入任务结果。
    """
    __tablename__ = "user_import_batches"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键ID")
    file_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=False, comment="关联的原始上传文件ID")
    file_name: Mapped[str] = mapped_column(String(255), nullable=False, comment="导入文件名，用于溯源")
    file_hash: Mapped[str] = mapped_column(String(128), index=True, nullable=False, comment="文件内容哈希，防重复导入")
    operator_user_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=False, comment="执行导入任务的管理员ID")
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, comment="任务总体状态(processing/completed/failed)")
    total_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="本次导入解析出的总行数")
    success_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="成功创建/更新的条目数")
    failed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="处理失败的条目数")
    skipped_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="被跳过(如无更新)的条目数")
    result_file_path: Mapped[str | None] = mapped_column(String(500), nullable=True, comment="包含失败原因的执行结果文件路径")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True, nullable=False, comment="导入任务创建时间")
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False, comment="导入任务结束或更新时间")

class UserImportRow(Base):
    """
    用户导入行级明细表。
    追踪单次导入任务中，每一行数据的处理结果与失败详情。
    """
    __tablename__ = "user_import_rows"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键ID")
    batch_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=False, comment="所属批次ID")
    row_no: Mapped[int] = mapped_column(Integer, nullable=False, comment="在原始文件中的行号")
    row_hash: Mapped[str] = mapped_column(String(128), index=True, nullable=False, comment="当前行核心内容的哈希，辅助防重")
    raw_data: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="原始行解析得到的原始JSON数据")
    normalized_data: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="清洗和验证后生成的规范化数据")
    import_match_key: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True, comment="根据匹配规则提取出的唯一键")
    matched_user_id: Mapped[int | None] = mapped_column(BigInteger, index=True, nullable=True, comment="如果在系统中匹配到了已有用户，则记录ID")
    created_user_id: Mapped[int | None] = mapped_column(BigInteger, index=True, nullable=True, comment="此次导入新创建的用户ID")
    created_profile_id: Mapped[int | None] = mapped_column(BigInteger, index=True, nullable=True, comment="此次导入新创建的档案ID")
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, comment="当前行的处理状态(success/failed/skipped)")
    message: Mapped[str | None] = mapped_column(String(500), nullable=True, comment="如果有错误或警告，记录具体信息")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False, comment="记录创建时间")
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False, comment="记录更新时间")
