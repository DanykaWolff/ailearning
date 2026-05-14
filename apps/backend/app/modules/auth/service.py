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
    def __init__(self, db, redis: Redis):
        self.user_repo = UserRepository(db)
        self.auth_repo = AuthRepository(db)
        self.admin_sec_repo = AdminSecurityRepository(db)
        self.redis = redis

    async def login(self, req: LoginRequest, client_type: str) -> TokenResponse:
        user = await self.user_repo.get_user_by_username(req.username)
        if not user or not verify_password(req.password, user.password_hash):
            raise HTTPException(status_code=400, detail="Invalid username or password")
        
        if user.status != "active":
            raise HTTPException(status_code=403, detail="Account is disabled")
            
        if client_type == "mobile" and user.account_type != "student":
            raise HTTPException(status_code=403, detail="Admin cannot log in to mobile")
        if client_type == "admin" and user.account_type != "admin":
            raise HTTPException(status_code=403, detail="Student cannot log in to admin")

        access_token = create_access_token(subject=user.id)
        raw_refresh = secrets.token_urlsafe(32)
        
        rt = RefreshToken(
            user_id=user.id,
            client_type=client_type,
            refresh_token_hash=hash_password(raw_refresh),
            expires_at=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=7)
        )
        await self.auth_repo.create_refresh_token(rt)
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=raw_refresh,
            must_change_password=user.must_change_password
        )

    async def change_initial_password(self, user_id: int, req: ChangeInitialPasswordRequest):
        user = await self.user_repo.get_user_by_id(user_id)
        if not user or not user.must_change_password:
            raise HTTPException(status_code=400, detail="Not in initial password state")
            
        if not verify_password(req.initial_password, user.password_hash):
            raise HTTPException(status_code=400, detail="Invalid initial password")
            
        user.password_hash = hash_password(req.new_password)
        user.must_change_password = False
        await self.user_repo.update_user(user)

    async def change_password(self, user_id: int, req: ChangePasswordRequest):
        user = await self.user_repo.get_user_by_id(user_id)
        if not verify_password(req.old_password, user.password_hash):
            raise HTTPException(status_code=400, detail="Invalid old password")
            
        user.password_hash = hash_password(req.new_password)
        await self.user_repo.update_user(user)

    async def verify_admin_confirmation_password(self, user_id: int, password: str):
        admin_sec = await self.admin_sec_repo.get_by_user_id(user_id)
        if not admin_sec:
            raise HTTPException(status_code=403, detail="Admin security settings not found")
        if not verify_password(password, admin_sec.confirmation_password_hash):
            raise HTTPException(status_code=400, detail="Invalid confirmation password")

    async def change_confirmation_password(self, user_id: int, old_password: str, new_password: str):
        admin_sec = await self.admin_sec_repo.get_by_user_id(user_id)
        if not admin_sec:
            raise HTTPException(status_code=403, detail="Admin security settings not found")
        if not verify_password(old_password, admin_sec.confirmation_password_hash):
            raise HTTPException(status_code=400, detail="Invalid old confirmation password")
        
        admin_sec.confirmation_password_hash = hash_password(new_password)
        admin_sec.password_updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        await self.admin_sec_repo.create(admin_sec)
