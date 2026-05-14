from pydantic import BaseModel, Field

class LoginRequest(BaseModel):
    """用户登录请求"""
    username: str = Field(..., max_length=64, description="用户登录名/账号")
    password: str = Field(..., max_length=255, description="用户登录密码(明文)")

class RefreshRequest(BaseModel):
    """刷新访问令牌请求"""
    refresh_token: str = Field(..., description="有效的刷新令牌(Refresh Token)")

class TokenResponse(BaseModel):
    """登录/刷新令牌成功后的响应数据"""
    access_token: str = Field(..., description="短期访问令牌(JWT)")
    refresh_token: str = Field(..., description="长效刷新令牌")
    token_type: str = Field("bearer", description="令牌类型(固定为bearer)")
    must_change_password: bool = Field(False, description="是否被强制要求修改密码(主要针对初始分配账号的学生)")

class ChangePasswordRequest(BaseModel):
    """日常修改登录密码请求"""
    old_password: str = Field(..., max_length=255, description="用户当前的旧密码")
    new_password: str = Field(..., min_length=6, max_length=255, description="用户期望设置的新密码")

class ChangeInitialPasswordRequest(BaseModel):
    """首次强制修改初始密码请求"""
    initial_password: str = Field(..., max_length=255, description="学校分配的初始密码")
    new_password: str = Field(..., min_length=6, max_length=255, description="学生自定义的新密码")

class VerifyConfirmationPasswordRequest(BaseModel):
    """校验管理员确认密码请求"""
    confirmation_password: str = Field(..., description="管理员的高危操作确认密码(明文)")

class ChangeConfirmationPasswordRequest(BaseModel):
    """修改管理员确认密码请求"""
    old_password: str = Field(..., description="当前的旧确认密码")
    new_password: str = Field(..., min_length=6, description="要设置的新确认密码")
