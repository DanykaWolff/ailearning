from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from app.core.dependencies import DbSession, RedisClient, CurrentAdmin
from app.modules.user.schemas.import_schema import UserImportBatchResponse, UserImportRowDTO
from app.modules.user.import_service import UserImportService

router = APIRouter()

def get_import_service(db: DbSession, redis: RedisClient) -> UserImportService:
    return UserImportService(db, redis)

class ImportRequest(BaseModel):
    """学生批量导入请求载荷"""
    file_id: int = Field(..., description="预先上传并通过校验的文件ID")
    mode: str = Field("create_only", description="导入模式: create_only(仅创建新学生) / upsert(存在时更新资料)")

@router.post("", response_model=UserImportBatchResponse)
async def import_students_batch(
    req: ImportRequest,
    current_admin = Depends(CurrentAdmin),
    service: UserImportService = Depends(get_import_service)
):
    """
    通过 file_id 批量导入学生账号与档案
    
    使用预先上传的 Excel 文件（必须包含“姓名”和“年级”列）进行批量导入。
    系统将自动执行行列的去重、冲突检测并生成系统学生编号和初始强随机密码。
    由于 MVP 采用同步处理模式，建议单次导入文件控制在 1000 行以内。
    """
    return await service.import_students(req.file_id, current_admin.id)

@router.get("/{batch_id}", response_model=UserImportBatchResponse)
async def get_import_batch(
    batch_id: int,
    current_admin = Depends(CurrentAdmin),
    service: UserImportService = Depends(get_import_service)
):
    """
    获取导入批次详情
    
    用于查询某次导入的整体执行情况（总数、成功、失败、跳过、当前状态）。
    """
    return await service.get_batch(batch_id)

@router.get("/{batch_id}/rows", response_model=list[UserImportRowDTO])
async def get_import_batch_rows(
    batch_id: int,
    current_admin = Depends(CurrentAdmin),
    service: UserImportService = Depends(get_import_service)
):
    """
    获取导入批次明细行
    
    以列表形式返回该批次所有数据行的处理详情。
    成功行会附带生成的随机初始密码信息。
    """
    return await service.get_batch_rows(batch_id)
