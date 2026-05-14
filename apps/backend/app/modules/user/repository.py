from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from app.modules.user.models import User, StudentProfile, AdminSecuritySetting, UserImportBatch, UserImportRow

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

class ImportRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_batch(self, batch: UserImportBatch) -> UserImportBatch:
        self.db.add(batch)
        await self.db.flush()
        return batch

    async def update_batch(self, batch: UserImportBatch) -> UserImportBatch:
        await self.db.commit()
        await self.db.refresh(batch)
        return batch

    async def create_rows(self, rows: list[UserImportRow]):
        self.db.add_all(rows)
        await self.db.flush()

    async def get_batch_by_id(self, batch_id: int) -> UserImportBatch | None:
        result = await self.db.execute(select(UserImportBatch).where(UserImportBatch.id == batch_id))
        return result.scalar_one_or_none()

    async def get_rows_by_batch_id(self, batch_id: int) -> list[UserImportRow]:
        result = await self.db.execute(
            select(UserImportRow).where(UserImportRow.batch_id == batch_id).order_by(UserImportRow.row_no)
        )
        return list(result.scalars().all())
