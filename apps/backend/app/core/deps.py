from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decode_access_token

# DB Session 依赖
DbSession = Annotated[AsyncSession, Depends(get_db)]

# Bearer Token 提取
bearer_scheme = HTTPBearer()
BearerToken = Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)]


def get_current_user_id(credentials: BearerToken) -> int:
    """从 JWT Token 中提取当前用户 ID"""
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
        return user_id
    except (JWTError, KeyError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token 无效或已过期",
            headers={"WWW-Authenticate": "Bearer"},
        )


# 当前用户 ID 依赖（在路由中使用）
CurrentUserId = Annotated[int, Depends(get_current_user_id)]
