import io
import os
import uuid
import secrets
import openpyxl
from redis.asyncio import Redis
from fastapi import HTTPException
from sqlalchemy import select
from app.core.config import settings
from app.modules.system.models import UploadedFile
from app.modules.system.models import AuditLog
from app.core.security import hash_password
from app.modules.user.repository import UserRepository, StudentProfileRepository, ImportRepository
from app.modules.user.models import User, StudentProfile, UserImportBatch, UserImportRow
from app.modules.user.schemas.import_schema import UserImportBatchResponse, UserImportRowDTO

GRADE_MAP = {
    "一年级": 1, "二年级": 2, "三年级": 3, "四年级": 4, "五年级": 5, "六年级": 6,
    "七年级": 7, "八年级": 8, "九年级": 9,
    "初一": 7, "初二": 8, "初三": 9,
    "高一": 10, "高二": 11, "高三": 12,
    "1": 1, "2": 2, "3": 3, "4": 4, "5": 5, "6": 6,
    "7": 7, "8": 8, "9": 9, "10": 10, "11": 11, "12": 12
}

from app.core.exceptions import BusinessException
from app.shared.enums.error_code import ErrorCode

class UserImportService:
    """
    负责处理 Excel 学生名单批量导入的服务。
    包括文件解析、数据清洗、排错以及大批量写入。
    """
    def __init__(self, db, redis: Redis):
        self.db = db
        self.user_repo = UserRepository(db)
        self.profile_repo = StudentProfileRepository(db)
        self.import_repo = ImportRepository(db)
        self.redis = redis

    async def import_students(self, file_id: int, operator_id: int) -> UserImportBatchResponse:
        """同步执行小批量的 Excel 学生名单导入。"""
        stmt = select(UploadedFile).where(UploadedFile.id == file_id)
        result = await self.db.execute(stmt)
        uploaded_file = result.scalar_one_or_none()
        
        if not uploaded_file:
            raise BusinessException(message="Upload file not found", code=ErrorCode.NOT_FOUND.value)
            
        file_path = os.path.join(settings.UPLOAD_DIR, uploaded_file.purpose, uploaded_file.object_key.split('/')[-3], uploaded_file.object_key.split('/')[-2], uploaded_file.object_key.split('/')[-1])
        if not os.path.exists(file_path):
            file_path = os.path.join(settings.UPLOAD_DIR, uploaded_file.object_key) # fallback
            
        try:
            wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
            sheet = wb.active
        except Exception:
            raise BusinessException(message="Invalid Excel file format. Must be .xlsx", code=ErrorCode.VALIDATION_ERROR.value)
            
        rows = list(sheet.iter_rows(values_only=True))
        if not rows or len(rows) < 2:
            raise BusinessException(message="Excel is empty or missing data rows", code=ErrorCode.VALIDATION_ERROR.value)
            
        headers = [str(h).strip() if h else "" for h in rows[0]]
        
        try:
            idx_name = headers.index("姓名")
            idx_grade = headers.index("年级")
        except ValueError:
            raise BusinessException(message="Excel missing required columns: '姓名', '年级'", code=ErrorCode.VALIDATION_ERROR.value)
            
        idx_username = headers.index("账号") if "账号" in headers else -1
        idx_phone = headers.index("手机号") if "手机号" in headers else -1
        idx_school = headers.index("学校") if "学校" in headers else -1
        idx_class = headers.index("班级") if "班级" in headers else -1

        # 初始化导入批次记录
        batch = UserImportBatch(
            file_id=file_id,
            file_name=uploaded_file.original_name,
            file_hash=uploaded_file.sha256 or "mock_hash",
            operator_user_id=operator_id,
            status="processing"
        )
        batch = await self.import_repo.create_batch(batch)
        
        import_rows = []
        success_count = 0
        failed_count = 0

        # 由于是 MVP，我们在同一个 DB Session 中逐条处理，以便遇到冲突直接利用 SQLAlchemy 特性。
        # 对于上万条数据，应改用 bulk_insert 或 ARQ 异步任务
        for row_idx, row_data in enumerate(rows[1:], start=2):
            if not any(row_data):
                continue # 空行跳过
                
            real_name = str(row_data[idx_name]).strip() if len(row_data) > idx_name and row_data[idx_name] else ""
            grade_str = str(row_data[idx_grade]).strip() if len(row_data) > idx_grade and row_data[idx_grade] else ""
            
            if not real_name or not grade_str:
                import_rows.append(UserImportRow(batch_id=batch.id, row_no=row_idx, row_hash="", status="failed", message="缺少姓名或年级"))
                failed_count += 1
                continue
                
            grade_int = GRADE_MAP.get(grade_str)
            if not grade_int:
                import_rows.append(UserImportRow(batch_id=batch.id, row_no=row_idx, row_hash="", status="failed", message=f"无法识别的年级格式: {grade_str}"))
                failed_count += 1
                continue

            username = str(row_data[idx_username]).strip() if idx_username != -1 and row_data[idx_username] else None
            phone = str(row_data[idx_phone]).strip() if idx_phone != -1 and row_data[idx_phone] else None
            school = str(row_data[idx_school]).strip() if idx_school != -1 and row_data[idx_school] else None
            class_name = str(row_data[idx_class]).strip() if idx_class != -1 and row_data[idx_class] else None
            
            # 如果没有指定用户名，根据姓名生成随机账号（实际生产中可使用拼音）
            if not username:
                username = f"stu_{secrets.token_hex(4)}"

            # 校验用户名冲突
            existing = await self.user_repo.get_user_by_username(username)
            if existing:
                import_rows.append(UserImportRow(batch_id=batch.id, row_no=row_idx, row_hash="", status="failed", message=f"账号 {username} 已存在"))
                failed_count += 1
                continue

            # 创建用户
            raw_password = secrets.token_urlsafe(8) # 生成8位高强度随机密码
            user = User(
                account_type="student",
                username=username,
                phone=phone,
                password_hash=hash_password(raw_password),
                status="active",
                must_change_password=True, # 强迫学生首次登录改密
                created_by=operator_id
            )
            self.db.add(user)
            await self.db.flush() # 获得 user.id

            # 创建档案
            profile = StudentProfile(
                user_id=user.id,
                student_code=str(uuid.uuid4()).replace("-", "")[:12],
                real_name=real_name,
                grade=grade_int,
                school_text=school,
                class_text=class_name,
                status="active"
            )
            self.db.add(profile)
            await self.db.flush()
            
            # 记录明细（这里巧妙地把密码写入 message，由于是管理员操作，后续可供下载并派发）
            # 注意：实际生产中这部分可放在 InitialCredential 表，此处为了演示导出方便挂载在消息上
            import_rows.append(UserImportRow(
                batch_id=batch.id, 
                row_no=row_idx, 
                row_hash="", 
                status="success", 
                created_user_id=user.id,
                created_profile_id=profile.id,
                message=f"密码: {raw_password}"
            ))
            success_count += 1

        # 批量写入导入明细
        await self.import_repo.create_rows(import_rows)
        
        # 更新批次统计
        batch.status = "completed" if failed_count == 0 else "completed_with_errors"
        batch.total_count = success_count + failed_count
        batch.success_count = success_count
        batch.failed_count = failed_count
        await self.import_repo.update_batch(batch)

        # 组装返回结构
        details_dto = [UserImportRowDTO.model_validate(r) for r in import_rows]
        
        self.db.add(AuditLog(
            operator_user_id=operator_id,
            action="import_students",
            target_type="import_batch",
            target_id=batch.id,
            result="success"
        ))
        await self.db.commit()
        
        return UserImportBatchResponse(
            id=batch.id,
            file_name=batch.file_name,
            status=batch.status,
            total_count=batch.total_count,
            success_count=batch.success_count,
            failed_count=batch.failed_count,
            skipped_count=batch.skipped_count,
            created_at=batch.created_at,
            details=details_dto
        )

    async def get_batch(self, batch_id: int) -> UserImportBatchResponse:
        batch = await self.import_repo.get_batch_by_id(batch_id)
        if not batch:
            raise BusinessException(message="Batch not found", code=ErrorCode.NOT_FOUND.value)
        return UserImportBatchResponse(
            id=batch.id,
            file_name=batch.file_name,
            status=batch.status,
            total_count=batch.total_count,
            success_count=batch.success_count,
            failed_count=batch.failed_count,
            skipped_count=batch.skipped_count,
            created_at=batch.created_at,
            details=[]
        )
        
    async def get_batch_rows(self, batch_id: int) -> list[UserImportRowDTO]:
        rows = await self.import_repo.get_rows_by_batch_id(batch_id)
        return [UserImportRowDTO.model_validate(r) for r in rows]
