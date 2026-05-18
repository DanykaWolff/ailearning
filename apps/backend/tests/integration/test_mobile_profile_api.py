"""
学生资料管理集成测试

测试学生对自己资料的管理：
- 获取当前学生资料
- 更新当前学生资料
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, MagicMock, patch

from app.main import app
from app.modules.user.models import User, StudentProfile


@pytest.fixture
def client():
    """创建测试客户端"""
    return TestClient(app)


@pytest.fixture
def mock_student_token():
    """模拟学生 Token"""
    with patch("app.core.dependencies.decode_access_token") as mock_decode:
        mock_decode.return_value = {
            "sub": 1,
            "type": "mobile",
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
def mock_current_student():
    """模拟当前登录的学生"""
    mock_student = MagicMock(spec=User)
    mock_student.id = 1
    mock_student.username = "student001"
    mock_student.account_type = "student"
    mock_student.status = "active"
    mock_student.must_change_password = False
    mock_student.nickname = "小张"
    mock_student.avatar_file_id = None
    mock_student.avatar_url = None
    
    with patch("app.core.dependencies.get_current_active_student") as mock_get_student:
        async def async_get_student(*args, **kwargs):
            return mock_student
        
        mock_get_student.return_value = async_get_student
        yield mock_student


class TestMobileUserMe:
    """测试获取当前学生资料"""
    
    def test_get_student_me_success(
        self,
        client,
        mock_student_token,
        mock_db_session,
        mock_redis,
        mock_current_student
    ):
        """测试获取当前学生资料成功"""
        with patch("app.modules.user.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            mock_repo.get_user_by_id = AsyncMock(return_value=mock_current_student)
            
            with patch("app.modules.user.service.StudentProfileRepository") as MockProfileRepo:
                mock_profile_repo = MockProfileRepo.return_value
                
                mock_profile = MagicMock(spec=StudentProfile)
                mock_profile.user_id = 1
                mock_profile.student_code = "ABC123456789"
                mock_profile.real_name = "张三"
                mock_profile.nickname = "小张"
                mock_profile.real_student_no = "2024001"
                mock_profile.grade = "一年级"
                mock_profile.learning_stage = "小学"
                mock_profile.school_text = "实验小学"
                mock_profile.class_text = "一班"
                mock_profile.status = "active"
                
                mock_profile_repo.get_profile_by_user_id = AsyncMock(return_value=mock_profile)
                
                response = client.get(
                    "/api/v1/mobile/users/me",
                    headers={"Authorization": "Bearer fake-token"}
                )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        assert body["data"]["username"] == "student001"
        assert body["data"]["profile"]["real_name"] == "张三"
    
    def test_get_student_me_without_profile(
        self,
        client,
        mock_student_token,
        mock_db_session,
        mock_redis,
        mock_current_student
    ):
        """测试获取当前学生资料（无档案）"""
        with patch("app.modules.user.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            mock_repo.get_user_by_id = AsyncMock(return_value=mock_current_student)
            
            with patch("app.modules.user.service.StudentProfileRepository") as MockProfileRepo:
                mock_profile_repo = MockProfileRepo.return_value
                mock_profile_repo.get_profile_by_user_id = AsyncMock(return_value=None)
                
                response = client.get(
                    "/api/v1/mobile/users/me",
                    headers={"Authorization": "Bearer fake-token"}
                )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        assert body["data"]["username"] == "student001"
        assert body["data"]["profile"] is None


class TestUpdateMobileUserMe:
    """测试更新当前学生资料"""
    
    def test_update_student_me_success(
        self,
        client,
        mock_student_token,
        mock_db_session,
        mock_redis,
        mock_current_student
    ):
        """测试更新当前学生资料成功"""
        with patch("app.modules.user.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            mock_repo.get_user_by_id = AsyncMock(return_value=mock_current_student)
            mock_repo.update_user = AsyncMock()
            
            with patch("app.modules.user.service.StudentProfileRepository") as MockProfileRepo:
                mock_profile_repo = MockProfileRepo.return_value
                
                mock_profile = MagicMock(spec=StudentProfile)
                mock_profile.user_id = 1
                mock_profile.real_name = "张三"
                
                mock_profile_repo.get_profile_by_user_id = AsyncMock(return_value=mock_profile)
                
                response = client.patch(
                    "/api/v1/mobile/users/me",
                    headers={"Authorization": "Bearer fake-token"},
                    json={
                        "nickname": "新昵称",
                        "avatar_file_id": 123
                    }
                )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        assert mock_current_student.nickname == "新昵称"
        assert mock_current_student.avatar_file_id == 123
    
    def test_update_student_me_nickname_only(
        self,
        client,
        mock_student_token,
        mock_db_session,
        mock_redis,
        mock_current_student
    ):
        """测试只更新昵称"""
        with patch("app.modules.user.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            mock_repo.get_user_by_id = AsyncMock(return_value=mock_current_student)
            mock_repo.update_user = AsyncMock()
            
            with patch("app.modules.user.service.StudentProfileRepository") as MockProfileRepo:
                mock_profile_repo = MockProfileRepo.return_value
                
                mock_profile = MagicMock(spec=StudentProfile)
                mock_profile.user_id = 1
                
                mock_profile_repo.get_profile_by_user_id = AsyncMock(return_value=mock_profile)
                
                response = client.patch(
                    "/api/v1/mobile/users/me",
                    headers={"Authorization": "Bearer fake-token"},
                    json={"nickname": "只改昵称"}
                )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        assert mock_current_student.nickname == "只改昵称"
    
    def test_update_student_me_avatar_only(
        self,
        client,
        mock_student_token,
        mock_db_session,
        mock_redis,
        mock_current_student
    ):
        """测试只更新头像"""
        with patch("app.modules.user.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            mock_repo.get_user_by_id = AsyncMock(return_value=mock_current_student)
            mock_repo.update_user = AsyncMock()
            
            with patch("app.modules.user.service.StudentProfileRepository") as MockProfileRepo:
                mock_profile_repo = MockProfileRepo.return_value
                
                mock_profile = MagicMock(spec=StudentProfile)
                mock_profile.user_id = 1
                
                mock_profile_repo.get_profile_by_user_id = AsyncMock(return_value=mock_profile)
                
                response = client.patch(
                    "/api/v1/mobile/users/me",
                    headers={"Authorization": "Bearer fake-token"},
                    json={"avatar_file_id": 456}
                )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        assert mock_current_student.avatar_file_id == 456


class TestMobileUserMeUnauthorized:
    """测试未授权访问"""
    
    def test_get_student_me_unauthorized(self, client):
        """测试未登录访问学生资料"""
        response = client.get("/api/v1/mobile/users/me")
        
        assert response.status_code == 401
    
    def test_update_student_me_unauthorized(self, client):
        """测试未登录更新学生资料"""
        response = client.patch(
            "/api/v1/mobile/users/me",
            json={"nickname": "新昵称"}
        )
        
        assert response.status_code == 401
