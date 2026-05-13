import json
from collections.abc import AsyncGenerator
from typing import Any

from redis.asyncio import Redis

from app.core.config import settings


def create_redis_client() -> Redis:
    return Redis.from_url(
        settings.REDIS_URL,
        decode_responses=True,
        socket_timeout=settings.REDIS_SOCKET_TIMEOUT_SECONDS,
        socket_connect_timeout=settings.REDIS_SOCKET_TIMEOUT_SECONDS,
    )


redis_client: Redis = create_redis_client()


async def get_redis() -> AsyncGenerator[Redis, None]:
    yield redis_client


async def ping_redis(client: Redis | None = None) -> bool:
    redis = client or redis_client
    return bool(await redis.ping())


async def cache_set_json(
    key: str,
    value: Any,
    *,
    expire_seconds: int | None = None,
    client: Redis | None = None,
) -> None:
    redis = client or redis_client
    await redis.set(key, json.dumps(value, ensure_ascii=False), ex=expire_seconds)


async def cache_get_json(key: str, *, client: Redis | None = None) -> Any | None:
    redis = client or redis_client
    value = await redis.get(key)
    if value is None:
        return None
    return json.loads(value)


async def cache_delete(key: str, *, client: Redis | None = None) -> int:
    redis = client or redis_client
    return int(await redis.delete(key))


async def close_redis() -> None:
    await redis_client.aclose()
