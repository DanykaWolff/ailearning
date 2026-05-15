from enum import IntEnum


class ErrorCode(IntEnum):
    """全局业务错误码定义"""
    
    # 成功
    SUCCESS = 0

    # ================= 通用错误 (10000 - 19999) =================
    VALIDATION_ERROR = 10001    # 参数校验错误
    NOT_FOUND = 10004           # 资源不存在
    INTERNAL_SERVER_ERROR = 10005 # 服务器内部错误

    # ================= 认证权限 (20000 - 29999) =================
    UNAUTHORIZED = 20001        # 未提供认证信息
    TOKEN_EXPIRED = 20002       # Token 已过期
    TOKEN_INVALID = 20003       # Token 无效
    FORBIDDEN = 20004           # 无权限访问此资源
    ACCOUNT_DISABLED = 20005    # 账号已被禁用
    ACCOUNT_TYPE_MISMATCH = 20006 # 账号类型不匹配 (如管理员登录移动端)

    # ================= 用户模块 (30000 - 39999) =================
    USER_NOT_EXISTS = 30001     # 用户不存在
    PASSWORD_ERROR = 30002      # 密码错误
    USER_ALREADY_EXISTS = 30003 # 用户已存在

    # ================= AI 模块 (40000 - 49999) =================
    AI_SERVICE_UNAVAILABLE = 40001 # AI 服务不可用
    AI_RATE_LIMIT_EXCEEDED = 40002 # AI 调用频率超限

    # ================= 宠物模块 (50000 - 59999) =================
    PET_IS_HUNGRY = 50001       # 宠物处于饥饿状态
    PET_LEVEL_TOO_LOW = 50002   # 宠物等级不足

    # ================= 学习模块 (60000 - 69999) =================
    COURSE_LOCKED = 60001       # 课程未解锁
