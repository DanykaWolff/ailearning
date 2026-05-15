from pydantic import BaseModel, ConfigDict, Field

class StudentProfileDTO(BaseModel):
    """移动端学生个人档案数据结构"""
    model_config = ConfigDict(from_attributes=True)
    student_code: str = Field(..., description="系统防伪学号/唯一身份码")
    real_name: str = Field(..., description="真实姓名")
    nickname: str | None = Field(None, description="展示昵称")
    real_student_no: str | None = Field(None, description="学校内部学号")
    grade: int = Field(..., description="当前年级(1-12代表小一至高三)")
    learning_stage: str | None = Field(None, description="所处学习阶段")
    school_text: str | None = Field(None, description="学校名称文本")
    class_text: str | None = Field(None, description="班级名称文本")

class MobileUserMeResponse(BaseModel):
    """移动端获取自身详细信息响应"""
    model_config = ConfigDict(from_attributes=True)
    id: int = Field(..., description="学生系统ID")
    username: str = Field(..., description="登录账号名")
    nickname: str | None = Field(None, description="展示昵称")
    avatar_url: str | None = Field(None, description="头像完整链接")
    must_change_password: bool = Field(..., description="是否必须修改初始密码(为true时需弹窗或拦截操作)")
    profile: StudentProfileDTO | None = Field(None, description="挂载的详细档案信息")

class MobileUserUpdateRequest(BaseModel):
    """移动端修改自身资料请求"""
    nickname: str | None = Field(None, description="新昵称")
    avatar_file_id: int | None = Field(None, description="新的头像文件ID(需先调用上传接口)")
