from pydantic import BaseModel, ConfigDict, Field

class UploadedFileResponse(BaseModel):
    """文件上传结果响应"""
    id: int = Field(..., description="上传文件记录ID")
    url: str | None = Field(None, description="外部可访问的文件URL或相对路径")
    object_key: str = Field(..., description="内部存储的唯一标识或本地相对路径")
    mime_type: str = Field(..., description="文件的MIME类型，如 image/png")
    size_bytes: int = Field(..., description="文件大小（字节）")
    sha256: str | None = Field(None, description="文件内容的SHA-256哈希值，用于防篡改和去重校验")
    scan_status: str = Field(..., description="文件安全扫描状态，如 passed, pending")
    
    model_config = ConfigDict(from_attributes=True)
