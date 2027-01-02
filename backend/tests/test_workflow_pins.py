"""Every third-party GitHub Action is pinned to a commit SHA (security audit SEC-9)."""

from __future__ import annotations

import json
import os
import re
import subprocess
import textwrap
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

_WORKFLOWS = Path(__file__).resolve().parents[2] / ".github" / "workflows"
_USES = re.compile(r"^\s*-?\s*uses:\s*(\S+)")
_PINNED = re.compile(r"^[\w.-]+/[\w.-]+(?:/[\w.-]+)*@[0-9a-f]{40}$")


@pytest.mark.skipif(
    not _WORKFLOWS.exists(),
    reason=(
        f"{_WORKFLOWS} not present; the compose test container only mounts "
        "./backend and ./scripts, not the repo's .github/ directory"
    ),
)
def test_every_action_is_pinned_to_a_commit_sha() -> None:
    files = sorted(_WORKFLOWS.glob("*.yml"))
    assert files, "no workflows found"
    unpinned = []
    for path in files:
        for line in path.read_text().splitlines():
            m = _USES.match(line)
            if m and not _PINNED.match(m.group(1)):
                unpinned.append(f"{path.name}: {m.group(1)}")
    assert unpinned == []


_DEPLOY = _WORKFLOWS / "deploy.yml"
_CHECKSUM = re.compile(r'echo "\$\{FLYCTL_SHA256\}  (\S+)" \| sha256sum -c -')


def _steps_by_job(text: str) -> dict[str, list[str]]:
    jobs: dict[str, list[str]] = {}
    job = ""
    for line in text.split("\n"):
        if m := re.match(r"^  ([\w-]+):\s*$", line):
            job = m.group(1)
            jobs[job] = []
        elif job and re.match(r"^      - ", line):
            jobs[job].append(line + "\n")
        elif job and jobs[job]:
            jobs[job][-1] += line + "\n"
    return jobs


@pytest.mark.skipif(not _DEPLOY.exists(), reason=f"{_DEPLOY} not present")
def test_flyctl_is_pinned_and_checksum_verified_before_it_runs() -> None:
    """SEC-19: flyctl holds FLY_API_TOKEN, so its bytes are verified first."""
    text = _DEPLOY.read_text()
    assert re.search(r'^  FLYCTL_VERSION: "\d+\.\d+\.\d+"$', text, re.M)
    assert re.search(r'^  FLYCTL_SHA256: "[0-9a-f]{64}"$', text, re.M)
    assert not re.search(r"^\s*-?\s*uses:\s*superfly/flyctl-actions", text, re.M)

    deploy_jobs = {
        name: steps
        for name, steps in _steps_by_job(text).items()
        if any("flyctl deploy" in s for s in steps)
    }
    assert set(deploy_jobs) == {"deploy-api", "deploy-worker", "deploy-titiler"}
    for name, steps in deploy_jobs.items():
        installs = [i for i, s in enumerate(steps) if "flyctl.tgz" in s]
        deploy = next(i for i, s in enumerate(steps) if "flyctl deploy" in s)
        assert len(installs) == 1, name
        install = steps[installs[0]]
        assert installs[0] < deploy, name
        m = _CHECKSUM.search(install)
        assert m, f"{name}: no sha256sum -c of the download"
        assert install.index(m.group(0)) < install.index("tar -x"), name
        assert f'-o "{m.group(1)}"' in install, f"{name}: checks a different file"


_TOKEN_REF = re.compile(r"FLY_API_TOKEN:\s*\$\{\{\s*secrets\.(\w+)\s*\}\}")


