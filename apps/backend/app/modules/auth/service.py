import secrets
from datetime import datetime, timedelta, timezone
from fastapi import status
from redis.asyncio import Redis
from sqlalchemy import select

from app.core.exceptions import BusinessException
from app.shared.enums.error_code import ErrorCode
from app.core.security import hash_password, verify_password, create_access_token
from app.modules.user.repository import UserRepository, AdminSecurityRepository
from app.modules.auth.repository import AuthRepository
from app.modules.auth.models import RefreshToken
from app.modules.auth.schemas.auth import LoginRequest, TokenResponse, ChangePasswordRequest, ChangeInitialPasswordRequest
from app.modules.system.models import LoginLog, AuditLog
from app.core.config import settings
from app.core.cache import token_blacklist

class AuthService:
    """
    认证核心业务逻辑服务。
    负责处理用户登录、Token签发、密码校验与修改、以及高危操作的确认密码管理。
    """
    def __init__(self, db, redis: Redis):
        self.db = db
        self.user_repo = UserRepository(db)
        self.auth_repo = AuthRepository(db)
        self.admin_sec_repo = AdminSecurityRepository(db)
        self.redis = redis

    async def login(self, req: LoginRequest, client_type: str, ip_address: str | None = None, user_agent: str | None = None) -> TokenResponse:
        """执行用户登录逻辑，签发长短期的访问凭证。"""
        user = await self.user_repo.get_user_by_username(req.username)
        
        async def _log_and_raise(reason: str, code: int, status_code: int = status.HTTP_400_BAD_REQUEST):
            log = LoginLog(
                user_id=user.id if user else None,
                username=req.username,
                client_type=client_type,
                result="failed",
                failure_reason=reason,
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.db.add(log)
            await self.db.commit()
            raise BusinessException(message=reason, code=code, status_code=status_code)

        if not user or not verify_password(req.password, user.password_hash):
            await _log_and_raise("Invalid username or password", ErrorCode.PASSWORD_ERROR.value, status.HTTP_401_UNAUTHORIZED)
        
        if user.status != "active":
            await _log_and_raise("Account is disabled", ErrorCode.ACCOUNT_DISABLED.value, status.HTTP_403_FORBIDDEN)
            
        if client_type == "mobile" and user.account_type != "student":
            await _log_and_raise("Admin cannot log in to mobile", ErrorCode.ACCOUNT_TYPE_MISMATCH.value, status.HTTP_403_FORBIDDEN)
        if client_type == "admin" and user.account_type != "admin":
            await _log_and_raise("Student cannot log in to admin", ErrorCode.ACCOUNT_TYPE_MISMATCH.value, status.HTTP_403_FORBIDDEN)

        # 根据客户端类型确定过期时间
        if client_type == "admin":
            access_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES_ADMIN)
            refresh_delta = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS_ADMIN)
        else:
            access_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES_MOBILE)
            refresh_delta = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS_MOBILE)

        access_token = create_access_token(subject=user.id, expires_delta=access_delta)
        raw_refresh = secrets.token_urlsafe(32)
        
        rt = RefreshToken(
            user_id=user.id,
            client_type=client_type,
            refresh_token_hash=hash_password(raw_refresh),
            expires_at=datetime.now(timezone.utc).replace(tzinfo=None) + refresh_delta,
            ip_address=ip_address,
            user_agent=user_agent
        )
        await self.auth_repo.create_refresh_token(rt)
        
        # 成功日志
        self.db.add(LoginLog(
            user_id=user.id,
            username=req.username,
            client_type=client_type,
            result="success",
            ip_address=ip_address,
            user_agent=user_agent
        ))
        
        # 更新最后登录时间
        user.last_login_at = datetime.now(timezone.utc).replace(tzinfo=None)
        await self.user_repo.update_user(user)
        
        # 确保所有变更（日志、Token、最后登录时间）都被持久化
        await self.db.commit()
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=raw_refresh,
            must_change_password=user.must_change_password
        )

    async def change_initial_password(self, user_id: int, req: ChangeInitialPasswordRequest, ip_address: str | None = None, user_agent: str | None = None):
        """处理首次登录的强制改密流程。"""
        user = await self.user_repo.get_user_by_id(user_id)
        
        if not user or not user.must_change_password:
            raise BusinessException(message="Not in initial password state", code=ErrorCode.VALIDATION_ERROR.value)
            
        if not verify_password(req.initial_password, user.password_hash):
            raise BusinessException(message="Invalid initial password", code=ErrorCode.PASSWORD_ERROR.value)
            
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
            user_agent=user_agent
        ))
        await self.db.commit()

    async def change_password(self, user_id: int, req: ChangePasswordRequest, ip_address: str | None = None, user_agent: str | None = None):
        """处理用户的日常密码修改。"""
        user = await self.user_repo.get_user_by_id(user_id)
        
        if not verify_password(req.old_password, user.password_hash):
            raise BusinessException(message="Invalid old password", code=ErrorCode.PASSWORD_ERROR.value)
            
        user.password_hash = hash_password(req.new_password)
        await self.user_repo.update_user(user)
        
        self.db.add(AuditLog(
            operator_user_id=user_id,
            action="change_password",
            target_type="user",
            target_id=user_id,
            result="success",
            ip_address=ip_address,
            user_agent=user_agent
        ))
        await self.db.commit()

    async def verify_admin_confirmation_password(self, user_id: int, password: str, ip_address: str | None = None, user_agent: str | None = None):
        """校验管理员专属的高危操作确认密码。"""
        admin_sec = await self.admin_sec_repo.get_by_user_id(user_id)
        if not admin_sec:
            raise BusinessException(message="Admin security settings not found", code=ErrorCode.FORBIDDEN.value, status_code=status.HTTP_403_FORBIDDEN)
            
        if not verify_password(password, admin_sec.confirmation_password_hash):
            self.db.add(AuditLog(
                operator_user_id=user_id,
                action="verify_confirmation_password",
                target_type="admin_security",
                target_id=admin_sec.id,
                result="failed",
                reason="Invalid confirmation password",
                ip_address=ip_address,
                user_agent=user_agent
            ))
            await self.db.commit()
            raise BusinessException(message="Invalid confirmation password", code=ErrorCode.PASSWORD_ERROR.value)
            
        self.db.add(AuditLog(
            operator_user_id=user_id,
            action="verify_confirmation_password",
            target_type="admin_security",
            target_id=admin_sec.id,
            result="success",
            ip_address=ip_address,
            user_agent=user_agent
        ))
        await self.db.commit()

    async def change_confirmation_password(self, user_id: int, old_password: str, new_password: str, ip_address: str | None = None, user_agent: str | None = None):
        """修改管理员的确认密码。"""
        admin_sec = await self.admin_sec_repo.get_by_user_id(user_id)
        if not admin_sec:
            raise BusinessException(message="Admin security settings not found", code=ErrorCode.FORBIDDEN.value, status_code=status.HTTP_403_FORBIDDEN)
            
        if not verify_password(old_password, admin_sec.confirmation_password_hash):
            raise BusinessException(message="Invalid old confirmation password", code=ErrorCode.PASSWORD_ERROR.value)
        
        admin_sec.confirmation_password_hash = hash_password(new_password)
        admin_sec.password_updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        await self.admin_sec_repo.create(admin_sec)
        
        self.db.add(AuditLog(
            operator_user_id=user_id,
            action="change_confirmation_password",
            target_type="admin_security",
            target_id=admin_sec.id,
            result="success",
            ip_address=ip_address,
            user_agent=user_agent
        ))
        await self.db.commit()

    async def refresh_token(self, refresh_token: str, client_type: str, ip_address: str | None = None, user_agent: str | None = None) -> TokenResponse:
        """刷新 Token"""
        stmt = select(RefreshToken).where(
            RefreshToken.revoked_at == None,
            RefreshToken.expires_at > datetime.now(timezone.utc).replace(tzinfo=None)
        )
        result = await self.db.execute(stmt)
        tokens = result.scalars().all()
        
        valid_rt = None
        for rt in tokens:
            if rt.client_type == client_type and verify_password(refresh_token, rt.refresh_token_hash):
                valid_rt = rt
                break
                
        if not valid_rt:
            raise BusinessException(message="Invalid or expired refresh token", code=ErrorCode.TOKEN_INVALID.value, status_code=status.HTTP_401_UNAUTHORIZED)
            
        # 轮换: 撤销旧的，创建新的
        valid_rt.revoked_at = datetime.now(timezone.utc).replace(tzinfo=None)
        
        user = await self.user_repo.get_user_by_id(valid_rt.user_id)
        if not user or user.status != "active":
            raise BusinessException(message="User disabled or not found", code=ErrorCode.ACCOUNT_DISABLED.value, status_code=status.HTTP_403_FORBIDDEN)
            
        # 根据客户端类型确定过期时间
        if client_type == "admin":
            access_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES_ADMIN)
            refresh_delta = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS_ADMIN)
        else:
            access_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES_MOBILE)
            refresh_delta = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS_MOBILE)

        access_token = create_access_token(subject=user.id, expires_delta=access_delta)
        raw_refresh = secrets.token_urlsafe(32)
        
        new_rt = RefreshToken(
            user_id=user.id,
            client_type=client_type,
            refresh_token_hash=hash_password(raw_refresh),
            expires_at=datetime.now(timezone.utc).replace(tzinfo=None) + refresh_delta,
            ip_address=ip_address,
            user_agent=user_agent
        )
        self.db.add(new_rt)
        await self.db.commit()
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=raw_refresh,
            must_change_password=user.must_change_password
        )

    async def logout(self, refresh_token: str, client_type: str, user_id: int, token_payload: dict | None = None):
        """登出并撤销 Refresh Token，并将 Access Token 加入黑名单"""
        # 1. 撤销数据库中的 Refresh Token
        stmt = select(RefreshToken).where(
            RefreshToken.user_id == user_id,
            RefreshToken.client_type == client_type,
            RefreshToken.revoked_at == None,
            RefreshToken.expires_at > datetime.now(timezone.utc).replace(tzinfo=None)
        )
        result = await self.db.execute(stmt)
        tokens = result.scalars().all()
        
        for rt in tokens:
            if verify_password(refresh_token, rt.refresh_token_hash):
                rt.revoked_at = datetime.now(timezone.utc).replace(tzinfo=None)
                break
        
        await self.db.commit()
        
        # 2. 将当前 Access Token 加入内存黑名单 (如果提供了 payload)
        if token_payload:
            jti = token_payload.get("jti")
            exp = token_payload.get("exp")
            if jti and exp:
                token_blacklist.add(jti, float(exp))
