"""scripts/requeue_empty_property.py: which parcels it selects.

The script lives outside the backend package, so it is loaded by path.
"""

from __future__ import annotations

import importlib.util
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path
from types import ModuleType

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from app.models.parcels import TimelineRequest, TimelineRequestTask

_HERE = Path(__file__).resolve()
_SCRIPT = next(
    p / "scripts" / "requeue_empty_property.py"
    for p in _HERE.parents
    if (p / "scripts" / "requeue_empty_property.py").exists()
)


def _load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("requeue_empty_property", _SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["requeue_empty_property"] = module
    spec.loader.exec_module(module)
    return module


script = _load_script()


def _empty_property_parcel(
    factory: sessionmaker[Session], county: str, state_fips: str | None
) -> uuid.UUID:
    """A parcel whose latest full-scope run recorded property as complete with zero."""
    parcel_id = uuid.uuid4()
    with factory() as db:
        # Bare hex, as the ORM binds a UUID on SQLite: the script joins on it.
        db.execute(
            text(
                "INSERT INTO parcels (id, address, latitude, longitude, county, state_fips)"
                " VALUES (:id, '100 Test St', 39.8, -77.2, :county, :state)"
            ),
            {"id": parcel_id.hex, "county": county, "state": state_fips},
        )
        request = TimelineRequest(
            id=uuid.uuid4(),
            parcel_id=parcel_id,
            status="complete",
            sources=list(TimelineRequest.FULL_SCOPE),
            origin="user",
            created_at=datetime.now(UTC),
        )
        db.add(request)
        db.add(
            TimelineRequestTask(
                id=uuid.uuid4(),
                timeline_request_id=request.id,
                source="property",
                status="complete",
                items_found=0,
            )
        )
        db.commit()
    return parcel_id


def test_candidates_need_the_state_as_well_as_the_county_name(
    committing_db: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    """NV-01, the script caller: Adams County, Pennsylvania is not a candidate.

    Delete-the-fix: look the adapter up by county name alone and all three
    parcels are selected.
    """
    monkeypatch.setattr(script, "SessionLocal", committing_db)
    colorado = _empty_property_parcel(committing_db, "Adams", "08")
    _empty_property_parcel(committing_db, "Adams", "42")
    _empty_property_parcel(committing_db, "Adams", None)

    assert script.find_candidates(None) == [(colorado, "Adams")]
