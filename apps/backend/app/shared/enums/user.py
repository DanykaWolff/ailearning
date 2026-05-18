from enum import StrEnum


class UserRole(StrEnum):
    """
    系统用户账号类型枚举。
    首期只支持学生和管理员两类，不建设教师、家长等角色。
    后续如需扩展，再补充角色系统和组织关系设计。
    """
    STUDENT = "student"  # 学生端用户，只能访问移动端学习流程
    ADMIN = "admin"      # 系统管理员，可访问后台管理全部功能
