from enum import StrEnum

class UserRole(StrEnum):
    """
    系统用户基础角色枚举。
    主要用于粗粒度的角色区分，目前核心划分为学生、教师与系统管理员。
    """
    STUDENT = "student"  # 学生端用户，受限访问移动端接口
    TEACHER = "teacher"  # 教师角色，具备部分班级/内容管理权限
    ADMIN = "admin"      # 顶层系统管理员，可访问并管理系统核心数据
