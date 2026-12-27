"""``scripts/ledger_gaps.py``'s stale bucket (Y3).

The script lives outside the backend package, so it is loaded by path,
matching ``test_requeue_parcels.py``.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from sqlalchemy.orm import Session, sessionmaker

from tests.test_ledger_selection import _parcel, _record, _run

_HERE = Path(__file__).resolve()
_SCRIPT = next(p / "scripts" / "ledger_gaps.py" for p in _HERE.parents if (p / "scripts").exists())


def _load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("ledger_gaps", _SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["ledger_gaps"] = module
    spec.loader.exec_module(module)
    return module


script = _load_script()


def test_a_retired_year_is_reported_stale_not_hidden(
    committing_db: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(script, "SessionLocal", committing_db)

    parcel_id = _parcel(committing_db)
    tasks = _run(committing_db, parcel_id, sources=("census",), age_hours=2)
    _record(committing_db, tasks["census"], "census_decennial", "1990", "absent", "api_no_data")
    _record(committing_db, tasks["census"], "census_decennial", "2000", "absent", "api_no_data")

    rows = script._fetch(None, None, None)
    by_group = {r.group_key: r for r in rows if r.parcel_id == str(parcel_id)}

    assert by_group["1990"].stale is True
    assert by_group["2000"].stale is False


def test_an_exhausted_group_is_reported_as_exhausted_not_as_retry(
    committing_db: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    """NV-12: the report must not say ``retry`` for a group nothing retries."""
    monkeypatch.setattr(script, "SessionLocal", committing_db)

    parcel_id = _parcel(committing_db)
    for age_hours in (30, 20, 10):
        tasks = _run(committing_db, parcel_id, sources=("landsat",), age_hours=age_hours)
        _record(committing_db, tasks["landsat"], "landsat", "1993", "failed", "read_timeout")
    _record(committing_db, tasks["landsat"], "landsat", "1994", "failed", "read_timeout")

    by_group = {r.group_key: r for r in script._fetch(None, str(parcel_id), None)}

    assert by_group["1993"].policy == "exhausted"
    assert by_group["1994"].policy == "retry"


def test_stale_bucket_prints_the_retired_group(
    committing_db: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    monkeypatch.setattr(script, "SessionLocal", committing_db)

    parcel_id = _parcel(committing_db)
    tasks = _run(committing_db, parcel_id, sources=("census",), age_hours=2)
    _record(committing_db, tasks["census"], "census_decennial", "1990", "absent", "api_no_data")

    rows = script._fetch(None, str(parcel_id), None)
    script._print_stale(rows)

    out = capsys.readouterr().out
    assert "1 stale" in out
    assert "census_decennial" in out
    assert "1990" in out


def test_stale_bucket_is_silent_when_nothing_is_stale(
    committing_db: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    monkeypatch.setattr(script, "SessionLocal", committing_db)

    parcel_id = _parcel(committing_db)
    tasks = _run(committing_db, parcel_id, sources=("census",), age_hours=2)
    _record(committing_db, tasks["census"], "census_decennial", "2000", "absent", "api_no_data")

    rows = script._fetch(None, str(parcel_id), None)
    script._print_stale(rows)

    assert capsys.readouterr().out == ""


def test_stopped_runs_lists_the_parcels_a_visit_starts_nothing_for(
    committing_db: sessionmaker[Session],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """RT-3's read-only command: one parcel at the limit, one in its cooldown.

    It prints that list and not the ledger report.
    """
    from tests.test_imagery import _parcel_with_failed_runs

    with committing_db() as db:
        stopped, _ = _parcel_with_failed_runs(db, 30, 20, 10)
        cooling, _ = _parcel_with_failed_runs(db, 1)
    monkeypatch.setattr(script, "SessionLocal", committing_db)
    monkeypatch.setattr(sys, "argv", ["ledger_gaps.py", "--stopped-runs"])

    script.main()

    out = capsys.readouterr().out
    at_limit, waiting = out.split("Waiting out the cooldown")
    assert "Stopped at the limit (3 failed full runs in a row): 1 parcel(s)." in at_limit
    assert f"{stopped}  failed 3 in a row" in at_limit
    assert "requeue_parcels.py --require-sha" in at_limit
    assert waiting.startswith(" before a visit tries again: 1 parcel(s).")
    assert f"{cooling}  failed 1 in a row" in waiting
    assert "retry from" in waiting
    assert "triples with a recorded outcome" not in out
