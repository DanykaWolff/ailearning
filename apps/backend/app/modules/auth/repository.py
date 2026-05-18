from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.modules.auth.models import RefreshToken


class AuthRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_refresh_token(self, token: RefreshToken) -> RefreshToken:
        self.db.add(token)
        await self.db.flush()
        return token

    async def get_refresh_token_by_hash(
        self, token_hash: str, user_id: int, client_type: str
    ) -> Optional[RefreshToken]:
        """通过 sha256 哈希直接定位 refresh token。
        
        加 user_id + client_type 过滤，避免全表扫描。
        token_hash 字段有 unique 索引，命中后最多返回 1 条。
        """
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        result = await self.db.execute(
            select(RefreshToken).where(
                RefreshToken.refresh_token_hash == token_hash,
                RefreshToken.user_id == user_id,
                RefreshToken.client_type == client_type,
                RefreshToken.revoked_at.is_(None),
                RefreshToken.expires_at > now,
            )
        )
        return result.scalar_one_or_none()

    async def get_active_tokens_by_user(
        self, user_id: int, client_type: str
    ) -> list[RefreshToken]:
        """查询某用户在某端的所有有效 token（用于登出时批量撤销）。"""
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        result = await self.db.execute(
            select(RefreshToken).where(
                RefreshToken.user_id == user_id,
                RefreshToken.client_type == client_type,
                RefreshToken.revoked_at.is_(None),
                RefreshToken.expires_at > now,
            )
        )
        return list(result.scalars().all())

    async def revoke_refresh_token(self, token: RefreshToken) -> RefreshToken:
        self.db.add(token)
        await self.db.flush()
        return token
