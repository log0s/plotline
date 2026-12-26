"""scripts/delete_non_property_parcels.py (AA4, SP-2), on real PostgreSQL.

The SQLite schema the other script tests use has no foreign keys worth the
name and no ``featured_locations``, and the point of this script is what a
parcel's rows are in the migrated database. So every test here runs against
a throwaway PostgreSQL database migrated to head.

Skipped without ``TEST_POSTGRES_URL``, and a failure rather than a skip in CI.
"""

from __future__ import annotations

import contextlib
import importlib.util
import os
import sys
import uuid
from collections.abc import Iterator
from datetime import UTC, date, datetime
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from alembic import command
from app.models.parcels import (
    CensusSnapshot,
    FeaturedLocation,
    Parcel,
    ParcelScene,
    PropertyEvent,
    Scene,
    TimelineRequest,
    TimelineRequestTask,
    TimelineTaskYear,
)
from tests.test_migrations_postgres import (
    _MAINTENANCE_URL,
    _alembic_config,
    _database_url,
    _temp_database,
    requires_postgres,
)

_HERE = Path(__file__).resolve()
_SCRIPTS = next(
    p / "scripts"
    for p in _HERE.parents
    if (p / "scripts" / "delete_non_property_parcels.py").exists()
)


def _load_script() -> ModuleType:
    # The script imports the seed lists from its own directory, as it does
    # when run as ``python scripts/delete_non_property_parcels.py``.
    sys.path.insert(0, str(_SCRIPTS))
    try:
        spec = importlib.util.spec_from_file_location(
            "delete_non_property_parcels", _SCRIPTS / "delete_non_property_parcels.py"
        )
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules["delete_non_property_parcels"] = module
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(str(_SCRIPTS))


script = _load_script()

_TABLES = [table for table, _ in script.TABLES]


def test_the_delete_tests_are_not_silently_skipped() -> None:
    if os.environ.get("CI") and not _MAINTENANCE_URL:
        pytest.fail(
            "TEST_POSTGRES_URL is not set, so the parcel delete tests would skip. "
            "CI must run them; see .github/workflows/deploy.yml."
        )


@pytest.fixture
def pg(monkeypatch: pytest.MonkeyPatch) -> Iterator[Session]:
    with _temp_database() as url:
        with _database_url(url):
            command.upgrade(_alembic_config(), "head")
        engine = create_engine(url, poolclass=NullPool)
        try:
            with Session(engine) as session:
                monkeypatch.setattr(script, "SessionLocal", lambda: contextlib.nullcontext(session))
                yield session
        finally:
            engine.dispose()


def _parcel(db: Session, address: str, status: str = "complete") -> str:
    """A parcel with one row in every table that hangs on it: 7 rows."""
    parcel = Parcel(
        address=address,
        normalized_address=address,
        latitude=37.32,
        longitude=-122.03,
        point="SRID=4326;POINT(-122.03 37.32)",
        county="Santa Clara",
        state_fips="06",
    )
    db.add(parcel)
    db.flush()
    request = TimelineRequest(parcel_id=parcel.id, status=status)
    db.add(request)
    db.flush()
    task = TimelineRequestTask(timeline_request_id=request.id, source="naip", status="complete")
    db.add(task)
    db.flush()
    scene = Scene(
        source="naip",
        collection="naip",
        item_id=f"item-{parcel.id}",
        capture_date=date(2022, 6, 1),
        cog_url=f"https://example.test/{parcel.id}.tif",
        provenance="selection",
        fetched_at=datetime.now(UTC),
    )
    db.add(scene)
    db.flush()
    db.add_all(
        [
            TimelineTaskYear(task_id=task.id, source="naip", group_key="2022", outcome="ok"),
            ParcelScene(
                parcel_id=parcel.id,
                source="naip",
                group_key="2022",
                scene_id=scene.id,
                selected_at=datetime.now(UTC),
            ),
            CensusSnapshot(
                parcel_id=parcel.id, tract_fips="06085508101", dataset="acs5", year=2022
            ),
            PropertyEvent(
                parcel_id=parcel.id, event_type="permit_other", source="san_jose_permits"
            ),
        ]
    )
    db.commit()
    return str(parcel.id)


