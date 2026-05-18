import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import HTTPException
from app.modules.user.service import UserService
from app.modules.user.models import User, StudentProfile
from app.modules.system.models import AuditLog
from app.modules.user.schemas.admin_user import (
    StudentCreateRequest, AdminCreateRequest
)

@pytest.fixture
def mock_db():
    db = MagicMock()
    db.flush = AsyncMock()
    db.commit = AsyncMock()
    db.refresh = AsyncMock()
    return db

@pytest.fixture
def mock_redis():
    return AsyncMock()

@pytest.fixture
def user_service(mock_db, mock_redis):
    service = UserService(mock_db, mock_redis)
    service.user_repo = AsyncMock()
    service.profile_repo = AsyncMock()
    service.admin_sec_repo = AsyncMock()
    return service

@pytest.mark.asyncio
async def test_create_student_success(user_service):
    user_service.user_repo.get_user_by_username.return_value = None
    
    req = StudentCreateRequest(
        username="newstu",
        profile={
            "real_name": "New Student",
            "grade": 1
        }
    )
    
    user_service.user_repo.create_user.side_effect = lambda x: x
    
    user = await user_service.create_student(req, creator_id=1)
    
    assert user.username == "newstu"
    assert user.account_type == "student"
    assert user.must_change_password is True
    
    # Check that repo methods were called
    user_service.user_repo.create_user.assert_called()
    user_service.profile_repo.create_profile.assert_called()

@pytest.mark.asyncio
async def test_create_admin_success(user_service):
    """创建管理员时，service 层会校验 creator 的确认密码。"""
    user_service.user_repo.get_user_by_username.return_value = None
    
    req = AdminCreateRequest(
        username="newadmin",
        password="securepass",
        confirmation_password="creator_confirm_pwd"
    )
    
    # mock creator 的 admin_security_settings
    mock_admin_sec = MagicMock()
    mock_admin_sec.confirmation_password_hash = "hashed_creator_confirm_pwd"
    user_service.admin_sec_repo.get_by_user_id = AsyncMock(return_value=mock_admin_sec)
    
    user_service.user_repo.create_user.side_effect = lambda x: x
    user_service.admin_sec_repo.create = AsyncMock(side_effect=lambda x: x)
    
    with patch("app.modules.user.service.verify_password", return_value=True):
        user, raw_pwd, raw_confirm_pwd = await user_service.create_admin(req, creator_id=1)

    assert user.username == "newadmin"
    assert user.account_type == "admin"
    assert raw_pwd == "securepass"
    
    user_service.user_repo.create_user.assert_called()
    user_service.admin_sec_repo.create.assert_called()

@pytest.mark.asyncio
async def test_set_student_status(user_service):
    mock_user = MagicMock(spec=User)
    mock_user.id = 10
    mock_user.account_type = "student"
    mock_user.status = "active"
    
    user_service.user_repo.get_user_by_id.return_value = mock_user
    
    await user_service.set_student_status(user_id=10, new_status="disabled", operator_id=1)
    
    assert mock_user.status == "disabled"
    user_service.user_repo.update_user.assert_called_with(mock_user)
    
    # Check AuditLog
    add_calls = [call[0][0] for call in user_service.db.add.call_args_list]
    audit = next((obj for obj in add_calls if isinstance(obj, AuditLog)), None)
    assert audit is not None
    assert audit.action == "set_student_status_disabled"


# ==================== 管理员管理功能测试 ====================

@pytest.mark.asyncio
async def test_get_admins_list_success(user_service):
    """测试获取管理员列表"""
    # Mock 返回数据
    mock_admin1 = MagicMock(spec=User)
    mock_admin1.id = 1
    mock_admin1.username = "admin1"
    mock_admin1.phone = "13800138001"
    mock_admin1.nickname = "管理员1"
    mock_admin1.avatar_file_id = None
    mock_admin1.avatar_url = None
    mock_admin1.status = "active"
    mock_admin1.must_change_password = False
    mock_admin1.created_at = MagicMock()
    mock_admin1.created_at.isoformat.return_value = "2026-05-18T10:00:00"
    mock_admin1.last_login_at = None
    
    mock_admin2 = MagicMock(spec=User)
    mock_admin2.id = 2
    mock_admin2.username = "admin2"
    mock_admin2.phone = None
    mock_admin2.nickname = None
    mock_admin2.avatar_file_id = None
    mock_admin2.avatar_url = None
    mock_admin2.status = "active"
    mock_admin2.must_change_password = False
    mock_admin2.created_at = MagicMock()
    mock_admin2.created_at.isoformat.return_value = "2026-05-18T11:00:00"
    mock_admin2.last_login_at = None
    
    user_service.user_repo.get_user_count_by_type.return_value = 2
    user_service.user_repo.get_users_by_type.return_value = [mock_admin1, mock_admin2]
    user_service.file_repo.get_files_by_ids = AsyncMock(return_value=[])
    
    result = await user_service.get_admins(skip=0, limit=10)
    
    assert result.total == 2
    assert len(result.items) == 2
    assert result.items[0].username == "admin1"
    assert result.items[1].username == "admin2"
    
    user_service.user_repo.get_user_count_by_type.assert_called_with("admin")
    user_service.user_repo.get_users_by_type.assert_called_with("admin", 0, 10)


