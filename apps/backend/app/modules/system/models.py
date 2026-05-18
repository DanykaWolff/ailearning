from datetime import datetime
from sqlalchemy import BigInteger, DateTime, String, func, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

class LoginLog(Base):
    """
    系统登录日志表。
    记录管理后台与移动端所有的登录尝试行为及结果。
    """
    __tablename__ = "login_logs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键ID")
    user_id: Mapped[int | None] = mapped_column(BigInteger, index=True, nullable=True, comment="用户ID，登录成功后记录")
    username: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True, comment="尝试登录的用户名")
    client_type: Mapped[str | None] = mapped_column(String(32), index=True, nullable=True, comment="客户端类型(admin/mobile)")
    result: Mapped[str] = mapped_column(String(32), index=True, nullable=False, comment="登录结果(success/failed)")
    failure_reason: Mapped[str | None] = mapped_column(String(255), nullable=True, comment="失败原因说明")
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True, comment="登录IP地址")
    user_agent: Mapped[str | None] = mapped_column(String(500), nullable=True, comment="浏览器或设备UA信息")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True, nullable=False, comment="日志创建时间")

class AuditLog(Base):
    """
    系统审计日志表。
    记录所有管理员或关键角色的高危操作和核心配置变更。
    """
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键ID")
    operator_user_id: Mapped[int | None] = mapped_column(BigInteger, index=True, nullable=True, comment="操作人ID")
    action: Mapped[str] = mapped_column(String(64), index=True, nullable=False, comment="操作动作标识(如: create_admin)")
    target_type: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True, comment="被操作目标类型(如: user)")
    target_id: Mapped[int | None] = mapped_column(BigInteger, index=True, nullable=True, comment="被操作目标ID")
    result: Mapped[str] = mapped_column(String(32), index=True, nullable=False, comment="操作结果(success/failed)")
    reason: Mapped[str | None] = mapped_column(String(255), nullable=True, comment="失败原因或补充说明")
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSON, nullable=True, comment="相关元数据或请求载荷")
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True, comment="操作IP地址")
    user_agent: Mapped[str | None] = mapped_column(String(500), nullable=True, comment="操作UA信息")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True, nullable=False, comment="日志记录时间")

class UploadedFile(Base):
    """
    全局上传文件记录表。
    记录所有上传到对象存储的文件元数据，用于后续的审查或引用。
    """
    __tablename__ = "uploaded_files"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键ID")
    uploader_user_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=False, comment="上传者ID")
    client_type: Mapped[str] = mapped_column(String(32), index=True, nullable=False, comment="上传来源客户端(admin/mobile)")
    purpose: Mapped[str] = mapped_column(String(64), index=True, nullable=False, comment="文件业务用途(如: avatar, assignment)")
    file_category: Mapped[str] = mapped_column(String(32), index=True, nullable=False, comment="文件类别(image/audio/video/doc)")
    original_name: Mapped[str] = mapped_column(String(255), nullable=False, comment="用户上传时的原始文件名")
    object_key: Mapped[str] = mapped_column(String(500), unique=True, nullable=False, comment="对象存储的唯一Key")
    url: Mapped[str | None] = mapped_column(String(1000), nullable=True, comment="文件的访问URL")
    mime_type: Mapped[str] = mapped_column(String(128), nullable=False, comment="文件的MIME类型")
    extension: Mapped[str | None] = mapped_column(String(32), nullable=True, comment="文件扩展名(如: .png)")
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="文件大小(字节数)")
    sha256: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True, comment="文件SHA256哈希值，用于秒传去重")
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, comment="文件状态(uploaded/linked/deleted/rejected)")
    scan_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, comment="机审状态(pending/passed/failed/skipped)")
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSON, nullable=True, comment="附加元数据信息")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False, comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False, comment="更新时间")
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, index=True, nullable=True, comment="软删除时间")
