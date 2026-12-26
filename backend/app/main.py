"""FastAPI application factory."""

from __future__ import annotations

import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.v1 import demographics, events, featured, geocode, health, imagery, parcels
from app.config import get_settings
from app.logging_config import configure_logging

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application."""
    settings = get_settings()
    configure_logging(settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        logger.info(
            "Plotline API starting",
            extra={"env": settings.app_env, "log_level": settings.log_level},
        )
        from app.services import stac as stac_service

        stac_service.schedule_startup_mint()
        yield
        from app.db import close_async_redis
        from app.services import stac as stac_service

        await imagery.close_clients()
        await stac_service.close_clients()
        await close_async_redis()

    app = FastAPI(
        title="Plotline API",
        description="Geospatial Time Machine — explore how any US location has changed over time.",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # ── Middleware ────────────────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        # No cookie or session auth anywhere in the API, so credentialed
        # requests have nothing to carry — and allowing them constrains
        # allow_origins to never be a wildcard.
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
        # A browser shows a page on another origin only the response headers
        # listed here, and the page and this API are two origins. The page
        # waits as long as a refusal's Retry-After says before it asks again
        # (the imagery list's 503, admission's 503); unexposed, the header
        # reaches the browser and not the page (STATUS.md ES-1).
        expose_headers=["Retry-After"],
    )

    # ── Routers ───────────────────────────────────────────────────────────────
    app.include_router(health.router, prefix="/api/v1", tags=["health"])
    app.include_router(geocode.router, prefix="/api/v1", tags=["geocode"])
    app.include_router(parcels.router, prefix="/api/v1", tags=["parcels"])
    app.include_router(imagery.router, prefix="/api/v1", tags=["imagery"])
    app.include_router(demographics.router, prefix="/api/v1", tags=["demographics"])
    app.include_router(events.router, prefix="/api/v1", tags=["events"])
    app.include_router(featured.router, prefix="/api/v1", tags=["featured"])

    # ── Static files ──────────────────────────────────────────────────────────
    os.makedirs(settings.static_dir, exist_ok=True)
    app.mount("/static", StaticFiles(directory=settings.static_dir), name="static")

    return app


app = create_app()
