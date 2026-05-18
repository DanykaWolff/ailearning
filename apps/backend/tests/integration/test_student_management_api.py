"""
学生管理功能集成测试

测试管理员对学生的管理操作：
- 创建学生
- 查询学生列表和详情
- 更新学生资料
- 启用/禁用学生
- 重置学生密码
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


class TestCreateStudent:
    """测试创建学生"""
    
    def test_create_student_success(
        self,
        client,
        mock_admin_token,
        mock_db_session,
        mock_redis,
        mock_current_admin
    ):
        """测试创建学生成功"""
        with patch("app.modules.user.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            mock_repo.get_user_by_username = AsyncMock(return_value=None)
            mock_repo.get_user_by_phone = AsyncMock(return_value=None)
            
            mock_student = MagicMock(spec=User)
            mock_student.id = 2
            mock_student.username = "student001"
            mock_student.account_type = "student"
            
            mock_repo.create_user = AsyncMock(return_value=mock_student)
            
            with patch("app.modules.user.service.StudentProfileRepository") as MockProfileRepo:
                mock_profile_repo = MockProfileRepo.return_value
                mock_profile_repo.create_profile = AsyncMock()
                
                with patch("app.core.security.hash_password") as mock_hash:
                    mock_hash.return_value = "$2b$12$test_hash"
                    
                    response = client.post(
                        "/api/v1/admin/users/students",
                        headers={"Authorization": "Bearer fake-token"},
                        json={
                            "username": "student001",
                            "phone": "13800138001",
                            "password": "123456",
                            "profile": {
                                "real_name": "张三",
                                "nickname": "小张",
                                "real_student_no": "2024001",
                                "grade": "一年级",
                                "learning_stage": "小学",
                                "school_text": "实验小学",
                                "class_text": "一班"
                            }
                        }
                    )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        assert body["data"]["username"] == "student001"
    
    def test_create_student_duplicate_username(
        self,
        client,
        mock_admin_token,
        mock_db_session,
        mock_redis,
        mock_current_admin
    ):
        """测试创建学生用户名重复"""
        with patch("app.modules.user.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            
            existing_user = MagicMock(spec=User)
            existing_user.id = 2
            existing_user.username = "student001"
            
            mock_repo.get_user_by_username = AsyncMock(return_value=existing_user)
            
            response = client.post(
                "/api/v1/admin/users/students",
                headers={"Authorization": "Bearer fake-token"},
                json={
                    "username": "student001",
                    "profile": {
                        "real_name": "张三",
                        "nickname": "小张",
                        "grade": "一年级",
                        "learning_stage": "小学"
                    }
                }
            )
        
        assert response.status_code == 400
        body = response.json()
        assert body["code"] != 0


class TestGetStudents:
    """测试查询学生列表"""
    
    def test_get_students_list_success(
        self,
        client,
        mock_admin_token,
        mock_db_session,
        mock_redis,
        mock_current_admin
    ):
        """测试获取学生列表成功"""
        with patch("app.modules.user.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            mock_repo.get_user_count_by_type = AsyncMock(return_value=2)
            
            mock_student1 = MagicMock(spec=User)
            mock_student1.id = 2
            mock_student1.username = "student001"
            mock_student1.phone = "13800138001"
            mock_student1.nickname = "小张"
            mock_student1.avatar_file_id = None
            mock_student1.avatar_url = None
            mock_student1.status = "active"
            mock_student1.must_change_password = True
            
            mock_student2 = MagicMock(spec=User)
            mock_student2.id = 3
            mock_student2.username = "student002"
            mock_student2.phone = None
            mock_student2.nickname = None
            mock_student2.avatar_file_id = None
            mock_student2.avatar_url = None
            mock_student2.status = "active"
            mock_student2.must_change_password = True
            
            mock_repo.get_users_by_type = AsyncMock(return_value=[mock_student1, mock_student2])
            
            with patch("app.modules.user.service.StudentProfileRepository") as MockProfileRepo:
                mock_profile_repo = MockProfileRepo.return_value
                
                mock_profile1 = MagicMock(spec=StudentProfile)
                mock_profile1.user_id = 2
                mock_profile1.real_name = "张三"
                mock_profile1.nickname = "小张"
                mock_profile1.grade = "一年级"
                
                mock_profile_repo.get_profiles_by_user_ids = AsyncMock(return_value=[mock_profile1])
                
                with patch("app.modules.user.service.FileRepository") as MockFileRepo:
                    mock_file_repo = MockFileRepo.return_value
                    mock_file_repo.get_files_by_ids = AsyncMock(return_value=[])
                    
                    response = client.get(
                        "/api/v1/admin/users/students?skip=0&limit=10",
                        headers={"Authorization": "Bearer fake-token"}
                    )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        assert body["data"]["total"] == 2
        assert len(body["data"]["items"]) == 2


class TestGetStudent:
    """测试查询学生详情"""
    
    def test_get_student_detail_success(
        self,
        client,
        mock_admin_token,
        mock_db_session,
        mock_redis,
        mock_current_admin
    ):
        """测试获取学生详情成功"""
        with patch("app.modules.user.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            
            mock_student = MagicMock(spec=User)
            mock_student.id = 2
            mock_student.username = "student001"
            mock_student.phone = "13800138001"
            mock_student.nickname = "小张"
            mock_student.avatar_url = None
            mock_student.account_type = "student"
            mock_student.status = "active"
            mock_student.must_change_password = True
            
            mock_repo.get_user_by_id = AsyncMock(return_value=mock_student)
            
            with patch("app.modules.user.service.StudentProfileRepository") as MockProfileRepo:
                mock_profile_repo = MockProfileRepo.return_value
                
                mock_profile = MagicMock(spec=StudentProfile)
                mock_profile.user_id = 2
                mock_profile.real_name = "张三"
                
                mock_profile_repo.get_profile_by_user_id = AsyncMock(return_value=mock_profile)
                
                response = client.get(
                    "/api/v1/admin/users/students/2",
                    headers={"Authorization": "Bearer fake-token"}
                )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        assert body["data"]["id"] == 2
        assert body["data"]["username"] == "student001"


class TestUpdateStudent:
    """测试更新学生资料"""
    
    def test_update_student_success(
        self,
        client,
        mock_admin_token,
        mock_db_session,
        mock_redis,
        mock_current_admin
    ):
        """测试更新学生资料成功"""
        with patch("app.modules.user.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            
            mock_student = MagicMock(spec=User)
            mock_student.id = 2
            mock_student.username = "student001"
            mock_student.phone = "13800138001"
            mock_student.account_type = "student"
            
            mock_repo.get_user_by_id = AsyncMock(return_value=mock_student)
            mock_repo.update_user = AsyncMock()
            
            with patch("app.modules.user.service.StudentProfileRepository") as MockProfileRepo:
                mock_profile_repo = MockProfileRepo.return_value
                
                mock_profile = MagicMock(spec=StudentProfile)
                mock_profile.user_id = 2
                mock_profile.real_name = "张三"
                
                mock_profile_repo.get_profile_by_user_id = AsyncMock(return_value=mock_profile)
                mock_profile_repo.update_profile = AsyncMock()
                
                response = client.patch(
                    "/api/v1/admin/users/students/2",
                    headers={"Authorization": "Bearer fake-token"},
                    json={
                        "phone": "13900139000",
                        "profile": {
                            "real_name": "张三",
                            "nickname": "新昵称",
                            "grade": "二年级"
                        }
                    }
                )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0


class TestStudentStatus:
    """测试学生状态管理"""
    
    def test_disable_student_success(
        self,
        client,
        mock_admin_token,
        mock_db_session,
        mock_redis,
        mock_current_admin
    ):
        """测试禁用学生成功"""
        with patch("app.modules.user.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            
            mock_student = MagicMock(spec=User)
            mock_student.id = 2
            mock_student.account_type = "student"
            mock_student.status = "active"
            
            mock_repo.get_user_by_id = AsyncMock(return_value=mock_student)
            mock_repo.update_user = AsyncMock()
            
            response = client.post(
                "/api/v1/admin/users/students/2/disable",
                headers={"Authorization": "Bearer fake-token"}
            )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        assert mock_student.status == "disabled"
    
    def test_enable_student_success(
        self,
        client,
        mock_admin_token,
        mock_db_session,
        mock_redis,
        mock_current_admin
    ):
        """测试启用学生成功"""
        with patch("app.modules.user.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            
            mock_student = MagicMock(spec=User)
            mock_student.id = 2
            mock_student.account_type = "student"
            mock_student.status = "disabled"
            
            mock_repo.get_user_by_id = AsyncMock(return_value=mock_student)
            mock_repo.update_user = AsyncMock()
            
            response = client.post(
                "/api/v1/admin/users/students/2/enable",
                headers={"Authorization": "Bearer fake-token"}
            )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        assert mock_student.status == "active"


class TestResetStudentPassword:
    """测试重置学生密码"""
    
    def test_reset_student_password_success(
        self,
        client,
        mock_admin_token,
        mock_db_session,
        mock_redis,
        mock_current_admin
    ):
        """测试重置学生密码成功"""
        with patch("app.modules.user.service.UserRepository") as MockUserRepo:
            mock_repo = MockUserRepo.return_value
            
            mock_student = MagicMock(spec=User)
            mock_student.id = 2
            mock_student.account_type = "student"
            mock_student.must_change_password = False
            
            mock_repo.get_user_by_id = AsyncMock(return_value=mock_student)
            mock_repo.update_user = AsyncMock()
            
            with patch("app.core.security.hash_password") as mock_hash:
                mock_hash.return_value = "$2b$12$new_hash"
                
                response = client.post(
                    "/api/v1/admin/users/students/2/reset-password",
                    headers={"Authorization": "Bearer fake-token"},
                    json={"new_password": "new_password123"}
                )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        assert mock_student.must_change_password == True