def _rows(db: Session, parcel_id: str) -> dict[str, int]:
    return {
        table: db.execute(
            script._ids(f"SELECT count(*) FROM {table} WHERE {where}"), {"ids": [parcel_id]}
        ).scalar_one()
        for table, where in script.TABLES
    }


def _run(monkeypatch: pytest.MonkeyPatch, *args: str) -> None:
    monkeypatch.setattr(sys, "argv", ["delete_non_property_parcels.py", *args])
    script.main()


_ALL = dict.fromkeys(_TABLES, 1)
_NONE = dict.fromkeys(_TABLES, 0)


@requires_postgres
def test_the_table_list_is_every_table_that_reaches_a_parcel(pg: Session) -> None:
    """The reference map, checked against the migrated schema in both
    directions: no table is missing from the list and none is listed that
    does not reference parcels."""
    referencing = {row[0] for row in pg.execute(script._REFERENCING)}

    assert referencing == (set(_TABLES) - {"parcels"}) | {"featured_locations"}
    assert script.unknown_tables(pg) == []


@requires_postgres
def test_dry_run_counts_rows_by_table_and_deletes_nothing(
    pg: Session, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    town = _parcel(pg, "Cupertino, California 95014")

    _run(monkeypatch, town)

    out = capsys.readouterr().out
    assert f"{town}  Cupertino, California 95014  [Santa Clara, 06]" in out
    assert (
        "timeline_task_years 1 | timeline_request_tasks 1 | timeline_requests 1 | "
        "parcel_scenes 1 | census_snapshots 1 | property_events 1 | parcels 1" in out
    )
    assert "TOTAL: 7 row(s) on 1 parcel(s); 0 parcel(s) refused." in out
    assert "--delete --expect 7" in out
    assert _rows(pg, town) == _ALL


@requires_postgres
def test_dry_run_with_no_ids_lists_the_parcels_with_no_house_number(
    pg: Session, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    town = _parcel(pg, "Cupertino, California 95014")
    house = _parcel(pg, "10300 TORRE AVE, CUPERTINO, CA, 95014")

    _run(monkeypatch)

    out = capsys.readouterr().out
    assert town in out
    assert house not in out
    assert "TOTAL: 7 row(s) on 1 parcel(s)" in out


@requires_postgres
def test_delete_removes_the_parcel_and_every_row_under_it(
    pg: Session, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    """Delete-the-fix: drop a table from ``TABLES`` and the count is short."""
    town = _parcel(pg, "Cupertino, California 95014")
    street = _parcel(pg, "Apple Park Way, Cupertino, California 95014")
    house = _parcel(pg, "10300 TORRE AVE, CUPERTINO, CA, 95014")

    _run(monkeypatch, "--delete", "--expect", "14", town, street)

    assert "Deleted 14 row(s) on 2 parcel(s)." in capsys.readouterr().out
    assert _rows(pg, town) == _NONE
    assert _rows(pg, street) == _NONE
    assert _rows(pg, house) == _ALL
    # A scene is not a parcel's: all three stay.
    assert pg.execute(text("SELECT count(*) FROM scenes")).scalar_one() == 3


@requires_postgres
@pytest.mark.parametrize("expect", ["6", "8", "0"])
def test_delete_refuses_when_the_count_is_not_the_dry_runs(
    pg: Session, monkeypatch: pytest.MonkeyPatch, expect: str
) -> None:
    town = _parcel(pg, "Cupertino, California 95014")

    with pytest.raises(SystemExit) as exc:
        _run(monkeypatch, "--delete", "--expect", expect, town)

    assert "REFUSING to delete: these parcels hold 7 row(s) now" in str(exc.value)
    assert _rows(pg, town) == _ALL


@requires_postgres
def test_a_featured_parcel_is_refused_and_stops_the_run(
    pg: Session, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    town = _parcel(pg, "Cupertino, California 95014")
    featured = _parcel(pg, "Reflecting Pool, Washington, District of Columbia")
    pg.add(
        FeaturedLocation(parcel_id=uuid.UUID(featured), name="Pool", subtitle="A pool", slug="pool")
    )
    pg.commit()

    with pytest.raises(SystemExit) as exc:
        _run(monkeypatch, "--delete", "--expect", "14", town, featured)

    assert "REFUSING to delete: 1 parcel(s) refused" in str(exc.value)
    assert "REFUSED: it is a featured location" in capsys.readouterr().out
    assert _rows(pg, town) == _ALL
    assert _rows(pg, featured) == _ALL
    assert pg.execute(text("SELECT count(*) FROM featured_locations")).scalar_one() == 1


@requires_postgres
def test_a_seeded_address_is_refused(
    pg: Session, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    """``seed.py`` posts 1437 Bannock St; however the parcel spells it."""
    seeded = _parcel(pg, "1437 BANNOCK ST, DENVER, CO, 80202")

    with pytest.raises(SystemExit):
        _run(monkeypatch, "--delete", "--expect", "7", "--allow-house-number", seeded)

    assert "REFUSED: it is a seeded address" in capsys.readouterr().out
    assert _rows(pg, seeded) == _ALL


@requires_postgres
@pytest.mark.parametrize("status", ["queued", "processing"])
def test_a_parcel_with_a_request_in_flight_is_refused(
    pg: Session, monkeypatch: pytest.MonkeyPatch, capsys: Any, status: str
) -> None:
    town = _parcel(pg, "Cupertino, California 95014", status=status)

    with pytest.raises(SystemExit):
        _run(monkeypatch, "--delete", "--expect", "7", town)

    assert "REFUSED: a request for it is queued or processing" in capsys.readouterr().out
    assert _rows(pg, town) == _ALL


@requires_postgres
def test_a_property_is_refused_unless_allowed(
    pg: Session, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    house = _parcel(pg, "10300 TORRE AVE, CUPERTINO, CA, 95014")

    with pytest.raises(SystemExit):
        _run(monkeypatch, "--delete", "--expect", "7", house)
    assert "REFUSED: its address has a house number" in capsys.readouterr().out
    assert _rows(pg, house) == _ALL

    _run(monkeypatch, "--delete", "--expect", "7", "--allow-house-number", house)
    assert _rows(pg, house) == _NONE


@requires_postgres
def test_an_id_that_is_not_a_parcel_is_refused(
    pg: Session, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    town = _parcel(pg, "Cupertino, California 95014")

    with pytest.raises(SystemExit):
        _run(monkeypatch, "--delete", "--expect", "7", town, str(uuid.uuid4()))

    assert "REFUSED: no such parcel" in capsys.readouterr().out
    assert _rows(pg, town) == _ALL


@requires_postgres
def test_a_table_the_script_does_not_know_is_refused(
    pg: Session, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    """A later migration hangs a new table on parcels, or on a request. Its
    rows would cascade away uncounted."""
    town = _parcel(pg, "Cupertino, California 95014")
    pg.execute(
        text(
            "CREATE TABLE request_notes (id serial PRIMARY KEY, request_id uuid"
            " REFERENCES timeline_requests(id) ON DELETE CASCADE)"
        )
    )
    pg.commit()

    with pytest.raises(SystemExit) as exc:
        _run(monkeypatch, "--delete", "--expect", "7", town)

    assert "1 unknown table(s)" in str(exc.value)
    assert "REFUSED: table request_notes references parcels" in capsys.readouterr().out
    assert _rows(pg, town) == _ALL


@requires_postgres
def test_delete_refuses_when_the_deletes_touch_another_number(
    pg: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The count says 8 and the DELETEs remove 7: nothing is committed."""
    town = _parcel(pg, "Cupertino, California 95014")
    survey = script.survey

    def one_more(*args: Any) -> Any:
        surveyed = survey(*args)
        surveyed[0].counts["property_events"] += 1
        return surveyed

    monkeypatch.setattr(script, "survey", one_more)

    with pytest.raises(SystemExit) as exc:
        script.delete_parcels(pg, [town], 8, False)

    assert "the DELETEs reported 7 row(s), not 8" in str(exc.value)
    assert _rows(pg, town) == _ALL


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (["--delete", str(uuid.uuid4())], "--delete needs --expect N"),
        (["--delete", "--expect", "7"], "--delete needs the parcel ids"),
        (["--expect", "7", str(uuid.uuid4())], "--expect only means something with --delete"),
        (["2e30825d"], "is not a full parcel id"),
    ],
)
def test_delete_needs_the_flag_the_ids_and_the_count(
    monkeypatch: pytest.MonkeyPatch, capsys: Any, args: list[str], message: str
) -> None:
    with pytest.raises(SystemExit) as exc:
        _run(monkeypatch, *args)

    assert exc.value.code == 2
    assert message in capsys.readouterr().err
