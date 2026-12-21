# backend/app/main.py
"""FastAPI application entry point for AquaPlan."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.app.api.v1.router import api_v1_router
from backend.app.core.config import Settings, get_settings
from backend.app.core.exceptions import AquaPlanError, register_exception_handlers
from backend.app.core.logging import configure_logging
from backend.app.infrastructure.storage import StorageManager

logger = logging.getLogger("aquaplan")


def create_app(settings_override: Settings | None = None) -> FastAPI:
    """Build and configure the AquaPlan FastAPI modular monolith."""
    settings = settings_override or get_settings()

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        storage = StorageManager(settings)
        storage.ensure_directories()
        configure_logging(settings.logs_dir)
        logger.info("AquaPlan started (stage=%s, env=%s)", settings.stage, settings.environment)
        yield
        logger.info("AquaPlan shutting down")

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        openapi_url=f"{settings.api_v1_prefix}/openapi.json",
        docs_url=f"{settings.api_v1_prefix}/docs",
        redoc_url=None,
        lifespan=lifespan,
    )

    app.state.settings = settings
    register_exception_handlers(app)

    if settings.environment == "development":
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            allow_headers=["*"],
        )

    app.include_router(api_v1_router, prefix=settings.api_v1_prefix)

    dist_dir = settings.frontend_dist_dir.resolve()
    assets_dir = dist_dir / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="frontend-assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            raise AquaPlanError(
                code="API_ROUTE_NOT_FOUND",
                message_key="errors.route_not_found",
                detail="API route does not exist.",
                status_code=404,
            )

        index_file = dist_dir / "index.html"
        if not index_file.is_file():
            raise AquaPlanError(
                code="FRONTEND_NOT_BUILT",
                message_key="errors.frontend_not_built",
                detail="Frontend build output not found. Run scripts/build.ps1 first.",
                status_code=503,
            )

        if full_path:
            candidate = (dist_dir / full_path).resolve()
            if candidate.is_relative_to(dist_dir) and candidate.is_file():
                return FileResponse(candidate)

        return FileResponse(index_file)

    return app


app = create_app()