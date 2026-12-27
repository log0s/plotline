"""Tests for the imagery service and API endpoints."""

from __future__ import annotations

import logging
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch
from urllib.parse import parse_qsl, urlparse

import httpx
import pytest
from fastapi.testclient import TestClient
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from .conftest import seed_served_scene

# ── Imagery service unit tests ─────────────────────────────────────────────────


def _insert_parcel(db: Session, parcel_id: uuid.UUID, addr: str = "Test St") -> None:
    """Insert a minimal parcel row using raw SQL (no PostGIS needed)."""
    from sqlalchemy import text

    db.execute(
        text(
            "INSERT INTO parcels (id, address, latitude, longitude, point) "
            "VALUES (:id, :addr, :lat, :lng, :pt)"
        ),
        {
            "id": str(parcel_id),
            "addr": addr,
            "lat": 39.7,
            "lng": -105.0,
            "pt": "POINT(-105.0 39.7)",
        },
    )
    db.commit()


def test_get_or_create_reuses_inflight_request(db: Session) -> None:
    """A queued/processing request is reused — no duplicate pipeline."""
    from app.services.imagery import get_or_create_timeline_request

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id)

    first, created_first = get_or_create_timeline_request(db, parcel_id)
    second, created_second = get_or_create_timeline_request(db, parcel_id)

    assert created_first is True
    assert created_second is False
    assert second.id == first.id


def test_get_or_create_reuses_complete_request(db: Session) -> None:
    from app.services.imagery import (
        get_or_create_timeline_request,
        update_timeline_request_status,
    )

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id)

    first, _ = get_or_create_timeline_request(db, parcel_id)
    update_timeline_request_status(db, first, "complete")

    second, created = get_or_create_timeline_request(db, parcel_id)
    assert created is False
    assert second.id == first.id


def test_get_or_create_replaces_failed_request(db: Session) -> None:
    from app.services.imagery import (
        get_or_create_timeline_request,
        update_timeline_request_status,
    )

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id)

    first, _ = get_or_create_timeline_request(db, parcel_id)
    update_timeline_request_status(db, first, "failed", error_message="boom")

    second, created = get_or_create_timeline_request(db, parcel_id)
    assert created is True
    assert second.id != first.id


def test_get_or_create_takes_over_stale_inflight(db: Session) -> None:
    """An in-flight request untouched past the hard time limit is replaced."""
    from sqlalchemy import text

    from app.models.parcels import TimelineRequest
    from app.services.imagery import get_or_create_timeline_request

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id)

    first, _ = get_or_create_timeline_request(db, parcel_id)
    db.execute(
        text("UPDATE timeline_requests SET updated_at = '2020-01-01 00:00:00' WHERE id = :id"),
        {"id": first.id.hex},
    )
    db.commit()
    db.expire_all()

    second, created = get_or_create_timeline_request(db, parcel_id)
    assert created is True
    assert second.id != first.id

    db.expire_all()
    stale = db.get(TimelineRequest, first.id)
    assert stale is not None
    assert stale.status == "failed"


def test_dispatch_timeline_task_marks_failed_when_broker_down(db: Session) -> None:
    """A broker outage at dispatch must not leave the request 'queued'
    forever — the client would poll it indefinitely."""
    from kombu.exceptions import OperationalError

    from app.services.imagery import (
        dispatch_timeline_task,
        get_or_create_timeline_request,
    )

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id)
    request, _ = get_or_create_timeline_request(db, parcel_id)

    with patch("app.tasks.timeline.fetch_imagery_timeline") as mock_task:
        mock_task.apply_async.side_effect = OperationalError("broker down")
        queued = dispatch_timeline_task(db, request)

    assert queued is False
    assert request.status == "failed"


def test_create_request_tasks_idempotent(db: Session) -> None:
    """Re-running the orchestrator (Celery redelivery) must not duplicate
    task rows — existing rows are reset to queued instead."""
    from sqlalchemy import text

    from app.services.imagery import (
        create_request_tasks,
        get_or_create_timeline_request,
        update_request_task,
    )

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id)
    request, _ = get_or_create_timeline_request(db, parcel_id)

    tasks = create_request_tasks(db, request.id, ["naip", "landsat"])
    update_request_task(db, tasks[0], "failed", error_message="boom")

    tasks_again = create_request_tasks(db, request.id, ["naip", "landsat"])

    count = db.execute(
        text("SELECT COUNT(*) FROM timeline_request_tasks WHERE timeline_request_id = :rid"),
        {"rid": request.id.hex},
    ).scalar()
    assert count == 2
    assert all(t.status == "queued" for t in tasks_again)
    assert all(t.error_message is None for t in tasks_again)


# ``upsert_imagery_snapshot``'s own insert and dedup tests lived here until the
# ADR 0001 step-4 cutover deleted the function. Their replacements are
# ``test_scene_dual_write.py``'s test_one_item_selected_by_two_parcels_is_one_
# scene_row (the insert-vs-lookup half of ``_ensure_scene``, which is what
# "returns True on insert, False on conflict" was really asserting) and
# test_a_changed_selection_updates_the_row_in_place (the upsert half). Named
# rather than merely deleted, per NORM-20: coverage that moves should be
# traceable, and coverage that is simply gone should be visible as gone.


# ``get_imagery_snapshots``' own sorted/source-filter tests lived here until
# the ADR 0001 step-3 cutover deleted the function. Their replacements are
# ``test_read_cutover.py``'s test_the_listing_serves_parcel_scenes_and_not_
# imagery_snapshots (capture_date ASC) and test_the_listing_filters_read_the_
# new_tables_columns (source and date-window filters), which assert the same
# behaviour against the read that now serves it.


# ── Timeline request API tests ─────────────────────────────────────────────────


def test_trigger_timeline_404_unknown_parcel(client: TestClient) -> None:
    """Triggering a timeline for a non-existent parcel returns 404."""
    unknown_id = uuid.uuid4()
    resp = client.post(f"/api/v1/parcels/{unknown_id}/timeline")
    assert resp.status_code == 404


def test_get_timeline_request_404_unknown(client: TestClient) -> None:
    """Fetching an unknown timeline request returns 404."""
    resp = client.get(f"/api/v1/timeline-requests/{uuid.uuid4()}")
    assert resp.status_code == 404


def test_list_imagery_404_unknown_parcel(client: TestClient) -> None:
    """Fetching imagery for a non-existent parcel returns 404."""
    resp = client.get(f"/api/v1/parcels/{uuid.uuid4()}/imagery")
    assert resp.status_code == 404


def test_list_imagery_empty_returns_empty_list(client: TestClient, db: Session) -> None:
    """Fetching imagery for a parcel with no snapshots returns empty list."""
    from sqlalchemy import text

    parcel_id = uuid.uuid4()
    db.execute(
        text(
            "INSERT INTO parcels (id, address, latitude, longitude, point) "
            "VALUES (:id, :addr, :lat, :lng, :pt)"
        ),
        {
            "id": str(parcel_id),
            "addr": "Empty Ave",
            "lat": 39.0,
            "lng": -104.0,
            "pt": "POINT(-104.0 39.0)",
        },
    )
    db.commit()

    # Mock the sign URL calls (list_imagery is async and signs URLs)
    with patch("app.api.v1.imagery.stac_service.sign_pc_url", new_callable=AsyncMock) as mock_sign:
        mock_sign.side_effect = lambda url, **_kwargs: url  # identity
        resp = client.get(f"/api/v1/parcels/{parcel_id}/imagery")

    assert resp.status_code == 200
    data = resp.json()
    assert data["parcel_id"] == str(parcel_id)
    assert data["snapshots"] == []


def test_list_imagery_caps_rendered_preview_thumbnails(client: TestClient, db: Session) -> None:
    """rendered_preview thumbnails come back size-capped and unsigned.

    Uncapped, preview.png renders the full scene (~1 MB) for a 64px card,
    and signing one is a wasted round-trip — the SAS endpoint returns it
    unchanged.
    """
    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id, "Preview St")
    preview = (
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png"
        "?collection=naip&item=naip_2020_item&assets=image&format=png"
    )
    seed_served_scene(
        db,
        parcel_id=parcel_id,
        source="naip",
        capture_date=date(2020, 7, 15),
        stac_item_id="naip_2020_item",
        stac_collection="naip",
        cog_url="https://example.com/naip.tif",
        thumbnail_url=preview,
        resolution_m=1.0,
    )

    with patch("app.api.v1.imagery.stac_service.sign_pc_url", new_callable=AsyncMock) as mock_sign:
        mock_sign.side_effect = lambda url, **_kwargs: url
        resp = client.get(f"/api/v1/parcels/{parcel_id}/imagery")

    assert resp.status_code == 200
    thumb = resp.json()["snapshots"][0]["thumbnail_url"]
    assert "max_size=128" in thumb
    assert preview not in [call.args[0] for call in mock_sign.call_args_list]


# ── Backfill eligibility ──────────────────────────────────────────────────────


def _backfill_setup(
    db: Session,
    property_status: str,
    age_hours: float = 24.0,
    coverage: str | None = None,
) -> tuple[object, object]:
    """Insert a completed request whose property task has the given status.

    ``age_hours`` is how long ago the request was created — backfill is
    suppressed inside the cooldown window, so the default puts it safely
    outside.

    The parcel is a stand-in rather than an ORM load — the real model selects
    its PostGIS geometry column, which SQLite can't evaluate.
    """
    from datetime import UTC, datetime, timedelta
    from types import SimpleNamespace

    from app.models.parcels import TimelineRequest, TimelineRequestTask

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id, "1437 Bannock St")

    # Inserted through the ORM so the UUID columns are bound the same way the
    # service's lookups bind them.
    req = TimelineRequest(
        id=uuid.uuid4(),
        parcel_id=parcel_id,
        status="complete",
        created_at=datetime.now(UTC) - timedelta(hours=age_hours),
    )
    db.add(req)
    for source, status in (("property", property_status), ("usgs_topo", "complete")):
        db.add(
            TimelineRequestTask(
                id=uuid.uuid4(),
                timeline_request_id=req.id,
                coverage=coverage if source == "property" else None,
                source=source,
                status=status,
                items_found=0,
            )
        )
    db.commit()

    parcel = SimpleNamespace(id=parcel_id, census_tract_id=None, county="Denver", state_fips="08")
    return parcel, req


def test_backfill_ignores_a_county_name_from_another_state(db: Session) -> None:
    """NV-01, the backfill caller: a failed task for Denver County, New York
    is not Colorado's to retry.

    Delete-the-fix: look the adapter up by ``parcel.county`` alone and the
    failed task dispatches a refetch.
    """
    from app.services.imagery import maybe_refetch_for_backfill

    parcel, req = _backfill_setup(db, "failed")
    parcel.state_fips = "36"

    assert maybe_refetch_for_backfill(db, parcel, req) is None


def test_backfill_retries_failed_property_task(db: Session) -> None:
    """A property task left failed by a county portal outage must be retried
    on the next visit — otherwise the outage is permanent for that parcel."""
    from app.services.imagery import maybe_refetch_for_backfill

    parcel, req = _backfill_setup(db, "failed")

    assert maybe_refetch_for_backfill(db, parcel, req) is not None


def test_backfill_suppressed_inside_the_cooldown(db: Session) -> None:
    """A failed source inside the cooldown window does not re-dispatch.

    Without this, every page view of a parcel with one persistently failing
    source re-runs the whole five-source pipeline.
    """
    from app.services.imagery import maybe_refetch_for_backfill

    parcel, req = _backfill_setup(db, "failed", age_hours=1.0)

    assert maybe_refetch_for_backfill(db, parcel, req) is None


def test_backfill_resumes_outside_the_cooldown(db: Session) -> None:
    """The same parcel becomes eligible again once the window has passed."""
    from app.services.imagery import maybe_refetch_for_backfill

    parcel, req = _backfill_setup(db, "failed", age_hours=7.0)

    assert maybe_refetch_for_backfill(db, parcel, req) is not None


def test_backfill_leaves_complete_property_task_alone(db: Session) -> None:
    """A genuine 'no records at this address' result is not refetched."""
    from app.services.imagery import maybe_refetch_for_backfill

    parcel, req = _backfill_setup(db, "complete")

    assert maybe_refetch_for_backfill(db, parcel, req) is None


def test_backfill_retries_a_partial_property_task(db: Session) -> None:
    """A task that lost some of its county queries has a known hole a later
    visit can honestly try to close — the same reason 'failed' is retried.

    Delete-the-fix: drop ``"partial"`` from the status tuple in
    ``maybe_refetch_for_backfill`` and this returns None, leaving the thin
    history in place with nothing that would ever revisit it.
    """
    from app.services.imagery import maybe_refetch_for_backfill

    parcel, req = _backfill_setup(db, "partial")

    assert maybe_refetch_for_backfill(db, parcel, req) is not None


def _set_property_query_counts(db: Session, req: object, run: int, failed: int) -> None:
    from app.models.parcels import TimelineRequestTask

    task = (
        db.query(TimelineRequestTask)
        .filter_by(timeline_request_id=req.id, source="property")  # type: ignore[attr-defined]  # req is the ORM row
        .one()
    )
    task.queries_run, task.queries_failed = run, failed
    db.commit()


def test_backfill_retries_a_partial_task_that_lost_a_query(db: Session) -> None:
    """The failed half of 'partial', with its counts on the row."""
    from app.services.imagery import maybe_refetch_for_backfill

    parcel, req = _backfill_setup(db, "partial")
    _set_property_query_counts(db, req, run=3, failed=1)

    assert maybe_refetch_for_backfill(db, parcel, req) is not None


def test_backfill_does_not_ask_again_for_an_answer_that_was_only_cut(db: Session) -> None:
    """NEW-3: every query answered and one answer was cut at the page bound.

    The same pages asked again end at the same bound, so a run started for
    it is a full run for nothing, at every visit after the cooldown until
    the retry limit. Delete-the-fix: drop ``not cut_only`` from the trigger
    and this returns a request.
    """
    from app.services.imagery import maybe_refetch_for_backfill

    parcel, req = _backfill_setup(db, "partial")
    _set_property_query_counts(db, req, run=3, failed=0)

    assert maybe_refetch_for_backfill(db, parcel, req) is None


def test_backfill_never_retries_a_not_covered_property_task(db: Session) -> None:
    """A jurisdiction gap is not a transient one.

    The county is not the permit authority for the address; re-asking would
    dispatch a full-scope request on every page view, forever, and get the
    same answer every time. Only a deploy — a new adapter, or a changed
    coverage rule — can move it.

    Delete-the-fix: remove the ``covered`` guard from
    ``maybe_refetch_for_backfill`` and this returns a request, because
    'skipped' is on the retry list.
    """
    from app.services.imagery import maybe_refetch_for_backfill

    parcel, req = _backfill_setup(db, "skipped", coverage="not_covered")

    assert maybe_refetch_for_backfill(db, parcel, req) is None


# ── Selection reconciliation ──────────────────────────────────────────────────
#
# Rewritten onto ``parcel_scenes``/``scenes`` by ADR 0001 step 4. Three of the
# tests that were here could not be migrated because their **fixtures** stopped
# being representable, which is a finding rather than a chore: they seeded two
# or more rows for one (parcel, source, period) — a state
# ``UNIQUE (parcel_id, source, group_key)`` now forbids — in order to prove the
# reconciler cleaned it up afterwards. That whole mechanism is gone: a
# superseding pick is an upsert of the one row for the period, so the duplicate
# state never exists to be cleaned. Where their coverage went:
#
# * two Landsat rows for 1987, one deleted → the period's single row is
#   repointed instead; ``test_reconcile_replaces_a_revalidated_landsat_scene``
#   below asserts that, and ``test_scenes_schema.py``'s
#   test_second_row_for_one_period_is_rejected asserts the state is now
#   impossible rather than merely cleaned.
# * three NAIP tiles as three rows for 2020 → one row carrying two
#   ``mosaic_scene_ids``; ``test_reconcile_keeps_every_tile_of_a_naip_mosaic``
#   asserts the tiles survive in that shape.
# * four Sentinel-2 rows across 2020 (G3's shape, seeded deliberately) →
#   unrepresentable; ``test_reconcile_year_scope_supersedes_an_earlier_capture``
#   keeps the property that a year-scoped pick supersedes an earlier capture in
#   the same year.


def _persist(
    db: Session,
    parcel_id: uuid.UUID,
    source: str,
    item_id: str,
    day: str,
    *,
    scope: str = "year",
    mosaic_cog_urls: tuple[str, ...] = (),
) -> uuid.UUID:
    """Seed one served period, in the only shape there is."""
    from app.services.imagery import encode_group_key

    captured = date.fromisoformat(day)
    return seed_served_scene(
        db,
        parcel_id=parcel_id,
        source=source,
        capture_date=captured,
        stac_item_id=item_id,
        stac_collection=source,
        cog_url=f"https://example.com/{item_id}.tif",
        group_key=encode_group_key(scope, captured),
        mosaic_cog_urls=mosaic_cog_urls,
    )


