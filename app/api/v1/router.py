from fastapi import APIRouter, Depends
from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.analyses import router as analyses_router
from app.api.v1.devices import router as devices_router
from app.cache.redis_cache import get_cache
from app.core.dependencies import get_db

router = APIRouter(prefix="/api/v1")
router.include_router(analyses_router)
router.include_router(devices_router)


@router.get("/health")
async def health(
    db: AsyncSession = Depends(get_db),
    cache: Redis = Depends(get_cache),
):
    db_status = "ok"
    try:
        await db.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"

    cache_status = "ok"
    try:
        await cache.ping()
    except Exception:
        cache_status = "error"

    return {"status": "ok", "db": db_status, "cache": cache_status}