@pytest.mark.skipif(not _DEPLOY.exists(), reason=f"{_DEPLOY} not present")
def test_each_deploy_job_uses_its_own_app_scoped_token() -> None:
    """SEC-19: one shared FLY_API_TOKEN covered every app; each job gets its own."""
    expected = {
        "deploy-api": "FLY_TOKEN_API",
        "deploy-worker": "FLY_TOKEN_WORKER",
        "deploy-titiler": "FLY_TOKEN_TITILER",
    }
    text = _DEPLOY.read_text()
    jobs = _steps_by_job(text)
    for name, secret in expected.items():
        deploy = next(s for s in jobs[name] if "flyctl deploy" in s)
        assert _TOKEN_REF.findall(deploy) == [secret], name
    for path in sorted(_WORKFLOWS.glob("*.yml")):
        assert "secrets.FLY_API_TOKEN" not in path.read_text(), path.name


@pytest.mark.skipif(not _DEPLOY.exists(), reason=f"{_DEPLOY} not present")
def test_api_deploy_boots_the_new_image_and_checks_its_sha() -> None:
    """SL-1: a deploy to a suspended API leaves it stopped, migrations unrun."""
    steps = _steps_by_job(_DEPLOY.read_text())["deploy-api"]
    deploy = next(i for i, s in enumerate(steps) if "flyctl deploy" in s)
    checks = [s for s in steps[deploy + 1 :] if "/api/v1/health" in s]
    assert len(checks) == 1
    assert '"$live" = "$GITHUB_SHA"' in checks[0]
    assert "exit 1" in checks[0]


@pytest.mark.skipif(not _DEPLOY.exists(), reason=f"{_DEPLOY} not present")
def test_worker_deploy_confirms_a_worker_is_running() -> None:
    """OD-2: a worker deploy passed while every worker machine was stopped."""
    steps = _steps_by_job(_DEPLOY.read_text())["deploy-worker"]
    deploy = next(i for i, s in enumerate(steps) if "flyctl deploy" in s)
    checks = [s for s in steps[deploy + 1 :] if "flyctl status" in s]
    assert len(checks) == 1
    assert 'select(.state == "started")' in checks[0]
    assert "select((.config.standbys // []) == [])" in checks[0]
    assert "select(.image_ref.labels.GH_SHA == $sha)" in checks[0]
    assert '--arg sha "$GITHUB_SHA"' in checks[0]
    assert "exit 1" in checks[0]


_NEW_SHA = "a" * 40
_OLD_SHA = "b" * 40

# Stands in for flyctl: `status` prints the next prepared answer, and the last
# one again after that; `machine start` is recorded. `sleep` returns at once.
_FAKE_FLYCTL = """\
#!/bin/bash
echo "$*" >> "$FAKE_FLY/calls"
if [ "$1" = status ]; then
  n=$(cat "$FAKE_FLY/asked")
  echo $((n + 1)) > "$FAKE_FLY/asked"
  [ -f "$FAKE_FLY/status.$n" ] || n=last
  [ -s "$FAKE_FLY/status.$n" ] || exit 1
  cat "$FAKE_FLY/status.$n"
elif [ "$1 $2" = "machine start" ]; then
  exit "$(cat "$FAKE_FLY/start_exit")"
fi
"""


def _worker_machine(
    state: str,
    check: str | None = "passing",
    *,
    sha: str = _NEW_SHA,
    standbys: list[str] | None = None,
) -> dict[str, Any]:
    machine: dict[str, Any] = {
        "id": "857274c1e0ee68",
        "state": state,
        "config": {"standbys": standbys},
        "image_ref": {"labels": {"GH_SHA": sha}},
    }
    if check is not None:
        machine["checks"] = [{"name": "ready", "status": check}]
    return machine


