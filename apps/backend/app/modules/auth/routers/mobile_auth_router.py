from fastapi import APIRouter, Depends, status
from app.core.dependencies import DbSession, RedisClient, CurrentStudent
from app.modules.auth.schemas.auth import LoginRequest, TokenResponse, ChangePasswordRequest, ChangeInitialPasswordRequest
from app.modules.auth.service import AuthService

router = APIRouter()

def get_auth_service(db: DbSession, redis: RedisClient) -> AuthService:
    return AuthService(db, redis)

@router.post("/login", response_model=TokenResponse)
async def student_login(
    req: LoginRequest,
    service: AuthService = Depends(get_auth_service)
):
    """
    学生登录
    
    学生在移动端使用账号密码登录。
    如果账号是初始分配的密码，返回体中的 must_change_password 将为 true。
    """
    return await service.login(req, client_type="mobile")

@router.post("/change-initial-password", status_code=status.HTTP_204_NO_CONTENT)
async def change_initial_password(
    req: ChangeInitialPasswordRequest,
    current_student = Depends(CurrentStudent),
    service: AuthService = Depends(get_auth_service)
):
    """
    首次强制修改密码
    
    当 must_change_password 为 true 时，学生必须调用此接口修改密码。
    修改成功后，系统的写操作拦截将会解除。
    """
    await service.change_initial_password(current_student.id, req)

@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    req: ChangePasswordRequest,
    current_student = Depends(CurrentStudent),
    service: AuthService = Depends(get_auth_service)
):
    """
    修改登录密码
    
    学生日常修改自己的登录密码，需要验证旧密码。
    """
    await service.change_password(current_student.id, req)
