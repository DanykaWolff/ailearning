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
        
    async def get_users_by_type(self, account_type: str, skip: int = 0, limit: int = 10) -> list[User]:
        result = await self.db.execute(
            select(User)
            .where(User.account_type == account_type, User.deleted_at.is_(None))
            .order_by(User.id.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_user_count_by_type(self, account_type: str) -> int:
        from sqlalchemy import func
        result = await self.db.execute(
            select(func.count()).select_from(User).where(User.account_type == account_type, User.deleted_at.is_(None))
        )
        return result.scalar() or 0

    async def get_user_by_username(self, username: str) -> Optional[User]:
        result = await self.db.execute(select(User).where(User.username == username, User.deleted_at.is_(None)))
        return result.scalar_one_or_none()

    async def get_user_by_phone(self, phone: str) -> Optional[User]:
        if not phone:
            return None
        result = await self.db.execute(select(User).where(User.phone == phone, User.deleted_at.is_(None)))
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

    async def get_profiles_by_user_ids(self, user_ids: list[int]) -> list[StudentProfile]:
        if not user_ids:
            return []
        result = await self.db.execute(
            select(StudentProfile)
            .where(StudentProfile.user_id.in_(user_ids), StudentProfile.deleted_at.is_(None))
        )
        return list(result.scalars().all())

    async def get_profile_by_student_code(self, student_code: str) -> Optional[StudentProfile]:
        """按系统学生编号精确查找（强身份匹配）。"""
        result = await self.db.execute(
            select(StudentProfile).where(
                StudentProfile.student_code == student_code,
                StudentProfile.deleted_at.is_(None),
            )
        )
        return result.scalar_one_or_none()

    async def get_profiles_by_import_match_key(self, import_match_key: str) -> list[StudentProfile]:
        """按软匹配键查找，可能返回 0、1 或多条（多条时标记失败）。"""
        result = await self.db.execute(
            select(StudentProfile).where(
                StudentProfile.import_match_key == import_match_key,
                StudentProfile.deleted_at.is_(None),
            )
        )
        return list(result.scalars().all())
        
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

    async def update(self, setting: AdminSecuritySetting) -> AdminSecuritySetting:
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
