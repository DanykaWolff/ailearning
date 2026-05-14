from fastapi import APIRouter, Depends, status
from app.core.dependencies import DbSession, RedisClient, CurrentAdmin
from app.modules.auth.schemas.auth import LoginRequest, TokenResponse, VerifyConfirmationPasswordRequest, ChangeConfirmationPasswordRequest
from app.modules.auth.service import AuthService

router = APIRouter()

def get_auth_service(db: DbSession, redis: RedisClient) -> AuthService:
    return AuthService(db, redis)

@router.post("/login", response_model=TokenResponse)
async def admin_login(
    req: LoginRequest,
    service: AuthService = Depends(get_auth_service)
):
    """
    管理员登录
    
    使用用户名和密码登录管理后台。
    如果登录成功，将返回 access_token 和 refresh_token。
    注意：学生账号无法通过此接口登录。
    """
    return await service.login(req, client_type="admin")

@router.post("/confirmation-password/verify", status_code=status.HTTP_204_NO_CONTENT)
async def verify_confirmation_password(
    req: VerifyConfirmationPasswordRequest,
    current_admin = Depends(CurrentAdmin),
    service: AuthService = Depends(get_auth_service)
):
    """
    校验确认密码
    
    管理员在执行高危操作（如创建其他管理员、审核通过奖励等）前，
    需要先通过此接口校验确认密码是否正确。
    """
    await service.verify_admin_confirmation_password(current_admin.id, req.confirmation_password)

@router.post("/confirmation-password/change", status_code=status.HTTP_204_NO_CONTENT)
async def change_confirmation_password(
    req: ChangeConfirmationPasswordRequest,
    current_admin = Depends(CurrentAdmin),
    service: AuthService = Depends(get_auth_service)
):
    """
    修改确认密码
    
    管理员主动修改自己的确认密码。需要提供旧密码进行验证。
    """
    await service.change_confirmation_password(current_admin.id, req.old_password, req.new_password)
