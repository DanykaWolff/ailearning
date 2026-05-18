from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class UserImportRowDTO(BaseModel):
    """单行导入明细数据"""
    model_config = ConfigDict(from_attributes=True)

    row_no: int = Field(..., description="Excel 中的行号")
    status: str = Field(..., description="处理状态(success/updated/failed/skipped)")
    message: str | None = Field(None, description="处理说明或失败原因")
    created_user_id: int | None = Field(None, description="新创建的用户 ID")
    # 明文初始密码仅在导入结果响应中出现一次，不持久化到数据库。
    # 该字段不来自 ORM（from_attributes），由 service 层在内存中组装后注入。
    initial_password: str | None = Field(
        None,
        description="系统生成的初始登录密码（仅在导入成功行中返回一次，请妥善保存后派发给学生）",
    )


class UserImportBatchResponse(BaseModel):
    """批量导入的整体结果统计"""
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(..., description="批次 ID")
    file_name: str = Field(..., description="原始上传的文件名")
    status: str = Field(..., description="总体状态(processing/completed/failed)")
    total_count: int = Field(..., description="总解析行数")
    success_count: int = Field(..., description="成功导入的学生数")
    failed_count: int = Field(..., description="失败的行数")
    skipped_count: int = Field(..., description="被跳过的行数")
    created_at: datetime = Field(..., description="导入时间")
    details: list[UserImportRowDTO] = Field(
        default_factory=list,
        description="详细的每行处理结果（含初始密码，仅在本次响应中可见）",
    )