def _start_and_confirm(
    tmp_path: Path, *answers: dict[str, Any] | None, start_exit: int = 0
) -> list[str]:
    """Run the worker job's last step against these `flyctl status` answers.

    Returns the `flyctl machine start` calls it made. None is a flyctl error.
    """
    step = _steps_by_job(_DEPLOY.read_text())["deploy-worker"][-1]
    assert "flyctl machine start" in step
    fake = tmp_path / "fake"
    bin_ = fake / "bin"
    bin_.mkdir(parents=True)
    (bin_ / "flyctl").write_text(_FAKE_FLYCTL)
    (bin_ / "sleep").write_text("#!/bin/bash\n")
    for tool in bin_.iterdir():
        tool.chmod(0o755)
    (fake / "asked").write_text("0")
    (fake / "calls").write_text("")
    (fake / "start_exit").write_text(str(start_exit))
    for n, answer in enumerate(answers):
        text = "" if answer is None else json.dumps({"Machines": [answer]})
        (fake / f"status.{n}").write_text(text)
        (fake / "status.last").write_text(text)
    try:
        _run_step(
            step,
            tmp_path,
            {
                "PATH": f"{bin_}:{os.environ['PATH']}",
                "FAKE_FLY": str(fake),
                "FLY_API_TOKEN": "not-a-token",
                "GITHUB_SHA": _NEW_SHA,
            },
        )
    finally:
        calls = (fake / "calls").read_text().splitlines()
    return [c for c in calls if c.startswith("machine start")]


_needs_deploy = pytest.mark.skipif(not _DEPLOY.exists(), reason=f"{_DEPLOY} not present")
_START = "machine start 857274c1e0ee68 --config fly.worker.toml"


@_needs_deploy
def test_a_worker_that_was_asleep_is_started_and_must_become_ready(tmp_path: Path) -> None:
    """SL-9: flyctl leaves a stopped machine stopped, so nothing had booted."""
    starts = _start_and_confirm(
        tmp_path,
        _worker_machine("stopped", "warning"),
        _worker_machine("started", "warning"),
        _worker_machine("started", "passing"),
    )

    assert starts == [_START]


@_needs_deploy
def test_a_worker_the_deploy_restarted_is_not_started_again(tmp_path: Path) -> None:
    assert _start_and_confirm(tmp_path, _worker_machine("started", "passing")) == []


@_needs_deploy
@pytest.mark.parametrize(
    "never_ready",
    [
        pytest.param(_worker_machine("started", "critical"), id="celery never came up"),
        pytest.param(_worker_machine("started", None), id="no check reported"),
        pytest.param(_worker_machine("started", sha=_OLD_SHA), id="ready on an old commit"),
        pytest.param(_worker_machine("started", standbys=["x"]), id="a standby alone"),
        pytest.param(None, id="flyctl cannot say"),
    ],
)
def test_the_deploy_fails_without_a_ready_worker_on_the_new_commit(
    tmp_path: Path, never_ready: dict[str, Any] | None
) -> None:
    with pytest.raises(subprocess.CalledProcessError) as failed:
        _start_and_confirm(tmp_path, never_ready)

    assert "no worker is ready on it" in failed.value.stdout
    assert "machine start" not in (tmp_path / "fake" / "calls").read_text()


@_needs_deploy
def test_a_worker_that_stays_stopped_fails_the_deploy(tmp_path: Path) -> None:
    with pytest.raises(subprocess.CalledProcessError):
        _start_and_confirm(tmp_path, _worker_machine("stopped", "warning"), start_exit=1)


@_needs_deploy
@pytest.mark.parametrize(
    "not_ours",
    [
        pytest.param(_worker_machine("stopped", sha=_OLD_SHA), id="an old image"),
        pytest.param(_worker_machine("stopped", standbys=["x"]), id="a standby"),
    ],
)
def test_only_a_machine_on_the_new_commit_is_started(
    tmp_path: Path, not_ours: dict[str, Any]
) -> None:
    with pytest.raises(subprocess.CalledProcessError):
        _start_and_confirm(tmp_path, not_ours)

    assert "machine start" not in (tmp_path / "fake" / "calls").read_text()


@_needs_deploy
def test_a_start_that_fails_does_not_fail_a_worker_that_came_up(tmp_path: Path) -> None:
    """A wake can start the machine between this step's read and its start."""
    starts = _start_and_confirm(
        tmp_path,
        _worker_machine("stopped", "warning"),
        _worker_machine("started", "passing"),
        start_exit=1,
    )

    assert starts == [_START]


