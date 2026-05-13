from app.core.redis import cache_delete, cache_get_json, cache_set_json


class FakeRedis:
    def __init__(self) -> None:
        self.values: dict[str, str] = {}

    async def set(self, key: str, value: str, ex: int | None = None) -> None:
        self.values[key] = value

    async def get(self, key: str) -> str | None:
        return self.values.get(key)

    async def delete(self, key: str) -> int:
        existed = key in self.values
        self.values.pop(key, None)
        return int(existed)


async def test_cache_json_round_trip() -> None:
    fake = FakeRedis()

    await cache_set_json("test:key", {"name": "EduPlay"}, client=fake)  # type: ignore[arg-type]
    assert await cache_get_json("test:key", client=fake) == {"name": "EduPlay"}  # type: ignore[arg-type]
    assert await cache_delete("test:key", client=fake) == 1  # type: ignore[arg-type]
    assert await cache_get_json("test:key", client=fake) is None  # type: ignore[arg-type]
