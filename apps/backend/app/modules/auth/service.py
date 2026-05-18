import secrets
from datetime import datetime, timedelta, timezone

from fastapi import status
from redis.asyncio import Redis

from app.core.cache import token_blacklist
from app.core.config import settings
from app.core.exceptions import BusinessException
from app.core.security import create_access_token, hash_password, hash_token, verify_password
from app.modules.auth.models import RefreshToken
from app.modules.auth.repository import AuthRepository
from app.modules.auth.schemas.auth import (
    ChangeInitialPasswordRequest,
    ChangePasswordRequest,
    LoginRequest,
    TokenResponse,
)
from app.modules.system.models import AuditLog, LoginLog
from app.modules.user.repository import AdminSecurityRepository, UserRepository
from app.shared.enums.error_code import ErrorCode

# 确认密码连续失败上限，超过后锁定账号
_CONFIRM_PWD_MAX_ATTEMPTS = 5
# 锁定时长（分钟）
_CONFIRM_PWD_LOCK_MINUTES = 30


class AuthService:
    """
    认证核心业务逻辑服务。
    负责处理用户登录、Token 签发、密码校验与修改、以及高危操作的确认密码管理。
    """

    def __init__(self, db, redis: Redis):
        self.db = db
        self.user_repo = UserRepository(db)
        self.auth_repo = AuthRepository(db)
        self.admin_sec_repo = AdminSecurityRepository(db)
        self.redis = redis

    # ------------------------------------------------------------------
    # 登录 / Token
    # ------------------------------------------------------------------

    async def login(
        self,
        req: LoginRequest,
        client_type: str,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> TokenResponse:
        """执行用户登录逻辑，签发长短期的访问凭证。"""
        user = await self.user_repo.get_user_by_username(req.username)

        async def _log_and_raise(reason: str, code: int, http_status: int = status.HTTP_400_BAD_REQUEST):
            self.db.add(LoginLog(
                user_id=user.id if user else None,
                username=req.username,
                client_type=client_type,
                result="failed",
                failure_reason=reason,
                ip_address=ip_address,
                user_agent=user_agent,
            ))
            await self.db.commit()
            raise BusinessException(message=reason, code=code, status_code=http_status)

        if not user or not verify_password(req.password, user.password_hash):
            await _log_and_raise(
                "Invalid username or password",
                ErrorCode.PASSWORD_ERROR.value,
                status.HTTP_401_UNAUTHORIZED,
            )

        if user.status != "active":
            await _log_and_raise(
                "Account is disabled",
                ErrorCode.ACCOUNT_DISABLED.value,
                status.HTTP_403_FORBIDDEN,
            )

        if client_type == "mobile" and user.account_type != "student":
            await _log_and_raise(
                "Admin cannot log in to mobile",
                ErrorCode.ACCOUNT_TYPE_MISMATCH.value,
                status.HTTP_403_FORBIDDEN,
            )
        if client_type == "admin" and user.account_type != "admin":
            await _log_and_raise(
                "Student cannot log in to admin",
                ErrorCode.ACCOUNT_TYPE_MISMATCH.value,
                status.HTTP_403_FORBIDDEN,
            )

        access_token, raw_refresh = self._issue_tokens(user.id, client_type)
        access_delta, refresh_delta = self._get_token_deltas(client_type)

        rt = RefreshToken(
            user_id=user.id,
            client_type=client_type,
            # sha256 哈希：确定性，支持数据库直查；refresh token 本身高熵，无需 bcrypt 慢哈希
            refresh_token_hash=hash_token(raw_refresh),
            expires_at=datetime.now(timezone.utc).replace(tzinfo=None) + refresh_delta,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        await self.auth_repo.create_refresh_token(rt)

        self.db.add(LoginLog(
            user_id=user.id,
            username=req.username,
            client_type=client_type,
            result="success",
            ip_address=ip_address,
            user_agent=user_agent,
        ))

        user.last_login_at = datetime.now(timezone.utc).replace(tzinfo=None)
        await self.user_repo.update_user(user)
        await self.db.commit()

        return TokenResponse(
            access_token=access_token,
            refresh_token=raw_refresh,
            must_change_password=user.must_change_password,
        )

    async def refresh_token(
        self,
        refresh_token: str,
        client_type: str,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> TokenResponse:
        """刷新 Token（Rotation 策略：旧 token 立即撤销，签发新的一对）。"""
        token_hash = hash_token(refresh_token)

        # 先用 sha256 哈希直接走索引查库，无需全表扫描或 Python 层逐一比对
        # 此处无法提前知道 user_id，所以只用 hash + client_type 过滤
        from sqlalchemy import select as sa_select
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        result = await self.db.execute(
            sa_select(RefreshToken).where(
                RefreshToken.refresh_token_hash == token_hash,
                RefreshToken.client_type == client_type,
                RefreshToken.revoked_at.is_(None),
                RefreshToken.expires_at > now,
            )
        )
        valid_rt = result.scalar_one_or_none()

        if not valid_rt:
            raise BusinessException(
                message="Invalid or expired refresh token",
                code=ErrorCode.TOKEN_INVALID.value,
                status_code=status.HTTP_401_UNAUTHORIZED,
            )

        user = await self.user_repo.get_user_by_id(valid_rt.user_id)
        if not user or user.status != "active":
            raise BusinessException(
                message="User disabled or not found",
                code=ErrorCode.ACCOUNT_DISABLED.value,
                status_code=status.HTTP_403_FORBIDDEN,
            )

        # 轮换：撤销旧 token，签发新的一对
        valid_rt.revoked_at = now
        _, refresh_delta = self._get_token_deltas(client_type)
        access_token, raw_refresh = self._issue_tokens(user.id, client_type)

        new_rt = RefreshToken(
            user_id=user.id,
            client_type=client_type,
            refresh_token_hash=hash_token(raw_refresh),
            expires_at=now + refresh_delta,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.db.add(new_rt)
        await self.db.commit()

        return TokenResponse(
            access_token=access_token,
            refresh_token=raw_refresh,
            must_change_password=user.must_change_password,
        )

    async def logout(
        self,
        refresh_token: str,
        client_type: str,
        user_id: int,
        token_payload: dict | None = None,
    ) -> None:
        """登出：撤销 Refresh Token，并将 Access Token 加入内存黑名单。"""
        token_hash = hash_token(refresh_token)
        valid_rt = await self.auth_repo.get_refresh_token_by_hash(
            token_hash, user_id, client_type
        )
        if valid_rt:
            valid_rt.revoked_at = datetime.now(timezone.utc).replace(tzinfo=None)
        await self.db.commit()

        if token_payload:
            jti = token_payload.get("jti")
            exp = token_payload.get("exp")
            if jti and exp:
                token_blacklist.add(jti, float(exp))

    # ------------------------------------------------------------------
    # 密码管理
    # ------------------------------------------------------------------

    async def change_initial_password(
        self,
        user_id: int,
        req: ChangeInitialPasswordRequest,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> None:
        """处理首次登录的强制改密流程。"""
        user = await self.user_repo.get_user_by_id(user_id)

        if not user or not user.must_change_password:
            raise BusinessException(
                message="Not in initial password state",
                code=ErrorCode.VALIDATION_ERROR.value,
            )

        if not verify_password(req.initial_password, user.password_hash):
            raise BusinessException(
                message="Invalid initial password",
                code=ErrorCode.PASSWORD_ERROR.value,
            )

        user.password_hash = hash_password(req.new_password)
        user.must_change_password = False
        await self.user_repo.update_user(user)

        self.db.add(AuditLog(
            operator_user_id=user_id,
            action="change_initial_password",
            target_type="user",
            target_id=user_id,
            result="success",
            ip_address=ip_address,
            user_agent=user_agent,
        ))
        await self.db.commit()

    async def change_password(
        self,
        user_id: int,
        req: ChangePasswordRequest,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> None:
        """处理用户的日常密码修改。"""
        user = await self.user_repo.get_user_by_id(user_id)

        if not verify_password(req.old_password, user.password_hash):
            raise BusinessException(
                message="Invalid old password",
                code=ErrorCode.PASSWORD_ERROR.value,
            )

        user.password_hash = hash_password(req.new_password)
        await self.user_repo.update_user(user)

        self.db.add(AuditLog(
            operator_user_id=user_id,
            action="change_password",
            target_type="user",
            target_id=user_id,
            result="success",
            ip_address=ip_address,
            user_agent=user_agent,
        ))
        await self.db.commit()

    # ------------------------------------------------------------------
    # 管理员确认密码（含锁定机制）
    # ------------------------------------------------------------------

    async def verify_admin_confirmation_password(
        self,
        user_id: int,
        password: str,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> None:
        """校验管理员专属的高危操作确认密码，含连续失败锁定机制。"""
        admin_sec = await self.admin_sec_repo.get_by_user_id(user_id)
        if not admin_sec:
            raise BusinessException(
                message="Admin security settings not found",
                code=ErrorCode.FORBIDDEN.value,
                status_code=status.HTTP_403_FORBIDDEN,
            )

        # 检查是否处于锁定期
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        if admin_sec.locked_until and admin_sec.locked_until > now:
            remaining = int((admin_sec.locked_until - now).total_seconds() / 60) + 1
            self.db.add(AuditLog(
                operator_user_id=user_id,
                action="verify_confirmation_password",
                target_type="admin_security",
                target_id=admin_sec.id,
                result="failed",
                reason=f"Account locked, {remaining} minutes remaining",
                ip_address=ip_address,
                user_agent=user_agent,
            ))
            await self.db.commit()
            raise BusinessException(
                message=f"Too many failed attempts. Try again in {remaining} minutes.",
                code=ErrorCode.FORBIDDEN.value,
                status_code=status.HTTP_403_FORBIDDEN,
            )

        if not verify_password(password, admin_sec.confirmation_password_hash):
            # 累加失败次数
            admin_sec.failed_attempt_count += 1

            if admin_sec.failed_attempt_count >= _CONFIRM_PWD_MAX_ATTEMPTS:
                # 达到上限，锁定账号
                admin_sec.locked_until = now + timedelta(minutes=_CONFIRM_PWD_LOCK_MINUTES)
                admin_sec.failed_attempt_count = 0  # 重置计数，锁定期结束后重新计算
                reason = f"Locked after {_CONFIRM_PWD_MAX_ATTEMPTS} failed attempts"
            else:
                remaining_attempts = _CONFIRM_PWD_MAX_ATTEMPTS - admin_sec.failed_attempt_count
                reason = f"Invalid confirmation password, {remaining_attempts} attempts remaining"

            self.db.add(AuditLog(
                operator_user_id=user_id,
                action="verify_confirmation_password",
                target_type="admin_security",
                target_id=admin_sec.id,
                result="failed",
                reason=reason,
                ip_address=ip_address,
                user_agent=user_agent,
            ))
            await self.db.commit()
            raise BusinessException(
                message="Invalid confirmation password",
                code=ErrorCode.PASSWORD_ERROR.value,
            )

        # 校验成功：重置失败计数和锁定状态
        admin_sec.failed_attempt_count = 0
        admin_sec.locked_until = None

        self.db.add(AuditLog(
            operator_user_id=user_id,
            action="verify_confirmation_password",
            target_type="admin_security",
            target_id=admin_sec.id,
            result="success",
            ip_address=ip_address,
            user_agent=user_agent,
        ))
        await self.db.commit()

    async def change_confirmation_password(
        self,
        user_id: int,
        old_password: str,
        new_password: str,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> None:
        """修改管理员的确认密码。"""
        admin_sec = await self.admin_sec_repo.get_by_user_id(user_id)
        if not admin_sec:
            raise BusinessException(
                message="Admin security settings not found",
                code=ErrorCode.FORBIDDEN.value,
                status_code=status.HTTP_403_FORBIDDEN,
            )

        if not verify_password(old_password, admin_sec.confirmation_password_hash):
            raise BusinessException(
                message="Invalid old confirmation password",
                code=ErrorCode.PASSWORD_ERROR.value,
            )

        admin_sec.confirmation_password_hash = hash_password(new_password)
        admin_sec.password_updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        # 修改密码后重置锁定状态
        admin_sec.failed_attempt_count = 0
        admin_sec.locked_until = None
        await self.admin_sec_repo.create(admin_sec)

        self.db.add(AuditLog(
            operator_user_id=user_id,
            action="change_confirmation_password",
            target_type="admin_security",
            target_id=admin_sec.id,
            result="success",
            ip_address=ip_address,
            user_agent=user_agent,
        ))
        await self.db.commit()

    # ------------------------------------------------------------------
    # 内部工具
    # ------------------------------------------------------------------

    def _get_token_deltas(self, client_type: str) -> tuple[timedelta, timedelta]:
        if client_type == "admin":
            return (
                timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES_ADMIN),
                timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS_ADMIN),
            )
        return (
            timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES_MOBILE),
            timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS_MOBILE),
        )

    def _issue_tokens(self, user_id: int, client_type: str) -> tuple[str, str]:
        """签发一对 access token + refresh token（返回 raw refresh token）。"""
        access_delta, _ = self._get_token_deltas(client_type)
        access_token = create_access_token(subject=user_id, expires_delta=access_delta)
        raw_refresh = secrets.token_urlsafe(32)
        return access_token, raw_refresh