@pytest.mark.skipif(not _DEPLOY.exists(), reason=f"{_DEPLOY} not present")
def test_worker_deploy_makes_one_machine_and_no_public_address() -> None:
    """SL-9: the worker has a service, and its wake listener has no authentication."""
    steps = _steps_by_job(_DEPLOY.read_text())["deploy-worker"]
    deploy = next(s for s in steps if "flyctl deploy" in s)
    assert "--ha=false" in deploy
    assert "--no-public-ips" in deploy


@pytest.mark.skipif(not _WORKFLOWS.exists(), reason=f"{_WORKFLOWS} not present")
def test_workflow_token_is_read_only() -> None:
    """SEC-19: GITHUB_TOKEN gets contents: read, and no job widens it."""
    for path in sorted(_WORKFLOWS.glob("*.yml")):
        text = path.read_text()
        assert re.search(r"^permissions:\n  contents: read\n(?!  )", text, re.M), path.name
        assert not re.search(r"^ +permissions:", text, re.M), path.name


@pytest.mark.skipif(not _DEPLOY.exists(), reason=f"{_DEPLOY} not present")
def test_deploy_runs_never_overlap() -> None:
    """OD-1: two flyctl deploys at once left production with no running worker."""
    text = _DEPLOY.read_text()
    block = re.search(r"^concurrency:\n((?:  .*\n)+)", text, re.M)
    assert block, "deploy.yml has no workflow-level concurrency group"
    settings = dict(line.strip().split(": ", 1) for line in block.group(1).splitlines())
    assert settings["cancel-in-progress"] == "false"
    assert settings["group"]
    assert "${{" not in settings["group"], "a per-run group lets runs overlap"


_STATUS_FUNCTION = re.compile(r"\b(always|cancelled|failure|success)\(")
_OUTPUT_IS_TRUE = re.compile(r"needs\.changes\.outputs\.\w+ == 'true'")


def _job_headers(text: str) -> dict[str, str]:
    return dict(re.findall(r"^  ([\w-]+):\n((?:    .*\n|\n)*?)    steps:\n", text, re.M))


def _job_header(text: str, job: str) -> str:
    return _job_headers(text)[job]


def _job_if(text: str, job: str) -> str:
    m = re.search(r"^    if: (.+)$", _job_header(text, job), re.M)
    assert m, f"{job} has no if:"
    return m.group(1)


def _job_needs(text: str, job: str) -> list[str]:
    m = re.search(r"^    needs: (.+)$", _job_header(text, job), re.M)
    return [n.strip() for n in m.group(1).strip("[]").split(",")] if m else []


def _path_filters(text: str) -> dict[str, list[str]]:
    block = re.search(r"^          filters: \|\n((?:            .*\n)+)", text, re.M)
    assert block, "no paths-filter filters block"
    filters: dict[str, list[str]] = {}
    name = ""
    for line in block.group(1).splitlines():
        if m := re.match(r"^            ([\w-]+):$", line):
            name = m.group(1)
            filters[name] = []
        elif m := re.match(r"^              - '(.+)'$", line):
            filters[name].append(m.group(1))
    return filters


@pytest.mark.skipif(not _DEPLOY.exists(), reason=f"{_DEPLOY} not present")
def test_test_job_runs_whenever_a_deploy_that_needs_it_can() -> None:
    """NV-36: a fly.toml-only push skipped `test`, which skipped the deploy, green.

    A job that needs a skipped job is skipped too unless its `if` calls a
    status function, and calling one would also let a failed test through."""
    text = _DEPLOY.read_text()
    test_if = _job_if(text, "test")
    assert "&&" not in test_if
    gated = {job for job in _job_headers(text) if "test" in _job_needs(text, job)}
    assert gated == {"deploy-api", "deploy-worker", "deploy-titiler"}
    for job in gated:
        condition = _job_if(text, job)
        assert not _STATUS_FUNCTION.search(condition), job
        outputs = _OUTPUT_IS_TRUE.findall(condition)
        assert outputs, job
        for clause in outputs:
            assert clause in test_if.split(" || "), f"{job} can run while test is skipped"
        if "workflow_dispatch" in condition:
            assert "github.event_name == 'workflow_dispatch'" in test_if.split(" || "), job

    filters = _path_filters(text)
    assert "fly.toml" in filters["api"]
    assert "fly.worker.toml" in filters["worker"]
    assert "fly.titiler.toml" in filters["titiler"]


