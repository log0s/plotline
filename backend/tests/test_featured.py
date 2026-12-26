"""Tests for the featured locations API.

In particular: locks in the N+1 fix for ``GET /api/v1/featured``.
With the fix in place the endpoint runs ≤3 SQL queries regardless of
how many featured locations exist; previously it was 2N+1.
"""

from __future__ import annotations

import uuid
from contextlib import contextmanager
from datetime import date
from typing import TYPE_CHECKING, Any

from sqlalchemy import event, text

if TYPE_CHECKING:
    from fastapi.testclient import TestClient
    from sqlalchemy.orm import Session

from .conftest import seed_served_scene


def _seed(db: Session, n_locations: int = 5, snaps_per_parcel: int = 10) -> list[uuid.UUID]:
    """Insert N parcels + featured rows + snapshots. Return the parcel ids."""
    # Ensure the test SQLite DB has a featured_locations table — the
    # main conftest doesn't create it.
    db.execute(
        text("""
        CREATE TABLE IF NOT EXISTS featured_locations (
            id              TEXT PRIMARY KEY,
            parcel_id       TEXT NOT NULL REFERENCES parcels(id),
            name            TEXT NOT NULL,
            subtitle        TEXT NOT NULL,
            slug            TEXT NOT NULL UNIQUE,
            key_stat        TEXT,
            description     TEXT,
            preview_image_url TEXT,
            display_order   INTEGER NOT NULL DEFAULT 0,
            created_at      TEXT DEFAULT (datetime('now'))
        )
    """)
    )

    parcel_ids: list[uuid.UUID] = []
    for i in range(n_locations):
        pid = uuid.uuid4()
        parcel_ids.append(pid)
        db.execute(
            text(
                "INSERT INTO parcels (id, address, latitude, longitude, point) "
                "VALUES (:id, :addr, :lat, :lng, :pt)"
            ),
            {
                "id": str(pid),
                "addr": f"{i} Test St",
                "lat": 39.7 + i * 0.001,
                "lng": -105.0 - i * 0.001,
                "pt": f"POINT({-105.0 - i * 0.001} {39.7 + i * 0.001})",
            },
        )
        db.execute(
            text(
                "INSERT INTO featured_locations "
                "(id, parcel_id, name, subtitle, slug, display_order) "
                "VALUES (:id, :pid, :n, :s, :slug, :ord)"
            ),
            {
                "id": str(uuid.uuid4()),
                "pid": str(pid),
                "n": f"Featured {i}",
                "s": f"subtitle {i}",
                "slug": f"feat-{i}",
                "ord": i,
            },
        )
        # parcel_scenes, not imagery_snapshots: the earliest/latest ids the
        # featured cards carry come from the normalized shape since the ADR
        # 0001 step-3 cutover, and seeding the old table leaves this endpoint
        # with no bounds at all. One served period per month, so each parcel's
        # ten rows fall in ten distinct group_keys.
        for s in range(snaps_per_parcel):
            captured = date(2010 + s, 6, 1)
            seed_served_scene(
                db,
                parcel_id=pid,
                source="naip",
                capture_date=captured,
                stac_item_id=f"item-{i}-{s}",
                stac_collection="naip",
                cog_url=f"https://example.com/{i}/{s}.tif",
            )
    db.commit()
    return parcel_ids


@contextmanager
def _count_queries(db: Session) -> Any:
    """Count SELECT statements issued on the bound engine while inside."""
    counter: dict[str, int] = {"n": 0}
    engine = db.get_bind()

    def _before_cursor_execute(_c, _cur, statement, _p, _ctx, _em):  # type: ignore[no-untyped-def]
        if statement.lstrip().upper().startswith("SELECT"):
            counter["n"] += 1

    event.listen(engine, "before_cursor_execute", _before_cursor_execute)
    try:
        yield counter
    finally:
        event.remove(engine, "before_cursor_execute", _before_cursor_execute)


def test_list_featured_uses_constant_queries(client: TestClient, db: Session) -> None:
    """/featured should issue ≤3 SELECTs no matter how many locations exist."""
    _seed(db, n_locations=5, snaps_per_parcel=10)

    with _count_queries(db) as counter:
        response = client.get("/api/v1/featured")

    assert response.status_code == 200
    body = response.json()
    assert len(body["locations"]) == 5

    # Pre-fix: 2N+1 = 11 queries for N=5. With the batch loader it's
    # 3 queries: list locations, batch parcels, batch snapshots.
    assert counter["n"] <= 4, f"featured endpoint ran {counter['n']} SELECT statements; expected ≤4"


