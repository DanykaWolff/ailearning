from fastapi import APIRouter, Depends
from app.core.dependencies import DbSession, RedisClient, CurrentStudent
from app.modules.user.schemas.mobile_user import MobileUserMeResponse
from app.modules.user.service import UserService

router = APIRouter()

def get_user_service(db: DbSession, redis: RedisClient) -> UserService:
    return UserService(db, redis)

@router.get("/me", response_model=MobileUserMeResponse)
async def get_my_profile(
    current_student = Depends(CurrentStudent),
    service: UserService = Depends(get_user_service)
):
    """
    获取当前学生档案信息
    
    返回学生基础信息及其绑定的 profile 数据（如真实姓名、年级等）。
    未改密的初始密码学生也可调用本只读接口。
    """
    return await service.get_student_me(current_student.id)