def _sel(source: str, item_id: str, day: str) -> object:
    """The selection form the reconciler takes: one item, as the pipeline has it.

    ``collection`` matches ``_persist``'s so a re-selection of a seeded item
    resolves to the scene already there rather than cataloguing a second row
    for the same id under a different collection — which would let an
    assertion about item ids pass for the wrong reason.
    """
    from app.services.imagery import SelectedScene

    return SelectedScene(
        source=source,
        collection=source,
        item_id=item_id,
        capture_date=date.fromisoformat(day),
        cog_url=f"https://example.com/{item_id}.tif",
    )


def _item_ids(db: Session, parcel_id: uuid.UUID, source: str) -> set[str]:
    """The item each served period of ``source`` resolves to."""
    from sqlalchemy import text

    rows = db.execute(
        text(
            "SELECT s.item_id FROM parcel_scenes ps JOIN scenes s ON s.id = ps.scene_id"
            " WHERE ps.parcel_id = :p AND ps.source = :s"
        ),
        {"p": str(parcel_id), "s": source},
    ).all()
    return {r.item_id for r in rows}


def _group_keys(db: Session, parcel_id: uuid.UUID, source: str) -> set[str]:
    from sqlalchemy import text

    rows = db.execute(
        text("SELECT group_key FROM parcel_scenes WHERE parcel_id = :p AND source = :s"),
        {"p": str(parcel_id), "s": source},
    ).all()
    return {r.group_key for r in rows}


def test_reconcile_replaces_a_revalidated_landsat_scene(db: Session) -> None:
    """A re-run picks a different scene for the same year, and the row moves.

    The original scenario: Landsat band re-validation rejects A and selects B
    for 1987. Under the old shape that inserted B alongside A — the conflict
    target was (parcel, item) — and the reconciler deleted A afterwards. Under
    the normalized shape 1987 is one row, so B *replaces* A in it, and the
    thing to assert is that the row is repointed rather than duplicated.

    Delete-the-fix: remove ``_write_selection_shapes``' UPDATE branch (make
    ``unchanged`` always True) and the row still names A.
    """
    from app.services.imagery import reconcile_source_snapshots

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id)
    served_id = _persist(db, parcel_id, "landsat", "LT05_A_1987", "1987-06-01")

    superseded = reconcile_source_snapshots(
        db, parcel_id, "landsat", [_sel("landsat", "LT05_B_1987", "1987-07-04")]
    )

    assert superseded == 1
    assert _item_ids(db, parcel_id, "landsat") == {"LT05_B_1987"}
    # One row, and the *same* row: replacement keeps the primary key, which is
    # what stops the API's served ids churning on every re-validation.
    assert _group_keys(db, parcel_id, "landsat") == {"1987"}
    still = db.execute(
        text("SELECT count(*) FROM parcel_scenes WHERE id = :id"), {"id": str(served_id)}
    ).scalar()
    assert still == 1


def test_reconcile_keeps_every_tile_of_a_naip_mosaic(db: Session) -> None:
    """NAIP's greedy selector returns several items for one year.

    They are one served period carrying two ``mosaic_scene_ids``, not three
    rows. Re-selecting the same mosaic must leave the period alone entirely —
    including its tile references, which a replacement that rewrote
    ``scene_id`` and forgot the array would silently empty.
    """
    from app.services.imagery import SelectedScene, reconcile_source_snapshots

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id)
    _persist(
        db,
        parcel_id,
        "naip",
        "naip_2020_nw",
        "2020-08-01",
        mosaic_cog_urls=(
            "https://example.com/naip_2020_ne.tif",
            "https://example.com/naip_2020_sw.tif",
        ),
    )
    before = db.execute(
        text("SELECT mosaic_scene_ids FROM parcel_scenes WHERE parcel_id = :p"),
        {"p": str(parcel_id)},
    ).scalar()

    primary = SelectedScene(
        source="naip",
        collection="naip",
        item_id="naip_2020_nw",
        capture_date=date(2020, 8, 1),
        cog_url="https://example.com/naip_2020_nw.tif",
        mosaic=(
            SelectedScene(
                source="naip",
                collection="naip",
                item_id="naip_2020_nw_t1",
                capture_date=date(2020, 8, 1),
                cog_url="https://example.com/naip_2020_ne.tif",
            ),
            SelectedScene(
                source="naip",
                collection="naip",
                item_id="naip_2020_nw_t2",
                capture_date=date(2020, 8, 1),
                cog_url="https://example.com/naip_2020_sw.tif",
            ),
        ),
    )
    superseded = reconcile_source_snapshots(db, parcel_id, "naip", [primary])

    assert superseded == 0
    assert _item_ids(db, parcel_id, "naip") == {"naip_2020_nw"}
    after = db.execute(
        text("SELECT mosaic_scene_ids FROM parcel_scenes WHERE parcel_id = :p"),
        {"p": str(parcel_id)},
    ).scalar()
    assert after == before, "an unchanged re-selection must not rewrite the mosaic"


def test_reconcile_leaves_years_this_run_did_not_select(db: Session) -> None:
    """A chunk_by_year source skips years whose STAC search failed. Those
    years are absent from the selection but their data is still good."""
    from app.services.imagery import reconcile_source_snapshots

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id)
    _persist(db, parcel_id, "landsat", "LT05_1987", "1987-06-01")
    _persist(db, parcel_id, "landsat", "LC08_2015", "2015-06-01")

    # Only 2015 came back this run
    superseded = reconcile_source_snapshots(
        db, parcel_id, "landsat", [_sel("landsat", "LC08_2015", "2015-06-01")]
    )

    assert superseded == 0
    assert _item_ids(db, parcel_id, "landsat") == {"LT05_1987", "LC08_2015"}


def test_reconcile_with_empty_selection_deletes_nothing(db: Session) -> None:
    """A search that returned nothing must not wipe the parcel."""
    from app.services.imagery import reconcile_source_snapshots

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id)
    _persist(db, parcel_id, "landsat", "LT05_1987", "1987-06-01")

    assert reconcile_source_snapshots(db, parcel_id, "landsat", []) == 0
    assert _item_ids(db, parcel_id, "landsat") == {"LT05_1987"}


def test_reconcile_scopes_its_work_to_one_source(db: Session) -> None:
    """A Landsat run must not touch the parcel's NAIP rows."""
    from app.services.imagery import reconcile_source_snapshots

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id)
    _persist(db, parcel_id, "naip", "naip_1987", "1987-08-01")
    _persist(db, parcel_id, "landsat", "LT05_A_1987", "1987-06-01")

    reconcile_source_snapshots(
        db, parcel_id, "landsat", [_sel("landsat", "LT05_B_1987", "1987-07-04")]
    )

    assert _item_ids(db, parcel_id, "naip") == {"naip_1987"}
    assert _item_ids(db, parcel_id, "landsat") == {"LT05_B_1987"}


# ── Reconciliation scope: usgs_topo groups by decade, not year ───────────────


def test_reconcile_topo_replaces_a_sheet_from_the_same_decade(db: Session) -> None:
    """select_topo_items picks one sheet per decade, so a replacement can
    carry a different publication year. Year-scoping would miss it."""
    from app.services.imagery import reconcile_source_snapshots

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id)
    _persist(db, parcel_id, "usgs_topo", "tnm-1954-sheet", "1954-01-01", scope="decade")

    # Re-run selects a different 1950s sheet — same decade, different year
    superseded = reconcile_source_snapshots(
        db,
        parcel_id,
        "usgs_topo",
        [_sel("usgs_topo", "tnm-1957-sheet", "1957-01-01")],
        scope="decade",
    )

    assert superseded == 1
    assert _item_ids(db, parcel_id, "usgs_topo") == {"tnm-1957-sheet"}
    assert _group_keys(db, parcel_id, "usgs_topo") == {"1950s"}


def test_reconcile_topo_leaves_decades_this_run_did_not_select(db: Session) -> None:
    """A TNM search that came back without the 1900s must not delete them."""
    from app.services.imagery import reconcile_source_snapshots

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id)
    _persist(db, parcel_id, "usgs_topo", "tnm-1906-sheet", "1906-01-01", scope="decade")
    _persist(db, parcel_id, "usgs_topo", "tnm-1965-sheet", "1965-01-01", scope="decade")

    superseded = reconcile_source_snapshots(
        db,
        parcel_id,
        "usgs_topo",
        [_sel("usgs_topo", "tnm-1965-sheet", "1965-01-01")],
        scope="decade",
    )

    assert superseded == 0
    assert _item_ids(db, parcel_id, "usgs_topo") == {"tnm-1906-sheet", "tnm-1965-sheet"}


def test_reconcile_topo_empty_selection_deletes_nothing(db: Session) -> None:
    from app.services.imagery import reconcile_source_snapshots

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id)
    _persist(db, parcel_id, "usgs_topo", "tnm-1954-sheet", "1954-01-01", scope="decade")

    assert reconcile_source_snapshots(db, parcel_id, "usgs_topo", [], scope="decade") == 0
    assert _item_ids(db, parcel_id, "usgs_topo") == {"tnm-1954-sheet"}


def test_reconcile_topo_does_not_touch_other_sources(db: Session) -> None:
    """A decade-wide replacement is broad — it must still stop at the source."""
    from app.services.imagery import reconcile_source_snapshots

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id)
    _persist(db, parcel_id, "landsat", "LT05_1957", "1957-06-01")
    _persist(db, parcel_id, "naip", "naip_1957", "1957-08-01")
    _persist(db, parcel_id, "usgs_topo", "tnm-1954-sheet", "1954-01-01", scope="decade")

    reconcile_source_snapshots(
        db,
        parcel_id,
        "usgs_topo",
        [_sel("usgs_topo", "tnm-1957-sheet", "1957-01-01")],
        scope="decade",
    )

    assert _item_ids(db, parcel_id, "usgs_topo") == {"tnm-1957-sheet"}
    assert _item_ids(db, parcel_id, "landsat") == {"LT05_1957"}
    assert _item_ids(db, parcel_id, "naip") == {"naip_1957"}


def test_reconcile_year_scope_would_miss_a_cross_year_topo_replacement(db: Session) -> None:
    """Guards the investigation's finding: scope has to match the selector.

    **The consequence of getting it wrong changed with the shape, and this
    test now asserts the new one.** Under the old table a year-scoped topo run
    left the superseded sheet in place — one stale row. Under
    ``parcel_scenes`` the stored ``group_key`` is the decade the row was
    written under, so a year-scoped run compares ``'1950s'`` against
    ``'1957'``, matches nothing, leaves the sheet — *and then inserts a second
    row keyed ``'1957'``*. One decade, two cards. The unique constraint cannot
    catch it, because the two rows genuinely differ in ``group_key``: it is a
    mismatch between two encodings of the same period, not a duplicate of one.
    STATUS.md NORM-33.
    """
    from app.services.imagery import reconcile_source_snapshots

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id)
    _persist(db, parcel_id, "usgs_topo", "tnm-1954-sheet", "1954-01-01", scope="decade")

    superseded = reconcile_source_snapshots(
        db,
        parcel_id,
        "usgs_topo",
        [_sel("usgs_topo", "tnm-1957-sheet", "1957-01-01")],
        scope="year",
    )

    assert superseded == 0
    assert _item_ids(db, parcel_id, "usgs_topo") == {"tnm-1954-sheet", "tnm-1957-sheet"}
    assert _group_keys(db, parcel_id, "usgs_topo") == {"1950s", "1957"}


def test_reconcile_year_scope_supersedes_an_earlier_capture(db: Session) -> None:
    """Sentinel-2 selects per year, so one pick supersedes the whole year.

    The February row and the September pick are one group under year scope, so
    the September item takes the row. Under the old ``scope="quarter"`` the
    February row sat in a group the run never selected and survived — which is
    how Green Valley Ranch came to hold two rows for one quarter and four for
    one year (G3). That state is unrepresentable now; what is still worth
    asserting is that a year-scoped pick reaches a capture from a different
    month of the same year, and stops at the year boundary.
    """
    from app.services.imagery import reconcile_source_snapshots

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id)
    _persist(db, parcel_id, "sentinel2", "S2_2020Q1", "2020-02-10")
    _persist(db, parcel_id, "sentinel2", "S2_2021", "2021-09-02")

    superseded = reconcile_source_snapshots(
        db,
        parcel_id,
        "sentinel2",
        [_sel("sentinel2", "S2_2020Q3_new", "2020-09-02")],
        scope="year",
    )

    assert superseded == 1
    assert _item_ids(db, parcel_id, "sentinel2") == {"S2_2020Q3_new", "S2_2021"}
    assert _group_keys(db, parcel_id, "sentinel2") == {"2020", "2021"}


def test_reconcile_quarter_scope_still_buckets_by_quarter(db: Session) -> None:
    """``SELECTION_SCOPES["quarter"]`` has no caller since S2 moved to year.

    Kept as a pin on the lambda itself so a future sub-annual source
    inherits a bucket rule that is known to work, not one that rotted
    unobserved.
    """
    from app.services.imagery import reconcile_source_snapshots

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id)
    _persist(db, parcel_id, "sentinel2", "S2_2020Q1", "2020-02-10", scope="quarter")
    _persist(db, parcel_id, "sentinel2", "S2_2020Q3_old", "2020-08-10", scope="quarter")

    superseded = reconcile_source_snapshots(
        db,
        parcel_id,
        "sentinel2",
        [_sel("sentinel2", "S2_2020Q3_new", "2020-09-02")],
        scope="quarter",
    )

    assert superseded == 1
    assert _item_ids(db, parcel_id, "sentinel2") == {"S2_2020Q1", "S2_2020Q3_new"}
    assert _group_keys(db, parcel_id, "sentinel2") == {"2020Q1", "2020Q3"}


# ── Tile-proxy input bounds and STAC fetch allowlist ──────────────────────────


def test_tile_proxy_rejects_out_of_range_zoom(client: TestClient) -> None:
    """z outside 0–24 is rejected at the boundary, not forwarded to Titiler."""
    snapshot_id = uuid.uuid4()
    assert client.get(f"/api/v1/imagery/{snapshot_id}/tiles/50/1/1").status_code == 422
    assert client.get(f"/api/v1/imagery/{snapshot_id}/tiles/-1/1/1").status_code == 422


def test_tile_proxy_rejects_negative_tile_index(client: TestClient) -> None:
    """Negative x/y are rejected at the boundary."""
    snapshot_id = uuid.uuid4()
    assert client.get(f"/api/v1/imagery/{snapshot_id}/tiles/10/-1/1").status_code == 422
    assert client.get(f"/api/v1/imagery/{snapshot_id}/tiles/10/1/-1").status_code == 422


def test_stac_host_allowlist() -> None:
    """Only the Planetary Computer host may be fetched for STAC items."""
    from app.api.v1.imagery import _is_allowed_stac_host

    assert _is_allowed_stac_host(
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/"
        "landsat-c2-l2/items/LT05_L2SP_033033_19870704_02_T1"
    )
    assert not _is_allowed_stac_host("https://evil.example.com/api/stac/v1/items/x")
    assert not _is_allowed_stac_host("http://169.254.169.254/latest/meta-data/")
    # A host that merely ends with the allowed name must not pass.
    assert not _is_allowed_stac_host("https://planetarycomputer.microsoft.com.evil.test/x")


# ── Signing failures never leak an unsigned href ─────────────────────────────

_BLOB_URL = "https://landsateuwest.blob.core.windows.net/landsat-c2/naip_2020.tif"


# These seed the *normalized* shape, because the id the tile proxy, warmup and
# the STAC callback resolve is a ``parcel_scenes`` id since the ADR 0001
# step-3 cutover. Seeding ``imagery_snapshots`` here would leave every test
# below looking up an id no serving read can resolve — which is exactly what
# these helpers did before the cutover, and how the cutover found them.
def _insert_snapshot(db: Session, parcel_id: uuid.UUID, source: str, cog_url: str) -> uuid.UUID:
    return seed_served_scene(
        db,
        parcel_id=parcel_id,
        source=source,
        capture_date=date(2020, 7, 15),
        stac_item_id=f"{source}_2020_item",
        stac_collection="naip" if source == "naip" else "landsat-c2-l2",
        cog_url=cog_url,
        resolution_m=1.0,
    )


def _insert_topo_snapshot(db: Session, parcel_id: uuid.UUID, cog_url: str) -> uuid.UUID:
    return seed_served_scene(
        db,
        parcel_id=parcel_id,
        source="usgs_topo",
        capture_date=date(1954, 1, 1),
        stac_item_id="tnm-1954-sheet",
        stac_collection="usgs_topo",
        cog_url=cog_url,
        resolution_m=2.0,
    )


