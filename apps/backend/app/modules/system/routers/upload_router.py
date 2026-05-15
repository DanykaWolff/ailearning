from fastapi import APIRouter, Depends, UploadFile, File, Form
from app.core.dependencies import DbSession, get_current_user
from app.core.responses import ApiResponse, success_response
from app.modules.system.service import UploadService
from app.modules.system.schemas.upload import UploadedFileResponse
from app.modules.user.models import User

router = APIRouter()

def get_upload_service(db: DbSession) -> UploadService:
    return UploadService(db)

@router.post("", response_model=ApiResponse[UploadedFileResponse])
async def upload_file(
    purpose: str = Form(...),
    file_category: str = Form(...),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    service: UploadService = Depends(get_upload_service)
):
    """
    通用文件上传接口
    """
    data = await service.upload_file(file, current_user.id, current_user.account_type, purpose, file_category)
    return success_response(data)

@router.get("/{file_id}", response_model=ApiResponse[UploadedFileResponse])
async def get_uploaded_file(
    file_id: int,
    current_user: User = Depends(get_current_user),
    service: UploadService = Depends(get_upload_service)
):
    """
    获取文件记录详情
    """
    data = await service.get_file(file_id, current_user.id, current_user.account_type)
    return success_response(data)
