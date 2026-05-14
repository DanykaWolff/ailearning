from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

from app.core.trace import get_trace_id
from app.shared.enums.error_code import ErrorCode

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    """全局统一的 API 响应结构"""
    code: int = Field(default=ErrorCode.SUCCESS.value, description="业务状态码，0 表示成功，非 0 表示业务异常")
    msg: str = Field(default="success", description="提示信息或错误描述")
    data: T | None = Field(default=None, description="实际返回的业务数据载荷")
    trace_id: str = Field(..., description="全链路追踪 ID，用于日志排查")

    model_config = ConfigDict(from_attributes=True)


def success_response(data: T | None = None, *, msg: str = "success") -> ApiResponse[T]:
    return ApiResponse(code=ErrorCode.SUCCESS.value, msg=msg, data=data, trace_id=get_trace_id())


def error_response(
    *,
    code: int,
    msg: str,
    data: Any | None = None,
) -> ApiResponse[Any]:
    return ApiResponse(code=code, msg=msg, data=data, trace_id=get_trace_id())