def test_topo_tile_on_an_unlisted_host_is_refused(client: TestClient, db: Session) -> None:
    """N5: the topo URL comes straight out of TNM's `urls.GeoTIFF`, unsigned.

    Nothing else inspects it — `_proxy_cog_tile` is called with `sign=False`
    for usgs_topo — so this check is the only thing between a stored value
    and Titiler fetching an attacker-chosen host from inside the network.
    Delete-the-fix: drop the `_refuse_unlisted_host` call at
    `api/imagery.py:486` and the request reaches Titiler.
    """
    from app.api.v1.imagery import _snapshot_cache

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id, "Topo Ln")
    snapshot_id = _insert_topo_snapshot(db, parcel_id, "https://evil.example.com/topo.tif")
    _snapshot_cache.clear()

    with patch("app.api.v1.imagery._get_titiler_client") as mock_titiler:
        resp = client.get(f"/api/v1/imagery/{snapshot_id}/tiles/12/100/200")

    assert resp.status_code == 502
    assert "evil.example.com" not in resp.text
    mock_titiler.assert_not_called()


def test_topo_tile_on_the_tnm_host_is_served(client: TestClient, db: Session) -> None:
    """The positive control: `prd-tnm.s3.amazonaws.com` is the real TNM host.

    Verified against production 2026-08-27: 1183 `usgs_topo`
    `imagery_snapshots` rows, one distinct host, this one. Without this half
    the refusal above would also pass with the allowlist emptied.
    """
    from app.api.v1.imagery import _snapshot_cache

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id, "Quad St")
    url = "https://prd-tnm.s3.amazonaws.com/StagedProducts/Maps/HistoricalTopo/GeoTIFF/x.tif"
    snapshot_id = _insert_topo_snapshot(db, parcel_id, url)
    _snapshot_cache.clear()

    upstream = MagicMock()
    upstream.status_code = 200
    upstream.content = b"tile"
    upstream.headers = {"content-type": "image/png"}
    titiler = MagicMock()
    titiler.get = AsyncMock(return_value=upstream)

    with patch("app.api.v1.imagery._get_titiler_client", return_value=titiler):
        resp = client.get(f"/api/v1/imagery/{snapshot_id}/tiles/12/100/200")

    assert resp.status_code == 200
    assert titiler.get.await_args.kwargs["params"]["url"] == url


def test_tile_proxy_502s_when_signing_fails(client: TestClient, db: Session) -> None:
    """A terminal signing failure 502s instead of handing Titiler an
    unsigned href — which Planetary Computer rejects with a 409 that
    surfaces to the user as a broken tile."""
    import httpx

    from app.api.v1.imagery import _snapshot_cache

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id, "Unsigned Ave")
    snapshot_id = _insert_snapshot(db, parcel_id, "naip", _BLOB_URL)
    _snapshot_cache.clear()

    with (
        patch("app.api.v1.imagery.stac_service.sign_pc_url", new_callable=AsyncMock) as mock_sign,
        patch("app.api.v1.imagery._get_titiler_client") as mock_titiler,
    ):
        mock_sign.side_effect = httpx.RequestError("signer unreachable")
        resp = client.get(f"/api/v1/imagery/{snapshot_id}/tiles/12/100/200")

    assert resp.status_code == 502
    assert "blob.core.windows.net" not in resp.text
    assert _BLOB_URL not in resp.text
    mock_titiler.assert_not_called()


def test_signed_stac_item_502s_when_band_signing_fails(client: TestClient, db: Session) -> None:
    """One unsignable band fails the whole item rather than serving a
    private blob href Titiler can only 409 on."""
    import httpx

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id, "Band St")
    stac_url = (
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/"
        "landsat-c2-l2/items/LT05_2020"
    )
    snapshot_id = _insert_snapshot(db, parcel_id, "landsat", stac_url)

    item = {
        "id": "LT05_2020",
        "assets": {band: {"href": f"{_BLOB_URL}#{band}"} for band in ("red", "green", "blue")},
    }
    fetch_client = AsyncMock()
    fetch_client.get.return_value = httpx.Response(
        200, json=item, request=httpx.Request("GET", stac_url)
    )

    async def _sign(url: str, **_kwargs: object) -> str:
        if url.endswith("#green"):
            raise httpx.HTTPStatusError(
                "429",
                request=httpx.Request("GET", url),
                response=httpx.Response(429, request=httpx.Request("GET", url)),
            )
        return f"{url}?sig=ok"

    with (
        patch("app.api.v1.imagery._get_stac_fetch_client", return_value=fetch_client),
        patch("app.api.v1.imagery.stac_service.sign_pc_url", side_effect=_sign),
    ):
        resp = client.get(f"/api/v1/imagery/{snapshot_id}/stac")

    assert resp.status_code == 502
    assert "blob.core.windows.net" not in resp.text


# ── The Landsat STAC callback URL rotates with its SAS token ─────────────────

_LANDSAT_STAC_URL = (
    "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_2020"
)


def _landsat_snapshot(db: Session, street: str) -> uuid.UUID:
    from app.api.v1.imagery import _snapshot_cache

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id, street)
    snapshot_id = _insert_snapshot(db, parcel_id, "landsat", _LANDSAT_STAC_URL)
    _snapshot_cache.clear()
    return snapshot_id


def _titiler_url_param(mock_titiler: MagicMock) -> str:
    params = mock_titiler.return_value.get.await_args.kwargs["params"]
    return str(params["url"])


def _stac_query(url: str) -> dict[str, str]:
    return dict(parse_qsl(urlparse(url).query))


def _ok_titiler() -> MagicMock:
    client = MagicMock()
    client.get = AsyncMock(
        return_value=httpx.Response(
            200,
            content=b"tile",
            headers={"content-type": "image/png"},
            request=httpx.Request("GET", "http://titiler/x"),
        )
    )
    return client


def test_landsat_tile_url_carries_token_expiry(client: TestClient, db: Session) -> None:
    """Titiler keys its STAC item cache on this URL, so it must name the
    token expiry the callback will embed."""
    snapshot_id = _landsat_snapshot(db, "Expiry Way")

    with (
        patch("app.api.v1.imagery._get_titiler_client") as mock_titiler,
        patch(
            "app.api.v1.imagery.stac_service.container_token_expiry",
            new_callable=AsyncMock,
            return_value="2026-08-12T05:00:40Z",
        ),
    ):
        mock_titiler.return_value = _ok_titiler()
        resp = client.get(f"/api/v1/imagery/{snapshot_id}/tiles/14/4757/6457")
        url = _titiler_url_param(mock_titiler)

    assert resp.status_code == 200
    assert urlparse(url).path == f"/api/v1/imagery/{snapshot_id}/stac"
    assert _stac_query(url)["v"] == "2026-08-12T05:00:40Z"


def test_landsat_tile_url_changes_when_token_rotates(client: TestClient, db: Session) -> None:
    """The regression test: a constant URL let Titiler serve a cached item
    whose SAS token had expired, which surfaced as a 502."""
    snapshot_id = _landsat_snapshot(db, "Rotation Rd")
    urls = []

    for expiry in ("2026-08-12T05:00:40Z", "2026-08-12T05:45:40Z"):
        with (
            patch("app.api.v1.imagery._get_titiler_client") as mock_titiler,
            patch(
                "app.api.v1.imagery.stac_service.container_token_expiry",
                new_callable=AsyncMock,
                return_value=expiry,
            ),
        ):
            mock_titiler.return_value = _ok_titiler()
            client.get(f"/api/v1/imagery/{snapshot_id}/tiles/14/4757/6457")
            urls.append(_titiler_url_param(mock_titiler))

    assert urls[0] != urls[1]


@pytest.mark.parametrize(
    "failure",
    [
        httpx.RequestError("signer unreachable"),
        RedisError("connection lost"),
        OSError("socket closed"),
    ],
    ids=["signer-down", "redis-down", "socket-error"],
)
def test_landsat_tile_falls_back_to_time_bucket_when_expiry_unavailable(
    client: TestClient, db: Session, caplog: pytest.LogCaptureFixture, failure: Exception
) -> None:
    """Computing a cache key must never fail a tile the callback could serve.

    Every dependency of the versioning step — the signer, Redis, the socket
    under it — degrades to a wall-clock bucket and a warning, not a 502.
    """
    snapshot_id = _landsat_snapshot(db, "Fallback Ave")

    with (
        caplog.at_level(logging.WARNING, logger="app.api.v1.imagery"),
        patch("app.api.v1.imagery._get_titiler_client") as mock_titiler,
        patch(
            "app.api.v1.imagery.stac_service.container_token_expiry",
            new_callable=AsyncMock,
            side_effect=failure,
        ),
    ):
        mock_titiler.return_value = _ok_titiler()
        resp = client.get(f"/api/v1/imagery/{snapshot_id}/tiles/14/4757/6457")
        url = _titiler_url_param(mock_titiler)

    assert resp.status_code == 200
    from app.api.v1.imagery import _STAC_URL_BUCKET_S

    assert _stac_query(url)["v"] == f"t{int(time.time()) // _STAC_URL_BUCKET_S}"
    assert "Landsat SAS token expiry unavailable" in caplog.text


def test_landsat_tile_versions_url_when_token_has_no_expiry(
    client: TestClient, db: Session
) -> None:
    """A token with no ``se`` yields None, not an exception — still version it."""
    snapshot_id = _landsat_snapshot(db, "No Expiry Ln")

    with (
        patch("app.api.v1.imagery._get_titiler_client") as mock_titiler,
        patch(
            "app.api.v1.imagery.stac_service.container_token_expiry",
            new_callable=AsyncMock,
            return_value=None,
        ),
    ):
        mock_titiler.return_value = _ok_titiler()
        resp = client.get(f"/api/v1/imagery/{snapshot_id}/tiles/14/4757/6457")
        url = _titiler_url_param(mock_titiler)

    assert resp.status_code == 200
    from app.api.v1.imagery import _STAC_URL_BUCKET_S

    assert _stac_query(url)["v"] == f"t{int(time.time()) // _STAC_URL_BUCKET_S}"


def test_warmup_uses_the_same_stac_url_as_the_tile_proxy(client: TestClient, db: Session) -> None:
    """Warming a different URL than tiles read primes a key nothing uses —
    and leaves the first tile paying the cold fetch anyway."""
    snapshot_id = _landsat_snapshot(db, "Warmup Walk")
    urls = []

    for path in ("tiles/14/4757/6457", "warmup"):
        with (
            patch("app.api.v1.imagery._get_titiler_client") as mock_titiler,
            patch(
                "app.api.v1.imagery.stac_service.container_token_expiry",
                new_callable=AsyncMock,
                return_value="2026-08-12T05:00:40Z",
            ),
        ):
            mock_titiler.return_value = _ok_titiler()
            method = client.post if path == "warmup" else client.get
            method(f"/api/v1/imagery/{snapshot_id}/{path}")
            urls.append(_titiler_url_param(mock_titiler))

    assert urls[0] == urls[1]


def test_signed_stac_item_cache_control_tracks_token_expiry(
    client: TestClient, db: Session
) -> None:
    """The item goes stale the moment its token does, so it must say so."""
    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id, "Freshness Ct")
    snapshot_id = _insert_snapshot(db, parcel_id, "landsat", _LANDSAT_STAC_URL)

    item = {
        "id": "LT05_2020",
        "assets": {
            band: {"href": f"https://landsateuwest.blob.core.windows.net/landsat-c2/{band}.tif"}
            for band in ("red", "green", "blue")
        },
    }
    fetch_client = AsyncMock()
    fetch_client.get.return_value = httpx.Response(
        200, json=item, request=httpx.Request("GET", _LANDSAT_STAC_URL)
    )

    def _sign_expiring_at(expiry: datetime) -> object:
        async def _sign(url: str, **_kwargs: object) -> str:
            return f"{url}?se={expiry.strftime('%Y-%m-%dT%H:%M:%SZ')}&sig=ok"

        return _sign

    live = datetime.now(UTC) + timedelta(minutes=30)
    with (
        patch("app.api.v1.imagery._get_stac_fetch_client", return_value=fetch_client),
        patch("app.api.v1.imagery.stac_service.sign_pc_url", side_effect=_sign_expiring_at(live)),
    ):
        fresh = client.get(f"/api/v1/imagery/{snapshot_id}/stac")

    max_age = int(fresh.headers["cache-control"].split("max-age=")[1])
    assert 0 < max_age <= 30 * 60 - 300

    dead = datetime.now(UTC) - timedelta(minutes=1)
    with (
        patch("app.api.v1.imagery._get_stac_fetch_client", return_value=fetch_client),
        patch("app.api.v1.imagery.stac_service.sign_pc_url", side_effect=_sign_expiring_at(dead)),
    ):
        stale = client.get(f"/api/v1/imagery/{snapshot_id}/stac")

    assert stale.headers["cache-control"] == "no-store"


def test_list_imagery_omits_snapshots_it_cannot_sign(client: TestClient, db: Session) -> None:
    """An unsignable snapshot is left out of the listing, not returned with
    a private blob URL the browser could only fail on."""
    import httpx

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id, "Partial Way")
    good_url = "https://example.blob.core.windows.net/good.tif"
    seed_served_scene(
        db,
        parcel_id=parcel_id,
        source="naip",
        capture_date=date(2018, 7, 15),
        stac_item_id="naip_2018",
        stac_collection="naip",
        cog_url=good_url,
        resolution_m=1.0,
    )
    _insert_snapshot(db, parcel_id, "sentinel2", _BLOB_URL)

    async def _sign(url: str, **_kwargs: object) -> str:
        if url == _BLOB_URL:
            raise httpx.RequestError("signer unreachable")
        return f"{url}?sig=ok"

    with patch("app.api.v1.imagery.stac_service.sign_pc_url", side_effect=_sign):
        resp = client.get(f"/api/v1/parcels/{parcel_id}/imagery")

    assert resp.status_code == 200
    snapshots = resp.json()["snapshots"]
    assert [s["cog_url"] for s in snapshots] == [f"{good_url}?sig=ok"]
    assert _BLOB_URL not in resp.text
    # NV-10. Delete-the-fix: stop counting the row that was left out.
    assert resp.json()["withheld"] == 1


async def _signer_down(url: str, **_kwargs: object) -> str:
    raise httpx.RequestError("signer unreachable")


def test_list_imagery_is_503_when_nothing_could_be_signed(client: TestClient, db: Session) -> None:
    """NV-10: a parcel with imagery and a signer that is down is not a parcel
    with no imagery. "Failed" and "zero" are different answers.

    Delete-the-fix: remove the raise and this is a 200 with an empty list,
    which the page reads as "No historical imagery found".
    """
    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id, "Signer Down Rd")
    _insert_snapshot(db, parcel_id, "naip", _BLOB_URL)

    with patch("app.api.v1.imagery.stac_service.sign_pc_url", side_effect=_signer_down):
        resp = client.get(f"/api/v1/parcels/{parcel_id}/imagery")

    assert resp.status_code == 503
    assert "try again" in resp.json()["detail"].lower()
    assert _BLOB_URL not in resp.text


def test_list_imagery_serves_what_needs_no_signature_and_counts_the_rest(
    client: TestClient, db: Session
) -> None:
    """Topo sheets are public files. A dead signer withholds the aerial and
    still lists the sheet, with the count."""
    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id, "Mixed Ave")
    _insert_snapshot(db, parcel_id, "naip", _BLOB_URL)
    topo_url = "https://prd-tnm.s3.amazonaws.com/StagedProducts/Maps/HistoricalTopo/x.tif"
    _insert_topo_snapshot(db, parcel_id, topo_url)

    with patch("app.api.v1.imagery.stac_service.sign_pc_url", side_effect=_signer_down):
        resp = client.get(f"/api/v1/parcels/{parcel_id}/imagery")

    assert resp.status_code == 200
    assert [s["source"] for s in resp.json()["snapshots"]] == ["usgs_topo"]
    assert resp.json()["withheld"] == 1


def test_list_imagery_withholds_nothing_when_everything_signs(
    client: TestClient, db: Session
) -> None:
    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id, "Fine St")
    _insert_snapshot(db, parcel_id, "naip", _BLOB_URL)

    with patch("app.api.v1.imagery.stac_service.sign_pc_url", new_callable=AsyncMock) as sign:
        sign.side_effect = lambda url, **_kwargs: f"{url}?sig=ok"
        resp = client.get(f"/api/v1/parcels/{parcel_id}/imagery")

    assert resp.status_code == 200
    assert resp.json()["withheld"] == 0


# ── Stranded-work janitor ────────────────────────────────────────────────────


def _stranded_setup(
    db: Session,
    *,
    request_status: str,
    task_status: str,
    age_minutes: float,
) -> tuple[uuid.UUID, uuid.UUID]:
    """Insert a request of the given age with one task row under it."""
    from datetime import UTC, datetime, timedelta

    from app.models.parcels import TimelineRequest, TimelineRequestTask

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id, "Stranded Rd")
    stamp = datetime.now(UTC) - timedelta(minutes=age_minutes)
    req = TimelineRequest(
        id=uuid.uuid4(),
        parcel_id=parcel_id,
        status=request_status,
        created_at=stamp,
        updated_at=stamp,
    )
    db.add(req)
    db.add(
        TimelineRequestTask(
            id=uuid.uuid4(),
            timeline_request_id=req.id,
            source="landsat",
            status=task_status,
            items_found=0,
        )
    )
    db.commit()
    return req.id, parcel_id


