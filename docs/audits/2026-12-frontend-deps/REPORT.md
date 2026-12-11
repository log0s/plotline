# Frontend dependency advisories + preview renderer test (2026-12-11)

Scope: every open npm Dependabot alert (38 alerts in 16 packages), plus
one `npm audit` finding that GitHub didn't list. Also the renderer test
gap found in the Pillow 13 pass (`../2026-12-dependabot-backend/`).
Nothing is pushed by this batch.

Result: `npm audit` reports **0 vulnerabilities** in all dependencies,
including dev. Each fix uses the smallest major that clears its alert,
not Dependabot's latest.

## Commits

| Commit | What | Alerts | Ships to browser? |
|---|---|---|---|
| `48955a6` | In-range lockfile updates: react-router(-dom) 7.18.7, lodash 4.18.1, protocol-buffers-schema 3.6.1, cross-spawn 7.1.2, nanoid 3.3.20, postcss 8.5.35, source-map-js 1.3.0, @babel/core 7.29.19 | 19 | react-router, lodash, protocol-buffers-schema: yes |
| `fb9430a` | maplibre-gl 4.7.1 → 5.24.1 | 1 critical (`DOM.sanitize` bypass; attribution HTML, SEC-21's surface) | yes |
| `40652a2` | vite 5 → 6.4.6, vitest 2 → 4.1.12, @vitejs/plugin-react ^4.7.0; `mockReset: true` | 15 (vite 8, esbuild, vitest 2, @vitest/mocker 2, tinypool 2) | build output only |
| `e7fe5b6` | eslint 8 → 9.39, typescript-eslint 7 → 8.75 (flat config) | 3 (glob, minimatch ×2) | no; bundle byte-identical |
| `b103f0b` | ws 8.23.2 (in range, via jsdom) | npm audit GHSA-37g9-w4hg-h9qr, no GitHub alert | no |
| `41811e3` | Backend: `decode_tile`/`composite_tiles` extracted, 6 tests | (coverage) | no |

Dependabot's own PRs went further: #23 to vite 8 / vitest 5, #24 to
eslint 10 (which drops eslintrc entirely), #16 to typescript-eslint 8. The
majors taken here are the smallest fixed ones.

## How the browser-facing changes were checked

Headless Chromium (the official Playwright 1.64.1 image; the host's cached
Chromium lacks `libnspr4`) loaded each production build through `vite
preview`, with `/api` proxied to the local compose stack. On
`/explore/<hudson-yards>` it did the initial load, a timeline switch to
Landsat 2022-11-02, and Compare. It recorded page errors, console errors,
failed requests and tile responses, and took screenshots.

| Bundle | Page errors | Console errors | Tiles OK / bad | Landsat switch | Compare |
|---|---|---|---|---|---|
| `main` (baseline) | 0 | 0 | 54 / 0 (initial load only) | n/a (harness extended later) | n/a |
| step 1 (in-range) | 0 | 0 | 98 / 0 | 32 new tiles | 2 maps |
| step 2 (maplibre 5) | 0 | 0 | 97 / 0 | 31 new tiles | 2 maps |
| step 3 (vite 6) | 0 | 0 | 98 / 0 | 32 new tiles | 2 maps |

The only failed requests in every run are NAIP tiles aborted
(`net::ERR_ABORTED`) when the Landsat switch replaces the layer. The same
set appears under maplibre 4 and 5. Screenshots match across bundles.
Compare opens with basemap only under both maplibre versions, so that is
existing behaviour.

**Harness error, caught and redone.** The first step-1 run was invalid. A
`vite preview` from an aborted earlier attempt was still serving the
*baseline* bundle on :4173, and the step-1 server failed to bind
(`--strictPort`). So the "step 1" numbers came from the baseline. Found
from `preview-step1.log` after the step-1 commit; that commit message's
smoke claim was unbacked for about ten minutes. The harness was fixed:
vite now runs directly so its PID is the server's, and the served
`index.html` is compared byte-for-byte with the bundle under test before
Chromium starts. Step 1 was then rerun on the verified bundle. Every row
except the baseline comes from the fixed harness. The baseline run is
valid: the stale server was serving that same baseline bundle.

## Findings

1. **Vitest 3+ changed `restoreMocks`.** It now restores only `vi.spyOn`
   spies, so `vi.fn()` call history leaked between tests, and two tests
   failed (`SearchBar` 422 no-match, autocomplete minimum length).
   `mockReset: true` restores the Vitest 2 isolation. Every test's result
   matches Vitest 2, the deliberate HousingChart `it.fails` included,
   across 3 runs.
2. **typescript-eslint 8's stricter `no-unnecessary-type-assertion`**
   flagged 7 casts that change no type. They were removed, along with the
   import that became unused. The production bundle is byte-identical.
3. **Renderer overlap order.** The old comment in `render_preview` said
   mosaic components fill the primary tile's transparent pixels. In fact
   `alpha_composite` paints each later tile over the canvas, so a
   component overwrites the primary wherever both are opaque. The
   behaviour is kept and pinned by a test; the comment now describes it.
   Whether the primary should win is an open product question.
4. **Pre-existing, not changed:** `prettier --check` fails on
   `src/api/client.ts` and `src/components/SearchBar.tsx` on `main` too.
5. `npm audit` found `ws` (GHSA-37g9-w4hg-h9qr, high, dev-only) before
   GitHub had an alert for it.

**Later (2026-12-11):** Finding 3 is resolved in `beecf29`. Ryan decided
the primary scene wins. Of the six featured previews, only hudson-yards
and navy-yard-capitol-riverfront changed (both are 3-tile mosaics).
Finding 4 is resolved in `61a105c` (prettier). Both are committed, not
pushed.
