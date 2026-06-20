from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.cache.redis_cache import get_cache
from app.core.dependencies import get_db, verify_device_token
from app.core.rate_limit import get_device_token, limiter
from app.schemas.analysis import AnalysisCreate, AnalysisResponse, AnalysisSaveResponse
from app.services import analysis_service
from app.services.youtube import extract_video_id

router = APIRouter()


@router.get("/analyses", response_model=AnalysisResponse)
@limiter.limit("60/minute")
async def get_analysis_by_url(
    request: Request,
    url: str = Query(...),
    db: AsyncSession = Depends(get_db),
    cache: Redis = Depends(get_cache),
):
    video_id = extract_video_id(url)
    if video_id is None:
        raise HTTPException(status_code=422, detail="Invalid YouTube URL")
    result = await analysis_service.get_analysis(video_id, db, cache)
    if result is None:
        raise HTTPException(status_code=404, detail="Not found")
    return result


@router.get("/analyses/{video_id}", response_model=AnalysisResponse)
@limiter.limit("60/minute")
async def get_analysis_by_id(
    request: Request,
    video_id: str,
    db: AsyncSession = Depends(get_db),
    cache: Redis = Depends(get_cache),
):
    if not extract_video_id(video_id):
        raise HTTPException(status_code=422, detail="Invalid video ID")
    result = await analysis_service.get_analysis(video_id, db, cache)
    if result is None:
        raise HTTPException(status_code=404, detail="Not found")
    return result


@router.post("/analyses", response_model=AnalysisSaveResponse)
@limiter.limit("30/hour", key_func=get_device_token)
async def save_analysis(
    request: Request,
    response: Response,
    body: AnalysisCreate,
    db: AsyncSession = Depends(get_db),
    cache: Redis = Depends(get_cache),
    _token: str = Depends(verify_device_token),
):
    video_id = extract_video_id(body.link)
    if video_id is None:
        raise HTTPException(status_code=422, detail="Invalid YouTube URL in link")
    result, created = await analysis_service.save_analysis(video_id, body, db, cache)
    response.status_code = 201 if created else 200
    return AnalysisSaveResponse(**result.model_dump(), created=created)
