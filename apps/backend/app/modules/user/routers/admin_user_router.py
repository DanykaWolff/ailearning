from fastapi import APIRouter, Depends, status, Request, Query
from app.core.dependencies import DbSession, RedisClient, get_current_active_admin
from app.core.responses import ApiResponse, success_response
from app.modules.user.schemas.admin_user import (
    StudentCreateRequest, AdminCreateRequest, StudentUpdateRequest,
    ResetStudentPasswordRequest, ResetAdminPasswordRequest,
    ResetAdminConfirmationPasswordRequest, AdminMeResponse,
    AdminUpdateRequest, StudentListResponse, StudentDetailResponse,
    UserCreateResponse, AdminCreateResponse, AdminListResponse,
    AdminDetailResponse, AdminUpdateByAdminRequest
)
from app.modules.user.service import UserService
from app.modules.user.models import User

router = APIRouter()

def get_user_service(db: DbSession, redis: RedisClient) -> UserService:
    return UserService(db, redis)

@router.post("/students", response_model=ApiResponse[UserCreateResponse])
async def create_student(
    req: StudentCreateRequest,
    current_admin: User = Depends(get_current_active_admin),
    service: UserService = Depends(get_user_service)
):
    """
    创建学生账号
    """
    user = await service.create_student(req, current_admin.id)
    return success_response(UserCreateResponse(id=user.id, username=user.username))

@router.get("/students", response_model=ApiResponse[StudentListResponse])
async def get_students(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    current_admin: User = Depends(get_current_active_admin),
    service: UserService = Depends(get_user_service)
):
    """查询学生列表"""
    data = await service.get_students(skip, limit)
    return success_response(data)

@router.get("/students/{student_user_id}", response_model=ApiResponse[StudentDetailResponse])
async def get_student(
    student_user_id: int,
    current_admin: User = Depends(get_current_active_admin),
    service: UserService = Depends(get_user_service)
):
    """获取学生详情"""
    data = await service.get_student(student_user_id)
    return success_response(data)

@router.patch("/students/{student_user_id}", response_model=ApiResponse[StudentDetailResponse])
async def update_student(
    student_user_id: int,
    req: StudentUpdateRequest,
    request: Request,
    current_admin: User = Depends(get_current_active_admin),
    service: UserService = Depends(get_user_service)
):
    """修改学生资料"""
    data = await service.update_student(student_user_id, req, current_admin.id, request.client.host if request.client else None, request.headers.get("user-agent"))
    return success_response(data)

@router.post("/students/{student_user_id}/disable", response_model=ApiResponse[None])
async def disable_student(
    student_user_id: int,
    request: Request,
    current_admin: User = Depends(get_current_active_admin),
    service: UserService = Depends(get_user_service)
):
    """禁用学生"""
    await service.set_student_status(student_user_id, "disabled", current_admin.id, request.client.host if request.client else None, request.headers.get("user-agent"))
    return success_response()

@router.post("/students/{student_user_id}/enable", response_model=ApiResponse[None])
async def enable_student(
    student_user_id: int,
    request: Request,
    current_admin: User = Depends(get_current_active_admin),
    service: UserService = Depends(get_user_service)
):
    """启用学生"""
    await service.set_student_status(student_user_id, "active", current_admin.id, request.client.host if request.client else None, request.headers.get("user-agent"))
    return success_response()

@router.post("/students/{student_user_id}/reset-password", response_model=ApiResponse[None])
async def reset_student_password(
    student_user_id: int,
    req: ResetStudentPasswordRequest,
    request: Request,
    current_admin: User = Depends(get_current_active_admin),
    service: UserService = Depends(get_user_service)
):
    """重置学生密码"""
    await service.reset_student_password(student_user_id, req, current_admin.id, request.client.host if request.client else None, request.headers.get("user-agent"))
    return success_response()

@router.post("/admins", response_model=ApiResponse[AdminCreateResponse])
async def create_admin(
    req: AdminCreateRequest,
    current_admin: User = Depends(get_current_active_admin),
    service: UserService = Depends(get_user_service),
):
    """
    创建其他管理员（高危操作，需在请求体中携带当前管理员的确认密码）
    """
    user, raw_pwd, raw_confirm_pwd = await service.create_admin(req, current_admin.id)
    return success_response(AdminCreateResponse(
        id=user.id,
        username=user.username,
        password=raw_pwd,
        confirmation_password=raw_confirm_pwd,
    ))

