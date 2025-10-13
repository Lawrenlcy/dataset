from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
import logging
import traceback

from app.api.router import api_router

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)
from app.core.config import settings
from app.db.base import Base
from app.db.session import engine
from app.tasks.scheduler import create_scheduler


async def _init_database() -> None:
    if settings.async_database_uri.startswith("sqlite+"):
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)


def create_application() -> FastAPI:
    application = FastAPI(
        title=settings.project_name,
        summary="Community group buying backend services",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_origin_regex=settings.cors_allow_origin_regex,
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    @application.middleware("http")
    async def log_requests(request: Request, call_next):
        logger.info(f"{request.method} {request.url.path}")
        try:
            response = await call_next(request)
            if response.status_code >= 400:
                logger.warning(f"Response status: {response.status_code}")
            return response
        except Exception as e:
            logger.error(f"Request failed: {type(e).__name__}: {e}")
            logger.error(traceback.format_exc())
            return Response(content=str(e), status_code=500)
    
    application.include_router(api_router, prefix=settings.api_prefix)

    @application.on_event("startup")
    async def prepare_database() -> None:  # pragma: no cover - side effect setup
        await _init_database()

    scheduler = create_scheduler()

    if scheduler:

        @application.on_event("startup")
        async def start_scheduler() -> None:  # pragma: no cover - side effect setup
            scheduler.start()

        @application.on_event("shutdown")
        async def shutdown_scheduler() -> None:  # pragma: no cover - side effect teardown
            scheduler.shutdown()

    return application


app = create_application()
