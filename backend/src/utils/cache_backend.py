"""The two places the cache can live: Redis, or the memory of this process."""

from asyncio import Lock

from fastapi_cache.backends.inmemory import InMemoryBackend, Value
from redis import asyncio as aioredis

from src.config.settings import settings


def create_redis_client() -> aioredis.Redis:
    """Redis client for the configured host, with the password if there is one."""
    password = settings.REDIS_PASSWORD
    return aioredis.Redis(
        host=settings.REDIS_HOST,
        port=settings.REDIS_PORT,
        password=password.get_secret_value() if password else None,
    )


class BoundedInMemoryBackend(InMemoryBackend):
    """In-memory cache with a size limit.

    The original one keeps every entry until somebody asks for it again, so it
    grows until the process has no memory left. Here the oldest entries go
    first when there is no room.
    """

    def __init__(self, max_bytes: int):
        self._store: dict[str, Value] = {}
        self._lock = Lock()
        self._max_bytes = max_bytes

    async def set(self, key: str, value: bytes, expire: int | None = None) -> None:
        async with self._lock:
            self._store.pop(key, None)
            now = self._now
            for old in [k for k, v in self._store.items() if v.ttl_ts < now]:
                del self._store[old]
            if len(value) > self._max_bytes:
                return
            used = sum(len(v.data) for v in self._store.values())
            while used + len(value) > self._max_bytes:
                oldest = next(iter(self._store))
                used -= len(self._store.pop(oldest).data)
            self._store[key] = Value(value, now + (expire or 0))
