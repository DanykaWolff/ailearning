from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.database import close_database
from app.core.exceptions import register_exception_handlers
from app.core.logger import setup_logging
from app.core.redis import close_redis
from app.core.responses import ApiResponse, success_response
from app.middleware.logging import RequestLoggingMiddleware
from app.middleware.trace import TraceMiddleware
from app.core.config import settings
from app.modules.system.routers.app import router as system_router
from app.modules.system.schemas.common import HealthData
from app.modules.system.service import SystemService


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    yield
    await close_database()
    await close_redis()


def create_app() -> FastAPI:
    setup_logging()

    app = FastAPI(
        title=settings.APP_NAME,
        description="AI 趣学系统后端服务",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(TraceMiddleware)

    register_exception_handlers(app)
    register_routes(app)

    return app


def register_routes(app: FastAPI) -> None:
    app.include_router(
        system_router,
        prefix=f"{settings.API_V1_PREFIX}/system",
        tags=["system"],
    )


app = create_app()


@app.get("/health", response_model=ApiResponse[HealthData], tags=["system"])
async def root_health_check() -> ApiResponse[HealthData]:
    return success_response(SystemService().get_health())
