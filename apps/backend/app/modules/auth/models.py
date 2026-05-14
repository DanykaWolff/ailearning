from datetime import datetime
from sqlalchemy import BigInteger, DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

class RefreshToken(Base):
    """
    长效登录令牌表 (Refresh Token)。
    用于管理用户的登录会话，支持设备的登出、撤销及状态跟踪。
    """
    __tablename__ = "refresh_tokens"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True, comment="主键ID")
    user_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=False, comment="归属的用户ID")
    client_type: Mapped[str] = mapped_column(String(32), index=True, nullable=False, comment="签发客户端类型(admin/mobile)")
    refresh_token_hash: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, comment="Refresh Token的哈希值(防泄漏)")
    device_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True, comment="客户端设备唯一标识")
    device_name: Mapped[str | None] = mapped_column(String(128), nullable=True, comment="设备可读名称")
    platform: Mapped[str | None] = mapped_column(String(32), nullable=True, comment="操作系统平台(ios/android/web)")
    app_version: Mapped[str | None] = mapped_column(String(64), nullable=True, comment="应用版本号")
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True, comment="签发时的IP地址")
    user_agent: Mapped[str | None] = mapped_column(String(500), nullable=True, comment="签发时的UA信息")
    expires_at: Mapped[datetime] = mapped_column(DateTime, index=True, nullable=False, comment="令牌过期时间")
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, index=True, nullable=True, comment="令牌被撤销的时间(为空代表有效)")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False, comment="签发时间")
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False, comment="更新时间")
