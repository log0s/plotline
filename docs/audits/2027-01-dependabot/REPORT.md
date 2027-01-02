# Dependabot PRs #30–#32: review (2027-01-01)

Scope: every open Dependabot PR on 2027-01-01. Nothing is merged or pushed
by this review. CI never tests a Dependabot PR (see
`../2026-12-dependabot-backend/REPORT.md`, finding 1), so the checks below
were run by hand.

**Decision: merge all three.**

| PR | Change | Why | Reaches production? |
|---|---|---|---|
| #32 | ws 8.23.2 → 8.23.4 | GHSA-25qv-j4h4-x525 and GHSA-8862-65x6-997w (both high, denial of service) | No: dev-only, through jsdom |
| #31 | minimatch 11.0.12 → 11.0.31, plus brace-expansion 5.1.6 and @isaacs/nonrecursive-glob-match 1.1.14 | GHSA-p9q2-3w37-w9wr (medium), and two more from `npm audit`: GHSA-69rp-mmxg-f33g, GHSA-x3pc-7mcg-p4r2 | No: dev-only, through typescript-eslint |
| #30 | `python:3.12-slim` digest `5b5fe805…` → `df5f432e…` | Debian security updates: libzstd1 (CVE-2026-124851), passwd and login.defs (CVE-2026-150246, CVE-2026-135901) | Yes: API and worker image |

## Evidence

The three branches merge into `c1846d4` without conflicts. Everything ran
in scratch copies and throwaway containers.

**Frontend**, in `node:20`, on four trees: `main`, #31, #32, and `main` with
all three PRs.

- `npm ci`, typecheck, lint, tests (123 passed, 1 expected fail) and build
  pass on all four.
- The built bundle is byte-identical to `main`'s on all three changed trees.
- `npm audit signatures` verifies every package. The lockfile hashes for the
  four bumped packages match the npm registry.

**Backend**, `Dockerfile.fly` built with the old and the new digest.

- `df5f432e…` is what Docker Hub serves for `python:3.12-slim`.
- Python stays 3.12.16 and OpenSSL 3.5.10. Installed Python packages are
  identical. Four Debian packages differ: the three above, and
  linux-libc-dev (headers only).
- Full suite inside each image, with Postgres: **1373 passed** on `main`,
  and **1373 passed** on `main` with all three PRs. #30's own branch gives
  1310, because it was cut before SL-9 added tests.
- Not checked: the new image booting on Fly. `deploy.yml` checks that after
  the deploy.

## Findings

1. **minimatch 11.0.25 to 11.0.31 can merge patterns wrongly** (upstream
   #371, fixed in 11.0.32). The advisory's fix introduced it, so #31 picks
   it up. It does not affect us: the only caller of this copy is
   typescript-eslint's `allowDefaultProject` matching, and
   `eslint.config.js` uses `parserOptions.project` instead. Revisit if the
   config moves to `projectService`.
2. **Two advisories remain after the merges, with no GitHub alert and no
   PR.** Both are dev-only; `npm audit --omit=dev` reports 0.
   - parse5 7.3.0 (GHSA-wp8c-jm64-5g84, high), through jsdom 25. It parses
     only our own test markup. npm's fix is jsdom 29, a major version.
   - semver 6.3.1 (GHSA-rfgr-cjwv-66j6, medium), through @babel/core. Build
     tool only. `npm audit fix` covers it in range.
3. **The third open alert, Pillow #123, still has no patched version.** It
   is already in STATUS.md as unreachable.

## Merging

`deploy.yml`'s path rules send #30 to the API and worker deploys. #31 and
#32 run `test-frontend` and a Cloudflare Pages build only. Let each Deploy
run finish before the next merge: GitHub cancels an older waiting run, and
the run after a cancelled one deploys all three apps.

**Later (2027-01-02):** Ryan merged all three: #32 `cd3c428`, #31
`8a87d7b`, #30 `b64b746`. Deploy run #191 put `b64b746` on the API and the
worker, and both booted on the new image. The ws and minimatch alerts are
fixed.

**Later (2027-01-02):** finding 2's semver is fixed by `npm audit fix
--package-lock-only`: one lockfile entry, 6.3.1 → 6.3.2. In `node:20`,
before and after: `npm ci`, signatures, typecheck, lint, tests (123 passed,
1 expected fail) and build pass, and the bundle is byte-identical. parse5
is still open and is the only advisory `npm audit` reports.

**Later (2027-01-02):** parse5 is fixed by jsdom 25.0.1 → 29.1.1, the newest
major that still runs on Node 20. 60 lockfile entries change, all dev-only;
ws leaves the tree. Typecheck, lint, build and three test runs (123 passed,
1 expected fail) pass with no test edits, the bundle is byte-identical, and
`npm audit` reports 0. Pull requests are now tested before the merge, by
`.github/workflows/pr-tests.yml`.
