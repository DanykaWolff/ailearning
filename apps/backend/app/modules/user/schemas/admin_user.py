from pydantic import BaseModel, ConfigDict, Field

class AdminMeResponse(BaseModel):
    """管理员自身的个人信息响应"""
    model_config = ConfigDict(from_attributes=True)
    id: int = Field(..., description="管理员ID")
    username: str = Field(..., description="管理员登录名")
    nickname: str | None = Field(None, description="管理员显示昵称")
    avatar_url: str | None = Field(None, description="管理员头像直链")

class AdminUpdateRequest(BaseModel):
    """管理员修改自身资料请求"""
    nickname: str | None = Field(None, description="要更新的昵称")
    avatar_file_id: int | None = Field(None, description="上传的新头像文件ID")

class StudentProfileCreate(BaseModel):
    """创建/更新学生档案时所携带的数据"""
    model_config = ConfigDict(from_attributes=True)
    real_name: str = Field(..., description="学生真实姓名")
    nickname: str | None = Field(None, description="学生系统内显示的昵称")
    real_student_no: str | None = Field(None, description="学校内部实际学号")
    grade: int = Field(..., description="当前所处年级(1-12代表小一至高三)")
    learning_stage: str | None = Field(None, description="学习阶段归属标识")
    school_text: str | None = Field(None, description="所属学校名称")
    class_text: str | None = Field(None, description="所属班级名称")

class StudentCreateRequest(BaseModel):
    """管理员手动创建单个学生账号请求"""
    username: str = Field(..., description="分配给学生的系统登录名")
    password: str | None = Field(None, description="手动指定的初始密码(为空则由系统自动生成123456)")
    phone: str | None = Field(None, description="绑定的家长/学生手机号")
    profile: StudentProfileCreate = Field(..., description="学生的档案信息(姓名/年级等)")

class StudentUpdateRequest(BaseModel):
    """管理员更新已有学生资料请求"""
    phone: str | None = Field(None, description="更新后的手机号")
    profile: StudentProfileCreate | None = Field(None, description="更新后的档案信息")

class AdminCreateRequest(BaseModel):
    """管理员创建新管理员请求(高危操作)"""
    username: str = Field(..., description="新管理员的登录名")
    phone: str | None = Field(None, description="新管理员的手机号")
    password: str | None = Field(None, description="手动指定的初始登录密码(为空则随机生成)")
    init_confirmation_password: str | None = Field(None, description="手动指定的初始确认密码(为空则随机生成)")
    confirmation_password: str = Field(..., description="当前操作者(老管理员)的确认密码")

class ResetStudentPasswordRequest(BaseModel):
    """管理员重置学生密码请求"""
    new_password: str | None = Field(None, description="要强制重置为的新密码(为空则生成默认或随机)")

class ResetAdminPasswordRequest(BaseModel):
    """管理员重置其他管理员密码请求"""
    new_password: str | None = Field(None, description="要强制重置为的新密码")
    confirmation_password: str = Field(..., description="当前操作者(老管理员)的确认密码")
    
class ResetAdminConfirmationPasswordRequest(BaseModel):
    """管理员重置其他管理员的确认密码请求"""
    new_password: str | None = Field(None, description="新确认密码")
    confirmation_password: str = Field(..., description="当前操作者(老管理员)的确认密码")

class StudentDetailResponse(BaseModel):
    """管理端获取学生详情的响应体"""
    id: int = Field(..., description="学生账号的主键ID")
    username: str = Field(..., description="学生登录名")
    phone: str | None = Field(None, description="绑定的家长/学生手机号")
    nickname: str | None = Field(None, description="学生的展示昵称")
    avatar_url: str | None = Field(None, description="学生头像的可访问直链")
    status: str = Field(..., description="账号状态：active, disabled")
    must_change_password: bool = Field(..., description="是否处于被强制要求修改密码的状态")
    profile: StudentProfileCreate | None = Field(None, description="学生业务档案的完整数据")
    
    model_config = ConfigDict(from_attributes=True)

class StudentListResponse(BaseModel):
    """管理端分页查询学生列表的响应体"""
    total: int = Field(..., description="符合查询条件的学生总数，用于分页计算")
    items: list[StudentDetailResponse] = Field(..., description="当前页的学生详细记录列表")

class UserCreateResponse(BaseModel):
    """创建用户后的简要响应"""
    id: int = Field(..., description="新创建的用户ID")
    username: str = Field(..., description="新创建的用户名")

class AdminCreateResponse(BaseModel):
    """创建管理员后的详细响应，包含自动生成的密码"""
    id: int = Field(..., description="新创建的用户ID")
    username: str = Field(..., description="新创建的用户名")
    password: str = Field(..., description="最终确定的登录密码")
    confirmation_password: str = Field(..., description="最终确定的确认密码")

class AdminDetailResponse(BaseModel):
    """管理员详情响应"""
    model_config = ConfigDict(from_attributes=True)
    id: int = Field(..., description="管理员ID")
    username: str = Field(..., description="管理员登录名")
    phone: str | None = Field(None, description="管理员手机号")
    nickname: str | None = Field(None, description="管理员显示昵称")
    avatar_url: str | None = Field(None, description="管理员头像直链")
    status: str = Field(..., description="账号状态：active, disabled")
    must_change_password: bool = Field(..., description="是否处于被强制要求修改密码的状态")
    created_at: str = Field(..., description="账号创建时间")
    last_login_at: str | None = Field(None, description="最后登录时间")

class AdminListResponse(BaseModel):
    """管理员列表响应"""
    total: int = Field(..., description="符合查询条件的管理员总数")
    items: list[AdminDetailResponse] = Field(..., description="当前页的管理员详细记录列表")

class AdminUpdateByAdminRequest(BaseModel):
    """管理员修改其他管理员资料请求"""
    phone: str | None = Field(None, description="要更新的手机号")
    nickname: str | None = Field(None, description="要更新的昵称")
    avatar_file_id: int | None = Field(None, description="上传的新头像文件ID")