def test_list_featured_returns_snapshot_endpoints(client: TestClient, db: Session) -> None:
    """earliest/latest snapshot ids should be the chronological extremes."""
    parcel_ids = _seed(db, n_locations=1, snaps_per_parcel=3)

    response = client.get("/api/v1/featured")
    assert response.status_code == 200
    locs = response.json()["locations"]
    assert len(locs) == 1
    loc = locs[0]
    assert loc["parcel_id"] == str(parcel_ids[0])
    # 3 snapshots seeded at 30-day intervals starting 2010-01-01;
    # earliest and latest should be different snapshot ids.
    assert loc["earliest_snapshot_id"] is not None
    assert loc["latest_snapshot_id"] is not None
    assert loc["earliest_snapshot_id"] != loc["latest_snapshot_id"]


def test_list_featured_skips_missing_parcel(client: TestClient, db: Session) -> None:
    """A featured row referencing a non-existent parcel is skipped, not a 500."""
    db.execute(
        text("""
        CREATE TABLE IF NOT EXISTS featured_locations (
            id              TEXT PRIMARY KEY,
            parcel_id       TEXT NOT NULL REFERENCES parcels(id),
            name            TEXT NOT NULL,
            subtitle        TEXT NOT NULL,
            slug            TEXT NOT NULL UNIQUE,
            key_stat        TEXT,
            description     TEXT,
            preview_image_url TEXT,
            display_order   INTEGER NOT NULL DEFAULT 0,
            created_at      TEXT DEFAULT (datetime('now'))
        )
    """)
    )
    db.execute(
        text(
            "INSERT INTO featured_locations "
            "(id, parcel_id, name, subtitle, slug, display_order) "
            "VALUES (:id, :pid, :n, :s, :slug, :ord)"
        ),
        {
            "id": str(uuid.uuid4()),
            "pid": str(uuid.uuid4()),
            "n": "Orphan",
            "s": "no parcel",
            "slug": "orphan",
            "ord": 0,
        },
    )
    db.commit()

    response = client.get("/api/v1/featured")
    assert response.status_code == 200
    assert response.json()["locations"] == []


# ── Featured copy the page can support (STATUS.md FV-6) ───────────────────────


def _seeded_locations() -> list[dict[str, Any]]:
    """``FEATURED_LOCATIONS`` from ``scripts/seed_featured.py``, loaded by path."""
    import importlib.util
    from pathlib import Path

    script = next(
        candidate
        for parent in Path(__file__).resolve().parents
        if (candidate := parent / "scripts" / "seed_featured.py").exists()
    )
    spec = importlib.util.spec_from_file_location("seed_featured", script)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    locations: list[dict[str, Any]] = module.FEATURED_LOCATIONS
    return locations


def _census_sentences(copy: str) -> list[str]:
    import re

    return [
        sentence
        for sentence in re.split(r"(?<=[.;])\s+", copy)
        if re.search(r"census|population", sentence, re.IGNORECASE)
    ]


def test_no_featured_copy_claims_census_data_from_2000() -> None:
    """FV-6: Green Valley Ranch promised "Census data back to 2000" and a
    population that "grew thousands of percent since 2000". The page's first
    census year for that parcel is 2010, as it is for every featured parcel
    (2009 or 2010 in production, 2026-12-26), so the page cannot show either.

    Delete-the-fix: restore either sentence.
    """
    locations = _seeded_locations()
    assert len(locations) >= 6

    claims = [
        sentence
        for location in locations
        for field in ("key_stat", "description", "subtitle")
        for sentence in _census_sentences(location[field])
    ]

    assert claims, "the search found no census sentence at all, so it proves nothing"
    assert [sentence for sentence in claims if "2000" in sentence] == []


def test_the_readme_blurb_makes_the_same_census_claim_as_the_seed() -> None:
    """FV-6's third sentence. The README's featured blurbs repeat the seeded
    descriptions; this one drifted once already (STATUS.md T6)."""
    from pathlib import Path

    import pytest

    readme = Path(__file__).resolve().parents[2] / "README.md"
    if not readme.exists():
        pytest.skip("README.md not mounted in this test environment")
    blurbs = [
        line for line in readme.read_text().splitlines() if line.startswith("**") and " — " in line
    ]
    assert len(blurbs) >= 5

    claims = [sentence for blurb in blurbs for sentence in _census_sentences(blurb)]

    assert claims, "the search found no census sentence at all, so it proves nothing"
    assert [sentence for sentence in claims if "2000" in sentence] == []