@pytest.mark.skipif(not _DEPLOY.exists(), reason=f"{_DEPLOY} not present")
def test_every_deploy_job_needs_the_tests() -> None:
    """DG-2: test_titiler_config.py guards fly.titiler.toml, and Titiler deployed without it."""
    text = _DEPLOY.read_text()
    deploy_jobs = {
        job
        for job, steps in _steps_by_job(text).items()
        if any("flyctl deploy" in s for s in steps)
    }
    assert deploy_jobs == {"deploy-api", "deploy-worker", "deploy-titiler"}
    for job in deploy_jobs:
        assert _job_needs(text, job) == ["changes", "test"], job


# ── Z7: what `changes` decides ───────────────────────────────────────────────
#
# The two steps below are run here as GitHub runs them (`bash -e`), with a
# fake `curl` standing in for the run list and a real git history. Every
# value reaches them through `env:`, which the wiring test pins.

_OUTPUTS = ("api", "worker", "titiler", "frontend")


def _changes_step(marker: str) -> str:
    steps = [s for s in _steps_by_job(_DEPLOY.read_text())["changes"] if marker in s]
    assert len(steps) == 1, marker
    return steps[0]


def _step_env(step: str) -> dict[str, str]:
    block = re.search(r"^        env:\n((?:          .*\n)+)", step, re.M)
    assert block, "step has no env block"
    return dict(line.strip().split(": ", 1) for line in block.group(1).splitlines())


def _run_step(step: str, cwd: Path, env: dict[str, str]) -> dict[str, str]:
    script = textwrap.dedent(step.split("        run: |\n", 1)[1])
    assert "${{" not in script, "an inline expression cannot be run here"
    assert set(env) >= set(_step_env(step)), "a value the step reads was not given"
    output = cwd / "github_output"
    output.write_text("")
    subprocess.run(
        ["bash", "-e", "-c", script],
        cwd=cwd,
        env={"PATH": os.environ["PATH"], "GITHUB_OUTPUT": str(output), **env},
        check=True,
        capture_output=True,
        text=True,
    )
    return dict(line.split("=", 1) for line in output.read_text().splitlines())


@dataclass
class _History:
    repo: Path
    older: str
    previous: str
    head: str
    aside: str


@pytest.fixture
def history(tmp_path: Path) -> _History:
    """older → previous → head on one line, and `aside` branching off `older`."""
    repo = tmp_path / "repo"
    repo.mkdir()

    def git(*args: str) -> str:
        done = subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
            cwd=repo,
            check=True,
            capture_output=True,
            text=True,
        )
        return done.stdout.strip()

    def commit(message: str) -> str:
        git("commit", "-q", "--allow-empty", "-m", message)
        return git("rev-parse", "HEAD")

    git("init", "-q", "-b", "main")
    older = commit("older")
    git("checkout", "-q", "-b", "aside")
    aside = commit("aside")
    git("checkout", "-q", "main")
    return _History(repo, older, commit("previous"), commit("head"), aside)


def _a_run(number: int, conclusion: str | None = "success", **fields: Any) -> dict[str, Any]:
    status = "completed" if conclusion else "in_progress"
    return {
        "run_number": number,
        "status": status,
        "conclusion": conclusion,
        "event": "push",
        **fields,
    }


_ME = 12


