import os
from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from app.core.dependencies import DbSession, RedisClient, get_current_active_admin
from app.core.responses import ApiResponse, success_response
from app.core.config import settings
from app.modules.user.schemas.import_schema import UserImportBatchResponse, UserImportRowDTO
from app.modules.user.import_service import UserImportService
from app.modules.user.models import User

router = APIRouter()

@router.get("/template")
async def download_template(
    current_admin: User = Depends(get_current_active_admin)
):
    """
    下载学生批量导入 Excel 模板
    """
    file_path = os.path.join(settings.UPLOAD_DIR, "templates", "student_import_template.xlsx")
    return FileResponse(
        path=file_path,
        filename="student_import_template.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

def get_import_service(db: DbSession, redis: RedisClient) -> UserImportService:
    return UserImportService(db, redis)

class ImportRequest(BaseModel):
    """学生批量导入请求载荷"""
    file_id: int = Field(..., description="预先上传并通过校验的文件ID")
    mode: str = Field("create_only", description="导入模式: create_only(仅创建新学生) / upsert(存在时更新资料)")

@router.post("", response_model=ApiResponse[UserImportBatchResponse])
async def import_students_batch(
    req: ImportRequest,
    current_admin: User = Depends(get_current_active_admin),
    service: UserImportService = Depends(get_import_service)
):
    """
    通过 file_id 批量导入学生账号与档案
    """
    data = await service.import_students(req.file_id, current_admin.id, req.mode)
    return success_response(data)

@router.get("/{batch_id}", response_model=ApiResponse[UserImportBatchResponse])
async def get_import_batch(
    batch_id: int,
    current_admin: User = Depends(get_current_active_admin),
    service: UserImportService = Depends(get_import_service)
):
    """
    获取导入批次详情
    """
    data = await service.get_batch(batch_id)
    return success_response(data)

@router.get("/{batch_id}/rows", response_model=ApiResponse[list[UserImportRowDTO]])
async def get_import_batch_rows(
    batch_id: int,
    current_admin: User = Depends(get_current_active_admin),
    service: UserImportService = Depends(get_import_service)
):
    """
    获取导入批次明细行
    """
    data = await service.get_batch_rows(batch_id)
    return success_response(data)
