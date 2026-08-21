from contextlib import asynccontextmanager
import logging
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address

from app.api import router
from app.audit import backfill_hashes_if_needed
from app.config import get_settings
from app.database.migrate import migrate_sqlite
from app.database.seed import seed_if_empty
from app.database.session import SessionLocal, engine
from app.models import Base

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("controlplane")

settings = get_settings()
limiter = Limiter(key_func=get_remote_address, default_limits=["120/minute"])


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    if settings.database_url.startswith("sqlite"):
        migrate_sqlite()
    db = SessionLocal()
    try:
        seed_if_empty(db)
        backfill_hashes_if_needed(db)
    finally:
        db.close()
    if settings.using_default_secret:
        logger.warning("SECRET_KEY is the development default. Set a unique SECRET_KEY before any real deployment.")
    yield


app = FastAPI(
    title="ControlPlane.ai",
    description="Enterprise AI governance and runtime risk-control plane.",
    version="0.2.0",
    lifespan=lifespan,
)
app.state.limiter = limiter
app.add_middleware(SlowAPIMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list or ["*"],
    allow_origin_regex=r"https?://.*\.(agent\.)?cvm\.dev",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RateLimitExceeded)
def _rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse({"detail": "Rate limit exceeded"}, status_code=429)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    request.state.request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Request-ID"] = request.state.request_id
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


app.include_router(router)


@app.get("/")
def root():
    return {
        "product": "ControlPlane.ai",
        "tagline": "Safe for whom, in which application, under which policy, with what evidence, at what confidence?",
        "demo_mode": settings.demo_mode or not settings.llm_api_key,
        "auth_required": settings.auth_required,
        "docs": "/docs",
        "disclaimer": "Production foundation for a prototype. Not a certified compliance product.",
    }
