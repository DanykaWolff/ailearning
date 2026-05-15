import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import HTTPException
from app.modules.auth.service import AuthService
from app.modules.auth.schemas.auth import LoginRequest, ChangePasswordRequest
from app.modules.user.models import User

@pytest.fixture
def mock_db():
    db = MagicMock() # Use MagicMock for sync methods like .add()
    db.flush = AsyncMock()
    db.commit = AsyncMock()
    return db

@pytest.fixture
def mock_redis():
    return AsyncMock()

@pytest.fixture
def auth_service(mock_db, mock_redis):
    service = AuthService(mock_db, mock_redis)
    service.user_repo = AsyncMock()
    service.auth_repo = AsyncMock()
    service.admin_sec_repo = AsyncMock()
    return service

@pytest.mark.asyncio
async def test_login_success(auth_service):
    # Setup
    mock_user = MagicMock(spec=User)
    mock_user.password_hash = "hashed_password"
    mock_user.status = "active" # Set status to active
    mock_user.account_type = "student" # Set account type to student
    auth_service.user_repo.get_user_by_username.return_value = mock_user
    
    with patch("app.modules.auth.service.verify_password", return_value=True), \
         patch("app.modules.auth.service.create_access_token", return_value="fake_token"):
        
        req = LoginRequest(username="testuser", password="password")
        response = await auth_service.login(req, client_type="mobile")
        
        assert response.access_token == "fake_token"
        assert response.token_type == "bearer"

@pytest.mark.asyncio
async def test_login_invalid_password(auth_service):
    # Setup
    mock_user = MagicMock(spec=User)
    mock_user.password_hash = "hashed_password"
    mock_user.status = "active" # Set status to active
    auth_service.user_repo.get_user_by_username.return_value = mock_user
    
    with patch("app.modules.auth.service.verify_password", return_value=False):
        req = LoginRequest(username="testuser", password="wrong_password")
        with pytest.raises(HTTPException) as exc:
            await auth_service.login(req, client_type="mobile")
        assert exc.value.status_code == 400 # Code uses 400 for invalid login