def _reload(db: Session, request_id: uuid.UUID) -> tuple[str, str]:
    from app.models.parcels import TimelineRequest, TimelineRequestTask

    db.expire_all()
    req = db.get(TimelineRequest, request_id)
    task = (
        db.query(TimelineRequestTask)
        .filter(TimelineRequestTask.timeline_request_id == request_id)
        .one()
    )
    assert req is not None
    return req.status, task.status


def test_janitor_fails_a_stale_processing_request(db: Session) -> None:
    """A request left processing past the hard time limit is failed, and its
    task rows with it — an OOM kill never runs the timeout handler."""
    from app.services.imagery import sweep_stranded_work

    request_id, _ = _stranded_setup(
        db, request_status="processing", task_status="processing", age_minutes=90
    )

    assert sweep_stranded_work(db) == (1, 0)

    from app.models.parcels import TimelineRequest

    assert _reload(db, request_id) == ("failed", "failed")
    req = db.get(TimelineRequest, request_id)
    assert req is not None
    assert req.error_message == "Stranded: worker died mid-task (janitor)"


def test_janitor_leaves_a_fresh_request_alone(db: Session) -> None:
    """Work that started minutes ago is running, not stranded."""
    from app.services.imagery import sweep_stranded_work

    request_id, _ = _stranded_setup(
        db, request_status="processing", task_status="processing", age_minutes=5
    )

    assert sweep_stranded_work(db) == (0, 0)
    assert _reload(db, request_id) == ("processing", "processing")


def test_janitor_fails_task_rows_orphaned_under_a_terminal_request(db: Session) -> None:
    """The shape actually found in production: the request is already failed
    (soft-limit handler, or a later stale takeover) while a task row under it
    is still processing. Nothing else ever closes those rows, and backfill
    cannot see the source as failed while they sit open."""
    from app.services.imagery import sweep_stranded_work

    request_id, _ = _stranded_setup(
        db, request_status="failed", task_status="processing", age_minutes=1440
    )

    assert sweep_stranded_work(db) == (0, 1)
    assert _reload(db, request_id) == ("failed", "failed")


def test_janitor_leaves_task_rows_under_a_just_finished_request(db: Session) -> None:
    """A request that completed seconds ago may still be mid-write."""
    from app.services.imagery import sweep_stranded_work

    request_id, _ = _stranded_setup(
        db, request_status="complete", task_status="queued", age_minutes=2
    )

    assert sweep_stranded_work(db) == (0, 0)
    assert _reload(db, request_id) == ("complete", "queued")


def test_janitor_runs_on_worker_startup() -> None:
    """The sweep is wired to worker_ready — a worker that was OOM-killed
    heals its own stranded rows on the next boot, with no separate script."""
    from celery.signals import worker_ready

    from app.tasks.celery_app import sweep_stranded_work as hook

    connected = [ref() if callable(ref) else ref for _, ref in worker_ready.receivers]
    assert any(getattr(r, "__name__", None) == hook.__name__ for r in connected)


def test_janitor_startup_hook_survives_a_database_outage() -> None:
    """A database hiccup at boot must not stop the worker starting."""
    from sqlalchemy.exc import OperationalError

    from app.tasks.celery_app import sweep_stranded_work as hook

    with patch(
        "app.services.imagery.sweep_stranded_work",
        side_effect=OperationalError("x", {}, Exception()),
    ):
        hook()


# ── Titiler access token (security audit SEC-1) ─────────────────────────────


def _settings_with_token(token: str | None) -> MagicMock:
    from app.config import Settings

    return Settings(
        database_url="postgresql://test:test@localhost/test",
        titiler_url="http://titiler",
        titiler_access_token=token,
    )


def test_titiler_params_unset_is_byte_identical() -> None:
    """With no token configured the request Titiler sees is exactly today's.

    This property is what makes the deploy ordering safe: the API can ship
    first, and a Titiler that does not yet enforce a token sees no change.
    """
    from app.services.titiler import titiler_params

    params = {"url": "https://x/y.tif", "bidx": [1, 2, 3]}
    assert titiler_params(_settings_with_token(None), params) == params
    assert titiler_params(_settings_with_token(""), params) == params
    assert "access_token" not in titiler_params(_settings_with_token(None), params)


def test_titiler_params_appends_token_when_set() -> None:
    from app.services.titiler import titiler_params

    out = titiler_params(_settings_with_token("s3cret"), {"url": "https://x/y.tif"})
    assert out == {"url": "https://x/y.tif", "access_token": "s3cret"}


def test_every_titiler_call_site_sends_the_token(client: TestClient, db: Session) -> None:
    """Tile proxy (COG and STAC) and warmup (COG and STAC) all carry access_token."""
    from app.config import get_settings

    client.app.dependency_overrides[get_settings] = lambda: _settings_with_token("s3cret")  # type: ignore[attr-defined]  # TestClient.app is typed as the ASGI protocol, not FastAPI
    landsat_id = _landsat_snapshot(db, "Token Way")
    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id, "Token Ave")
    naip_id = _insert_snapshot(db, parcel_id, "naip", _NAIP_BLOB_URL)

    calls = [
        (f"/api/v1/imagery/{landsat_id}/tiles/14/4757/6457", "get"),
        (f"/api/v1/imagery/{naip_id}/tiles/14/4757/6457", "get"),
        (f"/api/v1/imagery/{landsat_id}/warmup", "post"),
        (f"/api/v1/imagery/{naip_id}/warmup", "post"),
    ]
    for path, method in calls:
        with (
            patch("app.api.v1.imagery._get_titiler_client") as mock_titiler,
            patch(
                "app.api.v1.imagery.stac_service.sign_pc_url",
                new_callable=AsyncMock,
                return_value=_NAIP_BLOB_URL + "?sig=x",
            ),
            patch(
                "app.api.v1.imagery.stac_service.container_token_expiry",
                new_callable=AsyncMock,
                return_value="2026-08-12T05:00:40Z",
            ),
        ):
            mock_titiler.return_value = _ok_titiler()
            resp = getattr(client, method)(path)
            params = mock_titiler.return_value.get.await_args.kwargs["params"]
        assert resp.status_code in (200, 204), path
        assert params.get("access_token") == "s3cret", path


# ── Outbound host allowlist at the Titiler boundary (security audit P5) ─────

_NAIP_BLOB_URL = "https://naipeuwest.blob.core.windows.net/naip/v002/co/2021/x.tif"


def test_tile_proxy_refuses_non_allowlisted_cog_host(client: TestClient, db: Session) -> None:
    """A stored cog_url on an unknown host never reaches Titiler's url= or the signer."""
    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id, "Evil St")
    snapshot_id = _insert_snapshot(db, parcel_id, "naip", "https://evil.example.com/x.tif")

    with (
        patch("app.api.v1.imagery._get_titiler_client") as mock_titiler,
        patch("app.api.v1.imagery.stac_service.sign_pc_url", new_callable=AsyncMock) as sign,
    ):
        tile = client.get(f"/api/v1/imagery/{snapshot_id}/tiles/14/4757/6457")
        warm = client.post(f"/api/v1/imagery/{snapshot_id}/warmup")

    assert tile.status_code == 502
    assert warm.status_code == 204
    sign.assert_not_awaited()
    mock_titiler.assert_not_called()


# ── Declared scope: sources, origin, and what counts as the current request ──


def _scoped_request(
    db: Session,
    parcel_id: uuid.UUID,
    sources: list[str],
    *,
    status: str = "complete",
    origin: str = "backfill",
    age_hours: float = 1.0,
) -> object:
    from app.models.parcels import TimelineRequest

    req = TimelineRequest(
        id=uuid.uuid4(),
        parcel_id=parcel_id,
        status=status,
        sources=sources,
        origin=origin,
        created_at=datetime.now(UTC) - timedelta(hours=age_hours),
    )
    db.add(req)
    db.commit()
    return req


def test_a_request_declares_full_scope_by_default(db: Session) -> None:
    from app.models.parcels import TimelineRequest
    from app.services.imagery import get_or_create_timeline_request

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id)

    request, _ = get_or_create_timeline_request(db, parcel_id)

    assert request.sources == list(TimelineRequest.FULL_SCOPE)
    assert request.origin == "user"


def test_normalize_sources_dedupes_sorts_and_rejects_unknowns() -> None:
    """The cardinality test for "full scope" is only sound if this is."""
    from app.services.imagery import FULL_SCOPE, normalize_sources

    assert normalize_sources(None) == list(FULL_SCOPE)
    assert normalize_sources(["naip", "naip", "census"]) == ["census", "naip"]
    with pytest.raises(ValueError, match="Unknown timeline source"):
        normalize_sources(["naip", "landsat_8"])
    with pytest.raises(ValueError, match="at least one source"):
        normalize_sources([])


def test_scoped_request_never_becomes_the_parcels_current_request(db: Session) -> None:
    """INVESTIGATION §2.2a, trigger 6, traced through the new query.

    Before this filter: a census-only backfill is the parcel's newest
    queued/complete request, so ``_find_reusable_request`` hands it to
    ``maybe_refetch_for_backfill``, which finds no ``usgs_topo`` task row on
    it, fires trigger 6, and dispatches a full pipeline — on every page view,
    forever. Delete the ``full_scope_clause`` line from
    ``_find_reusable_request`` and this test fails on the id assertion.
    """
    from app.services.imagery import (
        _find_reusable_request,
        get_or_create_timeline_request,
        update_timeline_request_status,
    )

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id)
    full, _ = get_or_create_timeline_request(db, parcel_id)
    update_timeline_request_status(db, full, "complete")

    scoped = _scoped_request(db, parcel_id, ["census"], age_hours=0.0)

    current = _find_reusable_request(db, parcel_id)
    assert current is not None
    assert current.id == full.id, "a scoped request must never be the current one"
    assert current.id != scoped.id


def test_a_scoped_request_does_not_trigger_a_full_backfill(db: Session) -> None:
    """The same scenario one level up: the trigger cannot see the scoped run."""
    from types import SimpleNamespace

    from app.services.imagery import (
        create_request_tasks,
        get_or_create_timeline_request,
        maybe_refetch_for_backfill,
        update_timeline_request_status,
    )

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id)
    full, _ = get_or_create_timeline_request(db, parcel_id)
    create_request_tasks(db, full.id, ["usgs_topo", "property"])
    update_timeline_request_status(db, full, "complete")
    _scoped_request(db, parcel_id, ["census"], age_hours=0.0)

    parcel = SimpleNamespace(id=parcel_id, census_tract_id=None, county=None)
    assert maybe_refetch_for_backfill(db, parcel, full) is None


def test_a_partial_request_is_reusable_like_a_complete_one(db: Session) -> None:
    from app.services.imagery import (
        _find_reusable_request,
        get_or_create_timeline_request,
        update_timeline_request_status,
    )

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id)
    request, _ = get_or_create_timeline_request(db, parcel_id)
    update_timeline_request_status(db, request, "partial")

    found = _find_reusable_request(db, parcel_id)
    assert found is not None and found.id == request.id


def test_losing_the_race_to_a_scoped_request_reuses_it(
    committing_db: sessionmaker[Session],
) -> None:
    """``uq_timeline_requests_parcel_inflight`` does not care about scope.

    A scoped backfill holds the parcel's one in-flight slot, so the loser of
    that race has to be able to find it. Point ``_create_queued_request``'s
    recovery at ``_find_reusable_request`` — which is scope-filtered — and
    the lookup returns None and the IntegrityError is re-raised.

    ``committing_db`` rather than ``db``: the recovery path runs after a
    ``rollback()``, and the rollback-per-test fixture would take the racing
    request with it, so the race could not be staged at all.
    """
    from app.services.imagery import _create_queued_request

    parcel_id = uuid.uuid4()
    with committing_db() as db:
        _insert_parcel(db, parcel_id)
        inflight = _scoped_request(db, parcel_id, ["landsat"], status="queued", age_hours=0.0)
        inflight_id = inflight.id  # type: ignore[attr-defined]  # _scoped_request returns a TimelineRequest

    with committing_db() as db:
        request, created = _create_queued_request(db, parcel_id)

    assert created is False
    assert request.id == inflight_id


# ── A stranded request must not keep its parcel's in-flight slot (DS-1) ──────
#
# ``committing_db`` throughout: the takeover runs after the rollback that
# follows the lost race, which the rollback-per-test fixture cannot stage.


def _strand(
    db: Session,
    parcel_id: uuid.UUID,
    sources: list[str],
    *,
    status: str = "queued",
    age_hours: float = 24.0,
) -> uuid.UUID:
    """An in-flight request last touched ``age_hours`` ago, with one open task row."""
    from app.models.parcels import TimelineRequest, TimelineRequestTask

    stamp = datetime.now(UTC) - timedelta(hours=age_hours)
    holder = TimelineRequest(
        id=uuid.uuid4(),
        parcel_id=parcel_id,
        status=status,
        sources=sources,
        origin="backfill",
        created_at=stamp,
        updated_at=stamp,
    )
    db.add(holder)
    db.add(
        TimelineRequestTask(
            id=uuid.uuid4(),
            timeline_request_id=holder.id,
            source=sources[0],
            status=status,
            items_found=0,
        )
    )
    db.commit()
    return holder.id


def _inflight_ids(db: Session, parcel_id: uuid.UUID) -> list[uuid.UUID]:
    from app.models.parcels import TimelineRequest

    db.expire_all()
    return [
        r.id
        for r in db.query(TimelineRequest).filter(TimelineRequest.parcel_id == parcel_id)
        if r.status in ("queued", "processing")
    ]


def test_a_page_visit_replaces_a_stranded_scoped_request(
    committing_db: sessionmaker[Session],
) -> None:
    """The parcel's only request is a backfill that died. The stale takeover
    in ``get_or_create_timeline_request`` cannot see it, because it looks for
    full-scope requests, so the visitor was handed the dead one to poll."""
    from app.services.imagery import FULL_SCOPE, get_or_create_timeline_request

    parcel_id = uuid.uuid4()
    with committing_db() as db:
        _insert_parcel(db, parcel_id)
        stranded_id = _strand(db, parcel_id, ["landsat"])

    with committing_db() as db:
        request, created = get_or_create_timeline_request(db, parcel_id)

        assert created is True
        assert request.id != stranded_id
        assert request.sources == list(FULL_SCOPE)
        assert _reload(db, stranded_id) == ("failed", "failed")
        assert _inflight_ids(db, parcel_id) == [request.id]


def test_a_requeue_script_replaces_a_stranded_request(
    committing_db: sessionmaker[Session],
) -> None:
    """``create_queued_request_waiting`` is how all three requeue scripts
    enqueue. It reported a request that died hours ago as "already in
    flight" and skipped the parcel."""
    from app.services.imagery import FULL_SCOPE, create_queued_request_waiting

    parcel_id = uuid.uuid4()
    with committing_db() as db:
        _insert_parcel(db, parcel_id)
        stranded_id = _strand(db, parcel_id, list(FULL_SCOPE), status="processing")

    with committing_db() as db:
        request, created = create_queued_request_waiting(db, parcel_id, deadline=0.0)

        assert created is True
        assert request.origin == "heal"
        assert _reload(db, stranded_id) == ("failed", "failed")
        assert _inflight_ids(db, parcel_id) == [request.id]


def test_a_backfill_replaces_a_stranded_scoped_request(
    committing_db: sessionmaker[Session],
) -> None:
    """A backfill that died used to suppress every later backfill for its
    parcel as "another request is in flight"."""
    from app.services.imagery import maybe_refetch_for_backfill

    with committing_db() as db:
        parcel, complete, _ = _ledger_backfill_parcel(db)
        stranded_id = _strand(db, parcel.id, ["landsat"])  # type: ignore[attr-defined]  # SimpleNamespace stands in for Parcel

        new_req = maybe_refetch_for_backfill(db, parcel, complete)  # type: ignore[arg-type]  # as above

        assert new_req is not None
        assert new_req.sources == ["landsat"]
        assert _reload(db, stranded_id) == ("failed", "failed")


def test_a_page_visit_takeover_fails_the_task_rows_too(db: Session) -> None:
    """The full-scope takeover already replaced the request. It left the
    task rows in flight under a failed request, for the janitor to find."""
    from app.services.imagery import get_or_create_timeline_request

    stranded_id, parcel_id = _stranded_setup(
        db, request_status="processing", task_status="processing", age_minutes=60
    )

    request, created = get_or_create_timeline_request(db, parcel_id)

    assert created is True
    assert request.id != stranded_id
    assert _reload(db, stranded_id) == ("failed", "failed")


def test_a_live_holder_is_still_reused(committing_db: sessionmaker[Session]) -> None:
    from app.services.imagery import _create_queued_request

    parcel_id = uuid.uuid4()
    with committing_db() as db:
        _insert_parcel(db, parcel_id)
        live_id = _strand(db, parcel_id, ["landsat"], age_hours=0.5)

    with committing_db() as db:
        request, created = _create_queued_request(db, parcel_id)

        assert (request.id, created) == (live_id, False)
        assert _reload(db, live_id) == ("queued", "queued")


