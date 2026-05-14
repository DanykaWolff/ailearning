import uuid
from typing import Optional
from redis.asyncio import Redis
from fastapi import HTTPException, status
from app.core.security import hash_password
from app.modules.user.repository import UserRepository, StudentProfileRepository, AdminSecurityRepository
from app.modules.user.models import User, StudentProfile, AdminSecuritySetting
from app.modules.user.schemas.admin_user import StudentCreateRequest, AdminCreateRequest
from app.modules.user.schemas.mobile_user import StudentProfileDTO, MobileUserMeResponse

class UserService:
    def __init__(self, db, redis: Redis):
        self.user_repo = UserRepository(db)
        self.profile_repo = StudentProfileRepository(db)
        self.admin_sec_repo = AdminSecurityRepository(db)
        self.redis = redis

    async def create_student(self, req: StudentCreateRequest, creator_id: int) -> User:
        existing = await self.user_repo.get_user_by_username(req.username)
        if existing:
            raise HTTPException(status_code=400, detail="Username already exists")
        
        raw_password = req.password or "123456" 
        
        user = User(
            account_type="student",
            username=req.username,
            phone=req.phone,
            password_hash=hash_password(raw_password),
            status="active",
            must_change_password=True,
            created_by=creator_id
        )
        user = await self.user_repo.create_user(user)
        
        profile = StudentProfile(
            user_id=user.id,
            student_code=str(uuid.uuid4()).replace("-", "")[:12],
            real_name=req.profile.real_name,
            nickname=req.profile.nickname,
            real_student_no=req.profile.real_student_no,
            grade=req.profile.grade,
            learning_stage=req.profile.learning_stage,
            school_text=req.profile.school_text,
            class_text=req.profile.class_text,
            status="active"
        )
        await self.profile_repo.create_profile(profile)
        return user

    async def create_admin(self, req: AdminCreateRequest, creator_id: int) -> User:
        existing = await self.user_repo.get_user_by_username(req.username)
        if existing:
            raise HTTPException(status_code=400, detail="Username already exists")
            
        raw_password = "admin_initial" 
        
        user = User(
            account_type="admin",
            username=req.username,
            phone=req.phone,
            password_hash=hash_password(raw_password),
            status="active",
            must_change_password=False,
            created_by=creator_id
        )
        user = await self.user_repo.create_user(user)
        
        admin_sec = AdminSecuritySetting(
            user_id=user.id,
            confirmation_password_hash=hash_password("admin_confirm")
        )
        await self.admin_sec_repo.create(admin_sec)
        return user
        
    async def get_student_me(self, user_id: int) -> MobileUserMeResponse:
        user = await self.user_repo.get_user_by_id(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
            
        profile = await self.profile_repo.get_profile_by_user_id(user_id)
        profile_dto = None
        if profile:
            profile_dto = StudentProfileDTO.model_validate(profile)
            
        return MobileUserMeResponse(
            id=user.id,
            username=user.username,
            nickname=user.nickname,
            avatar_url=user.avatar_url,
            must_change_password=user.must_change_password,
            profile=profile_dto
        )
