import os

from pydantic import SecretStr
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    ENVIRONMENT: str = "development"
    PATH_PREFIX: str = "/api"
    REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", 6379))
    # Empty or not set: connect without a password (local dev)
    REDIS_PASSWORD: SecretStr | None = None
    # Default to True for production safety, explicitly disabled via Makefile in dev
    ENABLE_CACHE: bool = os.getenv("ENABLE_CACHE", "true").lower() == "true"
    # Size limit of the in-memory cache, used when Redis is down
    MEMORY_CACHE_MAX_MB: int = 32
    # Model jobs running at the same time. One TCAF run needs about 200 MB and
    # the pod has 512 MB, so more than one needs a bigger pod.
    MODEL_MAX_RUNNING: int = 1
    # Model jobs that can wait for their turn, the next ones get a 503
    MODEL_MAX_WAITING: int = 20


settings = Settings()
