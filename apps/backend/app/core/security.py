from datetime import datetime, timedelta, timezone
from typing import Any
import hashlib
import secrets

import bcrypt
import jwt

from app.core.config import settings


def hash_password(password: str) -> str:
    password_bytes = password.encode("utf-8")
    return bcrypt.hashpw(password_bytes, bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))


def hash_token(token: str) -> str:
    """对高熵随机 token（如 refresh token）做 sha256 哈希。
    
    与 bcrypt 不同，sha256 是确定性的，支持数据库直查（WHERE hash = sha256(token)）。
    对随机 token 使用 sha256 安全性足够——token 本身有 ~256 位熵，无法被字典攻击。
    """
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_access_token(subject: Any, expires_delta: timedelta | None = None) -> str:
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=30)
    payload = {
        "sub": str(subject),
        "exp": expire,
        "jti": secrets.token_hex(16)
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
