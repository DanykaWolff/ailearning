"""
管理员管理功能集成测试

测试完整的 HTTP 请求-响应流程，包括：
- 路由层
- Service 层
- Repository 层
- 数据库交互（使用 Mock）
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
    
    with patch("app.core.dependencies.get_current_active_admin") as mock_get_admin:
        async def async_get_admin(*args, **kwargs):
            return mock_admin
        
        mock_get_admin.return_value = async_get_admin
        yield mock_admin


class TestAdminListAPI:
    """测试管理员列表 API"""
    
    def test_get_admins_list_success(
        self, 
        client, 
        mock_admin_token, 
        mock_db_session, 
        mock_redis,
        mock_current_admin
    ):
        """测试获取管理员列表成功"""
        # Mock UserRepository
        with patch("app.modules.user.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            mock_repo.get_user_count_by_type = AsyncMock(return_value=2)
            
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
            
            mock_repo.get_users_by_type = AsyncMock(return_value=[mock_admin1, mock_admin2])
            
            # Mock FileRepository
            with patch("app.modules.user.service.FileRepository") as MockFileRepo:
                mock_file_repo = MockFileRepo.return_value
                mock_file_repo.get_files_by_ids = AsyncMock(return_value=[])
                
                response = client.get(
                    "/api/v1/admin/users/admins?skip=0&limit=10",
                    headers={"Authorization": "Bearer fake-token"}
                )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        assert body["msg"] == "success"
        assert body["data"]["total"] == 2
        assert len(body["data"]["items"]) == 2
        assert body["data"]["items"][0]["username"] == "admin1"
        assert body["data"]["items"][1]["username"] == "admin2"
    
    def test_get_admins_list_unauthorized(self, client):
        """测试未登录访问管理员列表"""
        response = client.get("/api/v1/admin/users/admins")
        
        assert response.status_code == 401


class TestAdminDetailAPI:
    """测试管理员详情 API"""
    
    def test_get_admin_detail_success(
        self,
        client,
        mock_admin_token,
        mock_db_session,
        mock_redis,
        mock_current_admin
    ):
        """测试获取管理员详情成功"""
        with patch("app.modules.user.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            
            mock_admin = MagicMock(spec=User)
            mock_admin.id = 2
            mock_admin.username = "admin2"
            mock_admin.phone = "13800138002"
            mock_admin.nickname = "管理员2"
            mock_admin.avatar_file_id = None
            mock_admin.avatar_url = "http://example.com/avatar.jpg"
            mock_admin.account_type = "admin"
            mock_admin.status = "active"
            mock_admin.must_change_password = False
            mock_admin.created_at = MagicMock()
            mock_admin.created_at.isoformat.return_value = "2026-05-18T10:00:00"
            mock_admin.last_login_at = None
            
            mock_repo.get_user_by_id = AsyncMock(return_value=mock_admin)
            
            response = client.get(
                "/api/v1/admin/users/admins/2",
                headers={"Authorization": "Bearer fake-token"}
            )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        assert body["data"]["id"] == 2
        assert body["data"]["username"] == "admin2"
        assert body["data"]["phone"] == "13800138002"
    
    def test_get_admin_detail_not_found(
        self,
        client,
        mock_admin_token,
        mock_db_session,
        mock_redis,
        mock_current_admin
    ):
        """测试获取不存在的管理员"""
        with patch("app.modules.user.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            mock_repo.get_user_by_id = AsyncMock(return_value=None)
            
            response = client.get(
                "/api/v1/admin/users/admins/999",
                headers={"Authorization": "Bearer fake-token"}
            )
        
        assert response.status_code == 404
        body = response.json()
        assert body["code"] != 0


class TestAdminUpdateAPI:
    """测试管理员更新 API"""
    
    def test_update_admin_success(
        self,
        client,
        mock_admin_token,
        mock_db_session,
        mock_redis,
        mock_current_admin
    ):
        """测试更新管理员资料成功"""
        with patch("app.modules.user.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            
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
            
            mock_repo.get_user_by_id = AsyncMock(return_value=mock_admin)
            mock_repo.get_user_by_phone = AsyncMock(return_value=None)
            mock_repo.update_user = AsyncMock(return_value=mock_admin)
            
            with patch("app.modules.user.service.FileRepository") as MockFileRepo:
                mock_file_repo = MockFileRepo.return_value
                mock_file_repo.get_file_by_id = AsyncMock(return_value=None)
                
                response = client.patch(
                    "/api/v1/admin/users/admins/2",
                    headers={"Authorization": "Bearer fake-token"},
                    json={
                        "nickname": "新昵称",
                        "phone": "13900139000"
                    }
                )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        assert mock_admin.nickname == "新昵称"
        assert mock_admin.phone == "13900139000"


class TestAdminStatusAPI:
    """测试管理员状态管理 API"""
    
    def test_disable_admin_success(
        self,
        client,
        mock_admin_token,
        mock_db_session,
        mock_redis,
        mock_current_admin
    ):
        """测试禁用管理员成功"""
        with patch("app.modules.user.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            
            mock_admin = MagicMock(spec=User)
            mock_admin.id = 2
            mock_admin.account_type = "admin"
            mock_admin.status = "active"
            
            mock_repo.get_user_by_id = AsyncMock(return_value=mock_admin)
            mock_repo.update_user = AsyncMock(return_value=mock_admin)
            
            response = client.post(
                "/api/v1/admin/users/admins/2/disable",
                headers={"Authorization": "Bearer fake-token"}
            )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        assert mock_admin.status == "disabled"
    
    def test_disable_self_forbidden(
        self,
        client,
        mock_admin_token,
        mock_db_session,
        mock_redis,
        mock_current_admin
    ):
        """测试禁用自己被拒绝"""
        with patch("app.modules.user.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            mock_repo.get_user_by_id = AsyncMock(return_value=mock_current_admin)
            
            response = client.post(
                "/api/v1/admin/users/admins/1/disable",
                headers={"Authorization": "Bearer fake-token"}
            )
        
        assert response.status_code == 403
        body = response.json()
        assert body["code"] != 0
    
    def test_enable_admin_success(
        self,
        client,
        mock_admin_token,
        mock_db_session,
        mock_redis,
        mock_current_admin
    ):
        """测试启用管理员成功"""
        with patch("app.modules.user.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            
            mock_admin = MagicMock(spec=User)
            mock_admin.id = 2
            mock_admin.account_type = "admin"
            mock_admin.status = "disabled"
            
            mock_repo.get_user_by_id = AsyncMock(return_value=mock_admin)
            mock_repo.update_user = AsyncMock(return_value=mock_admin)
            
            response = client.post(
                "/api/v1/admin/users/admins/2/enable",
                headers={"Authorization": "Bearer fake-token"}
            )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        assert mock_admin.status == "active"


class TestAdminDeleteAPI:
    """测试管理员删除 API"""
    
    def test_delete_admin_success(
        self,
        client,
        mock_admin_token,
        mock_db_session,
        mock_redis,
        mock_current_admin
    ):
        """测试删除管理员成功"""
        with patch("app.modules.user.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            
            mock_admin = MagicMock(spec=User)
            mock_admin.id = 2
            mock_admin.account_type = "admin"
            mock_admin.deleted_at = None
            
            mock_repo.get_user_by_id = AsyncMock(return_value=mock_admin)
            mock_repo.update_user = AsyncMock(return_value=mock_admin)
            
            response = client.delete(
                "/api/v1/admin/users/admins/2",
                headers={"Authorization": "Bearer fake-token"}
            )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        assert mock_admin.deleted_at is not None
    
    def test_delete_self_forbidden(
        self,
        client,
        mock_admin_token,
        mock_db_session,
        mock_redis,
        mock_current_admin
    ):
        """测试删除自己被拒绝"""
        with patch("app.modules.user.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            mock_repo.get_user_by_id = AsyncMock(return_value=mock_current_admin)
            
            response = client.delete(
                "/api/v1/admin/users/admins/1",
                headers={"Authorization": "Bearer fake-token"}
            )
        
        assert response.status_code == 403
        body = response.json()
        assert body["code"] != 0


class TestAdminAPIResponseFormat:
    """测试 API 响应格式"""
    
    def test_response_has_standard_format(
        self,
        client,
        mock_admin_token,
        mock_db_session,
        mock_redis,
        mock_current_admin
    ):
        """测试响应格式符合标准"""
        with patch("app.modules.user.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            mock_repo.get_user_count_by_type = AsyncMock(return_value=0)
            mock_repo.get_users_by_type = AsyncMock(return_value=[])
            
            with patch("app.modules.user.service.FileRepository") as MockFileRepo:
                mock_file_repo = MockFileRepo.return_value
                mock_file_repo.get_files_by_ids = AsyncMock(return_value=[])
                
                response = client.get(
                    "/api/v1/admin/users/admins",
                    headers={"Authorization": "Bearer fake-token"}
                )
        
        assert response.status_code == 200
        body = response.json()
        
        # 验证标准响应格式
        assert "code" in body
        assert "msg" in body
        assert "data" in body
        assert "trace_id" in body
        
        assert body["code"] == 0
        assert body["msg"] == "success"
        assert isinstance(body["data"], dict)
        assert "total" in body["data"]
        assert "items" in body["data"]
