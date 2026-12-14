from functools import wraps

from fastapi_cache.coder import Coder
from fastapi_cache.decorator import cache

from src.config.settings import settings


class BytesCoder(Coder):
    """For functions that return bytes: the cache keeps them as they are."""

    @classmethod
    def encode(cls, value: bytes) -> bytes:
        return value

    @classmethod
    def decode(cls, value: bytes) -> bytes:
        return value


def conditional_cache(expire: int = 600, coder: type[Coder] | None = None):
    """
    Decorator that applies caching only when ENABLE_CACHE is True.

    Args:
        expire: Cache expiration time in seconds (default: 600)
        coder: How to store the result (default: as JSON)
    """

    def decorator(func):
        if settings.ENABLE_CACHE:
            # Apply caching
            return cache(expire=expire, coder=coder)(func)
        else:
            # Return function without caching
            @wraps(func)
            async def wrapper(*args, **kwargs):
                return await func(*args, **kwargs)

            return wrapper

    return decorator