def test_of_two_visitors_only_one_takes_over(
    committing_db: sessionmaker[Session], caplog: pytest.LogCaptureFixture
) -> None:
    """The second visitor read the stranded holder before the first replaced
    it. It must end up on the first visitor's request: not on the dead one,
    not on a second new one, and without failing the new one."""
    from app.services import imagery

    parcel_id = uuid.uuid4()
    with committing_db() as db:
        _insert_parcel(db, parcel_id)
        stranded_id = _strand(db, parcel_id, ["landsat"])

    first: list[uuid.UUID] = []
    find_holder = imagery._find_inflight_request

    def find_then_lose_to_the_first_visitor(session: Session, pid: uuid.UUID) -> object:
        holder = find_holder(session, pid)
        if session is not second_visitor or first:
            return holder
        with committing_db() as other:
            request, created = imagery.get_or_create_timeline_request(other, pid)
            assert created is True
            first.append(request.id)
        return holder

    with (
        committing_db() as second_visitor,
        patch.object(imagery, "_find_inflight_request", find_then_lose_to_the_first_visitor),
        caplog.at_level(logging.WARNING, logger="app.services.imagery"),
    ):
        second, created = imagery.get_or_create_timeline_request(second_visitor, parcel_id)

        assert (second.id, created) == (first[0], False)
        assert _inflight_ids(second_visitor, parcel_id) == first
        assert _reload(second_visitor, stranded_id) == ("failed", "failed")
    assert caplog.text.count("Taking over stale in-flight timeline request") == 1


def test_a_holder_the_worker_just_picked_up_is_not_taken_over(
    committing_db: sessionmaker[Session],
) -> None:
    """Staleness is judged on the row as it is under the lock, not on the
    copy the caller read. A message that waited out a long outage can start
    between the two."""
    from app.models.parcels import TimelineRequest
    from app.services import imagery

    parcel_id = uuid.uuid4()
    with committing_db() as db:
        _insert_parcel(db, parcel_id)
        holder_id = _strand(db, parcel_id, ["landsat"])

    find_holder = imagery._find_inflight_request

    started: list[bool] = []

    def find_then_the_worker_starts(session: Session, pid: uuid.UUID) -> object:
        holder = find_holder(session, pid)
        if started:
            return holder
        with committing_db() as worker:
            running = worker.get(TimelineRequest, holder_id)
            assert running is not None
            started.append(imagery.update_timeline_request_status(worker, running, "processing"))
        return holder

    with (
        committing_db() as db,
        patch.object(imagery, "_find_inflight_request", find_then_the_worker_starts),
    ):
        request, created = imagery._create_queued_request(db, parcel_id)

        assert (request.id, created) == (holder_id, False)
        assert _reload(db, holder_id) == ("processing", "queued")


def test_create_queued_request_stamps_deployed_sha(db: Session) -> None:
    """Y7's write side: every request created through the service records
    the process's own build SHA — the same value /api/v1/health reports. A
    NULL deployed_sha can only be a pre-0013 row."""
    from app.config import get_settings
    from app.services.imagery import _create_queued_request

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id)

    request, created = _create_queued_request(db, parcel_id)

    assert created is True
    assert request.deployed_sha == get_settings().git_sha
    assert request.deployed_sha is not None


# ── Scoped task creation leaves other sources' ledger history alone ──────────


def test_create_request_tasks_only_touches_the_named_sources(db: Session) -> None:
    """A census-only run must not erase the landsat ledger it did not re-run."""
    from sqlalchemy import text

    from app.services.imagery import create_request_tasks, get_or_create_timeline_request
    from app.services.year_ledger import record_year_outcome

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id)
    request, _ = get_or_create_timeline_request(db, parcel_id)
    tasks = create_request_tasks(db, request.id, ["census", "landsat"])
    by_source = {t.source: t for t in tasks}
    record_year_outcome(db, by_source["landsat"].id, "landsat", "1993", "failed", "read_timeout")
    record_year_outcome(
        db, by_source["census"].id, "census_decennial", "2000", "absent", "api_no_data"
    )

    create_request_tasks(db, request.id, ["census"])

    rows = db.execute(
        text(
            "SELECT y.source, y.group_key FROM timeline_task_years y"
            " JOIN timeline_request_tasks t ON t.id = y.task_id"
            " WHERE t.timeline_request_id = :rid"
        ),
        {"rid": request.id.hex},
    ).all()
    assert [(r.source, r.group_key) for r in rows] == [("landsat", "1993")]


# ── Request status aggregation ───────────────────────────────────────────────


def test_aggregate_request_status_partial() -> None:
    """Crawford County 6563dedf: naip and sentinel2 failed, the rest did not.

    Delete the ``partial`` branch of ``aggregate_request_status`` and this
    reads ``complete`` — which is exactly what production said while the
    parcel served zero NAIP and zero Sentinel-2 rows.
    """
    from app.services.imagery import aggregate_request_status

    status, failed = aggregate_request_status(
        [
            ("census", "complete"),
            ("landsat", "complete"),
            ("naip", "failed"),
            ("property", "skipped"),
            ("sentinel2", "failed"),
            ("usgs_topo", "complete"),
        ]
    )
    assert status == "partial"
    assert failed == ["naip", "sentinel2"]


def test_aggregate_request_status_complete_and_failed() -> None:
    from app.services.imagery import aggregate_request_status

    assert aggregate_request_status([("naip", "complete"), ("property", "skipped")]) == (
        "complete",
        [],
    )
    assert aggregate_request_status([("naip", "failed"), ("census", "failed")]) == (
        "failed",
        ["naip", "census"],
    )
    assert aggregate_request_status([]) == ("complete", [])


def test_a_request_whose_every_attempted_source_failed_is_failed() -> None:
    """NV-09: five failed sources and one skipped is not a timeline with a gap.

    Delete-the-fix: count skipped tasks in the total and the first assertion
    reads ``partial``.
    """
    from app.services.imagery import aggregate_request_status

    five_failed = [(s, "failed") for s in ("naip", "landsat", "sentinel2", "usgs_topo", "census")]

    assert aggregate_request_status([*five_failed, ("property", "skipped")]) == (
        "failed",
        [source for source, _ in five_failed],
    )
    # Skipped is still not a failure, alone or beside a success.
    assert aggregate_request_status([("property", "skipped")]) == ("complete", [])
    assert aggregate_request_status([("naip", "complete"), ("property", "skipped")]) == (
        "complete",
        [],
    )
    assert aggregate_request_status(
        [("naip", "failed"), ("landsat", "complete"), ("property", "skipped")]
    ) == ("partial", ["naip"])


def test_aggregate_request_status_treats_a_partial_task_as_degraded() -> None:
    """A property task that lost some of its county queries holes the request.

    Delete-the-fix: drop ``"partial"`` from the ``degraded`` comprehension in
    ``aggregate_request_status`` and the first assertion reads ``complete`` —
    a request advertising a full timeline over a history that is missing
    whatever the 429'd permit layer held.

    The all-failed arm still reads ``failed`` only from genuinely failed
    tasks: a partial task served data, and demoting the whole request to
    ``failed`` for it would be the same lie in the other direction.
    """
    from app.services.imagery import aggregate_request_status

    assert aggregate_request_status(
        [("naip", "complete"), ("property", "partial")],
    ) == ("partial", ["property"])
    assert aggregate_request_status([("property", "partial")]) == ("partial", ["property"])
    assert aggregate_request_status(
        [("naip", "failed"), ("property", "partial")],
    ) == ("partial", ["naip", "property"])


# ── Reconciliation: a suppressed group is the one authority to delete ────────

# e513188c, live on 2026-08-26: the parcel serves a NAIP 2023 card built from
# tile nj_m_4007309_sw_18_030_20230820_20231019, while the point-coverage gate
# records that year suppressed/naip_no_point_coverage naming that same tile.
_E513188C_TILE = "nj_m_4007309_sw_18_030_20230820_20231019"
_E513188C_SIBLING = "nj_m_4007424_ne_18_030_20230820_20231019"


def _e513188c(db: Session) -> uuid.UUID:
    """Its eight ok NAIP years plus the wrong 2023 card."""
    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id)
    for year in (2010, 2011, 2013, 2015, 2017, 2019, 2021, 2022):
        _persist(db, parcel_id, "naip", f"naip_{year}", f"{year}-08-20")
    _persist(db, parcel_id, "naip", _E513188C_TILE, "2023-08-20")
    return parcel_id


def _reselect_the_eight_ok_years() -> list[object]:
    return [
        _sel("naip", f"naip_{y}", f"{y}-08-20")
        for y in (2010, 2011, 2013, 2015, 2017, 2019, 2021, 2022)
    ]


def test_reconcile_deletes_a_group_this_run_suppressed(db: Session) -> None:
    """The G1 fix. 2023 is absent from the selection — rule 3 keeps it — but
    this run positively identified the served tile as not covering the
    parcel, and that is the one thing allowed to say a served row is wrong.

    Delete the ``suppressed.get(group_key, ())`` branch from
    ``reconcile_source_snapshots`` and the wrong card survives, which is
    exactly what production does today.
    """
    from app.services.imagery import reconcile_source_snapshots

    parcel_id = _e513188c(db)

    superseded = reconcile_source_snapshots(
        db,
        parcel_id,
        "naip",
        _reselect_the_eight_ok_years(),
        suppressed={"2023": {_E513188C_TILE, _E513188C_SIBLING}},
    )

    assert superseded == 1
    assert _E513188C_TILE not in _item_ids(db, parcel_id, "naip")
    assert len(_item_ids(db, parcel_id, "naip")) == 8, "no other NAIP row may change"


def test_reconcile_does_not_delete_on_an_absent_outcome(db: Session) -> None:
    """The inverse, and it matters more than the delete does.

    All four absent reasons mean "the fetch completed and found nothing
    usable *this time*"; naip absent/no_scenes alone is 1,848 latest ledger
    rows fleet-wide, so a rule that deleted on absence would delete on the
    largest population in the ledger. Only ``suppressed`` reaches the
    ``suppressed`` argument at all — this asserts the boundary holds when the
    same group is absent rather than suppressed.
    """
    from app.services.imagery import reconcile_source_snapshots

    parcel_id = _e513188c(db)

    superseded = reconcile_source_snapshots(
        db, parcel_id, "naip", _reselect_the_eight_ok_years(), suppressed={}
    )

    assert superseded == 0
    assert _E513188C_TILE in _item_ids(db, parcel_id, "naip")


def test_reconcile_leaves_a_different_item_in_a_suppressed_group(db: Session) -> None:
    """The item-id condition is the safety property, not decoration.

    A suppression names the tiles the gate rejected. A row for the same year
    built from a *different* item was never judged, so it is not the
    suppression's to delete.
    """
    from app.services.imagery import reconcile_source_snapshots

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id)
    _persist(db, parcel_id, "naip", "some_other_2023_item", "2023-08-20")
    _persist(db, parcel_id, "naip", "naip_2021", "2021-08-20")

    superseded = reconcile_source_snapshots(
        db,
        parcel_id,
        "naip",
        [_sel("naip", "naip_2021", "2021-08-20")],
        suppressed={"2023": {_E513188C_TILE}},
    )

    assert superseded == 0
    assert _item_ids(db, parcel_id, "naip") == {"some_other_2023_item", "naip_2021"}


def test_reconcile_can_delete_a_suppression_when_nothing_was_selected(db: Session) -> None:
    """A run whose every other year came back empty still knows this tile is
    wrong: the suppression is positive evidence about an item, not an
    inference from an absence."""
    from app.services.imagery import reconcile_source_snapshots

    parcel_id = _e513188c(db)

    superseded = reconcile_source_snapshots(
        db, parcel_id, "naip", [], suppressed={"2023": {_E513188C_TILE}}
    )

    assert superseded == 1
    assert _E513188C_TILE not in _item_ids(db, parcel_id, "naip")


# ── Backfill reads the ledger ────────────────────────────────────────────────


def _ledger_backfill_parcel(
    db: Session, *, age_hours: float = 24.0, declared: list[str] | None = None
) -> tuple[object, object, uuid.UUID]:
    """A parcel whose latest full-scope request reads complete and whose
    ledger holds one failed landsat year. The three task-row triggers are all
    satisfied, so only the ledger can produce a refetch."""
    from types import SimpleNamespace

    from app.models.parcels import TimelineRequest, TimelineRequestTask
    from app.services.year_ledger import record_year_outcome

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id, "Crawford County")
    req = TimelineRequest(
        id=uuid.uuid4(),
        parcel_id=parcel_id,
        status="complete",
        sources=declared if declared is not None else list(TimelineRequest.FULL_SCOPE),
        origin="user",
        created_at=datetime.now(UTC) - timedelta(hours=age_hours),
    )
    db.add(req)
    db.commit()
    task_ids = {}
    for source in ("landsat", "usgs_topo"):
        task = TimelineRequestTask(
            id=uuid.uuid4(),
            timeline_request_id=req.id,
            source=source,
            status="complete",
            items_found=1,
        )
        db.add(task)
        task_ids[source] = task.id
    db.commit()
    record_year_outcome(db, task_ids["landsat"], "landsat", "1993", "failed", "read_timeout")
    record_year_outcome(db, task_ids["usgs_topo"], "usgs_topo", "1960s", "ok")

    parcel = SimpleNamespace(id=parcel_id, census_tract_id=None, county=None)
    return parcel, req, task_ids["landsat"]


def test_backfill_dispatches_a_scoped_request_from_the_ledger(db: Session) -> None:
    """The Crawford shape: a failed year under a complete task, which no
    task-row trigger can see. Delete the ``_ledger_backfill_sources`` call
    and this returns None — which is what production does today.
    """
    from app.services.imagery import maybe_refetch_for_backfill

    parcel, req, _ = _ledger_backfill_parcel(db)

    new_req = maybe_refetch_for_backfill(db, parcel, req)  # type: ignore[arg-type]  # SimpleNamespace stands in for Parcel

    assert new_req is not None
    assert new_req.sources == ["landsat"], "scoped to the source with work, not a full re-run"
    assert new_req.origin == "backfill"


def test_backfill_does_not_dispatch_for_a_never_retryable_outcome(db: Session) -> None:
    """absent/no_scenes is the fleet's largest population. It must not become
    a per-page-view dispatch."""
    from app.services.imagery import maybe_refetch_for_backfill
    from app.services.year_ledger import record_year_outcome

    parcel, req, task_id = _ledger_backfill_parcel(db)
    record_year_outcome(db, task_id, "landsat", "1993", "absent", "no_scenes")

    assert maybe_refetch_for_backfill(db, parcel, req) is None  # type: ignore[arg-type]  # SimpleNamespace


def test_backfill_never_selects_the_flag_gated_classes(db: Session) -> None:
    """Making absence retryable is an operator's assertion that the request
    changed. Backfill has no way to make that assertion, so it never does."""
    from app.services.imagery import maybe_refetch_for_backfill
    from app.services.year_ledger import record_year_outcome

    parcel, req, task_id = _ledger_backfill_parcel(db)
    record_year_outcome(db, task_id, "landsat", "1993", "absent", "api_no_data")

    assert maybe_refetch_for_backfill(db, parcel, req) is None  # type: ignore[arg-type]  # SimpleNamespace


def test_the_ledger_cooldown_is_per_source(db: Session) -> None:
    """A landsat request an hour ago blocks a landsat backfill. A census-only
    request an hour ago does not — which is what a per-parcel max(created_at)
    could not express.
    """
    from app.models.parcels import TimelineRequest
    from app.services.imagery import maybe_refetch_for_backfill

    parcel, req, _ = _ledger_backfill_parcel(db)

    # A census-only run an hour ago. Landsat was untouched by it, so the
    # landsat backfill is still eligible; a per-parcel max(created_at) would
    # have blocked it for six hours.
    db.add(
        TimelineRequest(
            id=uuid.uuid4(),
            parcel_id=parcel.id,  # type: ignore[attr-defined]  # SimpleNamespace
            status="complete",
            sources=["census"],
            origin="backfill",
            created_at=datetime.now(UTC) - timedelta(hours=1),
        )
    )
    db.commit()
    assert maybe_refetch_for_backfill(db, parcel, req) is not None  # type: ignore[arg-type]  # SimpleNamespace


def test_a_recent_run_of_the_same_source_suppresses_the_backfill(db: Session) -> None:
    from app.services.imagery import maybe_refetch_for_backfill

    parcel, req, _ = _ledger_backfill_parcel(db, age_hours=1.0)

    assert maybe_refetch_for_backfill(db, parcel, req) is None  # type: ignore[arg-type]  # SimpleNamespace


# ── A failed imagery task is asked again (STATUS.md NV-11) ───────────────────


