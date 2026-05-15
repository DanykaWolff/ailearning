from fastapi import APIRouter, Depends, status, Request, Query
from app.core.dependencies import DbSession, RedisClient, CurrentAdmin
from app.modules.user.schemas.admin_user import (
    StudentCreateRequest, AdminCreateRequest, StudentUpdateRequest,
    ResetStudentPasswordRequest, ResetAdminPasswordRequest,
    ResetAdminConfirmationPasswordRequest, AdminMeResponse,
    AdminUpdateRequest, StudentListResponse, StudentDetailResponse
)
from app.modules.user.service import UserService
from app.modules.auth.service import AuthService

router = APIRouter()

def get_user_service(db: DbSession, redis: RedisClient) -> UserService:
    return UserService(db, redis)

def get_auth_service(db: DbSession, redis: RedisClient) -> AuthService:
    return AuthService(db, redis)

@router.post("/students", status_code=status.HTTP_201_CREATED)
async def create_student(
    req: StudentCreateRequest,
    current_admin = Depends(CurrentAdmin),
    service: UserService = Depends(get_user_service)
):
    """
    创建学生账号
    
    管理员在后台手动创建一个学生账号。
    初始密码如果不提供，则默认为 123456（仅用于 MVP，后续应支持随机密码或 Excel 导入生成）。
    创建后，该学生初次登录时会被强制要求改密。
    """
    user = await service.create_student(req, current_admin.id)
    return {"id": user.id, "username": user.username}

@router.get("/students", response_model=StudentListResponse)
async def get_students(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    current_admin = Depends(CurrentAdmin),
    service: UserService = Depends(get_user_service)
):
    """查询学生列表"""
    return await service.get_students(skip, limit)

@router.get("/students/{student_user_id}", response_model=StudentDetailResponse)
async def get_student(
    student_user_id: int,
    current_admin = Depends(CurrentAdmin),
    service: UserService = Depends(get_user_service)
):
    """获取学生详情"""
    return await service.get_student(student_user_id)

@router.patch("/students/{student_user_id}", response_model=StudentDetailResponse)
async def update_student(
    student_user_id: int,
    req: StudentUpdateRequest,
    request: Request,
    current_admin = Depends(CurrentAdmin),
    service: UserService = Depends(get_user_service)
):
    """修改学生资料"""
    return await service.update_student(student_user_id, req, current_admin.id, request.client.host if request.client else None, request.headers.get("user-agent"))

@router.post("/students/{student_user_id}/disable", status_code=status.HTTP_204_NO_CONTENT)
async def disable_student(
    student_user_id: int,
    request: Request,
    current_admin = Depends(CurrentAdmin),
    service: UserService = Depends(get_user_service)
):
    """禁用学生"""
    await service.set_student_status(student_user_id, "disabled", current_admin.id, request.client.host if request.client else None, request.headers.get("user-agent"))

@router.post("/students/{student_user_id}/enable", status_code=status.HTTP_204_NO_CONTENT)
async def enable_student(
    student_user_id: int,
    request: Request,
    current_admin = Depends(CurrentAdmin),
    service: UserService = Depends(get_user_service)
):
    """启用学生"""
    await service.set_student_status(student_user_id, "active", current_admin.id, request.client.host if request.client else None, request.headers.get("user-agent"))

@router.post("/students/{student_user_id}/reset-password", status_code=status.HTTP_204_NO_CONTENT)
async def reset_student_password(
    student_user_id: int,
    req: ResetStudentPasswordRequest,
    request: Request,
    current_admin = Depends(CurrentAdmin),
    service: UserService = Depends(get_user_service)
):
    """重置学生密码"""
    await service.reset_student_password(student_user_id, req, current_admin.id, request.client.host if request.client else None, request.headers.get("user-agent"))

@router.post("/admins", status_code=status.HTTP_201_CREATED)
async def create_admin(
    req: AdminCreateRequest,
    current_admin = Depends(CurrentAdmin),
    user_service: UserService = Depends(get_user_service),
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    创建其他管理员
    
    【高危操作】创建管理员时，当前操作的管理员必须提供自己的确认密码。
    校验通过后，新管理员将被赋予初始确认密码。
    """
    # 验证当前管理员的确认密码
    await auth_service.verify_admin_confirmation_password(current_admin.id, req.confirmation_password)
    
    user = await user_service.create_admin(req, current_admin.id)
    return {"id": user.id, "username": user.username}

@router.get("/me", response_model=AdminMeResponse)
async def get_admin_me(
    current_admin = Depends(CurrentAdmin),
    service: UserService = Depends(get_user_service)
):
    """获取当前管理员资料"""
    return await service.get_admin_me(current_admin.id)

@router.patch("/me", response_model=AdminMeResponse)
async def update_admin_me(
    req: AdminUpdateRequest,
    current_admin = Depends(CurrentAdmin),
    service: UserService = Depends(get_user_service)
):
    """修改当前管理员资料"""
    return await service.update_admin_me(current_admin.id, req)

@router.post("/admins/{admin_user_id}/reset-password", status_code=status.HTTP_204_NO_CONTENT)
async def reset_admin_password(
    admin_user_id: int,
    req: ResetAdminPasswordRequest,
    request: Request,
    current_admin = Depends(CurrentAdmin),
    service: UserService = Depends(get_user_service)
):
    """重置管理员登录密码"""
    await service.reset_admin_password(admin_user_id, req, current_admin.id, request.client.host if request.client else None, request.headers.get("user-agent"))

@router.post("/admins/{admin_user_id}/reset-confirmation-password", status_code=status.HTTP_204_NO_CONTENT)
async def reset_admin_confirmation_password(
    admin_user_id: int,
    req: ResetAdminConfirmationPasswordRequest,
    request: Request,
    current_admin = Depends(CurrentAdmin),
    service: UserService = Depends(get_user_service)
):
    """重置管理员确认密码"""
    await service.reset_admin_confirmation_password(admin_user_id, req, current_admin.id, request.client.host if request.client else None, request.headers.get("user-agent"))
