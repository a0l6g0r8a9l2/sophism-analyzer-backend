from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api.v1.router import router as v1_router
from app.cache.redis_cache import close_cache
from app.core.config import settings
from app.core.rate_limit import limiter
from app.db.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield
    await close_cache()


app = FastAPI(title="Sophism Analyzer API", version="0.1.0", lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.include_router(v1_router)

ALLOWED_ORIGINS = {
    f"chrome-extension://{settings.EXT_ID_DEV}",
    f"chrome-extension://{settings.EXT_ID_PROD}",
}


@app.middleware("http")
async def check_extension_origin(request: Request, call_next):
    if request.method == "POST" and "/analyses" in request.url.path:
        origin = request.headers.get("origin", "")
        if settings.APP_ENV != "development" and origin not in ALLOWED_ORIGINS:
            return JSONResponse(status_code=403, content={"detail": "Forbidden origin"})
    return await call_next(request)