@pytest.mark.asyncio
async def test_get_admin_detail_success(user_service):
    """测试获取管理员详情"""
    mock_admin = MagicMock(spec=User)
    mock_admin.id = 1
    mock_admin.username = "admin1"
    mock_admin.phone = "13800138001"
    mock_admin.nickname = "管理员1"
    mock_admin.avatar_file_id = None
    mock_admin.avatar_url = "http://example.com/avatar.jpg"
    mock_admin.account_type = "admin"
    mock_admin.status = "active"
    mock_admin.must_change_password = False
    mock_admin.created_at = MagicMock()
    mock_admin.created_at.isoformat.return_value = "2026-05-18T10:00:00"
    mock_admin.last_login_at = None
    
    user_service.user_repo.get_user_by_id.return_value = mock_admin
    
    result = await user_service.get_admin(user_id=1)
    
    assert result.id == 1
    assert result.username == "admin1"
    assert result.phone == "13800138001"
    assert result.nickname == "管理员1"
    assert result.avatar_url == "http://example.com/avatar.jpg"
    assert result.status == "active"
    
    user_service.user_repo.get_user_by_id.assert_called_with(1)


@pytest.mark.asyncio
async def test_get_admin_detail_not_found(user_service):
    """测试获取不存在的管理员"""
    from app.core.exceptions import BusinessException
    
    user_service.user_repo.get_user_by_id.return_value = None
    
    with pytest.raises(BusinessException) as exc:
        await user_service.get_admin(user_id=999)
    
    assert exc.value.status_code == 404


@pytest.mark.asyncio
async def test_update_admin_success(user_service):
    """测试更新管理员资料"""
    from app.modules.user.schemas.admin_user import AdminUpdateByAdminRequest
    
    mock_admin = MagicMock(spec=User)
    mock_admin.id = 2
    mock_admin.username = "admin2"
    mock_admin.phone = "13800138001"
    mock_admin.nickname = "旧昵称"
    mock_admin.avatar_file_id = None
    mock_admin.avatar_url = None
    mock_admin.account_type = "admin"
    mock_admin.status = "active"
    mock_admin.must_change_password = False
    mock_admin.created_at = MagicMock()
    mock_admin.created_at.isoformat.return_value = "2026-05-18T10:00:00"
    mock_admin.last_login_at = None
    
    user_service.user_repo.get_user_by_id.return_value = mock_admin
    user_service.user_repo.get_user_by_phone.return_value = None
    user_service.file_repo.get_file_by_id = AsyncMock(return_value=None)
    
    req = AdminUpdateByAdminRequest(
        phone="13900139000",
        nickname="新昵称",
        avatar_file_id=123
    )
    
    result = await user_service.update_admin(
        user_id=2,
        req=req,
        operator_id=1,
        ip="127.0.0.1",
        ua="test-agent"
    )
    
    assert mock_admin.phone == "13900139000"
    assert mock_admin.nickname == "新昵称"
    assert mock_admin.avatar_file_id == 123
    
    user_service.user_repo.update_user.assert_called_with(mock_admin)
    
    # 检查审计日志
    add_calls = [call[0][0] for call in user_service.db.add.call_args_list]
    audit = next((obj for obj in add_calls if isinstance(obj, AuditLog)), None)
    assert audit is not None
    assert audit.action == "update_admin"
    assert audit.target_id == 2