def _parcel_with_a_failed_task(db: Session, source: str = "naip") -> tuple[object, object]:
    """A full run that reads partial: ``source`` failed and left no ledger row.

    The parcel has no tract and no county, so no task-row trigger applies, and
    the ledger is empty, so the ledger trigger does not either.
    """
    from types import SimpleNamespace

    from app.models.parcels import TimelineRequest, TimelineRequestTask

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id, "1 Save Failed Rd")
    req = TimelineRequest(
        id=uuid.uuid4(),
        parcel_id=parcel_id,
        status="partial",
        origin="user",
        created_at=datetime.now(UTC) - timedelta(hours=24),
    )
    db.add(req)
    for name in ("naip", "landsat", "sentinel2", "usgs_topo"):
        db.add(
            TimelineRequestTask(
                id=uuid.uuid4(),
                timeline_request_id=req.id,
                source=name,
                status="failed" if name == source else "complete",
            )
        )
    db.commit()
    return SimpleNamespace(id=parcel_id, census_tract_id=None, county=None), req


@pytest.mark.parametrize("source", ["naip", "landsat", "sentinel2", "usgs_topo"])
def test_a_failed_imagery_task_with_no_ledger_row_is_asked_again(db: Session, source: str) -> None:
    """NV-11: a source that fails while saving rolls back its ledger rows, and
    the ledger was the only thing that retried imagery. The failed task stayed
    failed on a parcel no later run touched.

    Delete-the-fix: drop ``_failed_imagery_sources`` from ``wanted``.
    """
    from app.services.imagery import maybe_refetch_for_backfill

    parcel, req = _parcel_with_a_failed_task(db, source)

    backfill = maybe_refetch_for_backfill(db, parcel, req)  # type: ignore[arg-type]  # SimpleNamespace stands in for Parcel

    assert backfill is not None
    assert backfill.sources == [source]
    assert backfill.origin == "backfill"


def test_a_failed_imagery_task_is_not_asked_again_once_a_later_run_completed(
    db: Session,
) -> None:
    """The trigger reads the source's latest task on the parcel, not the full
    run's: the scoped retry that completed is the answer, and nothing has to
    clear the old row."""
    from app.models.parcels import TimelineRequest, TimelineRequestTask
    from app.services.imagery import maybe_refetch_for_backfill

    parcel, req = _parcel_with_a_failed_task(db)
    retry = TimelineRequest(
        id=uuid.uuid4(),
        parcel_id=parcel.id,  # type: ignore[attr-defined]  # SimpleNamespace
        status="complete",
        sources=["naip"],
        origin="backfill",
        created_at=datetime.now(UTC) - timedelta(hours=12),
    )
    db.add(retry)
    db.add(
        TimelineRequestTask(
            id=uuid.uuid4(), timeline_request_id=retry.id, source="naip", status="complete"
        )
    )
    db.commit()

    assert maybe_refetch_for_backfill(db, parcel, req) is None  # type: ignore[arg-type]  # as above


def test_a_failed_imagery_task_waits_out_the_cooldown(db: Session) -> None:
    from app.models.parcels import TimelineRequest
    from app.services.imagery import maybe_refetch_for_backfill

    parcel, req = _parcel_with_a_failed_task(db)
    req.created_at = datetime.now(UTC) - timedelta(hours=1)  # type: ignore[attr-defined]  # ORM object
    db.commit()
    assert isinstance(req, TimelineRequest)

    assert maybe_refetch_for_backfill(db, parcel, req) is None  # type: ignore[arg-type]  # as above


def test_a_failed_imagery_task_stops_being_asked_at_the_retry_limit(db: Session) -> None:
    """NV-11 inside NV-12's limit: the full run's failure and two failed
    retries are three in a row."""
    from app.services.imagery import maybe_refetch_for_backfill

    parcel, req = _parcel_with_a_failed_task(db)
    _earlier_failed_runs(db, parcel.id, "naip", 1, newer=True)  # type: ignore[attr-defined]  # SimpleNamespace
    assert maybe_refetch_for_backfill(db, parcel, req) is not None  # type: ignore[arg-type]  # as above

    parcel, req = _parcel_with_a_failed_task(db)
    _earlier_failed_runs(db, parcel.id, "naip", 2, newer=True)  # type: ignore[attr-defined]  # as above
    assert maybe_refetch_for_backfill(db, parcel, req) is None  # type: ignore[arg-type]  # as above


# ── A failed source has a retry limit (STATUS.md NV-12) ──────────────────────


def _earlier_failed_runs(
    db: Session,
    parcel_id: uuid.UUID,
    source: str,
    count: int,
    status: str = "failed",
    *,
    newer: bool = False,
) -> None:
    """``count`` more requests of the parcel whose ``source`` task ended ``status``.

    Older than the 24-hour-old run the setup helpers make, unless ``newer``:
    then between it and the cooldown window.
    """
    from app.models.parcels import TimelineRequest, TimelineRequestTask

    for index in range(count):
        age = timedelta(hours=8 + index) if newer else timedelta(days=2 + index)
        req = TimelineRequest(
            id=uuid.uuid4(),
            parcel_id=parcel_id,
            status="failed",
            sources=[source],
            origin="backfill",
            created_at=datetime.now(UTC) - age,
        )
        db.add(req)
        db.add(
            TimelineRequestTask(
                id=uuid.uuid4(), timeline_request_id=req.id, source=source, status=status
            )
        )
    db.commit()


@pytest.mark.parametrize("status", ["failed", "partial"])
def test_a_property_source_that_keeps_failing_stops_being_retried(db: Session, status: str) -> None:
    """NV-12, the property trigger: a county layer that is gone, or one dead
    layer of DC's seven, re-ran the whole pipeline every cooldown for ever.

    Delete-the-fix: drop ``may_retry("property")`` and the third assertion
    gets a request.
    """
    from app.services.imagery import maybe_refetch_for_backfill

    parcel, req = _backfill_setup(db, status)
    _earlier_failed_runs(db, parcel.id, "property", 1, status)  # type: ignore[attr-defined]  # SimpleNamespace
    assert maybe_refetch_for_backfill(db, parcel, req) is not None  # type: ignore[arg-type]  # SimpleNamespace stands in for Parcel

    parcel, req = _backfill_setup(db, status)
    _earlier_failed_runs(db, parcel.id, "property", 2, status)  # type: ignore[attr-defined]  # as above
    assert maybe_refetch_for_backfill(db, parcel, req) is None  # type: ignore[arg-type]  # as above


def test_a_census_source_that_keeps_failing_stops_being_retried(db: Session) -> None:
    """NV-12, the census trigger. Delete-the-fix: drop ``may_retry("census")``."""
    from app.models.parcels import TimelineRequestTask
    from app.services.imagery import maybe_refetch_for_backfill

    def setup(earlier: int) -> tuple[object, object]:
        parcel, req = _backfill_setup(db, "complete")
        parcel.census_tract_id = "08031001702"  # type: ignore[attr-defined]  # SimpleNamespace
        parcel.county = None  # type: ignore[attr-defined]  # as above
        db.add(
            TimelineRequestTask(
                id=uuid.uuid4(),
                timeline_request_id=req.id,  # type: ignore[attr-defined]  # ORM object
                source="census",
                status="failed",
            )
        )
        db.commit()
        _earlier_failed_runs(db, parcel.id, "census", earlier)  # type: ignore[attr-defined]  # as above
        return parcel, req

    parcel, req = setup(earlier=1)
    assert maybe_refetch_for_backfill(db, parcel, req) is not None  # type: ignore[arg-type]  # SimpleNamespace stands in for Parcel

    parcel, req = setup(earlier=2)
    assert maybe_refetch_for_backfill(db, parcel, req) is None  # type: ignore[arg-type]  # as above


def test_a_missing_topo_task_stops_being_retried_once_topo_keeps_failing(db: Session) -> None:
    """NV-12, the topo trigger: a full run from before topo existed, and
    scoped topo runs since that all failed.

    Delete-the-fix: drop ``may_retry("usgs_topo")``.
    """
    from sqlalchemy import delete

    from app.models.parcels import TimelineRequestTask
    from app.services.imagery import maybe_refetch_for_backfill

    def setup(earlier: int) -> tuple[object, object]:
        parcel, req = _backfill_setup(db, "complete")
        db.execute(
            delete(TimelineRequestTask)
            .where(TimelineRequestTask.timeline_request_id == req.id)  # type: ignore[attr-defined]  # ORM object
            .where(TimelineRequestTask.source == "usgs_topo")
        )
        db.commit()
        _earlier_failed_runs(db, parcel.id, "usgs_topo", earlier)  # type: ignore[attr-defined]  # SimpleNamespace
        return parcel, req

    parcel, req = setup(earlier=2)
    assert maybe_refetch_for_backfill(db, parcel, req) is not None  # type: ignore[arg-type]  # SimpleNamespace stands in for Parcel

    parcel, req = setup(earlier=3)
    assert maybe_refetch_for_backfill(db, parcel, req) is None  # type: ignore[arg-type]  # as above


def test_a_ledger_group_out_of_retries_starts_no_backfill(db: Session) -> None:
    """NV-12 through the page trigger: the third failed run in a row is the
    last one a visit starts.

    Delete-the-fix: let ``is_retryable`` ignore the streak.
    """
    from app.models.parcels import TimelineRequest, TimelineRequestTask
    from app.services.imagery import maybe_refetch_for_backfill
    from app.services.year_ledger import record_year_outcome

    def fail_again(parcel_id: uuid.UUID, days_ago: int) -> None:
        req = TimelineRequest(
            id=uuid.uuid4(),
            parcel_id=parcel_id,
            status="complete",
            sources=["landsat"],
            origin="backfill",
            created_at=datetime.now(UTC) - timedelta(days=days_ago),
        )
        task = TimelineRequestTask(
            id=uuid.uuid4(), timeline_request_id=req.id, source="landsat", status="complete"
        )
        db.add_all([req, task])
        db.commit()
        record_year_outcome(db, task.id, "landsat", "1993", "failed", "read_timeout")

    parcel, req, _ = _ledger_backfill_parcel(db)
    fail_again(parcel.id, days_ago=3)  # type: ignore[attr-defined]  # SimpleNamespace
    assert maybe_refetch_for_backfill(db, parcel, req) is not None  # type: ignore[arg-type]  # SimpleNamespace stands in for Parcel

    parcel, req, _ = _ledger_backfill_parcel(db)
    fail_again(parcel.id, days_ago=3)  # type: ignore[attr-defined]  # as above
    fail_again(parcel.id, days_ago=2)  # type: ignore[attr-defined]  # as above
    assert maybe_refetch_for_backfill(db, parcel, req) is None  # type: ignore[arg-type]  # as above


# ── The run a page follows (STATUS.md NV-08) ─────────────────────────────────


def test_a_scoped_backfill_starts_but_the_page_follows_the_full_run(db: Session) -> None:
    """NV-08: a Landsat-only retry on a parcel whose full run is complete.

    Delete-the-fix: return the backfill from ``start_backfill_if_due`` and the
    id assertion fails.
    """
    from app.services import imagery

    parcel, full_run, _ = _ledger_backfill_parcel(db)

    with patch.object(imagery, "dispatch_timeline_task", return_value=True) as dispatch:
        followed = imagery.start_backfill_if_due(db, parcel, full_run)  # type: ignore[arg-type]  # SimpleNamespace stands in for Parcel

    assert followed.id == full_run.id  # type: ignore[attr-defined]  # the helper returns objects
    started = dispatch.call_args.args[1]
    assert started.sources == ["landsat"]
    assert started.id != full_run.id  # type: ignore[attr-defined]  # as above


def test_a_full_scope_backfill_starts_but_the_page_follows_the_finished_run(
    db: Session,
) -> None:
    """NV-08, the other scope. A failed property task starts the whole
    pipeline again. If that run fails, the parcel still serves what it
    served, so the page keeps following the run that finished.

    Delete-the-fix: return a full-scope backfill and the id is its own.
    """
    from app.services import imagery

    parcel, full_run = _backfill_setup(db, "failed")

    with patch.object(imagery, "dispatch_timeline_task", return_value=True) as dispatch:
        followed = imagery.start_backfill_if_due(db, parcel, full_run)  # type: ignore[arg-type]  # SimpleNamespace stands in for Parcel

    assert followed.id == full_run.id  # type: ignore[attr-defined]  # the helper returns objects
    started = dispatch.call_args.args[1]
    assert started.id != full_run.id  # type: ignore[attr-defined]  # as above
    assert started.sources == sorted(imagery.FULL_SCOPE)


def _full_run_in_flight(db: Session, parcel_id: uuid.UUID, origin: str) -> object:
    from app.models.parcels import TimelineRequest

    running = TimelineRequest(
        id=uuid.uuid4(),
        parcel_id=parcel_id,
        status="processing",
        origin=origin,
        created_at=datetime.now(UTC) - timedelta(minutes=2),
    )
    db.add(running)
    db.commit()
    return running


@pytest.mark.parametrize("origin", ["backfill", "heal"])
def test_a_full_run_in_flight_over_a_finished_one_is_not_the_run_followed(
    db: Session, origin: str
) -> None:
    """NV-08 on the visit after: the reuse rule hands back the newest full
    run, which is the retry or the requeue while it is in flight. The page
    follows the finished run under it.

    Delete-the-fix: return ``current`` when it is in flight.
    """
    from app.services import imagery

    parcel, finished = _backfill_setup(db, "complete")
    running = _full_run_in_flight(db, parcel.id, origin)  # type: ignore[attr-defined]  # SimpleNamespace

    current, is_new = imagery.get_or_create_timeline_request(db, parcel.id)  # type: ignore[attr-defined]  # as above
    assert (current.id, is_new) == (running.id, False)  # type: ignore[attr-defined]  # ORM object

    with patch.object(imagery, "dispatch_timeline_task") as dispatch:
        followed = imagery.start_backfill_if_due(db, parcel, current)  # type: ignore[arg-type]  # SimpleNamespace stands in for Parcel

    assert followed.id == finished.id  # type: ignore[attr-defined]  # as above
    dispatch.assert_not_called()


def test_a_first_run_in_flight_is_the_run_followed(db: Session) -> None:
    """Nothing finished to show, so the page waits on the run that will be."""
    from types import SimpleNamespace

    from app.services import imagery

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id, "1 First Run Rd")
    running = _full_run_in_flight(db, parcel_id, "user")
    parcel = SimpleNamespace(id=parcel_id, census_tract_id=None, county=None)

    followed = imagery.start_backfill_if_due(db, parcel, running)  # type: ignore[arg-type]  # SimpleNamespace stands in for Parcel

    assert followed.id == running.id  # type: ignore[attr-defined]  # ORM object


def test_the_trigger_answers_with_the_full_run_when_a_scoped_backfill_starts(
    client: TestClient, db: Session
) -> None:
    """NV-08 at the route a deep link calls.

    Delete-the-fix: answer with the request ``maybe_refetch_for_backfill``
    returned and the id is the Landsat backfill's.
    """
    from app.services import imagery

    parcel, full_run, _ = _ledger_backfill_parcel(db)

    with (
        patch.object(db, "get", return_value=parcel),
        patch.object(imagery, "dispatch_timeline_task", return_value=True) as dispatch,
    ):
        resp = client.post(f"/api/v1/parcels/{parcel.id}/timeline")  # type: ignore[attr-defined]  # SimpleNamespace

    assert resp.status_code == 202
    assert resp.json()["timeline_request_id"] == str(full_run.id)  # type: ignore[attr-defined]  # as above
    assert dispatch.call_args.args[1].sources == ["landsat"]


# ── The run above the one a page follows (STATUS.md RT-1) ────────────────────
#
# The two routes answer with the finished run, so the page does not poll. The
# second id is what lets an open page learn that a run above it has ended.


def test_the_trigger_names_the_backfill_it_started(client: TestClient, db: Session) -> None:
    """RT-1, started by this call, scoped.

    Delete-the-fix: drop ``refresh_request_id`` from the trigger's answer and
    the field is null.
    """
    from app.services import imagery

    parcel, full_run, _ = _ledger_backfill_parcel(db)

    with (
        patch.object(db, "get", return_value=parcel),
        patch.object(imagery, "dispatch_timeline_task", return_value=True) as dispatch,
    ):
        resp = client.post(f"/api/v1/parcels/{parcel.id}/timeline")  # type: ignore[attr-defined]  # SimpleNamespace

    body = resp.json()
    assert body["timeline_request_id"] == str(full_run.id)  # type: ignore[attr-defined]  # the helper returns objects
    assert body["refresh_request_id"] == str(dispatch.call_args.args[1].id)
    assert body["refresh_request_id"] != body["timeline_request_id"]


@pytest.mark.parametrize("origin", ["backfill", "heal"])
def test_the_trigger_names_a_run_already_in_flight_above_the_finished_one(
    client: TestClient, db: Session, origin: str
) -> None:
    """RT-1 on the visit after: nothing is started, and the run that is
    already in flight is the one named.

    Delete-the-fix: make ``run_in_flight_above`` return None.
    """
    from app.services import imagery

    parcel, finished = _backfill_setup(db, "complete")
    running = _full_run_in_flight(db, parcel.id, origin)  # type: ignore[attr-defined]  # SimpleNamespace

    with (
        patch.object(db, "get", return_value=parcel),
        patch.object(imagery, "dispatch_timeline_task") as dispatch,
    ):
        resp = client.post(f"/api/v1/parcels/{parcel.id}/timeline")  # type: ignore[attr-defined]  # as above

    body = resp.json()
    assert body["timeline_request_id"] == str(finished.id)  # type: ignore[attr-defined]  # the helper returns objects
    assert body["refresh_request_id"] == str(running.id)  # type: ignore[attr-defined]  # ORM object
    dispatch.assert_not_called()


