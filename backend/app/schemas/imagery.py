"""Pydantic schemas for imagery timeline endpoints."""

from __future__ import annotations

import uuid
from datetime import date, datetime

from pydantic import BaseModel


class TriggerTimelineResponse(BaseModel):
    """Response when triggering a new timeline fetch."""

    timeline_request_id: uuid.UUID
    # Set when `timeline_request_id` is a finished run and another run for the
    # parcel is queued or processing above it. The page polls it and loads
    # its data again when it ends (STATUS.md RT-1).
    refresh_request_id: uuid.UUID | None = None


class TimelineRequestTaskResponse(BaseModel):
    """Per-source task status within a timeline request."""

    source: str
    status: str
    # NULL since migration 0014 — a task that ran no queries because the
    # address is outside the adapter's jurisdiction has no count to report,
    # and readers must render that as "not asked", not as zero.
    items_found: int | None = None
    # Property-only, NULL elsewhere. 'not_covered' and 'no_adapter' are both
    # "we did not ask"; the UI must render them as that, not as zero records
    # and not as an error.
    coverage: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error_message: str | None = None

    model_config = {"from_attributes": True}


class TimelineRequestResponse(BaseModel):
    """Full timeline request status including per-source breakdown."""

    id: uuid.UUID
    parcel_id: uuid.UUID | None
    status: str
    created_at: datetime
    completed_at: datetime | None = None
    error_message: str | None = None
    tasks: list[TimelineRequestTaskResponse] = []
    # For a failed full run, what a new visit will do (RT-3). `retries_exhausted`
    # false with no `retry_at`: a visit starts a new run now. With a `retry_at`:
    # a visit starts one from that time on. `retries_exhausted` true: no visit
    # starts one. Both null for any other run. A page reading an API that
    # predates them sees neither, and that API did retry at every visit.
    retry_at: datetime | None = None
    retries_exhausted: bool | None = None

    model_config = {"from_attributes": True}


class ImagerySnapshotResponse(BaseModel):
    """A single imagery snapshot for display in the timeline."""

    id: uuid.UUID
    source: str
    capture_date: date
    cog_url: str
    # One entry per stored mosaic tile, in stored order: entry N-1 is the tile
    # `?cog=N` renders. Null where the tile could not be signed for this
    # response (STATUS.md TM-7).
    additional_cog_urls: list[str | None] | None = None
    bbox: list[float] | None = None
    thumbnail_url: str | None = None
    resolution_m: float | None = None
    cloud_cover_pct: float | None = None
    stac_item_id: str
    stac_collection: str
    # Names the picture behind `id`, which survives a replaced scene. The page
    # sends it back as `?scene=` on every tile request (STATUS.md NV-07).
    scene_key: str | None = None

    model_config = {"from_attributes": True}


class ImageryListResponse(BaseModel):
    """All imagery snapshots for a parcel, optionally filtered."""

    parcel_id: uuid.UUID
    snapshots: list[ImagerySnapshotResponse]
    # Rows the parcel serves that are missing from `snapshots` because their
    # URLs could not be signed for this response. When every row is withheld
    # the list answers 503 instead (STATUS.md NV-10).
    withheld: int = 0
