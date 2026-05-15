import time
from typing import Dict

class TokenBlacklist:
    """
    内存令牌黑名单，用于在不使用 Redis 的情况下实现 Token 立即失效。
    注意：在多进程（多个 uvicorn worker）环境下，内存缓存不共享。
    但对于小规模、单进程部署的项目足够使用。
    """
    def __init__(self):
        # key: jti, value: expire_at (timestamp)
        self._blacklist: Dict[str, float] = {}

    def add(self, jti: str, expire_at: float):
        self._blacklist[jti] = expire_at

    def is_blacklisted(self, jti: str) -> bool:
        expire_at = self._blacklist.get(jti)
        if expire_at is None:
            return False
        
        # 如果已过期，从黑名单移除并视为未拉黑
        if time.time() > expire_at:
            self._blacklist.pop(jti, None)
            return False
            
        return True

    def cleanup(self):
        """清理已过期的记录"""
        now = time.time()
        expired_keys = [k for k, v in self._blacklist.items() if now > v]
        for k in expired_keys:
            self._blacklist.pop(k, None)

# 单例
token_blacklist = TokenBlacklist()
