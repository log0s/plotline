"""scripts/recheck_property_events.py (REC-1): stored rows against the matcher.

The script lives outside the backend package, so it is loaded by path.
"""

from __future__ import annotations

import contextlib
import importlib.util
import json
import sys
import uuid
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

_HERE = Path(__file__).resolve()
_SCRIPT = next(
    p / "scripts" / "recheck_property_events.py"
    for p in _HERE.parents
    if (p / "scripts" / "recheck_property_events.py").exists()
)


def _load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("recheck_property_events", _SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["recheck_property_events"] = module
    spec.loader.exec_module(module)
    return module


script = _load_script()


def _parcel(db: Session, address: str, county: str, state_fips: str) -> str:
    parcel_id = str(uuid.uuid4())
    db.execute(
        text(
            "INSERT INTO parcels"
            " (id, address, normalized_address, latitude, longitude, county, state_fips)"
            " VALUES (:id, :address, :address, 38.87, -77.0, :county, :state)"
        ),
        {"id": parcel_id, "address": address, "county": county, "state": state_fips},
    )
    return parcel_id


def _row(db: Session, parcel_id: str, source: str, raw: dict[str, Any] | None) -> str:
    event_id = str(uuid.uuid4())
    db.execute(
        text(
            "INSERT INTO property_events"
            " (id, parcel_id, event_type, source, source_record_id, raw_data)"
            " VALUES (:id, :parcel_id, 'permit_other', :source, :id, :raw)"
        ),
        {
            "id": event_id,
            "parcel_id": parcel_id,
            "source": source,
            "raw": json.dumps(raw) if raw is not None else None,
        },
    )
    return event_id


@pytest.fixture
def stored(db: Session, monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    """Two parcels holding the local database's real wrong rows, and right ones."""
    navy = _parcel(db, "1300 4TH ST SE, WASHINGTON, DC, 20003", "District of Columbia", "11")
    broadway = _parcel(db, "1600 BROADWAY, DENVER, CO, 80202", "Denver", "08")

    def dc(address: str) -> str:
        return _row(db, navy, "dc_permits", {"FULL_ADDRESS": address, "PERMIT_ID": address})

    def denver(address: str) -> str:
        return _row(db, broadway, "denver_permits", {"ADDRESS": address, "PERMIT_NUM": address})

    ids = {
        "navy_right": dc("1300 4TH ST SE RU-1, WASHINGTON, DC 20003"),
        "navy_44th": dc("1300 44TH ST NE, WASHINGTON, DC 20019"),
        "navy_ne": dc("1300 4TH ST NE, WASHINGTON, DC 20002"),
        "navy_u_st": dc("1300 U ST SE 4, WASHINGTON, DC 20020"),
        "navy_no_raw": _row(db, navy, "dc_permits", None),
        "navy_old_source": _row(db, navy, "dc_assessments", {"FULL_ADDRESS": "9 ELSEWHERE ST"}),
        "broadway_north": denver("1600 N Broadway 470"),
        "broadway_bare": denver("1600 BROADWAY"),
        "broadway_south": denver("1600 S Broadway"),
    }
    db.flush()
    monkeypatch.setattr(script, "SessionLocal", lambda: contextlib.nullcontext(db))
    return ids


def _remaining(db: Session) -> set[str]:
    return {str(r[0]) for r in db.execute(text("SELECT id FROM property_events"))}


_WRONG = {"navy_44th", "navy_ne", "navy_u_st", "broadway_south"}


def test_recheck_finds_the_rows_todays_matcher_rejects(db: Session, stored: dict[str, str]) -> None:
    """The Denver verdict needs the adapter's directions, found by county and state."""
    verdicts = script.recheck(db)

    wrong = {event_id for v in verdicts for event_id in v.wrong_ids}
    assert wrong == {stored[name] for name in _WRONG}
    # No address to judge, or a source no adapter writes: counted, never condemned.
    assert sum(v.not_judged for v in verdicts) == 2


def test_dry_run_is_the_default_and_deletes_nothing(
    db: Session, stored: dict[str, str], monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    monkeypatch.setattr(sys, "argv", ["recheck_property_events.py"])

    script.main()

    out = capsys.readouterr().out
    assert "District of Columbia, 11: 3 / 6" in out
    assert "Denver, 08: 1 / 3" in out
    assert "1300 4TH ST SE  [District of Columbia, 11]: 3 / 6" in out
    assert "1 x dc_permits  1300 44TH ST NE, WASHINGTON, DC 20019" in out
    assert "1 x denver_permits  1600 S Broadway" in out
    assert "TOTAL: 4 of 9 stored row(s) fail the matcher." in out
    assert "--delete --expect 4" in out
    assert _remaining(db) == set(stored.values())


def test_delete_removes_exactly_the_failing_rows(
    db: Session, stored: dict[str, str], monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    monkeypatch.setattr(sys, "argv", ["recheck_property_events.py", "--delete", "--expect", "4"])

    script.main()

    assert "Deleted 4 row(s)." in capsys.readouterr().out
    assert _remaining(db) == {stored[name] for name in stored if name not in _WRONG}


@pytest.mark.parametrize("expect", ["3", "5", "0"])
def test_delete_refuses_when_the_count_is_not_the_dry_runs(
    db: Session, stored: dict[str, str], monkeypatch: pytest.MonkeyPatch, expect: str
) -> None:
    """Delete-the-fix: drop the ``len(ids) != expect`` refusal and all four rows go."""
    monkeypatch.setattr(sys, "argv", ["recheck_property_events.py", "--delete", "--expect", expect])

    with pytest.raises(SystemExit) as exc:
        script.main()

    assert "REFUSING to delete: 4 row(s) fail the matcher now" in str(exc.value)
    assert _remaining(db) == set(stored.values())


def test_delete_refuses_when_the_delete_touches_another_number(
    db: Session, stored: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A row gone between the read and the DELETE: nothing is committed."""
    verdicts = script.recheck(db)
    db.execute(text("DELETE FROM property_events WHERE id = :id"), {"id": stored["navy_ne"]})
    rolled_back: list[bool] = []
    monkeypatch.setattr(db, "rollback", lambda: rolled_back.append(True))
    monkeypatch.setattr(db, "commit", lambda: pytest.fail("committed a short delete"))

    with pytest.raises(SystemExit) as exc:
        script.delete_wrong(db, verdicts, 4)

    assert "the DELETE reported 3 row(s), not 4" in str(exc.value)
    assert rolled_back == [True]


def test_delete_needs_the_expected_count(
    stored: dict[str, str], monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    monkeypatch.setattr(sys, "argv", ["recheck_property_events.py", "--delete"])

    with pytest.raises(SystemExit) as exc:
        script.main()

    assert exc.value.code == 2
    assert "--delete needs --expect N" in capsys.readouterr().err


# ── The four rows of UA-2: another street's permits under 2 Broadway ─────────


@pytest.fixture
def two_broadway(db: Session, monkeypatch: pytest.MonkeyPatch) -> dict[str, list[str]]:
    """Production's 64a47cd8 in small: rows stored before the matcher learned
    that a street type the parcel lacks is another street."""
    parcel = _parcel(db, "2 BROADWAY, NEW YORK, NY, 10004", "New York", "36")

    def permits(street: str, count: int) -> list[str]:
        return [
            _row(
                db,
                parcel,
                "nyc_permits",
                {"house__": "2", "street_name": street, "job__": f"{street}-{n}"},
            )
            for n in range(count)
        ]

    ids = {"own": permits("BROADWAY", 6), "terrace": permits("BROADWAY TERRACE", 4)}
    db.flush()
    monkeypatch.setattr(script, "SessionLocal", lambda: contextlib.nullcontext(db))
    return ids


def test_the_dry_run_finds_the_four_rows_of_the_other_street(
    db: Session, two_broadway: dict[str, list[str]], monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    """Delete-the-fix: without the matcher's rule this prints 0 of 10, which
    is what the recheck of 2026-12-26 printed for these rows in production."""
    monkeypatch.setattr(sys, "argv", ["recheck_property_events.py"])

    script.main()

    out = capsys.readouterr().out
    assert "New York, 36: 4 / 10" in out
    assert "4 x nyc_permits  2 BROADWAY TERRACE" in out
    assert "TOTAL: 4 of 10 stored row(s) fail the matcher." in out
    assert "--delete --expect 4" in out
    assert _remaining(db) == {*two_broadway["own"], *two_broadway["terrace"]}


def test_the_delete_removes_the_four_and_keeps_the_parcels_own(
    db: Session, two_broadway: dict[str, list[str]], monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    monkeypatch.setattr(sys, "argv", ["recheck_property_events.py", "--delete", "--expect", "4"])

    script.main()

    assert "Deleted 4 row(s)." in capsys.readouterr().out
    assert _remaining(db) == set(two_broadway["own"])
