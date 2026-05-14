from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class UserImportRowDTO(BaseModel):
    """单行导入明细数据"""
    model_config = ConfigDict(from_attributes=True)
    row_no: int = Field(..., description="Excel中的行号")
    status: str = Field(..., description="处理状态(success/failed/skipped)")
    message: str | None = Field(None, description="错误或警告信息")
    created_user_id: int | None = Field(None, description="新创建的用户ID")

class UserImportBatchResponse(BaseModel):
    """批量导入的整体结果统计"""
    model_config = ConfigDict(from_attributes=True)
    id: int = Field(..., description="批次ID")
    file_name: str = Field(..., description="原始上传的文件名")
    status: str = Field(..., description="总体状态(processing/completed/failed)")
    total_count: int = Field(..., description="总解析行数")
    success_count: int = Field(..., description="成功导入的学生数")
    failed_count: int = Field(..., description="失败的行数")
    skipped_count: int = Field(..., description="被跳过的行数")
    created_at: datetime = Field(..., description="导入时间")
    details: list[UserImportRowDTO] = Field(default_factory=list, description="详细的每行处理结果")
