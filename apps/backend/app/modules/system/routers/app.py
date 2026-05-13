from fastapi import APIRouter

from app.core.responses import ApiResponse, success_response
from app.modules.system.schemas.common import HealthData
from app.modules.system.service import SystemService

router = APIRouter()


@router.get("/health", response_model=ApiResponse[HealthData])
async def health_check() -> ApiResponse[HealthData]:
    return success_response(SystemService().get_health())
