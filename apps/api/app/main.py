from __future__ import annotations

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.routes import activity, catalog, dashboard, matches, me, social, workspace
from app.core.config import get_settings
from app.core.errors import install_error_handlers
from app.core.logging import RequestLogMiddleware, configure_logging
from app.schemas.common import ErrorResponse


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    app = FastAPI(
        title="StudySync API",
        version="1.0.0",
        description="Explainable study-partner matching and study groups.",
        docs_url="/docs",
        responses={400: {"model": ErrorResponse}, 401: {"model": ErrorResponse},
                   404: {"model": ErrorResponse}, 409: {"model": ErrorResponse},
                   422: {"model": ErrorResponse}},
    )
    install_error_handlers(app)
    app.add_middleware(RequestLogMiddleware)
    app.add_middleware(
        CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"], allow_headers=["authorization", "content-type"],
    )

    api = APIRouter(prefix="/api/v1")
    for module in (me, catalog, matches, social, activity, workspace, dashboard):
        api.include_router(module.router)
    if settings.dev_auth_enabled and settings.app_env != "production":
        api.include_router(dashboard.dev_router)
    app.include_router(api)

    @app.get("/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok", "env": settings.app_env}

    return app


app = create_app()
