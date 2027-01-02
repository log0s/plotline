# Dependabot backend security PRs — review (2026-12-11)

Scope: the open Dependabot PRs against `backend/uv.lock`, #25–#28 as asked,
plus #17 (certifi) once it turned up, since it is the same shape and is
SEC-20's open item. #11 (Pillow 13.0.0) is reviewed for reachability only
and is not taken: it is a major version.

Result: `c013408`, one lockfile commit carrying #17, #25, #26, #27 and #28.
Every package entry is identical to its PR's. Not pushed.

## The PRs

| PR | Package | Alerts fixed | Reachable in production? |
|---|---|---|---|
| #25 | anyio 4.13.0 → 4.14.2 | GHSA-82r6-8w77-94w6 (critical, TLSStream IDNA-2003 host encoding), GHSA-5p39-cfhj-2xmp (medium, process-pool stderr) | **Yes**: `httpx.AsyncClient` (preview renderer, `services/preview_renderer.py:132`) runs TLS over anyio. Practical exposure is low, because every host we call is ASCII. |
| #17 | certifi 2026.5.20 → 2026.10.18 | GHSA-6q48-6c7w-9gw2 (critical, emSign roots with compromised intermediates) | **Yes**: every httpx/pyproj TLS verification. The bundle goes from 12 `emSign` lines to 0. |
| #28 | pydantic-settings 2.14.1 → 2.14.2 | GHSA-4xgf-cpjx-pc3j (medium) | **No**: needs `NestedSecretsSettingsSource` with `secrets_nested_subdir=True`; the backend sets no `secrets_dir`. |
| #26 | mako 1.3.12 → 1.4.2 | GHSA-5639-2j2p-m4mx (medium) | **No**: Windows drive-letter paths only; mako is used through alembic's migration templates. |
| #27 | cryptography 48.0.0 → 50.0.0 | GHSA-537c-gmf6-5ccf, -g6cj-pr64-35w5, -jwv3-5hgf-82ww (high), -m2h6-j472-rp4c (medium) | **No, not shipped**: required only by `types-pyopenssl`/`types-redis` (dev extra). `uv export --frozen --no-emit-project` (what `Dockerfile.fly` installs) has no `cryptography`. GitHub labels these alerts "runtime" anyway. |

## Method

- The bumps were applied with `uv lock --upgrade-package <pkg>==<version>`
  inside the api container, using uv 0.11.33, the version the image uses.
  Exactly these five packages changed. Each package's `[[package]]` entry
  was compared with its PR branch's lockfile; all five are identical.
- Merging the five PRs would have meant five pushes to `main` and five
  API/worker deploys, with Dependabot rebasing the rest each time. One
  commit means one deploy. Dependabot closes a PR once `main` already has
  its version.

## Evidence

- Baseline before any change: 749 passed, 25 skipped (no Postgres).
- Combined lock, `uv sync --locked --extra dev`, with
  `TEST_POSTGRES_URL` pointed at the compose Postgres, so the migration
  tests run alembic, and therefore mako: **762 passed, 12 skipped**.
  ruff check and format are clean; mypy is clean (48 files).
- Async HTTPS through the new anyio and certifi, in the container: 200
  from `log0s-plotline-api.fly.dev`, `planetarycomputer.microsoft.com`
  and `geocoding.geo.census.gov`.

## Findings

1. **CI never tests a Dependabot PR.** `deploy.yml` runs only on push to
   `main` or on dispatch, so a PR's checks are CodeQL and Cloudflare
   Pages. Merging a backend PR from the GitHub UI deploys code no test
   has run against. That's not a defect in the PRs; it is how the
   workflow is built. Recorded in STATUS.md.
   **Resolved:** `bbab6f6`, 2027-01-02 (`pr-tests.yml`).
2. **Lockfile revision.** Dependabot's uv is 0.13.7 and writes `revision
   = 5`; uv 0.11.33 writes `revision = 3`. Checked: uv 0.11.33 accepts a
   revision-5 lock under `uv lock --locked` and `uv export --frozen`, so
   merging a Dependabot PR would not break CI or the image build. The
   header changes back and forth between Dependabot merges and local
   `uv lock` runs. That's noise, not breakage.
3. **Pillow 13.0.0 (#11) is the largest open backend exposure.** It has
   43 open alerts: 5 critical, 24 high, 14 medium. It is reachable:
   `preview_renderer.py:130` calls `Image.open(BytesIO(resp.content))` on
   tiles fetched from upstreams. 13.0 is a major version, so it needs its
   own pass: changelog, renderer tests, and a rendered-preview smoke.
4. **Correction:** in conversation I first said Dependabot had opened no
   certifi or Pillow PR. That came from a 5-item `gh pr list`; #17 and #11
   exist. It was never written to STATUS.md.

**Later (2026-12-11): Pillow 13.0.0 taken in `5ac31a0`**, committed, not
pushed. The entry is identical to #11's. Breaking changes in 13.0 (Python
3.10, saving `I`-mode PNGs, `fromarray(mode=)`, `get_child_images`,
`_show`, ImageCms product fields, `ExifTags.IFD.Makernote`) don't touch
our use. Smoke: the real `render_preview` ran on `hudson-yards` (a 3-tile
mosaic), `stapleton-central-park` and `rodanthe-outer-banks` against the
local stack. It recorded hashes of each fetched tile, of the RGB composite
before save, and of the JPEG. A repeat 12.3.0 run was identical, so the
harness is deterministic, and 13.0.0 matched 12.3.0 on every hash for all
three. 762 tests pass with Postgres; ruff and mypy are clean.
