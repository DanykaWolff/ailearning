"""
Mobile 认证功能集成测试

测试 Mobile 端的认证流程：
- 学生登录/登出
- Token 刷新
- 首次修改密码
- 修改登录密码
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, MagicMock, patch

from app.main import app
from app.modules.user.models import User


@pytest.fixture
def client():
    """创建测试客户端"""
    return TestClient(app)


@pytest.fixture
def mock_db_session():
    """模拟数据库会话"""
    with patch("app.core.dependencies.get_db") as mock_get_db:
        mock_db = MagicMock()
        mock_db.flush = AsyncMock()
        mock_db.commit = AsyncMock()
        mock_db.add = MagicMock()
        
        async def async_generator():
            yield mock_db
        
        mock_get_db.return_value = async_generator()
        yield mock_db


@pytest.fixture
def mock_redis():
    """模拟 Redis"""
    with patch("app.core.dependencies.get_redis") as mock_get_redis:
        mock_redis_client = AsyncMock()
        mock_redis_client.get = AsyncMock(return_value=None)
        mock_redis_client.setex = AsyncMock()
        mock_redis_client.delete = AsyncMock()
        
        async def async_generator():
            yield mock_redis_client
        
        mock_get_redis.return_value = async_generator()
        yield mock_redis_client


class TestMobileLogin:
    """测试学生登录"""
    
    def test_student_login_success(self, client, mock_db_session, mock_redis):
        """测试学生登录成功"""
        with patch("app.modules.auth.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            
            # Mock 学生用户
            mock_student = MagicMock(spec=User)
            mock_student.id = 1
            mock_student.username = "student001"
            mock_student.account_type = "student"
            mock_student.status = "active"
            mock_student.must_change_password = False
            mock_student.password_hash = "$2b$12$test_hash"
            
            mock_repo.get_user_by_username = AsyncMock(return_value=mock_student)
            
            with patch("app.modules.auth.service.RefreshTokenRepository") as MockTokenRepo:
                mock_token_repo = MockTokenRepo.return_value
                mock_token_repo.create_refresh_token = AsyncMock()
                
                with patch("app.core.security.verify_password") as mock_verify:
                    mock_verify.return_value = True
                    
                    with patch("app.core.security.create_access_token") as mock_create_token:
                        mock_create_token.return_value = "fake_access_token"
                        
                        response = client.post(
                            "/api/v1/mobile/auth/login",
                            json={
                                "username": "student001",
                                "password": "password123"
                            }
                        )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        assert "access_token" in body["data"]
        assert "refresh_token" in body["data"]
        assert body["data"]["user"]["username"] == "student001"
    
    def test_admin_cannot_login_mobile(self, client, mock_db_session, mock_redis):
        """测试管理员不能登录移动端"""
        with patch("app.modules.auth.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            
            mock_admin = MagicMock(spec=User)
            mock_admin.id = 1
            mock_admin.username = "admin"
            mock_admin.account_type = "admin"
            mock_admin.status = "active"
            
            mock_repo.get_user_by_username = AsyncMock(return_value=mock_admin)
            
            response = client.post(
                "/api/v1/mobile/auth/login",
                json={
                    "username": "admin",
                    "password": "password123"
                }
            )
        
        assert response.status_code == 403
        body = response.json()
        assert body["code"] != 0
    
    def test_disabled_student_cannot_login(self, client, mock_db_session, mock_redis):
        """测试禁用的学生不能登录"""
        with patch("app.modules.auth.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            
            mock_student = MagicMock(spec=User)
            mock_student.id = 1
            mock_student.username = "student001"
            mock_student.account_type = "student"
            mock_student.status = "disabled"
            
            mock_repo.get_user_by_username = AsyncMock(return_value=mock_student)
            
            response = client.post(
                "/api/v1/mobile/auth/login",
                json={
                    "username": "student001",
                    "password": "password123"
                }
            )
        
        assert response.status_code == 403
        body = response.json()
        assert body["code"] != 0


class TestMobileRefreshToken:
    """测试 Token 刷新"""
    
    def test_refresh_token_success(self, client, mock_db_session, mock_redis):
        """测试刷新 Token 成功"""
        with patch("app.modules.auth.service.RefreshTokenRepository") as MockTokenRepo:
            mock_token_repo = MockTokenRepo.return_value
            
            # Mock refresh token 记录
            mock_token = MagicMock()
            mock_token.user_id = 1
            mock_token.client_type = "mobile"
            mock_token.revoked_at = None
            
            mock_token_repo.get_valid_refresh_token = AsyncMock(return_value=mock_token)
            mock_token_repo.revoke_refresh_token = AsyncMock()
            mock_token_repo.create_refresh_token = AsyncMock()
            
            with patch("app.modules.auth.service.UserRepository") as MockUserRepo:
                mock_user_repo = MockUserRepo.return_value
                
                mock_student = MagicMock(spec=User)
                mock_student.id = 1
                mock_student.username = "student001"
                mock_student.account_type = "student"
                mock_student.status = "active"
                
                mock_user_repo.get_user_by_id = AsyncMock(return_value=mock_student)
                
                with patch("app.core.security.create_access_token") as mock_create_token:
                    mock_create_token.return_value = "new_access_token"
                    
                    response = client.post(
                        "/api/v1/mobile/auth/refresh",
                        json={"refresh_token": "old_refresh_token"}
                    )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        assert "access_token" in body["data"]
        assert "refresh_token" in body["data"]


class TestMobileLogout:
    """测试学生登出"""
    
    def test_logout_success(self, client, mock_db_session, mock_redis):
        """测试登出成功"""
        with patch("app.core.dependencies.decode_access_token") as mock_decode:
            mock_decode.return_value = {
                "sub": 1,
                "type": "mobile",
                "jti": "test-jti"
            }
            
            with patch("app.modules.auth.service.RefreshTokenRepository") as MockTokenRepo:
                mock_token_repo = MockTokenRepo.return_value
                
                mock_token = MagicMock()
                mock_token.user_id = 1
                mock_token.client_type = "mobile"
                mock_token.revoked_at = None
                
                mock_token_repo.get_valid_refresh_token = AsyncMock(return_value=mock_token)
                mock_token_repo.revoke_refresh_token = AsyncMock()
                
                with patch("app.modules.auth.service.UserRepository") as MockUserRepo:
                    mock_user_repo = MockUserRepo.return_value
                    
                    mock_student = MagicMock(spec=User)
                    mock_student.id = 1
                    mock_student.username = "student001"
                    mock_student.account_type = "student"
                    mock_student.status = "active"
                    mock_student.must_change_password = False
                    
                    mock_user_repo.get_user_by_id = AsyncMock(return_value=mock_student)
                    
                    response = client.post(
                        "/api/v1/mobile/auth/logout",
                        headers={"Authorization": "Bearer fake_token"},
                        json={"refresh_token": "refresh_token"}
                    )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0


class TestChangeInitialPassword:
    """测试首次修改密码"""
    
    def test_change_initial_password_success(self, client, mock_db_session, mock_redis):
        """测试首次修改密码成功"""
        with patch("app.core.dependencies.decode_access_token") as mock_decode:
            mock_decode.return_value = {
                "sub": 1,
                "type": "mobile",
                "jti": "test-jti"
            }
            
            with patch("app.modules.auth.service.UserRepository") as MockUserRepo:
                mock_user_repo = MockUserRepo.return_value
                
                mock_student = MagicMock(spec=User)
                mock_student.id = 1
                mock_student.username = "student001"
                mock_student.account_type = "student"
                mock_student.status = "active"
                mock_student.must_change_password = True
                mock_student.password_hash = "$2b$12$old_hash"
                
                mock_user_repo.get_user_by_id = AsyncMock(return_value=mock_student)
                mock_user_repo.update_user = AsyncMock()
                
                with patch("app.core.security.verify_password") as mock_verify:
                    mock_verify.return_value = True
                    
                    with patch("app.core.security.hash_password") as mock_hash:
                        mock_hash.return_value = "$2b$12$new_hash"
                        
                        response = client.post(
                            "/api/v1/mobile/auth/change-initial-password",
                            headers={"Authorization": "Bearer fake_token"},
                            json={
                                "old_password": "123456",
                                "new_password": "new_password123"
                            }
                        )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        assert mock_student.must_change_password == False
    
    def test_change_initial_password_wrong_old_password(self, client, mock_db_session, mock_redis):
        """测试首次修改密码旧密码错误"""
        with patch("app.core.dependencies.decode_access_token") as mock_decode:
            mock_decode.return_value = {
                "sub": 1,
                "type": "mobile",
                "jti": "test-jti"
            }
            
            with patch("app.modules.auth.service.UserRepository") as MockUserRepo:
                mock_user_repo = MockUserRepo.return_value
                
                mock_student = MagicMock(spec=User)
                mock_student.id = 1
                mock_student.username = "student001"
                mock_student.account_type = "student"
                mock_student.status = "active"
                mock_student.must_change_password = True
                mock_student.password_hash = "$2b$12$old_hash"
                
                mock_user_repo.get_user_by_id = AsyncMock(return_value=mock_student)
                
                with patch("app.core.security.verify_password") as mock_verify:
                    mock_verify.return_value = False
                    
                    response = client.post(
                        "/api/v1/mobile/auth/change-initial-password",
                        headers={"Authorization": "Bearer fake_token"},
                        json={
                            "old_password": "wrong_password",
                            "new_password": "new_password123"
                        }
                    )
        
        assert response.status_code == 400
        body = response.json()
        assert body["code"] != 0


class TestChangePassword:
    """测试修改登录密码"""
    
    def test_change_password_success(self, client, mock_db_session, mock_redis):
        """测试修改登录密码成功"""
        with patch("app.core.dependencies.decode_access_token") as mock_decode:
            mock_decode.return_value = {
                "sub": 1,
                "type": "mobile",
                "jti": "test-jti"
            }
            
            with patch("app.modules.auth.service.UserRepository") as MockUserRepo:
                mock_user_repo = MockUserRepo.return_value
                
                mock_student = MagicMock(spec=User)
                mock_student.id = 1
                mock_student.username = "student001"
                mock_student.account_type = "student"
                mock_student.status = "active"
                mock_student.must_change_password = False
                mock_student.password_hash = "$2b$12$old_hash"
                
                mock_user_repo.get_user_by_id = AsyncMock(return_value=mock_student)
                mock_user_repo.update_user = AsyncMock()
                
                with patch("app.core.security.verify_password") as mock_verify:
                    mock_verify.return_value = True
                    
                    with patch("app.core.security.hash_password") as mock_hash:
                        mock_hash.return_value = "$2b$12$new_hash"
                        
                        response = client.post(
                            "/api/v1/mobile/auth/change-password",
                            headers={"Authorization": "Bearer fake_token"},
                            json={
                                "old_password": "old_password123",
                                "new_password": "new_password123"
                            }
                        )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