def _base(
    history: _History,
    runs: list[dict[str, Any]] | None,
    *,
    token_works: bool = True,
    anonymous_works: bool = True,
) -> dict[str, str]:
    """Run the diff-base step as run #12 at `head`; `runs=None` is an unreadable list."""
    bin_dir = history.repo.parent / "bin"
    bin_dir.mkdir(exist_ok=True)
    curl = bin_dir / "curl"
    curl.write_text(
        "#!/bin/sh\n"
        'printf "%s\\n" "$*" >> "$CURL_LOG"\n'
        'case "$*" in\n'
        '  *Authorization*) [ "$CURL_TOKEN_WORKS" = 1 ] || exit 22 ;;\n'
        '  *) [ "$CURL_ANONYMOUS_WORKS" = 1 ] || exit 22 ;;\n'
        "esac\n"
        'cat "$CURL_BODY"\n'
    )
    curl.chmod(0o755)
    body = history.repo.parent / "runs.json"
    listed = [_a_run(_ME, None, head_sha=history.head), *(runs or [])]
    body.write_text(json.dumps({"workflow_runs": listed}) if runs is not None else "not json")
    return _run_step(
        _changes_step("id: base"),
        history.repo,
        {
            "PATH": f"{bin_dir}:{os.environ['PATH']}",
            "GH_TOKEN": "t0ken",
            "RUNS_URL": "https://api.invalid/runs?per_page=30",
            "RUN_NUMBER": str(_ME),
            "GITHUB_SHA": history.head,
            "CURL_LOG": str(history.repo.parent / "curl.log"),
            "CURL_BODY": str(body),
            "CURL_TOKEN_WORKS": "1" if token_works else "0",
            "CURL_ANONYMOUS_WORKS": "1" if anonymous_works else "0",
        },
    )


def _resolve(tmp_path: Path, **given: str) -> dict[str, str]:
    env = {
        "EVENT": "push",
        "FORCE_DEPLOY": "",
        "BASE": "",
        "SUPERSEDED": "",
        "FILTER_API": "",
        "FILTER_WORKER": "",
        "FILTER_TITILER": "",
        "FILTER_FRONTEND": "",
        **given,
    }
    return _run_step(_changes_step("id: resolve"), tmp_path, env)


_EVERYTHING = dict.fromkeys(_OUTPUTS, "true")

needs_deploy_yml = pytest.mark.skipif(not _DEPLOY.exists(), reason=f"{_DEPLOY} not present")


@needs_deploy_yml
def test_base_is_the_head_of_the_previous_green_push(history: _History) -> None:
    """Z7: the base is what the last run left production at, not what /health says."""
    out = _base(history, [_a_run(11, head_sha=history.previous)])
    assert out["sha"] == history.previous
    assert out["superseded"] == ""


@needs_deploy_yml
@pytest.mark.parametrize(
    "previous",
    [
        pytest.param({"conclusion": "failure"}, id="failed"),
        pytest.param({"conclusion": "cancelled"}, id="cancelled"),
        pytest.param({"conclusion": "timed_out"}, id="timed-out"),
        pytest.param({"conclusion": None}, id="not-finished"),
        pytest.param({"event": "workflow_dispatch"}, id="manual-run"),
    ],
)
def test_no_base_unless_the_previous_run_was_a_green_push(
    history: _History, previous: dict[str, Any]
) -> None:
    """Z7: a deploy that failed or was cancelled is retried by the next push."""
    out = _base(history, [_a_run(11, **{"head_sha": history.previous, **previous})])
    assert out["sha"] == ""
    assert out["superseded"] == ""


@needs_deploy_yml
def test_an_older_green_run_does_not_stand_in_for_a_failed_one(history: _History) -> None:
    runs = [
        _a_run(11, "failure", head_sha=history.previous),
        _a_run(10, head_sha=history.older),
    ]
    assert _base(history, runs)["sha"] == ""


@needs_deploy_yml
@pytest.mark.parametrize("which", ["aside", "unknown"])
def test_no_base_when_the_previous_head_is_not_behind_this_one(
    history: _History, which: str
) -> None:
    head_sha = history.aside if which == "aside" else "f" * 40
    assert _base(history, [_a_run(11, head_sha=head_sha)])["sha"] == ""


