from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict

from app.core.trace import get_trace_id

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    code: int = 0
    msg: str = "success"
    data: T | None = None
    trace_id: str

    model_config = ConfigDict(from_attributes=True)


def success_response(data: T | None = None, *, msg: str = "success") -> ApiResponse[T]:
    return ApiResponse(code=0, msg=msg, data=data, trace_id=get_trace_id())


def error_response(
    *,
    code: int,
    msg: str,
    data: Any | None = None,
) -> ApiResponse[Any]:
    return ApiResponse(code=code, msg=msg, data=data, trace_id=get_trace_id())
