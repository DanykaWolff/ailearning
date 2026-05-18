"""
管理员资料管理集成测试

测试管理员对自己资料的管理：
- 获取当前管理员资料
- 更新当前管理员资料
- 创建其他管理员
- 重置管理员密码
- 重置管理员确认密码
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, MagicMock, patch

from app.main import app
from app.modules.user.models import User, AdminSecuritySetting


@pytest.fixture
def client():
    """创建测试客户端"""
    return TestClient(app)


@pytest.fixture
def mock_admin_token():
    """模拟管理员 Token"""
    with patch("app.core.dependencies.decode_access_token") as mock_decode:
        mock_decode.return_value = {
            "sub": 1,
            "type": "admin",
            "jti": "test-jti"
        }
        yield mock_decode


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
        
        async def async_generator():
            yield mock_redis_client
        
        mock_get_redis.return_value = async_generator()
        yield mock_redis_client


@pytest.fixture
def mock_current_admin():
    """模拟当前登录的管理员"""
    mock_admin = MagicMock(spec=User)
    mock_admin.id = 1
    mock_admin.username = "admin"
    mock_admin.account_type = "admin"
    mock_admin.status = "active"
    mock_admin.must_change_password = False
    mock_admin.nickname = "管理员"
    mock_admin.avatar_file_id = None
    
    with patch("app.core.dependencies.get_current_active_admin") as mock_get_admin:
        async def async_get_admin(*args, **kwargs):
            return mock_admin
        
        mock_get_admin.return_value = async_get_admin
        yield mock_admin


class TestAdminMe:
    """测试获取当前管理员资料"""
    
    def test_get_admin_me_success(
        self,
        client,
        mock_admin_token,
        mock_db_session,
        mock_redis,
        mock_current_admin
    ):
        """测试获取当前管理员资料成功"""
        with patch("app.modules.user.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            mock_repo.get_user_by_id = AsyncMock(return_value=mock_current_admin)
            
            response = client.get(
                "/api/v1/admin/users/me",
                headers={"Authorization": "Bearer fake-token"}
            )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        assert body["data"]["username"] == "admin"
    
    def test_update_admin_me_success(
        self,
        client,
        mock_admin_token,
        mock_db_session,
        mock_redis,
        mock_current_admin
    ):
        """测试更新当前管理员资料成功"""
        with patch("app.modules.user.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            mock_repo.get_user_by_id = AsyncMock(return_value=mock_current_admin)
            mock_repo.update_user = AsyncMock()
            
            response = client.patch(
                "/api/v1/admin/users/me",
                headers={"Authorization": "Bearer fake-token"},
                json={
                    "nickname": "新昵称",
                    "avatar_file_id": 123
                }
            )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        assert mock_current_admin.nickname == "新昵称"
        assert mock_current_admin.avatar_file_id == 123


class TestCreateAdmin:
    """测试创建管理员"""
    
    def test_create_admin_success(
        self,
        client,
        mock_admin_token,
        mock_db_session,
        mock_redis,
        mock_current_admin
    ):
        """测试创建管理员成功"""
        with patch("app.modules.user.service.AdminSecurityRepository") as MockSecRepo:
            mock_sec_repo = MockSecRepo.return_value
            
            mock_sec = MagicMock(spec=AdminSecuritySetting)
            mock_sec.user_id = 1
            mock_sec.confirmation_password_hash = "$2b$12$test_hash"
            
            mock_sec_repo.get_by_user_id = AsyncMock(return_value=mock_sec)
            mock_sec_repo.create = AsyncMock()
            
            with patch("app.modules.user.service.UserRepository") as MockUserRepo:
                mock_repo = MockUserRepo.return_value
                mock_repo.get_user_by_username = AsyncMock(return_value=None)
                mock_repo.get_user_by_phone = AsyncMock(return_value=None)
                
                mock_new_admin = MagicMock(spec=User)
                mock_new_admin.id = 2
                mock_new_admin.username = "admin2"
                
                mock_repo.create_user = AsyncMock(return_value=mock_new_admin)
                
                with patch("app.core.security.verify_password") as mock_verify:
                    mock_verify.return_value = True
                    
                    with patch("app.core.security.hash_password") as mock_hash:
                        mock_hash.return_value = "$2b$12$new_hash"
                        
                        response = client.post(
                            "/api/v1/admin/users/admins",
                            headers={"Authorization": "Bearer fake-token"},
                            json={
                                "username": "admin2",
                                "phone": "13800138002",
                                "password": "admin_password",
                                "init_confirmation_password": "confirm_password",
                                "confirmation_password": "current_admin_confirm_pwd"
                            }
                        )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        assert body["data"]["username"] == "admin2"
        assert "password" in body["data"]
        assert "confirmation_password" in body["data"]
    
    def test_create_admin_wrong_confirmation_password(
        self,
        client,
        mock_admin_token,
        mock_db_session,
        mock_redis,
        mock_current_admin
    ):
        """测试创建管理员确认密码错误"""
        with patch("app.modules.user.service.AdminSecurityRepository") as MockSecRepo:
            mock_sec_repo = MockSecRepo.return_value
            
            mock_sec = MagicMock(spec=AdminSecuritySetting)
            mock_sec.user_id = 1
            mock_sec.confirmation_password_hash = "$2b$12$test_hash"
            
            mock_sec_repo.get_by_user_id = AsyncMock(return_value=mock_sec)
            
            with patch("app.core.security.verify_password") as mock_verify:
                mock_verify.return_value = False
                
                response = client.post(
                    "/api/v1/admin/users/admins",
                    headers={"Authorization": "Bearer fake-token"},
                    json={
                        "username": "admin2",
                        "confirmation_password": "wrong_password"
                    }
                )
        
        assert response.status_code == 400
        body = response.json()
        assert body["code"] != 0


class TestResetAdminPassword:
    """测试重置管理员密码"""
    
    def test_reset_admin_password_success(
        self,
        client,
        mock_admin_token,
        mock_db_session,
        mock_redis,
        mock_current_admin
    ):
        """测试重置管理员密码成功"""
        with patch("app.modules.user.service.AdminSecurityRepository") as MockSecRepo:
            mock_sec_repo = MockSecRepo.return_value
            
            mock_sec = MagicMock(spec=AdminSecuritySetting)
            mock_sec.user_id = 1
            mock_sec.confirmation_password_hash = "$2b$12$test_hash"
            
            mock_sec_repo.get_by_user_id = AsyncMock(return_value=mock_sec)
            
            with patch("app.modules.user.service.UserRepository") as MockUserRepo:
                mock_repo = MockUserRepo.return_value
                
                mock_target_admin = MagicMock(spec=User)
                mock_target_admin.id = 2
                mock_target_admin.account_type = "admin"
                
                mock_repo.get_user_by_id = AsyncMock(return_value=mock_target_admin)
                mock_repo.update_user = AsyncMock()
                
                with patch("app.core.security.verify_password") as mock_verify:
                    mock_verify.return_value = True
                    
                    with patch("app.core.security.hash_password") as mock_hash:
                        mock_hash.return_value = "$2b$12$new_hash"
                        
                        response = client.post(
                            "/api/v1/admin/users/admins/2/reset-password",
                            headers={"Authorization": "Bearer fake-token"},
                            json={
                                "new_password": "new_admin_password",
                                "confirmation_password": "current_admin_confirm_pwd"
                            }
                        )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0


class TestResetAdminConfirmationPassword:
    """测试重置管理员确认密码"""
    
    def test_reset_admin_confirmation_password_success(
        self,
        client,
        mock_admin_token,
        mock_db_session,
        mock_redis,
        mock_current_admin
    ):
        """测试重置管理员确认密码成功"""
        with patch("app.modules.user.service.AdminSecurityRepository") as MockSecRepo:
            mock_sec_repo = MockSecRepo.return_value
            
            # 当前管理员的确认密码
            mock_current_sec = MagicMock(spec=AdminSecuritySetting)
            mock_current_sec.user_id = 1
            mock_current_sec.confirmation_password_hash = "$2b$12$current_hash"
            
            # 目标管理员的确认密码
            mock_target_sec = MagicMock(spec=AdminSecuritySetting)
            mock_target_sec.user_id = 2
            mock_target_sec.confirmation_password_hash = "$2b$12$old_hash"
            
            # 模拟两次调用返回不同的结果
            call_count = 0
            async def get_by_user_id_side_effect(user_id):
                nonlocal call_count
                call_count += 1
                if call_count == 1:
                    return mock_current_sec
                else:
                    return mock_target_sec
            
            mock_sec_repo.get_by_user_id = AsyncMock(side_effect=get_by_user_id_side_effect)
            mock_sec_repo.create = AsyncMock()
            
            with patch("app.core.security.verify_password") as mock_verify:
                mock_verify.return_value = True
                
                with patch("app.core.security.hash_password") as mock_hash:
                    mock_hash.return_value = "$2b$12$new_hash"
                    
                    response = client.post(
                        "/api/v1/admin/users/admins/2/reset-confirmation-password",
                        headers={"Authorization": "Bearer fake-token"},
                        json={
                            "new_password": "new_confirm_password",
                            "confirmation_password": "current_admin_confirm_pwd"
                        }
                    )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
