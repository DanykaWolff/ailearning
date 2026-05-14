import secrets
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException, status
from redis.asyncio import Redis

from app.core.security import hash_password, verify_password, create_access_token
from app.modules.user.repository import UserRepository, AdminSecurityRepository
from app.modules.auth.repository import AuthRepository
from app.modules.auth.models import RefreshToken
from app.modules.auth.schemas.auth import LoginRequest, TokenResponse, ChangePasswordRequest, ChangeInitialPasswordRequest

class AuthService:
    """
    认证核心业务逻辑服务。
    负责处理用户登录、Token签发、密码校验与修改、以及高危操作的确认密码管理。
    """
    def __init__(self, db, redis: Redis):
        self.user_repo = UserRepository(db)
        self.auth_repo = AuthRepository(db)
        self.admin_sec_repo = AdminSecurityRepository(db)
        self.redis = redis

    async def login(self, req: LoginRequest, client_type: str) -> TokenResponse:
        """执行用户登录逻辑，签发长短期的访问凭证。"""
        user = await self.user_repo.get_user_by_username(req.username)
        
        # 为了防范用户枚举攻击，无论账号存在与否，校验失败均返回一致的提示
        if not user or not verify_password(req.password, user.password_hash):
            raise HTTPException(status_code=400, detail="Invalid username or password")
        
        # 拦截已被禁用的账号
        if user.status != "active":
            raise HTTPException(status_code=403, detail="Account is disabled")
            
        # 基于端隔离的严格登录校验，防止学生登录管理后台或管理员误入移动端
        if client_type == "mobile" and user.account_type != "student":
            raise HTTPException(status_code=403, detail="Admin cannot log in to mobile")
        if client_type == "admin" and user.account_type != "admin":
            raise HTTPException(status_code=403, detail="Student cannot log in to admin")

        # 签发短期 Access Token，挂载 Subject ID
        access_token = create_access_token(subject=user.id)
        
        # 签发强随机的长效 Refresh Token
        raw_refresh = secrets.token_urlsafe(32)
        
        # 持久化 Refresh Token，保存哈希值以防数据库脱库导致 Token 滥用
        rt = RefreshToken(
            user_id=user.id,
            client_type=client_type,
            refresh_token_hash=hash_password(raw_refresh),
            expires_at=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=7)
        )
        await self.auth_repo.create_refresh_token(rt)
        
        # 如果是学生且未修改初始密码，返回的 must_change_password 为 true
        return TokenResponse(
            access_token=access_token,
            refresh_token=raw_refresh,
            must_change_password=user.must_change_password
        )

    async def change_initial_password(self, user_id: int, req: ChangeInitialPasswordRequest):
        """处理首次登录的强制改密流程。"""
        user = await self.user_repo.get_user_by_id(user_id)
        
        # 只有在初次分发状态下才允许走此通道
        if not user or not user.must_change_password:
            raise HTTPException(status_code=400, detail="Not in initial password state")
            
        # 必须校验初始密码正确性，避免利用 Token 漏洞或会话劫持修改密码
        if not verify_password(req.initial_password, user.password_hash):
            raise HTTPException(status_code=400, detail="Invalid initial password")
            
        user.password_hash = hash_password(req.new_password)
        # 解除强制改密状态，此后该账号的常规 API 拦截将被放行
        user.must_change_password = False
        await self.user_repo.update_user(user)

    async def change_password(self, user_id: int, req: ChangePasswordRequest):
        """处理用户的日常密码修改。"""
        user = await self.user_repo.get_user_by_id(user_id)
        
        if not verify_password(req.old_password, user.password_hash):
            raise HTTPException(status_code=400, detail="Invalid old password")
            
        user.password_hash = hash_password(req.new_password)
        await self.user_repo.update_user(user)

    async def verify_admin_confirmation_password(self, user_id: int, password: str):
        """校验管理员专属的高危操作确认密码。"""
        admin_sec = await self.admin_sec_repo.get_by_user_id(user_id)
        if not admin_sec:
            raise HTTPException(status_code=403, detail="Admin security settings not found")
            
        if not verify_password(password, admin_sec.confirmation_password_hash):
            raise HTTPException(status_code=400, detail="Invalid confirmation password")

    async def change_confirmation_password(self, user_id: int, old_password: str, new_password: str):
        """修改管理员的确认密码。"""
        admin_sec = await self.admin_sec_repo.get_by_user_id(user_id)
        if not admin_sec:
            raise HTTPException(status_code=403, detail="Admin security settings not found")
            
        if not verify_password(old_password, admin_sec.confirmation_password_hash):
            raise HTTPException(status_code=400, detail="Invalid old confirmation password")
        
        admin_sec.confirmation_password_hash = hash_password(new_password)
        admin_sec.password_updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        await self.admin_sec_repo.create(admin_sec)
