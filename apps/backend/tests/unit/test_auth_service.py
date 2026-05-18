import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.core.exceptions import BusinessException
from app.modules.auth.service import AuthService
from app.modules.auth.schemas.auth import LoginRequest
from app.modules.user.models import User


@pytest.fixture
def mock_db():
    db = MagicMock()
    db.flush = AsyncMock()
    db.commit = AsyncMock()
    db.execute = AsyncMock()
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
    mock_user = MagicMock(spec=User)
    mock_user.password_hash = "hashed_password"
    mock_user.status = "active"
    mock_user.account_type = "student"
    auth_service.user_repo.get_user_by_username.return_value = mock_user

    with patch("app.modules.auth.service.verify_password", return_value=True), \
         patch("app.modules.auth.service.create_access_token", return_value="fake_token"):
        req = LoginRequest(username="testuser", password="password")
        response = await auth_service.login(req, client_type="mobile")

        assert response.access_token == "fake_token"
        assert response.token_type == "bearer"


@pytest.mark.asyncio
async def test_login_invalid_password(auth_service):
    """密码错误时应抛出 BusinessException，并写入失败登录日志。"""
    mock_user = MagicMock(spec=User)
    mock_user.password_hash = "hashed_password"
    mock_user.status = "active"
    mock_user.username = "testuser"
    auth_service.user_repo.get_user_by_username.return_value = mock_user

    with patch("app.modules.auth.service.verify_password", return_value=False):
        req = LoginRequest(username="testuser", password="wrong_password")
        with pytest.raises(BusinessException) as exc:
            await auth_service.login(req, client_type="mobile")
        assert exc.value.status_code == 401

        # 验证写入了失败登录日志
        auth_service.db.add.assert_called()
        added_obj = auth_service.db.add.call_args[0][0]
        assert added_obj.__class__.__name__ == "LoginLog"
        assert added_obj.result == "failed"


@pytest.mark.asyncio
async def test_refresh_token_success(auth_service):
    """refresh token 成功时应返回新 token 对，并撤销旧 token。"""
    mock_token = MagicMock()
    mock_token.user_id = 1
    mock_token.client_type = "mobile"

    mock_user = MagicMock(spec=User)
    mock_user.status = "active"

    # 新的 refresh_token 实现通过 sha256 直接查库（scalar_one_or_none）
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = mock_token
    auth_service.db.execute.return_value = mock_result

    auth_service.user_repo.get_user_by_id.return_value = mock_user

    with patch("app.modules.auth.service.create_access_token", return_value="new_access"), \
         patch("app.modules.auth.service.hash_token", return_value="sha256_hash"):
        response = await auth_service.refresh_token("valid_refresh_token", "mobile")
        assert response.access_token == "new_access"
        assert response.refresh_token is not None
        # 旧 token 应被撤销
        assert mock_token.revoked_at is not None


@pytest.mark.asyncio
async def test_logout_success(auth_service):
    """登出时应撤销 refresh token 并提交。"""
    mock_token = MagicMock()
    mock_token.user_id = 1
    mock_token.client_type = "mobile"
    mock_token.revoked_at = None

    # logout 通过 auth_repo.get_refresh_token_by_hash 查询
    auth_service.auth_repo.get_refresh_token_by_hash = AsyncMock(return_value=mock_token)

    with patch("app.modules.auth.service.hash_token", return_value="sha256_hash"):
        await auth_service.logout("valid_refresh_token", "mobile", user_id=1)

    assert mock_token.revoked_at is not None
    auth_service.db.commit.assert_called()