@pytest.mark.asyncio
async def test_update_admin_phone_conflict(user_service):
    """测试更新管理员手机号冲突"""
    from app.modules.user.schemas.admin_user import AdminUpdateByAdminRequest
    from app.core.exceptions import BusinessException
    
    mock_admin = MagicMock(spec=User)
    mock_admin.id = 2
    mock_admin.account_type = "admin"
    
    # 模拟手机号已被其他用户使用
    mock_existing_user = MagicMock(spec=User)
    mock_existing_user.id = 3
    
    user_service.user_repo.get_user_by_id.return_value = mock_admin
    user_service.user_repo.get_user_by_phone.return_value = mock_existing_user
    
    req = AdminUpdateByAdminRequest(phone="13900139000")
    
    with pytest.raises(BusinessException) as exc:
        await user_service.update_admin(user_id=2, req=req, operator_id=1)
    
    assert "already exists" in str(exc.value.message).lower()


@pytest.mark.asyncio
async def test_set_admin_status_disable_success(user_service):
    """测试禁用管理员"""
    mock_admin = MagicMock(spec=User)
    mock_admin.id = 2
    mock_admin.account_type = "admin"
    mock_admin.status = "active"
    
    user_service.user_repo.get_user_by_id.return_value = mock_admin
    
    await user_service.set_admin_status(
        user_id=2,
        new_status="disabled",
        operator_id=1,
        ip="127.0.0.1",
        ua="test-agent"
    )
    
    assert mock_admin.status == "disabled"
    user_service.user_repo.update_user.assert_called_with(mock_admin)
    
    # 检查审计日志
    add_calls = [call[0][0] for call in user_service.db.add.call_args_list]
    audit = next((obj for obj in add_calls if isinstance(obj, AuditLog)), None)
    assert audit is not None
    assert audit.action == "set_admin_status_disabled"


@pytest.mark.asyncio
async def test_set_admin_status_self_protection(user_service):
    """测试管理员不能禁用自己"""
    from app.core.exceptions import BusinessException
    
    mock_admin = MagicMock(spec=User)
    mock_admin.id = 1
    mock_admin.account_type = "admin"
    
    user_service.user_repo.get_user_by_id.return_value = mock_admin
    
    with pytest.raises(BusinessException) as exc:
        await user_service.set_admin_status(
            user_id=1,
            new_status="disabled",
            operator_id=1  # 尝试禁用自己
        )
    
    assert exc.value.status_code == 403
    assert "cannot disable yourself" in str(exc.value.message).lower()


@pytest.mark.asyncio
async def test_delete_admin_success(user_service):
    """测试软删除管理员"""
    mock_admin = MagicMock(spec=User)
    mock_admin.id = 2
    mock_admin.account_type = "admin"
    mock_admin.deleted_at = None
    
    user_service.user_repo.get_user_by_id.return_value = mock_admin
    
    await user_service.delete_admin(
        user_id=2,
        operator_id=1,
        ip="127.0.0.1",
        ua="test-agent"
    )
    
    # 验证 deleted_at 被设置（不检查具体值，因为是 datetime.utcnow()）
    assert mock_admin.deleted_at is not None
    user_service.user_repo.update_user.assert_called_with(mock_admin)
    
    # 检查审计日志
    add_calls = [call[0][0] for call in user_service.db.add.call_args_list]
    audit = next((obj for obj in add_calls if isinstance(obj, AuditLog)), None)
    assert audit is not None
    assert audit.action == "delete_admin"


@pytest.mark.asyncio
async def test_delete_admin_self_protection(user_service):
    """测试管理员不能删除自己"""
    from app.core.exceptions import BusinessException
    
    mock_admin = MagicMock(spec=User)
    mock_admin.id = 1
    mock_admin.account_type = "admin"
    
    user_service.user_repo.get_user_by_id.return_value = mock_admin
    
    with pytest.raises(BusinessException) as exc:
        await user_service.delete_admin(
            user_id=1,
            operator_id=1  # 尝试删除自己
        )
    
    assert exc.value.status_code == 403
    assert "cannot delete yourself" in str(exc.value.message).lower()


@pytest.mark.asyncio
async def test_enable_admin_success(user_service):
    """测试启用管理员"""
    mock_admin = MagicMock(spec=User)
    mock_admin.id = 2
    mock_admin.account_type = "admin"
    mock_admin.status = "disabled"
    
    user_service.user_repo.get_user_by_id.return_value = mock_admin
    
    await user_service.set_admin_status(
        user_id=2,
        new_status="active",
        operator_id=1,
        ip="127.0.0.1",
        ua="test-agent"
    )
    
    assert mock_admin.status == "active"
    user_service.user_repo.update_user.assert_called_with(mock_admin)
    
    # 检查审计日志
    add_calls = [call[0][0] for call in user_service.db.add.call_args_list]
    audit = next((obj for obj in add_calls if isinstance(obj, AuditLog)), None)
    assert audit is not None
    assert audit.action == "set_admin_status_active"
