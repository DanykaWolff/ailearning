from fastapi import APIRouter, Depends
from app.core.dependencies import DbSession, RedisClient, get_current_active_student
from app.core.responses import ApiResponse, success_response
from app.modules.user.schemas.mobile_user import MobileUserMeResponse, MobileUserUpdateRequest
from app.modules.user.service import UserService
from app.modules.user.models import User

router = APIRouter()

def get_user_service(db: DbSession, redis: RedisClient) -> UserService:
    return UserService(db, redis)

@router.get("/me", response_model=ApiResponse[MobileUserMeResponse])
async def get_my_profile(
    current_student: User = Depends(get_current_active_student),
    service: UserService = Depends(get_user_service)
):
    """
    获取当前学生档案信息
    """
    data = await service.get_student_me(current_student.id)
    return success_response(data)

@router.patch("/me", response_model=ApiResponse[MobileUserMeResponse])
async def update_my_profile(
    req: MobileUserUpdateRequest,
    current_student: User = Depends(get_current_active_student),
    service: UserService = Depends(get_user_service)
):
    """修改当前学生资料"""
    data = await service.update_student_me(current_student.id, req)
    return success_response(data)