@router.get("/me", response_model=ApiResponse[AdminMeResponse])
async def get_admin_me(
    current_admin: User = Depends(get_current_active_admin),
    service: UserService = Depends(get_user_service)
):
    """获取当前管理员资料"""
    data = await service.get_admin_me(current_admin.id)
    return success_response(data)

@router.patch("/me", response_model=ApiResponse[AdminMeResponse])
async def update_admin_me(
    req: AdminUpdateRequest,
    current_admin: User = Depends(get_current_active_admin),
    service: UserService = Depends(get_user_service)
):
    """修改当前管理员资料"""
    data = await service.update_admin_me(current_admin.id, req)
    return success_response(data)

@router.post("/admins/{admin_user_id}/reset-password", response_model=ApiResponse[None])
async def reset_admin_password(
    admin_user_id: int,
    req: ResetAdminPasswordRequest,
    request: Request,
    current_admin: User = Depends(get_current_active_admin),
    service: UserService = Depends(get_user_service)
):
    """重置管理员登录密码"""
    await service.reset_admin_password(admin_user_id, req, current_admin.id, request.client.host if request.client else None, request.headers.get("user-agent"))
    return success_response()

@router.post("/admins/{admin_user_id}/reset-confirmation-password", response_model=ApiResponse[None])
async def reset_admin_confirmation_password(
    admin_user_id: int,
    req: ResetAdminConfirmationPasswordRequest,
    request: Request,
    current_admin: User = Depends(get_current_active_admin),
    service: UserService = Depends(get_user_service)
):
    """重置管理员确认密码"""
    await service.reset_admin_confirmation_password(admin_user_id, req, current_admin.id, request.client.host if request.client else None, request.headers.get("user-agent"))
    return success_response()

@router.get("/admins", response_model=ApiResponse[AdminListResponse])
async def get_admins(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    current_admin: User = Depends(get_current_active_admin),
    service: UserService = Depends(get_user_service)
):
    """查询管理员列表"""
    data = await service.get_admins(skip, limit)
    return success_response(data)

@router.get("/admins/{admin_user_id}", response_model=ApiResponse[AdminDetailResponse])
async def get_admin(
    admin_user_id: int,
    current_admin: User = Depends(get_current_active_admin),
    service: UserService = Depends(get_user_service)
):
    """获取管理员详情"""
    data = await service.get_admin(admin_user_id)
    return success_response(data)

@router.patch("/admins/{admin_user_id}", response_model=ApiResponse[AdminDetailResponse])
async def update_admin(
    admin_user_id: int,
    req: AdminUpdateByAdminRequest,
    request: Request,
    current_admin: User = Depends(get_current_active_admin),
    service: UserService = Depends(get_user_service)
):
    """修改管理员资料"""
    data = await service.update_admin(admin_user_id, req, current_admin.id, request.client.host if request.client else None, request.headers.get("user-agent"))
    return success_response(data)

@router.post("/admins/{admin_user_id}/disable", response_model=ApiResponse[None])
async def disable_admin(
    admin_user_id: int,
    request: Request,
    current_admin: User = Depends(get_current_active_admin),
    service: UserService = Depends(get_user_service)
):
    """禁用管理员"""
    await service.set_admin_status(admin_user_id, "disabled", current_admin.id, request.client.host if request.client else None, request.headers.get("user-agent"))
    return success_response()

@router.post("/admins/{admin_user_id}/enable", response_model=ApiResponse[None])
async def enable_admin(
    admin_user_id: int,
    request: Request,
    current_admin: User = Depends(get_current_active_admin),
    service: UserService = Depends(get_user_service)
):
    """启用管理员"""
    await service.set_admin_status(admin_user_id, "active", current_admin.id, request.client.host if request.client else None, request.headers.get("user-agent"))
    return success_response()

@router.delete("/admins/{admin_user_id}", response_model=ApiResponse[None])
async def delete_admin(
    admin_user_id: int,
    request: Request,
    current_admin: User = Depends(get_current_active_admin),
    service: UserService = Depends(get_user_service)
):
    """删除管理员（软删除）"""
    await service.delete_admin(admin_user_id, current_admin.id, request.client.host if request.client else None, request.headers.get("user-agent"))
    return success_response()
