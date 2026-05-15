from fastapi import APIRouter, Depends, status, Request
from pydantic import BaseModel, Field
from app.core.dependencies import DbSession, RedisClient, CurrentAdmin
from app.core.responses import ApiResponse, success_response
from app.modules.auth.schemas.auth import LoginRequest, TokenResponse, VerifyConfirmationPasswordRequest, ChangeConfirmationPasswordRequest
from app.modules.auth.service import AuthService

router = APIRouter()

def get_auth_service(db: DbSession, redis: RedisClient) -> AuthService:
    return AuthService(db, redis)

class RefreshRequest(BaseModel):
    """Token刷新请求载荷"""
    refresh_token: str = Field(..., description="长效的刷新凭证")

@router.post("/login", response_model=ApiResponse[TokenResponse])
async def admin_login(
    req: LoginRequest,
    request: Request,
    service: AuthService = Depends(get_auth_service)
):
    """
    管理员登录
    """
    data = await service.login(req, client_type="admin", ip_address=request.client.host if request.client else None, user_agent=request.headers.get("user-agent"))
    return success_response(data)

@router.post("/confirmation-password/verify", response_model=ApiResponse[None])
async def verify_confirmation_password(
    req: VerifyConfirmationPasswordRequest,
    request: Request,
    current_admin = Depends(CurrentAdmin),
    service: AuthService = Depends(get_auth_service)
):
    """
    校验确认密码
    
    管理员在执行高危操作（如创建其他管理员、审核通过奖励等）前，
    需要先通过此接口校验确认密码是否正确。
    """
    await service.verify_admin_confirmation_password(current_admin.id, req.confirmation_password, ip_address=request.client.host if request.client else None, user_agent=request.headers.get("user-agent"))
    return success_response()

@router.post("/confirmation-password/change", response_model=ApiResponse[None])
async def change_confirmation_password(
    req: ChangeConfirmationPasswordRequest,
    request: Request,
    current_admin = Depends(CurrentAdmin),
    service: AuthService = Depends(get_auth_service)
):
    """
    修改确认密码
    """
    await service.change_confirmation_password(current_admin.id, req.old_password, req.new_password, ip_address=request.client.host if request.client else None, user_agent=request.headers.get("user-agent"))
    return success_response()

@router.post("/refresh", response_model=ApiResponse[TokenResponse])
async def refresh_token(
    req: RefreshRequest,
    request: Request,
    service: AuthService = Depends(get_auth_service)
):
    """
    刷新 Token
    """
    data = await service.refresh_token(req.refresh_token, client_type="admin", ip_address=request.client.host if request.client else None, user_agent=request.headers.get("user-agent"))
    return success_response(data)

@router.post("/logout", response_model=ApiResponse[None])
async def logout(
    req: RefreshRequest,
    service: AuthService = Depends(get_auth_service)
):
    """
    退出登录
    """
    await service.logout(req.refresh_token, client_type="admin")
    return success_response()
