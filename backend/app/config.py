"""Application configuration via pydantic-settings.

All settings are read from environment variables (or a .env file).
Validation happens at startup — missing required vars raise a clear error.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration object. Instantiated once via get_settings()."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ───────────────────────────────────────────────────────────
    app_env: Literal["development", "staging", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    # ── Build identity ────────────────────────────────────────────────────────
    # Baked into the image (ARG → ENV) and reported by /api/v1/health, so what
    # is running in production is readable rather than inferred from image
    # build dates. Both default to "unknown": a build that didn't pass them
    # must still boot and still pass its health check.
    git_sha: str = "unknown"
    built_at: str = "unknown"

    # ── Database ──────────────────────────────────────────────────────────────
    database_url: str = Field(
        ...,
        description="PostgreSQL connection string, e.g. postgresql://user:pass@host:5432/db",
    )

    # ── Redis / Celery ────────────────────────────────────────────────────────
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection string",
    )

    # ── CORS ──────────────────────────────────────────────────────────────────
    # Must be a JSON array in the environment: ["http://localhost:5173"]
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    # ── External APIs ─────────────────────────────────────────────────────────
    census_api_key: str | None = None
    census_api_timeout: float = 30.0  # seconds — Census data API
    census_geocoder_url: str = (
        "https://geocoding.geo.census.gov/geocoder/geographies/onelineaddress"
    )
    census_geocoder_timeout: float = 20.0  # seconds — Census API is genuinely slow

    # ── Socrata (county open data) ────────────────────────────────────────────
    socrata_app_token: str | None = None  # Optional; increases rate limit 1K→10K/hr

    # ── Parcel deduplication ──────────────────────────────────────────────────
    parcel_dedup_radius_meters: float = 50.0

    # ── Backfill ──────────────────────────────────────────────────────────────
    # A parcel whose census or property source keeps failing would otherwise
    # re-run the whole five-source pipeline on every single page view. This is
    # the minimum age of the last attempt before another backfill is allowed.
    backfill_cooldown_hours: float = 6.0

    # ── Rate limiting ─────────────────────────────────────────────────────────
    # Per-IP limits on the endpoints that fan out to external APIs and the
    # Celery worker. Disabled in tests.
    rate_limit_enabled: bool = True

    # ── Admission control (security audit SEC-2) ──────────────────────────────
    # Per-IP limits are the only limits otherwise, and 10/min/IP across a
    # handful of IPs outruns the single worker (median run 42 s, concurrency
    # 2 ≈ 170 runs/hour). These bound new work globally; existing parcels
    # stay fully browsable either way — see services/admission.py.
    #
    # ACCEPT_NEW_PARCELS=false is the kill switch: refuses new parcel
    # creation and new pipeline dispatch without a code change.
    accept_new_parcels: bool = True
    # Cap on queued + processing timeline requests before new work is
    # refused with a 503. 30 ≈ a 10-minute wait for the last one in line at
    # today's drain rate — past that, queueing is a worse answer than a
    # polite refusal.
    max_inflight_timeline_requests: int = 30
    # Slots the cap holds back from non-user work. A ledger-driven backfill
    # can find work on most of the fleet, and at the gate a backfill request
    # and a first-time visitor's geocode were indistinguishable until
    # TimelineRequest.origin existed — but only the geocode's refusal is a
    # 503 someone is looking at. backfill/heal are refused at
    # (cap - reserve); user requests still get the whole cap.
    user_admission_reserve: int = 5

    # ── Worker sleep (SL-9) ───────────────────────────────────────────────────
    # Where the API asks Fly's proxy to start the worker: the worker app's
    # Flycast address (fly.toml). Unset, no wake is sent, which is right for
    # local runs, for tests, and for scripts on the worker's own machine.
    worker_wake_url: str | None = None
    # The worker stops itself after this many idle minutes. Unset, it never
    # stops itself. Stage 1 leaves it unset everywhere.
    worker_idle_exit_minutes: float | None = Field(default=None, gt=0)

    # ── Planetary Computer SAS signing ────────────────────────────────────────
    # The signing endpoint limits request *rate*, not volume. Unbounded
    # asyncio.gather over a parcel's Landsat years produced ~1 request per
    # 185ms and 21 consecutive 429s in production, silently dropping 20 of
    # 43 years. Cap concurrent signs and retry 429s rather than treating
    # them as "item is broken".
    pc_signing_concurrency: int = 4
    pc_signing_attempts: int = 4

    # ── Imagery / Titiler ─────────────────────────────────────────────────────
    titiler_url: str = "http://titiler:80"
    # Sent as ?access_token= on every Titiler request when set. Must equal
    # TITILER_API_GLOBAL_ACCESS_TOKEN on the Titiler app; unset means the
    # request is byte-identical to before the token existed, which is what
    # lets the API deploy first and Titiler take the token afterwards
    # (docs/audits/2026-08-security-audit/DEPLOY-SEC-1.md).
    titiler_access_token: str | None = None
    # Internal URL Titiler uses to call back to the API (for signed STAC items).
    # In Docker Compose this resolves via service-name DNS.
    api_internal_url: str = "http://api:8000"

    # ── Static assets (pre-rendered featured previews, etc.) ──────────────────
    # Relative by default so it resolves under the process cwd — /app/static_data
    # in the container (WORKDIR=/app), backend/static_data when running tests
    # from the backend/ directory. Override with STATIC_DIR env var.
    static_dir: str = "static_data"

    @field_validator("worker_wake_url")
    @classmethod
    def validate_worker_wake_url(cls, v: str | None) -> str | None:
        if not v:
            return None
        if not v.startswith(("http://", "https://")):
            raise ValueError("WORKER_WAKE_URL must be an http(s) URL")
        return v

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, v: str) -> str:
        if not v.startswith(("postgresql", "postgres")):
            raise ValueError("DATABASE_URL must be a PostgreSQL connection string")
        # Normalize shorthand schemes to the full form with psycopg2 driver
        v = v.replace("postgresql+asyncpg://", "postgresql://")
        v = v.replace("postgres://", "postgresql://")
        # psycopg2 uses 'sslmode', not 'ssl'
        v = v.replace("?ssl=true", "?sslmode=require")
        v = v.replace("&ssl=true", "&sslmode=require")
        v = v.replace("?ssl=require", "?sslmode=require")
        v = v.replace("&ssl=require", "&sslmode=require")
        return v


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance. Inject via FastAPI Depends()."""
    return Settings()
