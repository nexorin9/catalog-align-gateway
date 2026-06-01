"""FastAPI 主应用"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from cag.api.auth import AuthMiddleware
from cag.api.routes import health_router, align_router, config_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: ensure data directories exist
    Path("data").mkdir(exist_ok=True)
    Path("logs").mkdir(exist_ok=True)
    yield
    # Shutdown: flush审计日志 placeholder


def create_app() -> FastAPI:
    app = FastAPI(
        title="Catalog Alignment Gateway",
        description="医保目录版本对齐引擎 API",
        version="1.0.0",
    )

    # CORS - allow院内系统域名
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # 生产环境应限制具体域名
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register auth middleware (disabled by default for local dev)
    auth_type = "stub"  # Override via .env AUTH_TYPE=api_key|jwt
    if auth_type not in ("stub",):
        app.add_middleware(AuthMiddleware, auth_type=auth_type)

    # Register routes
    app.include_router(health_router)
    app.include_router(align_router)
    app.include_router(config_router)

    # Register exception handler
    @app.exception_handler(Exception)
    async def global_exception_handler(request, exc):
        return {"detail": str(exc)}, 500

    return app


app = create_app()