from pydantic import BaseModel, ConfigDict, Field


class HealthData(BaseModel):
    """系统健康检查响应数据"""
    status: str = Field(..., description="系统整体运行状态，例如: 'ok'")
    app_name: str = Field(..., description="后端应用的名称")
    version: str = Field(..., description="当前运行的服务版本号")
    environment: str = Field(..., description="当前运行环境，例如: 'development', 'production'")

    model_config = ConfigDict(from_attributes=True)