def test_the_trigger_names_no_second_run_when_nothing_is_in_flight(
    client: TestClient, db: Session
) -> None:
    """A finished parcel with nothing due: the page has all there is."""
    from app.services import imagery

    parcel, finished = _backfill_setup(db, "complete")

    with (
        patch.object(db, "get", return_value=parcel),
        patch.object(imagery, "dispatch_timeline_task") as dispatch,
    ):
        resp = client.post(f"/api/v1/parcels/{parcel.id}/timeline")  # type: ignore[attr-defined]  # SimpleNamespace

    body = resp.json()
    assert body["timeline_request_id"] == str(finished.id)  # type: ignore[attr-defined]  # the helper returns objects
    assert body["refresh_request_id"] is None
    dispatch.assert_not_called()


def test_a_first_run_in_flight_has_no_second_run(db: Session) -> None:
    """The page already polls the run it follows. Naming it twice would have
    the page load everything again when it ends.

    Delete-the-fix: drop the finished-status guard in ``run_in_flight_above``
    and the run names itself.
    """
    from app.services import imagery

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id, "2 First Run Rd")
    running = _full_run_in_flight(db, parcel_id, "user")

    assert imagery.run_in_flight_above(db, parcel_id, running) is None  # type: ignore[arg-type]  # ORM object typed as object by the helper


def test_a_stranded_run_is_not_named_as_the_second_run(db: Session) -> None:
    """A holder nothing is running will not end while the page watches.

    Delete-the-fix: drop the stale check and the stranded run is returned.
    """
    from app.models.parcels import TimelineRequest
    from app.services import imagery
    from app.services.admission import STALE_INFLIGHT

    parcel, finished = _backfill_setup(db, "complete")
    stranded = TimelineRequest(
        id=uuid.uuid4(),
        parcel_id=parcel.id,  # type: ignore[attr-defined]  # SimpleNamespace
        status="processing",
        origin="backfill",
        sources=["landsat"],
        created_at=datetime.now(UTC) - STALE_INFLIGHT - timedelta(minutes=5),
        updated_at=datetime.now(UTC) - STALE_INFLIGHT - timedelta(minutes=5),
    )
    db.add(stranded)
    db.commit()

    assert imagery.run_in_flight_above(db, parcel.id, finished) is None  # type: ignore[attr-defined, arg-type]  # SimpleNamespace; ORM object typed as object by the helper


# ── A tile matches its scene (STATUS.md NV-07) ───────────────────────────────
#
# A re-run repoints a served row at another scene and keeps the row's id, so
# the id cannot be what a tile's address or a cache is keyed on. Every
# replacement below goes through ``reconcile_source_snapshots``, the path a
# re-run takes, so these tests hold the stable id as a premise rather than
# seeding it.

_NAIP_TILES = "https://naipeuwest.blob.core.windows.net/naip/v002/co/2021/"
_LANDSAT_ITEMS = (
    "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/"
)
_IMMUTABLE = "public, max-age=86400, immutable"


def _serve(
    db: Session, source: str, item_id: str, cog_url: str, *, mosaic: tuple[str, ...] = ()
) -> tuple[uuid.UUID, uuid.UUID]:
    from app.api.v1.imagery import _snapshot_cache

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id, f"{item_id} St")
    served_id = seed_served_scene(
        db,
        parcel_id=parcel_id,
        source=source,
        capture_date=date(2021, 6, 1),
        stac_item_id=item_id,
        stac_collection=source,
        cog_url=cog_url,
        mosaic_cog_urls=mosaic,
    )
    _snapshot_cache.clear()
    return parcel_id, served_id


def _rerun_selects(
    db: Session,
    parcel_id: uuid.UUID,
    source: str,
    item_id: str,
    cog_url: str,
    *,
    mosaic: tuple[tuple[str, str], ...] = (),
) -> None:
    """A re-run picks ``item_id`` for 2021, as the pipeline would."""
    from app.services.imagery import SelectedScene, reconcile_source_snapshots

    def scene(item: str, url: str, parts: tuple[SelectedScene, ...] = ()) -> SelectedScene:
        return SelectedScene(
            source=source,
            collection=source,
            item_id=item,
            capture_date=date(2021, 8, 1),
            cog_url=url,
            mosaic=parts,
        )

    parts = tuple(scene(item, url) for item, url in mosaic)
    reconcile_source_snapshots(db, parcel_id, source, [scene(item_id, cog_url, parts)])


@contextmanager
def _upstreams() -> Iterator[MagicMock]:
    """Titiler answers 200; the signer hands every URL back unchanged."""
    with (
        patch("app.api.v1.imagery._get_titiler_client") as mock_titiler,
        patch(
            "app.api.v1.imagery.stac_service.sign_pc_url",
            new_callable=AsyncMock,
            side_effect=lambda url, **_kwargs: url,
        ),
        patch(
            "app.api.v1.imagery.stac_service.container_token_expiry",
            new_callable=AsyncMock,
            return_value="2026-08-12T05:00:40Z",
        ),
    ):
        mock_titiler.return_value = _ok_titiler()
        yield mock_titiler


def _listed(client: TestClient, parcel_id: uuid.UUID) -> dict[str, Any]:
    """The one snapshot the imagery list hands the page for this parcel."""
    with _upstreams():
        resp = client.get(f"/api/v1/parcels/{parcel_id}/imagery")
    assert resp.status_code == 200
    (snapshot,) = resp.json()["snapshots"]
    return dict(snapshot)


def test_the_imagery_list_names_the_scene_behind_a_stable_id(
    client: TestClient, db: Session
) -> None:
    """The page can only put the scene in a tile's address if the list gives it.

    Delete-the-fix: drop ``scene_key=snap.scene_key`` from ``list_imagery``.
    """
    parcel_id, served_id = _serve(db, "naip", "naip_a", f"{_NAIP_TILES}a.tif")
    before = _listed(client, parcel_id)

    _rerun_selects(db, parcel_id, "naip", "naip_b", f"{_NAIP_TILES}b.tif")
    after = _listed(client, parcel_id)

    assert before["id"] == after["id"] == str(served_id)
    assert before["scene_key"]
    assert after["scene_key"]
    assert before["scene_key"] != after["scene_key"]


def test_the_scene_key_changes_when_only_a_mosaic_tile_changes(
    client: TestClient, db: Session
) -> None:
    """``?cog=1`` is rendered from the mosaic, so the mosaic is part of the scene.

    Same primary item, same row id, a different second tile. Delete-the-fix:
    hash ``cog_url`` alone in ``ServedSceneRow.scene_key``.
    """
    parcel_id, _ = _serve(
        db, "naip", "naip_a", f"{_NAIP_TILES}a.tif", mosaic=(f"{_NAIP_TILES}b.tif",)
    )
    before = _listed(client, parcel_id)

    _rerun_selects(
        db,
        parcel_id,
        "naip",
        "naip_a",
        f"{_NAIP_TILES}a.tif",
        mosaic=(("naip_c", f"{_NAIP_TILES}c.tif"),),
    )
    after = _listed(client, parcel_id)

    assert before["id"] == after["id"]
    assert before["stac_item_id"] == after["stac_item_id"] == "naip_a"
    assert after["additional_cog_urls"] == [f"{_NAIP_TILES}c.tif"]
    assert before["scene_key"] != after["scene_key"]


def test_a_mosaic_tile_the_list_cannot_sign_keeps_its_number(
    client: TestClient, db: Session
) -> None:
    """TM-7: the page numbers ``?cog=N`` from the list, the proxy from the
    stored row. Both must mean the same tile when one tile fails to sign.

    Delete-the-fix: drop the unsigned entry from ``additional_cog_urls`` and
    ``?cog=1`` renders ``b`` where the list's first entry is ``c``.
    """
    a, b, c, d = (f"{_NAIP_TILES}{name}.tif" for name in "abcd")
    parcel_id, served_id = _serve(db, "naip", "naip_a", a, mosaic=(b, c, d))

    async def _sign(url: str, **_kwargs: object) -> str:
        if url == b:
            raise httpx.RequestError("signer unreachable")
        return f"{url}?sig=list"

    with patch("app.api.v1.imagery.stac_service.sign_pc_url", side_effect=_sign):
        resp = client.get(f"/api/v1/parcels/{parcel_id}/imagery")

    assert resp.status_code == 200
    (listed,) = resp.json()["snapshots"]
    extras = listed["additional_cog_urls"]

    rendered: list[str] = []
    for number, listed_url in enumerate(extras, start=1):
        with _upstreams() as titiler:
            tile = client.get(f"/api/v1/imagery/{served_id}/tiles/14/4757/6457?cog={number}")
            rendered.append(_titiler_url_param(titiler))
        assert tile.status_code == 200
        if listed_url is not None:
            assert listed_url == f"{rendered[-1]}?sig=list"

    assert extras == [None, f"{c}?sig=list", f"{d}?sig=list"]
    assert rendered == [b, c, d], "every stored tile has a number, the last one included"
    assert resp.json()["withheld"] == 0


def test_a_replaced_scene_is_not_rendered_from_the_row_cached_under_its_id(
    client: TestClient, db: Session
) -> None:
    """The in-process cache held a row for 300 s under its id alone.

    Delete-the-fix: key ``_snapshot_cache`` on ``snapshot_id`` only and both
    requests after the re-run render the first scene's file.
    """
    parcel_id, served_id = _serve(db, "naip", "naip_a", f"{_NAIP_TILES}a.tif")
    tiles = f"/api/v1/imagery/{served_id}/tiles/14/4757/6457"
    key_a = _listed(client, parcel_id)["scene_key"]

    with _upstreams() as titiler:
        client.get(tiles, params={"scene": key_a})
        assert _titiler_url_param(titiler) == f"{_NAIP_TILES}a.tif"

    _rerun_selects(db, parcel_id, "naip", "naip_b", f"{_NAIP_TILES}b.tif")
    key_b = _listed(client, parcel_id)["scene_key"]

    with _upstreams() as titiler:
        pinned = client.get(tiles, params={"scene": key_b})
        assert _titiler_url_param(titiler) == f"{_NAIP_TILES}b.tif"
    with _upstreams() as titiler:
        client.get(tiles)
        assert _titiler_url_param(titiler) == f"{_NAIP_TILES}b.tif"

    assert pinned.headers["cache-control"] == _IMMUTABLE


def test_a_browser_may_keep_a_tile_only_under_the_address_naming_its_scene(
    client: TestClient, db: Session
) -> None:
    """An address without the scene, or with a replaced one, shows the row's
    current scene, and the next replacement would make a kept copy wrong.

    Delete-the-fix: drop the ``_UNPINNED_CACHE_CONTROL`` override in
    ``proxy_imagery_tile`` and all three answers are immutable for a day.
    """
    from app.api.v1.imagery import _snapshot_cache

    parcel_id, served_id = _serve(db, "naip", "naip_a", f"{_NAIP_TILES}a.tif")
    tiles = f"/api/v1/imagery/{served_id}/tiles/14/4757/6457"
    key_a = _listed(client, parcel_id)["scene_key"]

    with _upstreams():
        pinned = client.get(tiles, params={"scene": key_a})
        old_page = client.get(tiles)

    _rerun_selects(db, parcel_id, "naip", "naip_b", f"{_NAIP_TILES}b.tif")
    _snapshot_cache.clear()  # the 300 s have passed
    with _upstreams() as titiler:
        stale_page = client.get(tiles, params={"scene": key_a})
        rendered = _titiler_url_param(titiler)

    assert pinned.headers["cache-control"] == _IMMUTABLE
    assert old_page.status_code == 200
    assert old_page.headers["cache-control"] == "no-cache"
    assert stale_page.status_code == 200
    assert rendered == f"{_NAIP_TILES}b.tif"
    assert stale_page.headers["cache-control"] == "no-cache"


class _FakeRedis:
    def __init__(self) -> None:
        self.store: dict[str, bytes] = {}

    async def get(self, key: str) -> bytes | None:
        return self.store.get(key)

    async def setex(self, key: str, _ttl: int, value: str) -> None:
        self.store[key] = value.encode()


def _landsat_item_fetcher() -> AsyncMock:
    """Planetary Computer: each item URL answers with an item of that id."""

    async def _get(url: str) -> httpx.Response:
        item_id = url.rsplit("/", 1)[1]
        item = {
            "id": item_id,
            "assets": {
                band: {"href": f"https://landsateuwest.blob.core.windows.net/x/{item_id}_{band}"}
                for band in ("red", "green", "blue")
            },
        }
        return httpx.Response(200, json=item, request=httpx.Request("GET", url))

    fetcher = AsyncMock()
    fetcher.get.side_effect = _get
    return fetcher


def test_a_replaced_landsat_scene_is_not_served_from_the_item_cached_under_its_id(
    client: TestClient, db: Session
) -> None:
    """Redis kept the raw item for an hour under ``stac:{row id}``.

    Delete-the-fix: key it on ``snapshot_id`` again and the second answer is
    still item A. The third call is the control: it proves the fake cache is
    read at all, without which this test would pass with no cache.
    """
    parcel_id, served_id = _serve(db, "landsat", "LT05_A", f"{_LANDSAT_ITEMS}LT05_A")
    fetcher = _landsat_item_fetcher()

    with (
        _upstreams(),
        patch("app.db.get_async_redis", return_value=_FakeRedis()),
        patch("app.api.v1.imagery._get_stac_fetch_client", return_value=fetcher),
    ):
        first = client.get(f"/api/v1/imagery/{served_id}/stac")
        _rerun_selects(db, parcel_id, "landsat", "LT05_B", f"{_LANDSAT_ITEMS}LT05_B")
        second = client.get(f"/api/v1/imagery/{served_id}/stac")
        third = client.get(f"/api/v1/imagery/{served_id}/stac")

    assert first.json()["id"] == "LT05_A"
    assert second.json()["id"] == "LT05_B"
    assert third.json()["id"] == "LT05_B"
    assert fetcher.get.await_count == 2


def test_the_landsat_callback_url_names_the_scene(client: TestClient, db: Session) -> None:
    """Titiler keeps a fetched item under this URL until its process restarts.

    The token expiry in ``v`` is the same before and after, so ``scene`` is
    the only thing that moves the key. Delete-the-fix: drop ``scene`` from
    ``_landsat_stac_url`` and the two URLs are equal.
    """
    parcel_id, served_id = _serve(db, "landsat", "LT05_A", f"{_LANDSAT_ITEMS}LT05_A")
    tiles = f"/api/v1/imagery/{served_id}/tiles/14/4757/6457"

    with _upstreams() as titiler:
        client.get(tiles)
        before = _stac_query(_titiler_url_param(titiler))

    _rerun_selects(db, parcel_id, "landsat", "LT05_B", f"{_LANDSAT_ITEMS}LT05_B")
    with _upstreams() as titiler:
        client.get(tiles)
        after = _stac_query(_titiler_url_param(titiler))

    assert before["v"] == after["v"]
    assert before.get("scene") != after.get("scene")
    assert after.get("scene") == _listed(client, parcel_id)["scene_key"]


def test_the_stac_callback_refuses_a_scene_the_row_no_longer_serves(
    client: TestClient, db: Session
) -> None:
    """Answering scene A's URL with scene B's item would file B under A in
    Titiler's cache, for a tile the proxy then marks immutable.

    Delete-the-fix: drop the ``scene != snap.scene_key`` check in
    ``get_signed_stac_item`` and the first answer is 200 with item B.
    """
    parcel_id, served_id = _serve(db, "landsat", "LT05_A", f"{_LANDSAT_ITEMS}LT05_A")
    key_a = _listed(client, parcel_id)["scene_key"]
    _rerun_selects(db, parcel_id, "landsat", "LT05_B", f"{_LANDSAT_ITEMS}LT05_B")
    key_b = _listed(client, parcel_id)["scene_key"]
    fetcher = _landsat_item_fetcher()

    with (
        _upstreams(),
        patch("app.api.v1.imagery._get_stac_fetch_client", return_value=fetcher),
    ):
        replaced = client.get(f"/api/v1/imagery/{served_id}/stac", params={"scene": key_a})
        current = client.get(f"/api/v1/imagery/{served_id}/stac", params={"scene": key_b})

    assert replaced.status_code == 404
    assert current.status_code == 200
    assert current.json()["id"] == "LT05_B"


# ── A failed full run is limited as a failed source is (STATUS.md RT-3) ──────
#
# Three states, and each is tested at the service and at the route: a visit
# starts a run now, a visit starts one after the cooldown, no visit starts one.


