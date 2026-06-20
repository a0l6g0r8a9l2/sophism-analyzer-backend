from collections.abc import AsyncGenerator

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.cache.redis_cache import get_cache
from app.db.database import SessionLocal

bearer = HTTPBearer()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with SessionLocal() as session:
        yield session


async def verify_device_token(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    cache: Redis = Depends(get_cache),
) -> str:
    token = credentials.credentials
    key = f"sophism:device:{token}"
    if not await cache.exists(key):
        raise HTTPException(status_code=401, detail="Unknown device")
    await cache.expire(key, 60 * 60 * 24 * 365)
    return token
