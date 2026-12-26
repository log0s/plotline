"""Deployment-gate tests for scripts/requeue_parcels.py.

The script lives outside the backend package, so it is loaded by path.
Every test exercises ``_check_deploy_gate`` directly: the gate runs before
any database access, so nothing here needs a session.

The gate reads the worker image the script is running in
(``app.services.deploy.worker_image_version``), not the API's health
endpoint: that one passed while the worker ran older code (NV-37). The
tests set what a machine would give it, ``FLY_APP_NAME`` and the image's
build stamp.

Delete-the-fix: put the health fetch back in ``_check_deploy_gate`` and
``test_require_sha_is_judged_on_the_worker_image_not_the_api`` fails; drop
the ``FLY_APP_NAME`` check from ``worker_image_version`` and the two
``test_require_sha_refuses_*`` tests about where the script runs fail.
"""

from __future__ import annotations

import importlib.util
import sys
import tomllib
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from app.services import deploy

_HERE = Path(__file__).resolve()
# Repo layout puts scripts/ beside backend/; the container copies it to /app/scripts.
_SCRIPT = next(
    p / "scripts" / "requeue_parcels.py"
    for p in _HERE.parents
    if (p / "scripts" / "requeue_parcels.py").exists()
)
_FLY_WORKER_TOML = _HERE.parents[2] / "fly.worker.toml"


