import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from fastapi_cache import FastAPICache
from fastapi_cache.backends.redis import RedisBackend
from pydantic import ValidationError
from redis import asyncio as aioredis

from src.api.routes import router
from src.config.settings import settings
from src.utils.cache_backend import BoundedInMemoryBackend
from src.utils.region_config import RegionConfig


# Initialize cache on startup
@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Initialize cache with Redis fallback to in-memory cache."""
    logger = logging.getLogger(__name__)

    if not settings.ENABLE_CACHE:
        logger.info("🚫 Caching disabled (development mode)")
        yield
        return

    logger.info("🚀 Initializing caching system...")

    # Get current region for cache namespacing
    current_region = RegionConfig.get_current_region()
    cache_prefix = f"fastapi-cache-{current_region.lower()}"

    logger.info(f"🌍 Using region-specific cache namespace: {cache_prefix}")

    try:
        # Try to connect to Redis
        logger.info(
            f"🔗 Attempting to connect to Redis at {settings.REDIS_HOST}:{settings.REDIS_PORT}"
        )
        redis = aioredis.from_url(
            f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}"
        )
        # Test the connection
        await redis.ping()
        FastAPICache.init(RedisBackend(redis), prefix=cache_prefix)
        logger.info(
            f"✅ CACHE BACKEND: Redis cache initialized successfully at {settings.REDIS_HOST}:{settings.REDIS_PORT}"
        )
        logger.info(
            f"📊 Cache features: Persistent, shared across instances, high performance, region: {current_region}"
        )
    except Exception as e:
        # If Redis connection fails, fall back to in-memory cache
        logger.warning(f"⚠️  Redis connection failed: {str(e)}")
        logger.warning("🔄 Falling back to in-memory cache...")
        FastAPICache.init(
            BoundedInMemoryBackend(settings.MEMORY_CACHE_MAX_MB * 1024 * 1024),
            prefix=cache_prefix,
        )
        logger.info("✅ CACHE BACKEND: In-memory cache initialized as fallback")
        logger.info(
            f"📊 Cache features: Non-persistent, single instance only, basic performance, region: {current_region}"
        )
        logger.info(
            "💡 To enable Redis caching, ensure Redis server is running on configured host:port"
        )

    yield


app = FastAPI(lifespan=lifespan, root_path=settings.PATH_PREFIX)
app.include_router(router)
app.add_middleware(GZipMiddleware, minimum_size=100000, compresslevel=1)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)


@app.exception_handler(ValidationError)
async def validation_exception_handler(request: Request, exc: ValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "detail": exc.errors(),
            "body": exc.model.model_dump() if exc.model else None,
        },
    )


# Optional: Serve the main HTML file at the root
@app.get("/")
async def get_index():
    from pathlib import Path

    from fastapi.responses import FileResponse

    index_path = Path(__file__).parent.parent / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return {"message": "Welcome to AddLidar API"}