def _full_run(
    db: Session,
    parcel_id: uuid.UUID,
    status: str,
    hours_ago: float,
    *,
    reached_a_worker: bool = True,
    error_message: str | None = None,
) -> uuid.UUID:
    """A full run created ``hours_ago``, with a task row if a worker took it."""
    from app.models.parcels import TimelineRequest, TimelineRequestTask

    stamp = datetime.now(UTC) - timedelta(hours=hours_ago)
    run = TimelineRequest(
        id=uuid.uuid4(),
        parcel_id=parcel_id,
        status=status,
        error_message=error_message,
        created_at=stamp,
        updated_at=stamp,
    )
    db.add(run)
    if reached_a_worker:
        db.add(
            TimelineRequestTask(
                id=uuid.uuid4(),
                timeline_request_id=run.id,
                source="landsat",
                status=status if status in ("failed", "processing") else "complete",
                items_found=0,
            )
        )
    db.commit()
    return run.id


def _parcel_with_failed_runs(db: Session, *hours_ago: float) -> tuple[uuid.UUID, list[uuid.UUID]]:
    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id, "Failed Run Rd")
    return parcel_id, [_full_run(db, parcel_id, "failed", hours) for hours in hours_ago]


def _run_count(db: Session, parcel_id: uuid.UUID) -> int:
    return int(
        db.execute(
            text("SELECT COUNT(*) FROM timeline_requests WHERE parcel_id = :p"),
            {"p": parcel_id.hex},
        ).scalar_one()
    )


def test_a_failed_full_run_inside_the_cooldown_is_answered_and_nothing_starts(
    db: Session,
) -> None:
    """Delete-the-fix: the ``retry.held`` return in ``get_or_create_timeline_request``.

    Before it, every visit to this parcel started a full run.
    """
    from app.services.imagery import get_or_create_timeline_request

    parcel_id, (failed_id,) = _parcel_with_failed_runs(db, 1)

    request, created = get_or_create_timeline_request(db, parcel_id)

    assert (request.id, created) == (failed_id, False)
    assert request.status == "failed"
    assert _run_count(db, parcel_id) == 1


def test_a_failed_full_run_past_the_cooldown_is_replaced(db: Session) -> None:
    from app.services.imagery import get_or_create_timeline_request

    parcel_id, (failed_id,) = _parcel_with_failed_runs(db, 7)

    request, created = get_or_create_timeline_request(db, parcel_id)

    assert created is True
    assert request.id != failed_id
    assert request.status == "queued"


def test_three_failed_full_runs_in_a_row_stop_the_parcel(db: Session) -> None:
    """Each was past its cooldown when the next was made, and so is the last.

    Delete-the-fix: drop the limit in ``failed_run_retry`` and the fourth
    run starts, and a fifth six hours later, for ever.
    """
    from app.services.imagery import failed_run_retry, get_or_create_timeline_request

    parcel_id, runs = _parcel_with_failed_runs(db, 30, 20, 10)

    request, created = get_or_create_timeline_request(db, parcel_id)

    assert (request.id, created) == (runs[-1], False)
    assert _run_count(db, parcel_id) == 3
    retry = failed_run_retry(db, parcel_id)
    assert retry is not None
    assert (retry.failures, retry.exhausted, retry.retry_at) == (3, True, None)


def test_two_failed_full_runs_are_not_yet_the_limit(db: Session) -> None:
    from app.services.imagery import get_or_create_timeline_request

    parcel_id, _ = _parcel_with_failed_runs(db, 20, 10)

    _, created = get_or_create_timeline_request(db, parcel_id)

    assert created is True


def test_a_run_that_succeeds_resets_the_count(db: Session) -> None:
    """Two failures, a run that finished, one more failure: one in a row."""
    from app.services.imagery import failed_run_retry

    parcel_id, _ = _parcel_with_failed_runs(db, 40, 30)
    _full_run(db, parcel_id, "partial", 20)
    newest = _full_run(db, parcel_id, "failed", 10)

    retry = failed_run_retry(db, parcel_id)

    assert retry is not None
    assert (retry.latest.id, retry.failures, retry.exhausted) == (newest, 1, False)
    assert not retry.held(datetime.now(UTC))


def test_a_parcel_whose_newest_run_finished_has_no_failed_run_to_wait_on(db: Session) -> None:
    from app.services.imagery import failed_run_retry

    parcel_id, _ = _parcel_with_failed_runs(db, 30, 20, 10)
    _full_run(db, parcel_id, "complete", 1)

    assert failed_run_retry(db, parcel_id) is None


def test_a_failed_run_that_never_reached_a_worker_counts_for_nothing(db: Session) -> None:
    """A job the broker refused, or one no worker picked up: no task rows.

    Three of them a minute ago are neither a cooldown nor the limit, so a
    visit after a worker outage gets its page (DS-1).

    Delete-the-fix: drop the ``| started`` condition and this parcel is
    stopped for good.
    """
    from app.services.imagery import failed_run_retry, get_or_create_timeline_request

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id, "Never Ran Rd")
    for _ in range(3):
        _full_run(db, parcel_id, "failed", 0.02, reached_a_worker=False)

    assert failed_run_retry(db, parcel_id) is None
    _, created = get_or_create_timeline_request(db, parcel_id)
    assert created is True


def test_a_scoped_run_that_failed_is_not_a_failed_full_run(db: Session) -> None:
    from app.models.parcels import TimelineRequest
    from app.services.imagery import failed_run_retry

    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id, "Scoped Rd")
    with db.no_autoflush:
        _strand(db, parcel_id, ["landsat"], status="queued", age_hours=1)
    db.execute(text("UPDATE timeline_requests SET status = 'failed'"))
    db.commit()
    assert db.query(TimelineRequest).filter_by(parcel_id=parcel_id).count() == 1

    assert failed_run_retry(db, parcel_id) is None


def test_the_requeue_script_can_still_start_a_parcel_stopped_at_the_limit(db: Session) -> None:
    """``requeue_parcels.py`` creates its run with this function, which does
    not pass through the limit. When that run succeeds the parcel is served
    again. Fails if the limit is ever moved into ``_create_queued_request``.
    """
    from app.services.imagery import (
        create_queued_request_waiting,
        get_or_create_timeline_request,
        update_timeline_request_status,
    )

    parcel_id, _ = _parcel_with_failed_runs(db, 30, 20, 10)

    started, created = create_queued_request_waiting(
        db, parcel_id, deadline=time.monotonic() + 1, origin="heal"
    )

    assert created is True
    assert started.status == "queued"
    update_timeline_request_status(db, started, "complete")
    request, created = get_or_create_timeline_request(db, parcel_id)
    assert (request.id, created) == (started.id, False)


@pytest.mark.parametrize(
    ("hours_ago", "exhausted", "has_time"),
    [((7,), False, False), ((1,), False, True), ((30, 20, 10), True, False)],
    ids=["a visit tries now", "a visit tries after the cooldown", "no visit tries"],
)
def test_the_status_answer_says_what_a_visit_will_do_about_a_failed_run(
    client: TestClient,
    db: Session,
    hours_ago: tuple[float, ...],
    exhausted: bool,
    has_time: bool,
) -> None:
    """Delete-the-fix: drop the two fields from the answer and all three are null,
    which is what an API from before the limit sends."""
    from app.config import get_settings

    parcel_id, runs = _parcel_with_failed_runs(db, *hours_ago)

    body = client.get(f"/api/v1/timeline-requests/{runs[-1]}").json()

    assert body["status"] == "failed"
    assert body["retries_exhausted"] is exhausted
    assert (body["retry_at"] is not None) is has_time
    if has_time:
        retry_at = datetime.fromisoformat(body["retry_at"])
        expected = datetime.now(UTC) + timedelta(hours=get_settings().backfill_cooldown_hours - 1)
        assert abs((retry_at - expected).total_seconds()) < 60


def test_the_status_answer_has_no_retry_fields_for_a_run_that_did_not_fail(
    client: TestClient, db: Session
) -> None:
    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id, "Fine Rd")
    run_id = _full_run(db, parcel_id, "complete", 1)

    body = client.get(f"/api/v1/timeline-requests/{run_id}").json()

    assert (body["retry_at"], body["retries_exhausted"]) == (None, None)


@pytest.mark.parametrize(
    "hours_ago", [(1,), (30, 20, 10)], ids=["inside the cooldown", "at the limit"]
)
def test_the_trigger_answers_with_the_failed_run_and_starts_nothing(
    client: TestClient, db: Session, hours_ago: tuple[float, ...]
) -> None:
    """Not a full run, and not a scoped backfill on top of the failed one."""
    from app.services import imagery

    parcel_id, runs = _parcel_with_failed_runs(db, *hours_ago)

    with patch.object(imagery, "dispatch_timeline_task", return_value=True) as dispatch:
        resp = client.post(f"/api/v1/parcels/{parcel_id}/timeline")

    assert resp.status_code == 202
    assert resp.json() == {"timeline_request_id": str(runs[-1]), "refresh_request_id": None}
    dispatch.assert_not_called()
    assert _run_count(db, parcel_id) == len(runs)


def test_the_trigger_starts_a_run_once_the_cooldown_is_over(
    client: TestClient, db: Session
) -> None:
    from app.services import imagery

    parcel_id, (failed_id,) = _parcel_with_failed_runs(db, 7)

    with patch.object(imagery, "dispatch_timeline_task", return_value=True) as dispatch:
        resp = client.post(f"/api/v1/parcels/{parcel_id}/timeline")

    assert resp.json()["timeline_request_id"] != str(failed_id)
    dispatch.assert_called_once()


def test_the_held_list_names_stopped_and_cooling_parcels_and_no_others(db: Session) -> None:
    """What ``ledger_gaps.py --stopped-runs`` prints."""
    from app.services.imagery import held_failed_runs

    stopped, _ = _parcel_with_failed_runs(db, 30, 20, 10)
    cooling, _ = _parcel_with_failed_runs(db, 1)
    _parcel_with_failed_runs(db, 7)  # a visit starts this one
    served, _ = _parcel_with_failed_runs(db, 3)
    _full_run(db, served, "complete", 50)  # an older finished run is what a visit gets

    held = {retry.latest.parcel_id: retry.exhausted for retry in held_failed_runs(db)}

    assert held == {stopped: True, cooling: False}


# ── A stranded run counts and waits out nothing (owner call, 2026-12-26) ─────
#
# A run a visit's takeover or the janitor failed for its dead worker is our
# failure, not an upstream's: the next visit starts a run at once, as DS-1
# built, unless it is the third failure in a row. A run its sources failed
# still waits out the cooldown. The newest failure decides which.
#
# Delete-the-fix for all of these: the ``_was_stranded`` branch in
# ``failed_run_retry``. Without it a stranded run waits six hours.

_SOURCES_FAILED = "All sources failed"


def _failed_runs_of_kinds(db: Session, *runs: tuple[str, float]) -> tuple[uuid.UUID, uuid.UUID]:
    """A parcel whose failed full runs are of the given kinds, oldest first.

    Returns (parcel id, newest run id).
    """
    from app.services import imagery

    messages = {
        "takeover": imagery._TAKEOVER_ERROR,
        "janitor": imagery._STRANDED_ERROR,
        "sources": _SOURCES_FAILED,
        "timed out": "Task timed out",
    }
    parcel_id = uuid.uuid4()
    _insert_parcel(db, parcel_id, "Dead Worker Rd")
    run_ids = [
        _full_run(db, parcel_id, "failed", hours, error_message=messages[kind])
        for kind, hours in runs
    ]
    return parcel_id, run_ids[-1]


def test_a_run_the_janitor_failed_is_replaced_by_the_next_visit(db: Session) -> None:
    """The janitor's own write, then a visit. The takeover's own write is
    ``test_a_page_visit_takeover_fails_the_task_rows_too``."""
    from app.services.imagery import (
        failed_run_retry,
        get_or_create_timeline_request,
        sweep_stranded_work,
    )

    stranded_id, parcel_id = _stranded_setup(
        db, request_status="processing", task_status="processing", age_minutes=90
    )
    assert sweep_stranded_work(db) == (1, 0)

    retry = failed_run_retry(db, parcel_id)
    request, created = get_or_create_timeline_request(db, parcel_id)

    assert retry is not None
    assert (retry.latest.id, retry.failures, retry.exhausted) == (stranded_id, 1, False)
    assert created is True
    assert request.id != stranded_id
    assert request.status == "queued"


@pytest.mark.parametrize("kind", ["takeover", "janitor"])
def test_a_stranded_run_a_minute_old_waits_out_no_cooldown(db: Session, kind: str) -> None:
    from app.services.imagery import get_or_create_timeline_request

    parcel_id, stranded_id = _failed_runs_of_kinds(db, (kind, 0.02))

    request, created = get_or_create_timeline_request(db, parcel_id)

    assert created is True
    assert request.id != stranded_id
    assert _run_count(db, parcel_id) == 2


def test_three_stranded_runs_in_a_row_stop_the_parcel(db: Session) -> None:
    """Two died before; the visit takes over the third and is answered with it.

    Fails if a stranded run is ever left out of the count: then a parcel
    that kills its worker is given a new worker to kill at every visit.
    """
    from app.services.imagery import failed_run_retry, get_or_create_timeline_request

    parcel_id, _ = _failed_runs_of_kinds(db, ("janitor", 3), ("takeover", 2))
    dying_id = _full_run(db, parcel_id, "processing", 1)

    request, created = get_or_create_timeline_request(db, parcel_id)

    assert (request.id, created) == (dying_id, False)
    assert _reload(db, dying_id) == ("failed", "failed")
    assert _run_count(db, parcel_id) == 3
    retry = failed_run_retry(db, parcel_id)
    assert retry is not None
    assert (retry.failures, retry.exhausted, retry.retry_at) == (3, True, None)


@pytest.mark.parametrize("kind", ["sources", "timed out"])
def test_a_run_its_sources_failed_still_waits_out_the_cooldown(db: Session, kind: str) -> None:
    """A run the worker ended itself, by its sources or by its time limit, is
    not a stranded one: the worker was alive to say so."""
    from app.config import get_settings
    from app.services.imagery import failed_run_retry, get_or_create_timeline_request

    parcel_id, failed_id = _failed_runs_of_kinds(db, (kind, 1))

    request, created = get_or_create_timeline_request(db, parcel_id)

    assert (request.id, created) == (failed_id, False)
    assert _run_count(db, parcel_id) == 1
    retry = failed_run_retry(db, parcel_id)
    assert retry is not None and retry.retry_at is not None
    expected = datetime.now(UTC) + timedelta(hours=get_settings().backfill_cooldown_hours - 1)
    assert abs((retry.retry_at - expected).total_seconds()) < 60


@pytest.mark.parametrize(
    ("runs", "failures", "a_visit"),
    [
        ((("sources", 10), ("takeover", 0.02)), 2, "starts a run now"),
        ((("janitor", 10), ("sources", 1)), 2, "waits"),
        ((("janitor", 10), ("sources", 7)), 2, "starts a run now"),
        ((("sources", 30), ("sources", 20), ("janitor", 0.02)), 3, "starts none"),
        ((("takeover", 30), ("janitor", 20), ("sources", 10)), 3, "starts none"),
        ((("janitor", 30), ("sources", 20), ("takeover", 0.02)), 3, "starts none"),
    ],
    ids=[
        "sources then stranded",
        "stranded then sources, inside the cooldown",
        "stranded then sources, past the cooldown",
        "two of sources then stranded",
        "two stranded then sources",
        "alternating",
    ],
)
def test_the_two_kinds_mixed_count_together_and_the_newest_decides_the_wait(
    client: TestClient,
    db: Session,
    runs: tuple[tuple[str, float], ...],
    failures: int,
    a_visit: str,
) -> None:
    """The status answer is read first and the search is run second: what the
    page is told is what the next visit does."""
    from app.services.imagery import failed_run_retry, get_or_create_timeline_request

    parcel_id, newest_id = _failed_runs_of_kinds(db, *runs)

    retry = failed_run_retry(db, parcel_id)
    body = client.get(f"/api/v1/timeline-requests/{newest_id}").json()
    request, created = get_or_create_timeline_request(db, parcel_id)

    assert retry is not None
    assert retry.failures == failures
    told = (body["retries_exhausted"], body["retry_at"] is not None)
    assert (
        told
        == {
            "starts a run now": (False, False),
            "waits": (False, True),
            "starts none": (True, False),
        }[a_visit]
    )
    assert created is (a_visit == "starts a run now")
    assert (request.id == newest_id) is (a_visit != "starts a run now")


def test_the_held_list_has_no_parcel_whose_one_run_was_stranded(db: Session) -> None:
    from app.services.imagery import held_failed_runs

    _failed_runs_of_kinds(db, ("janitor", 0.02))
    stopped, _ = _failed_runs_of_kinds(db, ("janitor", 3), ("takeover", 2), ("janitor", 1))

    held = {retry.latest.parcel_id: retry.exhausted for retry in held_failed_runs(db)}

    assert held == {stopped: True}
