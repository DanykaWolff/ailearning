from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.modules.user.models import User, StudentProfile, AdminSecuritySetting

class UserRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user_by_id(self, user_id: int) -> Optional[User]:
        result = await self.db.execute(select(User).where(User.id == user_id, User.deleted_at.is_(None)))
        return result.scalar_one_or_none()

    async def get_user_by_username(self, username: str) -> Optional[User]:
        result = await self.db.execute(select(User).where(User.username == username, User.deleted_at.is_(None)))
        return result.scalar_one_or_none()

    async def create_user(self, user: User) -> User:
        self.db.add(user)
        await self.db.flush()
        return user

    async def update_user(self, user: User) -> User:
        self.db.add(user)
        await self.db.flush()
        return user

class StudentProfileRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_profile_by_user_id(self, user_id: int) -> Optional[StudentProfile]:
        result = await self.db.execute(select(StudentProfile).where(StudentProfile.user_id == user_id, StudentProfile.deleted_at.is_(None)))
        return result.scalar_one_or_none()
        
    async def create_profile(self, profile: StudentProfile) -> StudentProfile:
        self.db.add(profile)
        await self.db.flush()
        return profile

    async def update_profile(self, profile: StudentProfile) -> StudentProfile:
        self.db.add(profile)
        await self.db.flush()
        return profile

class AdminSecurityRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_user_id(self, user_id: int) -> Optional[AdminSecuritySetting]:
        result = await self.db.execute(select(AdminSecuritySetting).where(AdminSecuritySetting.user_id == user_id))
        return result.scalar_one_or_none()

    async def create(self, setting: AdminSecuritySetting) -> AdminSecuritySetting:
        self.db.add(setting)
        await self.db.flush()
        return setting
