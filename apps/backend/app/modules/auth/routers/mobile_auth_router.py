from fastapi import APIRouter, Depends, status, Request
from pydantic import BaseModel, Field
from app.core.dependencies import DbSession, RedisClient, get_current_active_student, get_current_token_payload
from app.core.responses import ApiResponse, success_response
from app.modules.auth.schemas.auth import LoginRequest, TokenResponse, ChangePasswordRequest, ChangeInitialPasswordRequest
from app.modules.auth.service import AuthService
from app.modules.user.models import User

router = APIRouter()

def get_auth_service(db: DbSession, redis: RedisClient) -> AuthService:
    return AuthService(db, redis)

class RefreshRequest(BaseModel):
    """Token刷新请求载荷"""
    refresh_token: str = Field(..., description="长效的刷新凭证")

@router.post("/login", response_model=ApiResponse[TokenResponse])
async def student_login(
    req: LoginRequest,
    request: Request,
    service: AuthService = Depends(get_auth_service)
):
    """
    学生登录
    """
    data = await service.login(req, client_type="mobile", ip_address=request.client.host if request.client else None, user_agent=request.headers.get("user-agent"))
    return success_response(data)

@router.post("/change-initial-password", response_model=ApiResponse[None])
async def change_initial_password(
    req: ChangeInitialPasswordRequest,
    request: Request,
    current_student: User = Depends(get_current_active_student),
    service: AuthService = Depends(get_auth_service)
):
    """
    首次强制修改密码
    """
    await service.change_initial_password(current_student.id, req, ip_address=request.client.host if request.client else None, user_agent=request.headers.get("user-agent"))
    return success_response()

@router.post("/change-password", response_model=ApiResponse[None])
async def change_password(
    req: ChangePasswordRequest,
    request: Request,
    current_student: User = Depends(get_current_active_student),
    service: AuthService = Depends(get_auth_service)
):
    """
    修改登录密码
    """
    await service.change_password(current_student.id, req, ip_address=request.client.host if request.client else None, user_agent=request.headers.get("user-agent"))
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
    data = await service.refresh_token(req.refresh_token, client_type="mobile", ip_address=request.client.host if request.client else None, user_agent=request.headers.get("user-agent"))
    return success_response(data)

@router.post("/logout", response_model=ApiResponse[None])
async def logout(
    req: RefreshRequest,
    current_student: User = Depends(get_current_active_student),
    payload: dict = Depends(get_current_token_payload),
    service: AuthService = Depends(get_auth_service)
):
    """
    退出登录
    """
    await service.logout(req.refresh_token, client_type="mobile", user_id=current_student.id, token_payload=payload)
    return success_response()