def _load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("requeue_parcels", _SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["requeue_parcels"] = module
    spec.loader.exec_module(module)
    return module


script = _load_script()


def _machine(
    monkeypatch: pytest.MonkeyPatch, app: str | None, sha: str, built: str = "unknown"
) -> None:
    """Make this process look like one on ``app``'s machine, in an image built from ``sha``."""
    if app is None:
        monkeypatch.delenv("FLY_APP_NAME", raising=False)
    else:
        monkeypatch.setenv("FLY_APP_NAME", app)
    monkeypatch.setattr(
        deploy, "get_settings", lambda: SimpleNamespace(git_sha=sha, built_at=built)
    )


@pytest.fixture
def no_version_read(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Record reads of the image's version, failing loudly if one is made unexpectedly."""
    calls: list[str] = []

    def _read() -> deploy.DeployedVersion:
        calls.append("read")
        raise AssertionError("unexpected read of the worker image's version")

    monkeypatch.setattr(script, "worker_image_version", _read)
    return calls


def test_matching_sha_passes(monkeypatch: pytest.MonkeyPatch) -> None:
    _machine(monkeypatch, deploy.WORKER_APP, "abc123def456")
    script._check_deploy_gate("abc123", skip=False)


def test_mismatched_sha_refuses(monkeypatch: pytest.MonkeyPatch, capsys: Any) -> None:
    _machine(monkeypatch, deploy.WORKER_APP, "abc123def456")
    with pytest.raises(SystemExit) as exc:
        script._check_deploy_gate("999999", skip=False)
    assert exc.value.code == 1
    err = capsys.readouterr().err
    assert "REFUSING" in err
    assert "abc123def456" in err


def test_require_sha_is_judged_on_the_worker_image_not_the_api(
    monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    """NV-37: the API reports the wanted SHA while the worker runs an older one."""

    def _api_health(*a: Any, **k: Any) -> Any:
        payload = {"status": "ok", "version": {"sha": "abc123def456"}}
        return SimpleNamespace(status_code=200, json=lambda: payload)

    monkeypatch.setattr(httpx, "get", _api_health)
    _machine(monkeypatch, deploy.WORKER_APP, "0ld0ld0ld0ld")
    with pytest.raises(SystemExit) as exc:
        script._check_deploy_gate("abc123", skip=False)
    assert exc.value.code == 1
    assert "0ld0ld0ld0ld" in capsys.readouterr().err


def test_require_sha_refuses_on_the_api_machine(
    monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    """Same image, same SHA, wrong app: it says nothing about the worker."""
    _machine(monkeypatch, "log0s-plotline-api", "abc123def456")
    with pytest.raises(SystemExit) as exc:
        script._check_deploy_gate("abc123", skip=False)
    assert exc.value.code == 1
    err = capsys.readouterr().err
    assert "log0s-plotline-api" in err
    assert f"Run the script on {deploy.WORKER_APP}" in err


def test_require_sha_refuses_off_fly(monkeypatch: pytest.MonkeyPatch, capsys: Any) -> None:
    _machine(monkeypatch, None, "abc123def456")
    with pytest.raises(SystemExit) as exc:
        script._check_deploy_gate("abc123", skip=False)
    assert exc.value.code == 1
    assert "not on a Fly machine" in capsys.readouterr().err


def test_unstamped_image_refuses(monkeypatch: pytest.MonkeyPatch, capsys: Any) -> None:
    """Not even for an operator who asks for "unknown": the prefix would match."""
    _machine(monkeypatch, deploy.WORKER_APP, "unknown")
    with pytest.raises(SystemExit) as exc:
        script._check_deploy_gate("unknown", skip=False)
    assert exc.value.code == 1
    assert "reports its build SHA as 'unknown'" in capsys.readouterr().err


@pytest.mark.skipif(not _FLY_WORKER_TOML.exists(), reason=f"{_FLY_WORKER_TOML} not present")
def test_worker_app_name_is_the_one_fly_deploys() -> None:
    assert tomllib.loads(_FLY_WORKER_TOML.read_text())["app"] == deploy.WORKER_APP


def test_skip_deploy_check_proceeds_without_reading_the_version(
    no_version_read: list[str],
) -> None:
    script._check_deploy_gate(None, skip=True)
    assert no_version_read == []


def test_gate_runs_for_dry_run(monkeypatch: pytest.MonkeyPatch) -> None:
    """--dry-run still reports whether the real run would be allowed."""
    _machine(monkeypatch, deploy.WORKER_APP, "abc123def456")
    monkeypatch.setattr(
        sys, "argv", ["requeue_parcels.py", "--dry-run", "--require-sha", "999999", "not-a-uuid"]
    )
    with pytest.raises(SystemExit) as exc:
        script.main()
    assert exc.value.code == 1


def test_groups_without_from_ledger_refuses(monkeypatch: pytest.MonkeyPatch, capsys: Any) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        ["requeue_parcels.py", "--skip-deploy-check", "not-a-uuid", "--groups", "2000"],
    )
    with pytest.raises(SystemExit) as exc:
        script.main()
    assert exc.value.code == 2
    assert "--groups only means something with --from-ledger" in capsys.readouterr().err


def test_bare_invocation_refuses_naming_both_flags(no_version_read: list[str], capsys: Any) -> None:
    with pytest.raises(SystemExit) as exc:
        script._check_deploy_gate(None, skip=False)
    assert exc.value.code == 1
    assert no_version_read == []
    err = capsys.readouterr().err
    assert "--require-sha" in err
    assert "--skip-deploy-check" in err
    assert "wrong granules" in err


def test_both_flags_refuse(no_version_read: list[str], capsys: Any) -> None:
    with pytest.raises(SystemExit) as exc:
        script._check_deploy_gate("abc123", skip=True)
    assert exc.value.code == 1
    assert no_version_read == []
    assert "mutually exclusive" in capsys.readouterr().err


# ── --sources and --from-ledger ──────────────────────────────────────────────


def test_sources_rejects_an_unknown_value(
    monkeypatch: pytest.MonkeyPatch, no_version_read: list[str], capsys: Any
) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "requeue_parcels.py",
            "--skip-deploy-check",
            "--sources",
            "naip,not_a_source",
            "00000000-0000-0000-0000-000000000000",
        ],
    )
    with pytest.raises(SystemExit) as exc:
        script.main()
    assert exc.value.code == 2
    assert "invalid --sources value(s): not_a_source" in capsys.readouterr().err
    assert no_version_read == []


@pytest.mark.parametrize(
    "argv_tail",
    [
        ["--sources", "naip", "{pid}"],
        ["{pid}", "--sources", "naip"],
    ],
)
def test_sources_does_not_swallow_a_trailing_parcel_id(
    monkeypatch: pytest.MonkeyPatch, capsys: Any, argv_tail: list[str]
) -> None:
    """HEAL-1/HEAL-2: with nargs='+', ``--sources naip <id>`` used to consume
    the id as a second (invalid) source. A single comma-separated flag value
    can't do that — both token orders must select the same scope."""
    pid = "11111111-1111-1111-1111-111111111111"
    monkeypatch.setattr(script, "_known_parcels", lambda ids: set(ids))
    argv = ["requeue_parcels.py", "--skip-deploy-check", "--dry-run"]
    argv += [tok.format(pid=pid) for tok in argv_tail]
    monkeypatch.setattr(sys, "argv", argv)

    script.main()

    out = capsys.readouterr().out
    assert f"would re-queue: {pid} [naip]" in out


@pytest.mark.parametrize("value", ["", ",", " , "])
def test_sources_that_names_nothing_refuses(
    monkeypatch: pytest.MonkeyPatch, capsys: Any, value: str
) -> None:
    """The NV-41 shape on the other filter: an empty --sources meant every source."""
    pid = "11111111-1111-1111-1111-111111111111"
    monkeypatch.setattr(script, "_known_parcels", lambda ids: set(ids))
    monkeypatch.setattr(
        sys,
        "argv",
        ["requeue_parcels.py", "--skip-deploy-check", "--dry-run", "--sources", value, pid],
    )
    with pytest.raises(SystemExit) as exc:
        script.main()
    assert exc.value.code == 2
    assert "--sources names no source" in capsys.readouterr().err


def test_sources_speaks_the_ledgers_vocabulary() -> None:
    """``census_decennial`` is a legal --sources value and expands to the two
    census ledger sources only when the operator asked for ``census``."""
    assert "census_decennial" in script.SELECTABLE_SOURCES
    assert script.ledger_filter(["census_decennial"]) == {"census_decennial"}
    assert script.ledger_filter(["census"]) == {"census_acs5", "census_decennial"}
    assert script.ledger_filter(["naip", "landsat"]) == {"naip", "landsat"}
    assert script.ledger_filter(None) is None


def test_ledger_selection_is_scoped_per_parcel(
    committing_db: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Two parcels, different damage: each gets its own scope, not the union.

    Delete the per-parcel ``setdefault`` in ``select_from_ledger`` and both
    parcels would be re-queued with both sources — half of it pointless work
    against a source that is fine.
    """
    from tests.test_ledger_selection import _parcel, _record, _run

    monkeypatch.setattr(script, "SessionLocal", committing_db)

    landsat_parcel = _parcel(committing_db)
    census_parcel = _parcel(committing_db)
    landsat_tasks = _run(committing_db, landsat_parcel, sources=("landsat",), age_hours=2)
    census_tasks = _run(committing_db, census_parcel, sources=("census",), age_hours=2)
    _record(committing_db, landsat_tasks["landsat"], "landsat", "1993", "failed", "read_timeout")
    _record(committing_db, census_tasks["census"], "census_decennial", "2000", "failed", "sign_5xx")

    selected = script.select_from_ledger(
        None, None, include_cloud_filtered=False, include_absent_api=False
    )

    assert sorted(selected[landsat_parcel]) == ["landsat"]
    assert sorted(selected[census_parcel]) == ["census"]


def test_from_ledger_needs_the_flag_to_reach_absent_api(
    committing_db: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    """The decennial-2000 case. Without --include-absent-api the selection is
    empty; with it the parcel appears scoped to census."""
    from tests.test_ledger_selection import _parcel, _record, _run

    monkeypatch.setattr(script, "SessionLocal", committing_db)

    parcel_id = _parcel(committing_db)
    tasks = _run(committing_db, parcel_id, sources=("census",), age_hours=2)
    _record(committing_db, tasks["census"], "census_decennial", "2000", "absent", "api_no_data")

    without = script.select_from_ledger(
        None, ["census_decennial"], include_cloud_filtered=False, include_absent_api=False
    )
    with_flag = script.select_from_ledger(
        None, ["census_decennial"], include_cloud_filtered=False, include_absent_api=True
    )

    assert without == {}
    assert sorted(with_flag[parcel_id]) == ["census"]
    assert len(with_flag[parcel_id]["census"]) == 1


def test_from_ledger_needs_the_flag_to_reach_an_exhausted_group(
    committing_db: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    """NV-12: three failed runs in a row end the self-running retries. The
    operator's selection follows the same rule unless told the upstream is
    back. Delete-the-fix: stop passing ``include_exhausted`` through."""
    from tests.test_ledger_selection import _parcel, _record, _run

    monkeypatch.setattr(script, "SessionLocal", committing_db)

    parcel_id = _parcel(committing_db)
    for age_hours in (30, 20, 10):
        tasks = _run(committing_db, parcel_id, sources=("usgs_topo",), age_hours=age_hours)
        _record(committing_db, tasks["usgs_topo"], "usgs_topo", "*", "failed", "stac_5xx")

    without = script.select_from_ledger(
        None, None, include_cloud_filtered=False, include_absent_api=False
    )
    with_flag = script.select_from_ledger(
        None,
        None,
        include_cloud_filtered=False,
        include_absent_api=False,
        include_exhausted=True,
    )

    assert without == {}
    assert sorted(with_flag[parcel_id]) == ["usgs_topo"]


def test_groups_narrows_selection_within_a_source(
    committing_db: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    """``--groups`` is operator scope on top of the retry policy, not a
    substitute for the stale filter — see test_ledger_selection.py's Y3
    tests for that half."""
    from tests.test_ledger_selection import _parcel, _record, _run

    monkeypatch.setattr(script, "SessionLocal", committing_db)

    parcel_id = _parcel(committing_db)
    tasks = _run(committing_db, parcel_id, sources=("landsat",), age_hours=2)
    _record(committing_db, tasks["landsat"], "landsat", "1993", "failed", "read_timeout")
    _record(committing_db, tasks["landsat"], "landsat", "1994", "failed", "read_timeout")

    narrowed = script.select_from_ledger(
        None, None, include_cloud_filtered=False, include_absent_api=False, groups=["1993"]
    )

    assert [g.group_key for g in narrowed[parcel_id]["landsat"]] == ["1993"]


def test_from_ledger_narrows_to_the_ids_given(
    committing_db: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    from tests.test_ledger_selection import _parcel, _record, _run

    monkeypatch.setattr(script, "SessionLocal", committing_db)

    wanted = _parcel(committing_db)
    other = _parcel(committing_db)
    for parcel_id in (wanted, other):
        tasks = _run(committing_db, parcel_id, sources=("landsat",), age_hours=2)
        _record(committing_db, tasks["landsat"], "landsat", "1993", "failed", "read_timeout")

    selected = script.select_from_ledger(
        [wanted], None, include_cloud_filtered=False, include_absent_api=False
    )

    assert list(selected) == [wanted]


def test_from_ledger_with_only_unknown_ids_selects_nothing(
    committing_db: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    """NV-41: a mistyped id used to requeue every parcel with something to retry.

    Delete-the-fix: pass the filtered list straight to ``select_from_ledger``
    with ``set(parcel_ids) or None`` and the retryable parcel is selected.
    """
    from tests.test_ledger_selection import _parcel, _record, _run

    monkeypatch.setattr(script, "SessionLocal", committing_db)
    retryable = _parcel(committing_db)
    tasks = _run(committing_db, retryable, sources=("landsat",), age_hours=2)
    _record(committing_db, tasks["landsat"], "landsat", "1993", "failed", "read_timeout")
    dispatched: list[str] = []
    monkeypatch.setattr(
        script.imagery_service,
        "dispatch_timeline_task",
        lambda db, request: dispatched.append(str(request.id)) or True,
    )
    mistyped = "99999999-9999-9999-9999-999999999999"
    monkeypatch.setattr(
        sys, "argv", ["requeue_parcels.py", "--skip-deploy-check", "--from-ledger", mistyped]
    )

    script.main()

    out = capsys.readouterr().out
    assert f"skipped {mistyped} — no such parcel" in out
    assert "None of the 1 parcel id(s) given exists" in out
    assert "Ledger selected 0 group(s) across 0 parcel(s)." in out
    assert "Nothing to do." in out
    assert dispatched == []


def test_an_empty_id_list_is_not_the_fleet(
    committing_db: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    """NV-41, at the function: only ``None`` means every parcel."""
    from tests.test_ledger_selection import _parcel, _record, _run

    monkeypatch.setattr(script, "SessionLocal", committing_db)
    retryable = _parcel(committing_db)
    tasks = _run(committing_db, retryable, sources=("landsat",), age_hours=2)
    _record(committing_db, tasks["landsat"], "landsat", "1993", "failed", "read_timeout")

    kwargs = {"include_cloud_filtered": False, "include_absent_api": False}
    assert script.select_from_ledger([], None, **kwargs) == {}
    assert list(script.select_from_ledger(None, None, **kwargs)) == [retryable]


def test_a_stranded_request_does_not_make_the_script_skip_its_parcel(
    committing_db: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    """DS-1, through the script itself. The parcel's last run died hours ago
    and still held the in-flight slot, so the heal printed "request already
    in flight" and moved on. All three requeue scripts enqueue through the
    same call; this one stands for them.
    """
    from tests.test_imagery import _reload, _stranded_setup

    with committing_db() as db:
        stranded_id, parcel_id = _stranded_setup(
            db, request_status="processing", task_status="processing", age_minutes=180
        )
        # The script looks its parcels up through the ORM, which binds a UUID
        # to SQLite as bare hex. The helper's raw insert wrote it with dashes.
        db.execute(
            text("UPDATE parcels SET id = :hex WHERE id = :dashed"),
            {"hex": parcel_id.hex, "dashed": str(parcel_id)},
        )
        db.commit()
    dispatched: list[str] = []
    monkeypatch.setattr(script, "SessionLocal", committing_db)
    monkeypatch.setattr(
        script.imagery_service,
        "dispatch_timeline_task",
        lambda db, request: dispatched.append(str(request.id)) or True,
    )
    monkeypatch.setattr(sys, "argv", ["requeue_parcels.py", "--skip-deploy-check", str(parcel_id)])

    script.main()

    out = capsys.readouterr().out
    assert "already in flight" not in out
    assert "queued 1 timeline request(s), skipped 0" in out
    assert len(dispatched) == 1 and dispatched[0] != str(stranded_id)
    with committing_db() as db:
        assert _reload(db, stranded_id) == ("failed", "failed")
