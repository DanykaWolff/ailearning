import uuid
import secrets
from typing import Optional
from redis.asyncio import Redis
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import hash_password, verify_password
from app.modules.user.repository import UserRepository, StudentProfileRepository, AdminSecurityRepository
from app.modules.user.models import User, StudentProfile, AdminSecuritySetting
from app.modules.user.schemas.admin_user import (
    StudentCreateRequest, AdminCreateRequest, StudentUpdateRequest, 
    ResetStudentPasswordRequest, ResetAdminPasswordRequest, 
    ResetAdminConfirmationPasswordRequest, AdminMeResponse, 
    AdminUpdateRequest, StudentListResponse, StudentDetailResponse,
    AdminListResponse, AdminDetailResponse, AdminUpdateByAdminRequest
)
from app.modules.user.schemas.mobile_user import StudentProfileDTO, MobileUserMeResponse, MobileUserUpdateRequest
from app.modules.system.models import AuditLog
from app.modules.system.repository import FileRepository

from app.core.exceptions import BusinessException
from app.shared.enums.error_code import ErrorCode

class UserService:
    """
    用户域核心业务逻辑服务。
    负责学生与管理员账号的生命周期管理（创建、修改、查询）。
    """
    def __init__(self, db: AsyncSession, redis: Redis):
        self.db = db
        self.user_repo = UserRepository(db)
        self.profile_repo = StudentProfileRepository(db)
        self.admin_sec_repo = AdminSecurityRepository(db)
        self.file_repo = FileRepository(db)
        self.redis = redis

    async def create_student(self, req: StudentCreateRequest, creator_id: int) -> User:
        """创建单个学生账号并初始化其业务档案。"""
        existing = await self.user_repo.get_user_by_username(req.username)
        if existing:
            raise BusinessException(message="Username already exists", code=ErrorCode.USER_ALREADY_EXISTS.value)
        
        # 校验手机号冲突并归一化
        phone = req.phone.strip() if req.phone and req.phone.strip() else None
        if phone:
            existing_phone = await self.user_repo.get_user_by_phone(phone)
            if existing_phone:
                raise BusinessException(message="Phone number already exists", code=ErrorCode.USER_ALREADY_EXISTS.value)

        # 对于 MVP，若管理员未指定则赋予基础弱密码 123456
        # 该安全隐患会被后置的 `must_change_password=True` 强制拦截策略所弥补
        raw_password = req.password or "123456" 
        
        user = User(
            account_type="student",
            username=req.username,
            phone=phone,
            password_hash=hash_password(raw_password),
            status="active",
            # 创建时必须标记为 True，强制其初次登录必须改密，这是 K12 场景下的风控底线
            must_change_password=True,
            created_by=creator_id
        )
        user = await self.user_repo.create_user(user)
        
        profile = StudentProfile(
            user_id=user.id,
            # 生成内部防伪身份标识，保障系统跨表数据一致性时的唯一溯源键
            student_code=str(uuid.uuid4()).replace("-", "")[:12],
            real_name=req.profile.real_name,
            nickname=req.profile.nickname,
            real_student_no=req.profile.real_student_no,
            grade=req.profile.grade,
            learning_stage=req.profile.learning_stage,
            school_text=req.profile.school_text,
            class_text=req.profile.class_text,
            status="active"
        )
        await self.profile_repo.create_profile(profile)
        await self.db.commit()
        return user

    async def create_admin(self, req: AdminCreateRequest, creator_id: int) -> tuple[User, str, str]:
        """创建子级系统管理员账号。
        
        高危操作：内部会校验 creator 的确认密码，调用方无需在 router 层重复校验。
        """
        # 校验操作人的确认密码（高危操作前置门禁，统一在 service 层执行）
        admin_sec = await self.admin_sec_repo.get_by_user_id(creator_id)
        if not admin_sec:
            raise BusinessException(
                message="Admin security settings not found",
                code=ErrorCode.FORBIDDEN.value,
                status_code=status.HTTP_403_FORBIDDEN,
            )
        if not verify_password(req.confirmation_password, admin_sec.confirmation_password_hash):
            self.db.add(AuditLog(
                operator_user_id=creator_id,
                action="create_admin",
                target_type="user",
                target_id=None,
                result="failed",
                reason="Invalid confirmation password",
            ))
            await self.db.commit()
            raise BusinessException(
                message="Invalid confirmation password",
                code=ErrorCode.PASSWORD_ERROR.value,
            )

        existing = await self.user_repo.get_user_by_username(req.username)
        if existing:
            raise BusinessException(message="Username already exists", code=ErrorCode.USER_ALREADY_EXISTS.value)
        
        # 校验手机号冲突并归一化
        phone = req.phone.strip() if req.phone and req.phone.strip() else None
        if phone:
            existing_phone = await self.user_repo.get_user_by_phone(phone)
            if existing_phone:
                raise BusinessException(message="Phone number already exists", code=ErrorCode.USER_ALREADY_EXISTS.value)
            
        # 如果未指定 (None 或 "")，生成随机 8 位安全密码
        raw_password = req.password if req.password and req.password.strip() else secrets.token_urlsafe(8)
        raw_confirm_pwd = req.init_confirmation_password if req.init_confirmation_password and req.init_confirmation_password.strip() else secrets.token_urlsafe(8)
        
        user = User(
            account_type="admin",
            username=req.username,
            phone=phone,
            password_hash=hash_password(raw_password),
            status="active",
            must_change_password=False,
            created_by=creator_id
        )
        user = await self.user_repo.create_user(user)
        
        # 所有的管理员创建时，必须自动开通高危确认密码
        new_admin_sec = AdminSecuritySetting(
            user_id=user.id,
            confirmation_password_hash=hash_password(raw_confirm_pwd)
        )
        await self.admin_sec_repo.create(new_admin_sec)
        await self.db.commit()
        return user, raw_password, raw_confirm_pwd

    async def _resolve_avatar_url(self, user: User, file_map: dict[int, str] | None = None) -> str | None:
        """解析头像 URL，优先使用 avatar_file_id 关联的文件 URL"""
        if user.avatar_file_id:
            if file_map and user.avatar_file_id in file_map:
                return file_map[user.avatar_file_id]
            
            file = await self.file_repo.get_file_by_id(user.avatar_file_id)
            if file:
                return file.url
        return user.avatar_url
        
    async def get_student_me(self, user_id: int) -> MobileUserMeResponse:
        """组装供移动端展示的当前学生全局信息。"""
        user = await self.user_repo.get_user_by_id(user_id)
        if not user:
            raise BusinessException(message="User not found", code=ErrorCode.USER_NOT_EXISTS.value, status_code=status.HTTP_404_NOT_FOUND)
            
        profile = await self.profile_repo.get_profile_by_user_id(user_id)
        profile_dto = None
        if profile:
            profile_dto = StudentProfileDTO.model_validate(profile)
            
        return MobileUserMeResponse(
            id=user.id,
            username=user.username,
            nickname=user.nickname,
            avatar_url=await self._resolve_avatar_url(user),
            must_change_password=user.must_change_password,
            profile=profile_dto
        )

    async def update_student_me(self, user_id: int, req: MobileUserUpdateRequest) -> MobileUserMeResponse:
        user = await self.user_repo.get_user_by_id(user_id)
        if not user or user.account_type != "student":
            raise BusinessException(message="Student not found", code=ErrorCode.USER_NOT_EXISTS.value, status_code=status.HTTP_404_NOT_FOUND)
        if req.nickname is not None:
            user.nickname = req.nickname
        if req.avatar_file_id is not None:
            user.avatar_file_id = req.avatar_file_id
        await self.user_repo.update_user(user)
        await self.db.commit()
        return await self.get_student_me(user_id)

    # ------------------ Admin Student CRUD ------------------
    async def get_students(self, skip: int = 0, limit: int = 10) -> StudentListResponse:
        total = await self.user_repo.get_user_count_by_type("student")
        users = await self.user_repo.get_users_by_type("student", skip, limit)
        profiles = await self.profile_repo.get_profiles_by_user_ids([u.id for u in users])
        profile_map = {p.user_id: p for p in profiles}
        
        # 批量获取头像 URL
        avatar_ids = [u.avatar_file_id for u in users if u.avatar_file_id]
        avatar_files = await self.file_repo.get_files_by_ids(avatar_ids)
        avatar_map = {f.id: f.url for f in avatar_files}

        items = []
        for user in users:
            p = profile_map.get(user.id)
            items.append(StudentDetailResponse(
                id=user.id,
                username=user.username,
                phone=user.phone,
                nickname=user.nickname,
                avatar_url=await self._resolve_avatar_url(user, avatar_map),
                status=user.status,
                must_change_password=user.must_change_password,
                profile=p
            ))
        return StudentListResponse(total=total, items=items)

    async def get_student(self, user_id: int) -> StudentDetailResponse:
        user = await self.user_repo.get_user_by_id(user_id)
        if not user or user.account_type != "student":
            raise BusinessException(message="Student not found", code=ErrorCode.USER_NOT_EXISTS.value, status_code=status.HTTP_404_NOT_FOUND)
        profile = await self.profile_repo.get_profile_by_user_id(user_id)
        return StudentDetailResponse(
            id=user.id,
            username=user.username,
            phone=user.phone,
            nickname=user.nickname,
            avatar_url=user.avatar_url,
            status=user.status,
            must_change_password=user.must_change_password,
            profile=profile
        )

    async def update_student(self, user_id: int, req: StudentUpdateRequest, operator_id: int, ip: str | None = None, ua: str | None = None) -> StudentDetailResponse:
        user = await self.user_repo.get_user_by_id(user_id)
        if not user or user.account_type != "student":
            raise BusinessException(message="Student not found", code=ErrorCode.USER_NOT_EXISTS.value, status_code=status.HTTP_404_NOT_FOUND)
            
        if req.phone is not None:
            user.phone = req.phone
        await self.user_repo.update_user(user)
        
        profile = await self.profile_repo.get_profile_by_user_id(user_id)
        if profile and req.profile:
            profile.real_name = req.profile.real_name
            profile.nickname = req.profile.nickname
            profile.real_student_no = req.profile.real_student_no
            profile.grade = req.profile.grade
            profile.learning_stage = req.profile.learning_stage
            profile.school_text = req.profile.school_text
            profile.class_text = req.profile.class_text
            await self.profile_repo.update_profile(profile)
            
        self._log_audit(operator_id, "update_student", user_id, ip, ua)
        await self.db.commit()
        return await self.get_student(user_id)

    async def set_student_status(self, user_id: int, new_status: str, operator_id: int, ip: str | None = None, ua: str | None = None):
        from fastapi import status as http_status
        user = await self.user_repo.get_user_by_id(user_id)
        if not user or user.account_type != "student":
            raise BusinessException(message="Student not found", code=ErrorCode.USER_NOT_EXISTS.value, status_code=http_status.HTTP_404_NOT_FOUND)
        user.status = new_status
        await self.user_repo.update_user(user)
        self._log_audit(operator_id, f"set_student_status_{new_status}", user_id, ip, ua)
        await self.db.commit()

    async def reset_student_password(self, user_id: int, req: ResetStudentPasswordRequest, operator_id: int, ip: str | None = None, ua: str | None = None):
        user = await self.user_repo.get_user_by_id(user_id)
        if not user or user.account_type != "student":
            raise BusinessException(message="Student not found", code=ErrorCode.USER_NOT_EXISTS.value, status_code=status.HTTP_404_NOT_FOUND)
        
        new_pwd = req.new_password or "123456"
        user.password_hash = hash_password(new_pwd)
        user.must_change_password = True
        await self.user_repo.update_user(user)
        self._log_audit(operator_id, "reset_student_password", user_id, ip, ua)
        await self.db.commit()

    # ------------------ Admin User CRUD ------------------
    async def get_admin_me(self, user_id: int) -> AdminMeResponse:
        user = await self.user_repo.get_user_by_id(user_id)
        if not user or user.account_type != "admin":
            raise BusinessException(message="Admin not found", code=ErrorCode.USER_NOT_EXISTS.value, status_code=status.HTTP_404_NOT_FOUND)
        return AdminMeResponse.model_validate(user)

    async def update_admin_me(self, user_id: int, req: AdminUpdateRequest) -> AdminMeResponse:
        user = await self.user_repo.get_user_by_id(user_id)
        if not user or user.account_type != "admin":
            raise BusinessException(message="Admin not found", code=ErrorCode.USER_NOT_EXISTS.value, status_code=status.HTTP_404_NOT_FOUND)
        if req.nickname is not None:
            user.nickname = req.nickname
        if req.avatar_file_id is not None:
            user.avatar_file_id = req.avatar_file_id
        await self.user_repo.update_user(user)
        await self.db.commit()
        return AdminMeResponse.model_validate(user)

    async def reset_admin_password(self, user_id: int, req: ResetAdminPasswordRequest, operator_id: int, ip: str | None = None, ua: str | None = None):
        await self._verify_operator_confirm_pwd(operator_id, req.confirmation_password, ip, ua)
        user = await self.user_repo.get_user_by_id(user_id)
        if not user or user.account_type != "admin":
            raise BusinessException(message="Admin not found", code=ErrorCode.USER_NOT_EXISTS.value, status_code=status.HTTP_404_NOT_FOUND)
        new_pwd = req.new_password or "admin_initial"
        user.password_hash = hash_password(new_pwd)
        await self.user_repo.update_user(user)
        self._log_audit(operator_id, "reset_admin_password", user_id, ip, ua)
        await self.db.commit()

    async def reset_admin_confirmation_password(self, user_id: int, req: ResetAdminConfirmationPasswordRequest, operator_id: int, ip: str | None = None, ua: str | None = None):
        await self._verify_operator_confirm_pwd(operator_id, req.confirmation_password, ip, ua)
        admin_sec = await self.admin_sec_repo.get_by_user_id(user_id)
        if not admin_sec:
            raise BusinessException(message="Admin security not found", code=ErrorCode.USER_NOT_EXISTS.value, status_code=status.HTTP_404_NOT_FOUND)
        new_pwd = req.new_password or "admin_confirm"
        admin_sec.confirmation_password_hash = hash_password(new_pwd)
        await self.admin_sec_repo.create(admin_sec)
        self._log_audit(operator_id, "reset_admin_confirmation_password", user_id, ip, ua)
        await self.db.commit()

    # ------------------ Admin Management ------------------
    async def get_admins(self, skip: int = 0, limit: int = 10) -> AdminListResponse:
        """获取管理员列表"""
        total = await self.user_repo.get_user_count_by_type("admin")
        users = await self.user_repo.get_users_by_type("admin", skip, limit)
        
        # 批量获取头像 URL
        avatar_ids = [u.avatar_file_id for u in users if u.avatar_file_id]
        avatar_files = await self.file_repo.get_files_by_ids(avatar_ids)
        avatar_map = {f.id: f.url for f in avatar_files}

        items = []
        for user in users:
            items.append(AdminDetailResponse(
                id=user.id,
                username=user.username,
                phone=user.phone,
                nickname=user.nickname,
                avatar_url=await self._resolve_avatar_url(user, avatar_map),
                status=user.status,
                must_change_password=user.must_change_password,
                created_at=user.created_at.isoformat() if user.created_at else "",
                last_login_at=user.last_login_at.isoformat() if user.last_login_at else None
            ))
        return AdminListResponse(total=total, items=items)

    async def get_admin(self, user_id: int) -> AdminDetailResponse:
        """获取管理员详情"""
        user = await self.user_repo.get_user_by_id(user_id)
        if not user or user.account_type != "admin":
            raise BusinessException(message="Admin not found", code=ErrorCode.USER_NOT_EXISTS.value, status_code=status.HTTP_404_NOT_FOUND)
        return AdminDetailResponse(
            id=user.id,
            username=user.username,
            phone=user.phone,
            nickname=user.nickname,
            avatar_url=await self._resolve_avatar_url(user),
            status=user.status,
            must_change_password=user.must_change_password,
            created_at=user.created_at.isoformat() if user.created_at else "",
            last_login_at=user.last_login_at.isoformat() if user.last_login_at else None
        )

    async def update_admin(self, user_id: int, req: AdminUpdateByAdminRequest, operator_id: int, ip: str | None = None, ua: str | None = None) -> AdminDetailResponse:
        """更新管理员资料"""
        user = await self.user_repo.get_user_by_id(user_id)
        if not user or user.account_type != "admin":
            raise BusinessException(message="Admin not found", code=ErrorCode.USER_NOT_EXISTS.value, status_code=status.HTTP_404_NOT_FOUND)
            
        if req.phone is not None:
            # 校验手机号冲突
            if req.phone.strip():
                existing_phone = await self.user_repo.get_user_by_phone(req.phone.strip())
                if existing_phone and existing_phone.id != user_id:
                    raise BusinessException(message="Phone number already exists", code=ErrorCode.USER_ALREADY_EXISTS.value)
            user.phone = req.phone.strip() if req.phone.strip() else None
            
        if req.nickname is not None:
            user.nickname = req.nickname
            
        if req.avatar_file_id is not None:
            user.avatar_file_id = req.avatar_file_id
            
        await self.user_repo.update_user(user)
        self._log_audit(operator_id, "update_admin", user_id, ip, ua)
        await self.db.commit()
        return await self.get_admin(user_id)

    async def set_admin_status(self, user_id: int, new_status: str, operator_id: int, ip: str | None = None, ua: str | None = None):
        """启用/禁用管理员"""
        from fastapi import status as http_status
        user = await self.user_repo.get_user_by_id(user_id)
        if not user or user.account_type != "admin":
            raise BusinessException(message="Admin not found", code=ErrorCode.USER_NOT_EXISTS.value, status_code=http_status.HTTP_404_NOT_FOUND)
        
        # 防止管理员禁用自己
        if user_id == operator_id:
            raise BusinessException(message="Cannot disable yourself", code=ErrorCode.FORBIDDEN.value, status_code=http_status.HTTP_403_FORBIDDEN)
            
        user.status = new_status
        await self.user_repo.update_user(user)
        self._log_audit(operator_id, f"set_admin_status_{new_status}", user_id, ip, ua)
        await self.db.commit()

    async def delete_admin(self, user_id: int, operator_id: int, ip: str | None = None, ua: str | None = None):
        """软删除管理员"""
        from datetime import datetime, UTC
        from fastapi import status as http_status
        
        user = await self.user_repo.get_user_by_id(user_id)
        if not user or user.account_type != "admin":
            raise BusinessException(message="Admin not found", code=ErrorCode.USER_NOT_EXISTS.value, status_code=http_status.HTTP_404_NOT_FOUND)
        
        # 防止管理员删除自己
        if user_id == operator_id:
            raise BusinessException(message="Cannot delete yourself", code=ErrorCode.FORBIDDEN.value, status_code=http_status.HTTP_403_FORBIDDEN)
            
        user.deleted_at = datetime.now(UTC)
        await self.user_repo.update_user(user)
        self._log_audit(operator_id, "delete_admin", user_id, ip, ua)
        await self.db.commit()

    # ------------------ Helpers ------------------
    async def _verify_operator_confirm_pwd(self, operator_id: int, password: str, ip: str | None, ua: str | None):
        admin_sec = await self.admin_sec_repo.get_by_user_id(operator_id)
        if not admin_sec or not verify_password(password, admin_sec.confirmation_password_hash):
            self._log_audit(operator_id, "verify_confirmation_password_failed", operator_id, ip, ua, result="failed")
            raise BusinessException(message="Invalid confirmation password", code=ErrorCode.PASSWORD_ERROR.value)

    def _log_audit(self, operator_id: int, action: str, target_id: int, ip: str | None, ua: str | None, result: str = "success"):
        self.db.add(AuditLog(
            operator_user_id=operator_id,
            action=action,
            target_type="user",
            target_id=target_id,
            result=result,
            ip_address=ip,
            user_agent=ua
        ))
