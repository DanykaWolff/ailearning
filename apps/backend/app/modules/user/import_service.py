import io
import uuid
import secrets
import openpyxl
from redis.asyncio import Redis
from fastapi import UploadFile, HTTPException
from app.core.security import hash_password
from app.modules.user.repository import UserRepository, StudentProfileRepository, ImportRepository
from app.modules.user.models import User, StudentProfile, UserImportBatch, UserImportRow
from app.modules.user.schemas.import_schema import UserImportBatchResponse, UserImportRowDTO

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

    async def import_students(self, file: UploadFile, operator_id: int) -> UserImportBatchResponse:
        """同步执行小批量的 Excel 学生名单导入。"""
        content = await file.read()
        try:
            wb = openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True)
            sheet = wb.active
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid Excel file format. Must be .xlsx")
            
        rows = list(sheet.iter_rows(values_only=True))
        if not rows or len(rows) < 2:
            raise HTTPException(status_code=400, detail="Excel is empty or missing data rows")
            
        headers = [str(h).strip() if h else "" for h in rows[0]]
        
        try:
            idx_name = headers.index("姓名")
            idx_grade = headers.index("年级")
        except ValueError:
            raise HTTPException(status_code=400, detail="Excel missing required columns: '姓名', '年级'")
            
        idx_username = headers.index("账号") if "账号" in headers else -1
        idx_phone = headers.index("手机号") if "手机号" in headers else -1
        idx_school = headers.index("学校") if "学校" in headers else -1
        idx_class = headers.index("班级") if "班级" in headers else -1

        # 初始化导入批次记录
        batch = UserImportBatch(
            file_id=0, # MVP 中暂时写死，因为上传系统尚未全量打通
            file_name=file.filename or "unknown.xlsx",
            file_hash="mock_hash",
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
            grade = str(row_data[idx_grade]).strip() if len(row_data) > idx_grade and row_data[idx_grade] else ""
            
            if not real_name or not grade:
                import_rows.append(UserImportRow(batch_id=batch.id, row_no=row_idx, row_hash="", status="failed", message="缺少姓名或年级"))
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
                grade=grade,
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