@needs_deploy_yml
def test_no_base_when_the_run_list_cannot_be_read(history: _History) -> None:
    green = [_a_run(11, head_sha=history.previous)]
    assert _base(history, green, token_works=False, anonymous_works=False)["sha"] == ""
    assert _base(history, None)["sha"] == ""
    assert _base(history, [])["sha"] == ""


@needs_deploy_yml
def test_run_list_is_read_without_the_token_if_the_token_is_refused(history: _History) -> None:
    """The token has no `actions: read`; the list is public while the repo is."""
    out = _base(history, [_a_run(11, head_sha=history.previous)], token_works=False)
    assert out["sha"] == history.previous
    calls = (history.repo.parent / "curl.log").read_text().splitlines()
    assert ["Authorization" in call for call in calls] == [True, False]


@needs_deploy_yml
def test_a_run_overtaken_by_a_newer_one_deploys_nothing(history: _History, tmp_path: Path) -> None:
    """Run order in a concurrency group is not guaranteed; older must not land on newer."""
    previous = _a_run(11, head_sha=history.previous)
    out = _base(history, [_a_run(13, head_sha="e" * 40), previous])
    assert out["superseded"] == "true"
    resolved = _resolve(tmp_path, BASE=out["sha"], SUPERSEDED=out["superseded"])
    assert "true" not in resolved.values()

    for conclusion in ("cancelled", None):
        out = _base(history, [_a_run(13, conclusion, head_sha="e" * 40), previous])
        assert out == {"sha": history.previous, "superseded": "", "reason": ""}


@needs_deploy_yml
def test_a_cancelled_waiting_run_is_covered_by_the_run_that_replaced_it(
    history: _History, tmp_path: Path
) -> None:
    """OD-1: run 11 waited, run 12 replaced it. 12 must deploy what 11 would have."""
    runs = [
        _a_run(11, "cancelled", head_sha=history.previous),
        _a_run(10, head_sha=history.older),
    ]
    out = _base(history, runs)
    assert out["sha"] == ""
    assert _resolve(tmp_path, BASE=out["sha"], SUPERSEDED=out["superseded"]) == _EVERYTHING


@needs_deploy_yml
def test_a_push_with_a_base_deploys_what_the_diff_touched(tmp_path: Path) -> None:
    resolved = _resolve(tmp_path, BASE="abc", FILTER_WORKER="true", FILTER_API="false")
    assert resolved == {"api": "false", "worker": "true", "titiler": "", "frontend": ""}


@needs_deploy_yml
def test_a_manual_run_with_force_deploy_deploys_every_app(tmp_path: Path) -> None:
    """Z7: the manual run redeployed the API and the worker but not Titiler."""
    forced = _resolve(tmp_path, EVENT="workflow_dispatch", FORCE_DEPLOY="true")
    assert forced == _EVERYTHING
    unforced = _resolve(tmp_path, EVENT="workflow_dispatch", FORCE_DEPLOY="false")
    assert "true" not in unforced.values()

    text = _DEPLOY.read_text()
    for app in ("api", "worker", "titiler"):
        assert _job_if(text, f"deploy-{app}") == f"needs.changes.outputs.{app} == 'true'"


