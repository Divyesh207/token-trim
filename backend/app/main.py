"""FastAPI application factory. Every public route lives under /api, /r or /og."""

from fastapi import FastAPI

from app import __version__
from app.api.routes import engine, health, intake
from app.core.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    is_prod = settings.is_production
    app = FastAPI(
        title="TokenTrim API",
        version=__version__,
        docs_url=None if is_prod else "/api/docs",
        redoc_url=None,
        openapi_url=None if is_prod else "/api/openapi.json",
    )
    app.include_router(health.router, prefix="/api")
    app.include_router(engine.router, prefix="/api")
    app.include_router(intake.router, prefix="/api")
    return app


app = create_app()
