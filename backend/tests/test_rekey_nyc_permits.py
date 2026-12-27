"""scripts/rekey_nyc_permits.py: stored NYC permit rows get the adapter's new id.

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
    p / "scripts" / "rekey_nyc_permits.py"
    for p in _HERE.parents
    if (p / "scripts" / "rekey_nyc_permits.py").exists()
)


def _load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("rekey_nyc_permits", _SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["rekey_nyc_permits"] = module
    spec.loader.exec_module(module)
    return module


script = _load_script()


def _parcel(db: Session) -> str:
    parcel_id = str(uuid.uuid4())
    db.execute(
        text(
            "INSERT INTO parcels (id, address, normalized_address, latitude, longitude)"
            " VALUES (:id, '2 BROADWAY', '2 BROADWAY', 40.7, -74.0)"
        ),
        {"id": parcel_id},
    )
    return parcel_id


def _row(
    db: Session,
    parcel_id: str,
    record_id: str,
    raw: dict[str, Any] | None,
    source: str = "nyc_permits",
) -> str:
    event_id = str(uuid.uuid4())
    db.execute(
        text(
            "INSERT INTO property_events"
            " (id, parcel_id, event_type, source, source_record_id, raw_data)"
            " VALUES (:id, :parcel_id, 'permit_other', :source, :record_id, :raw)"
        ),
        {
            "id": event_id,
            "parcel_id": parcel_id,
            "source": source,
            "record_id": record_id,
            "raw": json.dumps(raw) if raw is not None else None,
        },
    )
    return event_id


def _permit(
    job: str, kind: str, subtype: str | None = None, sequence: str = "01"
) -> dict[str, Any]:
    row = {"job__": job, "job_doc___": "01", "permit_type": kind, "permit_sequence__": sequence}
    if subtype:
        row["permit_subtype"] = subtype
    return row


@pytest.fixture
def stored(db: Session, monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    """One parcel as production holds it, and one a run reached before the script."""
    first = _parcel(db)
    second = _parcel(db)
    ids = {
        # Keyed by the job alone, as every stored row is today.
        "plumbing": _row(db, first, "121618856", _permit("121618856", "PL")),
        "renewal": _row(db, first, "121567063", _permit("121567063", "EW", "OT", "02")),
        "no_raw": _row(db, first, "100000001", None),
        # A sale, and another county's permit: not this script's.
        "sale": _row(db, first, "16-4201-2026-09-10", {"block": "16"}, source="nyc_sales"),
        "denver": _row(db, first, "2019-1", {"PERMIT_NUM": "2019-1"}, source="denver_permits"),
        # The second parcel was run after the deploy: one permit is stored
        # under both ids, and one row is already on its new id.
        "old_copy": _row(db, second, "110074179", _permit("110074179", "EW", "MH")),
        "new_copy": _row(db, second, "110074179-01-EW-MH", _permit("110074179", "EW", "MH")),
    }
    db.flush()
    monkeypatch.setattr(script, "SessionLocal", lambda: contextlib.nullcontext(db))
    return ids


def _record_ids(db: Session) -> dict[str, str]:
    rows = db.execute(text("SELECT id, source_record_id FROM property_events"))
    return {str(r[0]): str(r[1]) for r in rows}


def test_plan_rekeys_from_each_rows_own_raw_data(db: Session, stored: dict[str, str]) -> None:
    result = script.plan(db)

    assert result.rekey == {
        stored["plumbing"]: "121618856-01-PL",
        stored["renewal"]: "121567063-01-EW-OT",
    }
    # The new id is already held on that parcel: the old-keyed row is a second copy.
    assert result.delete == [stored["old_copy"]]
    assert (result.unchanged, result.no_raw_data, result.total) == (1, 1, 3)
    # A stored renewal stays a renewal, and the dry run says how many.
    assert result.later_issuance == 1


def test_dry_run_is_the_default_and_writes_nothing(
    db: Session, stored: dict[str, str], monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    before = _record_ids(db)
    monkeypatch.setattr(sys, "argv", ["rekey_nyc_permits.py"])

    script.main()

    out = capsys.readouterr().out
    assert "to re-key:               2" in out
    assert "to delete (second copy): 1" in out
    assert "TOTAL: 3 row(s) to change." in out
    assert "--write --expect 3" in out
    assert _record_ids(db) == before


def test_write_changes_exactly_the_planned_rows(
    db: Session, stored: dict[str, str], monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    before = _record_ids(db)
    monkeypatch.setattr(sys, "argv", ["rekey_nyc_permits.py", "--write", "--expect", "3"])

    script.main()

    assert "Changed 3 row(s)." in capsys.readouterr().out
    after = _record_ids(db)
    assert after[stored["plumbing"]] == "121618856-01-PL"
    assert after[stored["renewal"]] == "121567063-01-EW-OT"
    assert stored["old_copy"] not in after
    untouched = ("no_raw", "sale", "denver", "new_copy")
    assert {after[stored[name]] for name in untouched} == {
        before[stored[name]] for name in untouched
    }
    # Nothing left to do: the next dry run is zero.
    assert script.plan(db).total == 0


def test_write_refuses_when_the_total_is_not_the_dry_runs(
    db: Session, stored: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    before = _record_ids(db)
    monkeypatch.setattr(sys, "argv", ["rekey_nyc_permits.py", "--write", "--expect", "2"])

    with pytest.raises(SystemExit, match="REFUSING to write: 3 row"):
        script.main()

    assert _record_ids(db) == before


def test_write_refuses_when_the_statements_touch_another_number(
    db: Session, stored: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A row gone between the plan and the write: nothing is committed."""
    result = script.plan(db)
    db.execute(text("DELETE FROM property_events WHERE id = :id"), {"id": stored["plumbing"]})
    rolled_back: list[bool] = []
    monkeypatch.setattr(db, "rollback", lambda: rolled_back.append(True))
    monkeypatch.setattr(db, "commit", lambda: pytest.fail("committed a short write"))

    with pytest.raises(SystemExit, match="the statements reported 2 row"):
        script.apply(db, result, 3)

    assert rolled_back == [True]


@pytest.mark.parametrize("argv", [["--write"], ["--expect", "3"]])
def test_write_and_expect_go_together(
    argv: list[str], stored: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "argv", ["rekey_nyc_permits.py", *argv])

    with pytest.raises(SystemExit):
        script.main()