@needs_deploy_yml
def test_changes_steps_are_wired_to_what_the_tests_above_gave_them() -> None:
    text = _DEPLOY.read_text()
    base = _changes_step("id: base")
    assert "        if: github.event_name == 'push'\n" in base
    assert _step_env(base) == {
        "GH_TOKEN": "${{ github.token }}",
        "RUNS_URL": "${{ github.api_url }}/repos/${{ github.repository }}"
        "/actions/workflows/deploy.yml/runs?per_page=30",
        "RUN_NUMBER": "${{ github.run_number }}",
    }

    paths_filter = _changes_step("id: filter")
    assert "if: github.event_name == 'push' && steps.base.outputs.sha != ''\n" in paths_filter
    assert "          base: ${{ steps.base.outputs.sha }}\n" in paths_filter

    assert _step_env(_changes_step("id: resolve")) == {
        "EVENT": "${{ github.event_name }}",
        "FORCE_DEPLOY": "${{ inputs.force_deploy }}",
        "BASE": "${{ steps.base.outputs.sha }}",
        "SUPERSEDED": "${{ steps.base.outputs.superseded }}",
        **{f"FILTER_{k.upper()}": f"${{{{ steps.filter.outputs.{k} }}}}" for k in _OUTPUTS},
    }
    header = _job_header(text, "changes")
    for key in _OUTPUTS:
        assert f"      {key}: ${{{{ steps.resolve.outputs.{key} }}}}\n" in header

    # The API's health is not a base: it says nothing about the other two apps.
    assert "/api/v1/health" not in "".join(_steps_by_job(text)["changes"])
    assert "github.event.before" not in text


_PR_TESTS = _WORKFLOWS / "pr-tests.yml"


def _triggers(text: str) -> set[str]:
    block = re.search(r"^on:\n((?:  .*\n|\n)+)", text, re.M)
    assert block, "no on: block"
    return set(re.findall(r"^  (\w+):", block.group(1), re.M))


def _without_comments(text: str) -> list[str]:
    return [
        s for line in text.splitlines() if (s := line.rstrip()) and not s.lstrip().startswith("#")
    ]


def _services(text: str, job: str) -> list[str]:
    block = re.search(r"^    services:\n((?:      .*\n)+)", _job_header(text, job), re.M)
    return _without_comments(block.group(1)) if block else []


@pytest.mark.skipif(not _WORKFLOWS.exists(), reason=f"{_WORKFLOWS} not present")
def test_pull_requests_never_start_a_deploy_run() -> None:
    """A PR run in deploy.yml could cancel a waiting deploy, and hides the last green push."""
    assert _triggers(_DEPLOY.read_text()) == {"push", "workflow_dispatch"}
    assert _triggers(_PR_TESTS.read_text()) == {"pull_request"}
    assert not re.search(r"\$\{\{[^}]*\bsecrets\b", _PR_TESTS.read_text())


@pytest.mark.skipif(not _WORKFLOWS.exists(), reason=f"{_WORKFLOWS} not present")
@pytest.mark.parametrize("job", ["test", "test-frontend"])
def test_pull_requests_run_the_tests_a_deploy_runs(job: str) -> None:
    deploy, pr = _DEPLOY.read_text(), _PR_TESTS.read_text()
    steps = _without_comments("".join(_steps_by_job(pr)[job]))
    assert steps
    assert steps == _without_comments("".join(_steps_by_job(deploy)[job]))
    assert _services(pr, job) == _services(deploy, job)
    assert not re.search(r"^    if:", _job_header(pr, job), re.M)


_DOCKERFILE_FLY = Path(__file__).resolve().parents[2] / "Dockerfile.fly"
_FROM = re.compile(r"^FROM\s+(\S+)(?:\s+AS\s+(\S+))?", re.M | re.I)
_COPY_FROM = re.compile(r"^COPY\s+--from=(\S+)", re.M | re.I)


@pytest.mark.skipif(not _DOCKERFILE_FLY.exists(), reason=f"{_DOCKERFILE_FLY} not present")
def test_fly_base_images_are_pinned_by_digest() -> None:
    """SEC-19: a rebuild must not re-resolve a tag to different bytes.

    Images come in only through FROM, because Dependabot reads nothing else."""
    text = _DOCKERFILE_FLY.read_text()
    froms = _FROM.findall(text)
    assert len(froms) == 2, froms
    for image, _ in froms:
        assert re.search(r"@sha256:[0-9a-f]{64}$", image), image
    stages = {stage for _, stage in froms if stage}
    for source in _COPY_FROM.findall(text):
        assert source in stages, f"COPY --from={source} is not a named stage"
