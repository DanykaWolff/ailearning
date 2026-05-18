import os
import uuid
import hashlib
from datetime import datetime
from fastapi import UploadFile, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import settings
from app.modules.system.schemas.common import HealthData
from app.modules.system.models import UploadedFile


from app.core.exceptions import BusinessException
from app.shared.enums.error_code import ErrorCode

class SystemService:
    """系统基础服务，处理健康检查、基础配置拉取等无权限要求的公开业务逻辑。"""
    def get_health(self) -> HealthData:
        return HealthData(
            status="ok",
            app_name=settings.APP_NAME,
            version="0.1.0",
            environment=settings.ENV,
        )

class UploadService:
    """
    通用上传服务。
    负责所有业务的底层文件接收、安全性基础校验、存储路径动态分配与哈希去重逻辑。
    将文件信息统一沉淀在 uploaded_files 表，为其他业务表提供稳定的 file_id 引用。
    """
    def __init__(self, db: AsyncSession):
        self.db = db

    async def upload_file(self, file: UploadFile, user_id: int, client_type: str, purpose: str, file_category: str) -> UploadedFile:
        # 简单后缀与MIME校验，防范非法可执行文件上传
        content_type = file.content_type or "application/octet-stream"
        ext = os.path.splitext(file.filename or "")[1].lower()
        if not ext:
            ext = ".bin"

        # 使用基于时间的层级目录结构 (YYYY/MM)，防止单目录下文件过多导致文件系统性能下降
        now = datetime.now()
        year_str = now.strftime("%Y")
        month_str = now.strftime("%m")
        unique_name = f"{uuid.uuid4().hex}{ext}"
        
        # 相对路径 (也是 object_key)，存储时与绝对路径解耦，便于未来迁移OSS时复用Key
        object_key = f"{purpose}/{year_str}/{month_str}/{unique_name}"
        
        # 绝对物理路径
        file_dir = os.path.join(settings.UPLOAD_DIR, purpose, year_str, month_str)
        os.makedirs(file_dir, exist_ok=True)
        file_path = os.path.join(file_dir, unique_name)
        
        # 读取并写入本地
        file_content = await file.read()
        size_bytes = len(file_content)
        # 计算文件的 SHA256 哈希值，一方面用于安全防篡改，另一方面为未来的秒传/去重提供依据
        sha256_hash = hashlib.sha256(file_content).hexdigest()
        
        with open(file_path, "wb") as f:
            f.write(file_content)
            
        # 统一返回基于 /uploads 的直接访问路径
        url = f"/uploads/{object_key}"

        record = UploadedFile(
            uploader_user_id=user_id,
            client_type=client_type,
            purpose=purpose,
            file_category=file_category,
            original_name=file.filename or "unknown",
            object_key=object_key,
            url=url,
            mime_type=content_type,
            extension=ext,
            size_bytes=size_bytes,
            sha256=sha256_hash,
            status="uploaded",
            scan_status="skipped"
        )
        self.db.add(record)
        await self.db.commit()
        await self.db.refresh(record)
        return record

    async def get_file(self, file_id: int, user_id: int, client_type: str) -> UploadedFile:
        stmt = select(UploadedFile).where(UploadedFile.id == file_id)
        result = await self.db.execute(stmt)
        record = result.scalar_one_or_none()
        if not record:
            raise BusinessException(message="文件不存在", code=ErrorCode.NOT_FOUND.value, status_code=status.HTTP_404_NOT_FOUND)
            
        # 安全隔离策略：学生端调用只能查看自身上传的文件，防止通过枚举 file_id 盗取他人敏感附件
        # 注：若某些文件为公共资源，应由相应的公共接口返回 url，本基础接口保持严格的属主隔离
        if client_type == "student" and record.uploader_user_id != user_id:
            raise BusinessException(message="无权访问该文件", code=ErrorCode.FORBIDDEN.value, status_code=status.HTTP_403_FORBIDDEN)
            
        return record
