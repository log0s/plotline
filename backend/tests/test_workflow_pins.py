"""Every third-party GitHub Action is pinned to a commit SHA (security audit SEC-9)."""

from __future__ import annotations

import re
from pathlib import Path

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
    assert gated == {"deploy-api", "deploy-worker"}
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
