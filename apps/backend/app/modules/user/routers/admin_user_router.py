from fastapi import APIRouter, Depends, status
from app.core.dependencies import DbSession, RedisClient, CurrentAdmin
from app.modules.user.schemas.admin_user import StudentCreateRequest, AdminCreateRequest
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
