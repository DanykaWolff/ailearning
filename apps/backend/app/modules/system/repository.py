from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List
from app.modules.system.models import UploadedFile

class FileRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_file_by_id(self, file_id: int) -> Optional[UploadedFile]:
        result = await self.db.execute(select(UploadedFile).where(UploadedFile.id == file_id))
        return result.scalar_one_or_none()

    async def get_files_by_ids(self, file_ids: List[int]) -> List[UploadedFile]:
        if not file_ids:
            return []
        result = await self.db.execute(select(UploadedFile).where(UploadedFile.id.in_(file_ids)))
        return list(result.scalars().all())
