import secrets

from fastapi import APIRouter, Depends, HTTPException
from redis.asyncio import Redis

from app.cache.redis_cache import get_cache

router = APIRouter()


@router.post("/devices/register", status_code=201)
async def register_device(cache: Redis = Depends(get_cache)):
    count = await cache.incr("sophism:register:global")
    if count == 1:
        await cache.expire("sophism:register:global", 60)
    if count > 200:
        raise HTTPException(status_code=429, detail="Too many registrations, try later")

    token = secrets.token_urlsafe(32)
    await cache.set(f"sophism:device:{token}", "active", ex=60 * 60 * 24 * 365)
    return {"token": token}
