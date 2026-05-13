import asyncio
from uuid import uuid4

from app.core.redis import cache_delete, cache_get_json, cache_set_json, ping_redis


async def main_async() -> None:
    key = f"eduplay:infra-check:{uuid4().hex}"
    value = {"status": "ok"}

    if not await ping_redis():
        raise RuntimeError("Redis ping failed")

    await cache_set_json(key, value, expire_seconds=30)
    cached = await cache_get_json(key)
    deleted = await cache_delete(key)

    if cached != value or deleted != 1:
        raise RuntimeError("Redis set/get/delete check failed")

    print("Redis ping/set/get/delete ok")


def main() -> None:
    asyncio.run(main_async())


if __name__ == "__main__":
    main()
