import asyncio
import logging

from redis.asyncio import Redis
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Analysis
from app.schemas.analysis import AnalysisCreate, AnalysisResponse

logger = logging.getLogger(__name__)

CACHE_TTL = 3600


def _cache_key(video_id: str) -> str:
    return f"sophism:analysis:{video_id}"


def _to_response(row: Analysis) -> AnalysisResponse:
    return AnalysisResponse(
        video_id=row.video_id,
        fallacies=row.fallacies,
        summary=row.summary,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


async def _increment_hit_count(video_id: str, db: AsyncSession) -> None:
    try:
        engine = db.get_bind()
        from sqlalchemy.ext.asyncio import async_sessionmaker

        factory = async_sessionmaker(engine, expire_on_commit=False)
        async with factory() as session:
            await session.execute(
                update(Analysis)
                .where(Analysis.video_id == video_id)
                .values(hit_count=Analysis.hit_count + 1)
            )
            await session.commit()
    except Exception:
        logger.exception("Failed to increment hit_count for %s", video_id)


async def get_analysis(
    video_id: str, db: AsyncSession, cache: Redis
) -> AnalysisResponse | None:
    cached = await cache.get(_cache_key(video_id))
    if cached:
        asyncio.create_task(_increment_hit_count(video_id, db))
        return AnalysisResponse.model_validate_json(cached)

    result = await db.execute(select(Analysis).where(Analysis.video_id == video_id))
    row = result.scalar_one_or_none()
    if not row:
        return None

    response = _to_response(row)
    await cache.set(_cache_key(video_id), response.model_dump_json(), ex=CACHE_TTL)
    asyncio.create_task(_increment_hit_count(video_id, db))
    return response


async def save_analysis(
    video_id: str, body: AnalysisCreate, db: AsyncSession, cache: Redis
) -> tuple[AnalysisResponse, bool]:
    stmt = (
        insert(Analysis)
        .values(
            video_id=video_id,
            fallacies=[f.model_dump() for f in body.fallacies],
            summary=body.summary,
        )
        .on_conflict_do_nothing(index_elements=["video_id"])
        .returning(Analysis)
    )
    result = await db.execute(stmt)
    await db.commit()

    new_row = result.scalar_one_or_none()
    created = new_row is not None

    if not created:
        existing = await db.execute(
            select(Analysis).where(Analysis.video_id == video_id)
        )
        new_row = existing.scalar_one()

    response = _to_response(new_row)
    if created:
        await cache.set(_cache_key(video_id), response.model_dump_json(), ex=CACHE_TTL)
    return response, created
