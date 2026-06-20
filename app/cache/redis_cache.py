from redis.asyncio import Redis

from app.core.config import settings

cache: Redis | None = None


async def get_cache() -> Redis:
    global cache
    if cache is None:
        cache = Redis.from_url(settings.REDIS_URL, decode_responses=True)
    return cache


async def close_cache() -> None:
    global cache
    if cache is not None:
        await cache.aclose()
        cache = None
