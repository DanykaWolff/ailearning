import pytest
from unittest.mock import AsyncMock, MagicMock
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
            "grade": "一年级"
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
    user_service.user_repo.get_user_by_username.return_value = None
    
    req = AdminCreateRequest(
        username="newadmin",
        password="securepass",
        confirmation_password="oldadminconfirmpass"
    )
    
    user_service.user_repo.create_user.side_effect = lambda x: x
    user = await user_service.create_admin(req, creator_id=1)
    
    assert user.username == "newadmin"
    assert user.account_type == "admin"
    
    user_service.user_repo.create_user.assert_called()
    user_service.admin_sec_repo.create.assert_called()

@pytest.mark.asyncio
async def test_set_student_status(user_service):
    mock_user = MagicMock(spec=User)
    mock_user.id = 10
    mock_user.account_type = "student"
    mock_user.status = "active"
    
    user_service.user_repo.get_user_by_id.return_value = mock_user
    
    await user_service.set_student_status(user_id=10, status="disabled", operator_id=1)
    
    assert mock_user.status == "disabled"
    user_service.user_repo.update_user.assert_called_with(mock_user)
    
    # Check AuditLog
    add_calls = [call[0][0] for call in user_service.db.add.call_args_list]
    audit = next((obj for obj in add_calls if isinstance(obj, AuditLog)), None)
    assert audit is not None
    assert audit.action == "set_student_status_disabled"
