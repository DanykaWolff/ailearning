"""
Admin 认证功能集成测试

测试 Admin 端的认证流程：
- 登录/登出
- Token 刷新
- 确认密码校验和修改

注意：这些测试使用真实数据库，需要存在管理员账号 admin/123456
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    """创建测试客户端"""
    return TestClient(app)


@pytest.fixture
def admin_token(client):
    """获取管理员 Token"""
    response = client.post(
        "/api/v1/admin/auth/login",
        json={
            "username": "admin",
            "password": "123456"
        }
    )
    assert response.status_code == 200
    data = response.json()["data"]
    return {
        "access_token": data["access_token"],
        "refresh_token": data["refresh_token"]
    }


class TestAdminLogin:
    """测试管理员登录"""
    
    def test_admin_login_success(self, client):
        """测试管理员登录成功"""
        response = client.post(
            "/api/v1/admin/auth/login",
            json={
                "username": "admin",
                "password": "123456"
            }
        )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        assert "access_token" in body["data"]
        assert "refresh_token" in body["data"]
        assert "must_change_password" in body["data"]
        assert body["data"]["token_type"] == "bearer"
    
    def test_admin_login_invalid_password(self, client):
        """测试管理员登录密码错误"""
        response = client.post(
            "/api/v1/admin/auth/login",
            json={
                "username": "admin",
                "password": "wrong_password"
            }
        )
        
        assert response.status_code == 401
        body = response.json()
        assert body["code"] != 0
    
    def test_admin_login_user_not_found(self, client):
        """测试用户不存在"""
        response = client.post(
            "/api/v1/admin/auth/login",
            json={
                "username": "nonexistent_user",
                "password": "password123"
            }
        )
        
        assert response.status_code == 401
        body = response.json()
        assert body["code"] != 0


class TestAdminRefreshToken:
    """测试 Token 刷新"""
    
    def test_refresh_token_success(self, client, admin_token):
        """测试刷新 Token 成功"""
        response = client.post(
            "/api/v1/admin/auth/refresh",
            json={"refresh_token": admin_token["refresh_token"]}
        )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        assert "access_token" in body["data"]
        assert "refresh_token" in body["data"]
        # 新的 refresh_token 应该与旧的不同（Token 轮换）
        assert body["data"]["refresh_token"] != admin_token["refresh_token"]
    
    def test_refresh_token_invalid(self, client):
        """测试使用无效的 refresh token"""
        response = client.post(
            "/api/v1/admin/auth/refresh",
            json={"refresh_token": "invalid_refresh_token"}
        )
        
        assert response.status_code == 401
        body = response.json()
        assert body["code"] != 0


class TestAdminLogout:
    """测试管理员登出"""
    
    def test_logout_success(self, client, admin_token):
        """测试登出成功"""
        response = client.post(
            "/api/v1/admin/auth/logout",
            headers={"Authorization": f"Bearer {admin_token['access_token']}"},
            json={"refresh_token": admin_token["refresh_token"]}
        )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        
        # 验证 refresh token 已失效
        refresh_response = client.post(
            "/api/v1/admin/auth/refresh",
            json={"refresh_token": admin_token["refresh_token"]}
        )
        assert refresh_response.status_code == 401


class TestConfirmationPassword:
    """测试确认密码功能
    
    注意：这些测试会修改数据库中的确认密码和失败计数。
    测试设计为独立的，每个测试都会先重置失败计数。
    """
    
    @pytest.fixture(scope="class", autouse=True)
    def reset_admin_security_once(self, client):
        """在测试类开始前重置管理员安全设置（只执行一次）"""
        # 通过登录获取 token
        response = client.post(
            "/api/v1/admin/auth/login",
            json={"username": "admin", "password": "123456"}
        )
        if response.status_code == 200:
            token = response.json()["data"]["access_token"]
            # 尝试用正确密码验证，这会重置失败计数和锁定状态
            client.post(
                "/api/v1/admin/auth/confirmation-password/verify",
                headers={"Authorization": f"Bearer {token}"},
                json={"confirmation_password": "123456"}
            )
        yield
    
    def _reset_failed_attempts(self, client, admin_token):
        """通过成功验证来重置失败计数"""
        # 先用正确密码验证一次，这会重置失败计数
        client.post(
            "/api/v1/admin/auth/confirmation-password/verify",
            headers={"Authorization": f"Bearer {admin_token['access_token']}"},
            json={"confirmation_password": "123456"}
        )
    
    def test_verify_confirmation_password_success(self, client, admin_token):
        """测试校验确认密码成功"""
        # 先重置失败计数
        self._reset_failed_attempts(client, admin_token)
        
        response = client.post(
            "/api/v1/admin/auth/confirmation-password/verify",
            headers={"Authorization": f"Bearer {admin_token['access_token']}"},
            json={"confirmation_password": "123456"}
        )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
    
    def test_verify_confirmation_password_wrong(self, client, admin_token):
        """测试校验确认密码错误"""
        # 先重置失败计数
        self._reset_failed_attempts(client, admin_token)
        
        response = client.post(
            "/api/v1/admin/auth/confirmation-password/verify",
            headers={"Authorization": f"Bearer {admin_token['access_token']}"},
            json={"confirmation_password": "wrong_password"}
        )
        
        assert response.status_code == 400
        body = response.json()
        assert body["code"] != 0
    
    def test_change_confirmation_password_wrong_old(self, client, admin_token):
        """测试修改确认密码旧密码错误"""
        # 先重置失败计数
        self._reset_failed_attempts(client, admin_token)
        
        response = client.post(
            "/api/v1/admin/auth/confirmation-password/change",
            headers={"Authorization": f"Bearer {admin_token['access_token']}"},
            json={
                "old_password": "wrong_old_password",
                "new_password": "new_confirm_password"
            }
        )
        
        assert response.status_code == 400
        body = response.json()
        assert body["code"] != 0
    
    def test_change_confirmation_password_success(self, client, admin_token):
        """测试修改确认密码成功"""
        # 先重置失败计数
        self._reset_failed_attempts(client, admin_token)
        
        # 修改确认密码
        response = client.post(
            "/api/v1/admin/auth/confirmation-password/change",
            headers={"Authorization": f"Bearer {admin_token['access_token']}"},
            json={
                "old_password": "123456",
                "new_password": "new_confirm_password"
            }
        )
        
        assert response.status_code == 200
        body = response.json()
        assert body["code"] == 0
        
        # 验证新密码可以使用
        verify_response = client.post(
            "/api/v1/admin/auth/confirmation-password/verify",
            headers={"Authorization": f"Bearer {admin_token['access_token']}"},
            json={"confirmation_password": "new_confirm_password"}
        )
        assert verify_response.status_code == 200
        
        # 改回原密码（清理测试数据）
        change_back_response = client.post(
            "/api/v1/admin/auth/confirmation-password/change",
            headers={"Authorization": f"Bearer {admin_token['access_token']}"},
            json={
                "old_password": "new_confirm_password",
                "new_password": "123456"
            }
        )
        assert change_back_response.status_code == 200
