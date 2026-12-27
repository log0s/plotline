# Tiles match their scene: queue batch 4

2026-12-26. Build mode. NV-07. Two code commits on branch `batch-4-tiles`,
`efb7d96` (API) and `6da6ebd` (page), plus the docs commit that adds this
file. **Committed, not merged, not pushed, not deployed.** Production was not
read and nothing was written to it. Until the API commit is deployed,
production has the fault as NV-07 describes it.

*Later (2026-12-26): merged to `main` by fast-forward, pushed and **deployed as
`3a2ba2c`**. The owner's readings, from a browser, 07:50Z to 07:53Z:*

- *`/api/v1/health`: `3a2ba2c`, built 07:45:41Z, status ok.*
- *Parcel `1a67b7ae` (Stapleton): the imagery list returns 69 snapshots, and
  all 69 carry a 16-hex `scene_key`.*
- *Tiles, one each for NAIP (2023-09-25), Landsat (2026-10-16) and topo
  (1890): with the right `scene`, 200 and `public, max-age=86400, immutable`;
  with no `scene`, 200 and `no-cache`. NAIP with a wrong `scene`: 200 and
  `no-cache`.*
- *The live page `/explore/1a67b7ae…`: 42 tile requests, all 42 with
  `?scene=`. So the page half is live too.*

*This session's reading, read-only: `fly image show -a plotline-worker` at
07:52Z gives `GH_SHA=3a2ba2c` on both machines (`857274c1e0ee68`,
`e7845415f57728`). No scene was replaced in production to watch the
caches turn over; the readings show the addresses and headers, which is what
the fix changes.*

*The owner's calls, 2026-12-26: the hash key and "answered, not refused" stand. TM-1, TM-2 and TM-4 go to batch 8. TM-3 is accepted. TM-5 becomes a re-render step after the batch 5 and 6 requeue. TM-6 goes to batches 5 and 6 if their steps use that script. TM-7 goes to batch 7.*

*Later (2026-12-26, batch 8): TM-1 and TM-4 are fixed in `d3831a8` and TM-2 in
`963d7ac`, on branch `batch-8-explore-states`: not merged, not pushed, not
deployed (STATUS.md TM-1, TM-2, TM-4).*

*Later (2026-12-27): batch 8 is merged and deployed as `6a0e9b4`.*

*What follows is as first committed, except the notes marked "Later".*

## The short version

1. **Tiles.** Fixed. The list hands out a `scene_key` for each row. The page
   sends it back as `?scene=` on every tile. The API's row cache, the Redis
   item cache and Titiler's item cache are keyed on it.
2. **Thumbnails.** They do not have the fault, and nothing was changed. They
   are Planetary Computer addresses that name the item, not the row.
3. **Deploy gap.** Safe in both directions. `scene` is optional on the API,
   and the page sends it only when the list carries it.
4. **Grep.** One more server-side cache had the fault and is fixed: Titiler's
   item cache. Seven other things were found and not fixed (TM-1 to TM-7).

## What was wrong

A re-run can pick another scene for a period. `_upsert_parcel_scene` then
updates the `parcel_scenes` row and keeps its id. Four caches were keyed on
that id:

| Cache | Key before | Kept the old picture for |
|---|---|---|
| API row cache (`_snapshot_cache`) | row id | 300 s |
| Redis raw Landsat item | `stac:{row id}` | 1 h |
| Titiler's item cache | callback URL: row id and token expiry | until the SAS token rotated, about 40 min |
| Browser | tile address: row id | 24 h, `immutable` |

NV-07 names three of the four. Titiler's is the one it missed. rio-tiler keeps
a fetched STAC item in an `LRUCache` with no expiry, keyed on the URL
(`fly.titiler.toml:70-79`). The callback URL was
`/imagery/{row id}/stac?v={token expiry}`, so a replaced Landsat scene kept
rendering from the old item. It matters more after the fix than before:
without it, an old picture would have been rendered under the new address and
kept there for a day.

## What changed

### The scene key

`ServedSceneRow.scene_key` (`services/imagery.py`) is the first 16 hex digits
of a SHA-256 over the row's `cog_url` and its mosaic tiles' URLs, in order.
Those are the files a tile is rendered from, so the key changes exactly when
the picture can. It is a property, so the row's frozen field set
(`tests/fixtures/step3_served_shape.json`) is unchanged.

### API (`efb7d96`)

- **List.** `ImagerySnapshotResponse` has a new optional field, `scene_key`.
- **Tile proxy.** New optional query parameter `scene`.
  - The row cache is keyed on `(row id, scene_key)`. An entry can only answer
    a request that names that scene. A request with no `scene` reads the row.
  - The answer is `public, max-age=86400, immutable` only when `scene` equals
    the key of the scene that was rendered. Otherwise it is the row's current
    scene with `Cache-Control: no-cache`. That covers an address with no
    `scene` (an older page) and one whose scene was replaced (a page holding
    an older list).
- **Redis.** The raw Landsat item is stored under `stac:{scene_key}`. The
  value depends only on the item URL, so the row id is no longer in the key.
- **Titiler callback.** The callback URL is
  `/imagery/{row id}/stac?scene={scene_key}&v={token expiry}`. The callback
  answers 404 when `scene` is not the row's current key. Otherwise scene B's
  item would be filed under scene A's URL in Titiler's cache.
- **Warmup** reads the row each time. It carries no `scene`, so it cannot use
  the row cache. It still warms the URL the tile proxy will use.

### Page (`6da6ebd`)

`applyImageryLayer.ts` appends `?scene=<scene_key>` to the primary tile
address and `&scene=<scene_key>` after `?cog=N` on each mosaic address. With
no `scene_key` in the list it builds the addresses it built before.

## Tests, and each one with its fix removed

Backend, in `tests/test_imagery.py`. Every replacement goes through
`reconcile_source_snapshots`, the path a re-run takes, so the stable row id is
exercised and not seeded.

| Test | Fix removed | Result with the fix removed |
|---|---|---|
| `test_the_imagery_list_names_the_scene_behind_a_stable_id` | list omits `scene_key` | failed: `assert None` |
| `test_the_scene_key_changes_when_only_a_mosaic_tile_changes` | key hashes `cog_url` alone | failed: `'e15efb00083d74b3' != 'e15efb00083d74b3'` |
| `test_a_replaced_scene_is_not_rendered_from_the_row_cached_under_its_id` | row cache keyed on the row id | failed: rendered `a.tif`, expected `b.tif` |
| `test_a_browser_may_keep_a_tile_only_under_the_address_naming_its_scene` | no `no-cache` override | failed: `'public, max-age=86400, immutable' == 'no-cache'` |
| `test_a_replaced_landsat_scene_is_not_served_from_the_item_cached_under_its_id` | Redis key `stac:{row id}` | failed: `'LT05_A' == 'LT05_B'` |
| `test_the_landsat_callback_url_names_the_scene` | callback URL without `scene` | failed: `None != None` |
| `test_the_stac_callback_refuses_a_scene_the_row_no_longer_serves` | callback does not check `scene` | failed: `200 == 404` |

Page, in `applyImageryLayer.test.ts` (new file). With both addresses built
from the row id alone, two of its three tests fail: "names the scene in the
primary and in every mosaic address" and "gives a replaced scene a new address
under the same row id". The third, "keeps the old address when the list
carries no scene key", is the deploy-gap guard and passes either way.

Three existing assertions on the callback URL's text were changed to read the
query string, because `scene` now comes before `v`. What they assert is the
same.

Totals at `6da6ebd`:

- Backend, compose container: 1002 passed, 68 skipped. `ruff check`,
  `ruff format --check` and `mypy` clean.
- Backend, whole repository mounted: 1069 passed, 1 skipped.
- Frontend: 37 passed, 1 expected fail, in 11 files. `tsc`, `eslint` and
  `prettier` clean.

### Against the local stack

One local parcel (`1383d7b0`), real Titiler, real Planetary Computer.

| Request | Status | `Cache-Control` |
|---|---|---|
| Landsat tile, `?scene=` current | 200 | `public, max-age=86400, immutable` |
| Landsat tile, no `scene` | 200 | `no-cache` |
| Landsat tile, `?scene=` unknown | 200 | `no-cache` |
| NAIP tile, `?scene=` current | 200 | `public, max-age=86400, immutable` |
| NAIP tile, no `scene` | 200 | `no-cache` |
| Callback, `?scene=` current | 200 | `private, max-age=900` |
| Callback, `?scene=` unknown | 404 | none |
| Callback, no `scene` | 200 | `private, max-age=900` |

Redis then held `stac:b38a1133de52644a`, the Landsat row's scene key.

Titiler was also asked directly for a tile whose callback answers 404. It
answered 500, which the proxy turns into a 502 with no cache header. A failed
fetch is not stored in Titiler's item cache.

## Thumbnails

They do not have the fault.

- Plotline does not serve them. The list hands out `scenes.thumbnail_url`.
  In the local database 3,169 of 3,496 served rows have one. All 3,169 are on
  `planetarycomputer.microsoft.com` and each names its own item
  (`preview.png?collection=…&item=…`). The other 327 have none: 324 topo
  sheets and 3 NAIP rows.
- A replaced scene is another item, so its thumbnail has another address.
- Planetary Computer answered one of them with
  `cache-control: public, max-age=3600`: an hour, and under the item.
- The code has a second shape, a signed blob URL, for a thumbnail that is not
  a `preview.png`. That is also the item's own file. The local database holds
  none. Production was not read.

"Cached publicly for a day under the row id" describes the tiles. No test was
added, because nothing was fixed.

One thing next to it is keyed on the row id and is recorded as TM-4: the
timeline card remembers a failed thumbnail by row id.

## The deploy gap

The page ships through Cloudflare Pages and the API through Fly, at different
times. Both changes are optional on the wire.

| Page | API | Tile address | What the API does | Browser keeps it |
|---|---|---|---|---|
| old | old | no `scene` | as before | 24 h (the fault) |
| old | new | no `scene` | reads the row, renders its current scene | no (`no-cache`) |
| new | old | no `scene`: the old list has no `scene_key` | as before | 24 h (the fault) |
| new | new | `?scene=` | keyed on the scene | 24 h, under an address that names the scene |

- **Old page, new API.** `scene` is optional. Covered by the `old_page`
  request in `test_a_browser_may_keep_a_tile_only_…` and by the local check
  above.
- **New page, old API.** The page adds `?scene=` only when the list has a
  `scene_key`. Covered by the third page test. If a `?scene=` address did
  reach an old API, for instance after a rollback, FastAPI ignores a query
  parameter it does not declare and serves the tile as before.
- **Either order works.** The API deploy alone closes the fault: the server
  caches are keyed on the scene, and tiles are `no-cache` until the page
  catches up. The page deploy alone changes nothing.
- **Nothing old is read again.** The new API never reads a `stac:{row id}`
  key or a callback URL without `scene`. Those expire or are evicted.

What the fix cannot reach:

- **Tiles stored before the API deploy.** A browser stored them as
  `immutable` for 24 h under the address without `scene`. No server change
  clears them. Only a page that still builds that address reads them: a tab
  opened before the page deploy. A new page asks for another address.
- **Cost in the middle state.** While old pages talk to the new API, every
  tile they show is rendered again by Titiler. That lasts as long as those
  tabs stay open.

For batches 5 and 6: the requeues need the API on a commit that contains
`efb7d96`. They do not need the page deploy. A visitor on a tab opened before
the page deploy can see a tile stored earlier for up to 24 h after it was
stored.

## Grep for the shape

The shape: a cache or an address keyed on a row whose content can be replaced
under it.

**Fixed here**

| Where | Key before | Key now |
|---|---|---|
| `api/v1/imagery.py`, `_snapshot_cache` | row id | row id and scene key |
| `api/v1/imagery.py`, Redis `stac:` | row id | scene key |
| `api/v1/imagery.py`, `_landsat_stac_url` (Titiler's item cache) | row id, token expiry | row id, scene key, token expiry |
| `applyImageryLayer.ts`, tile addresses (browser) | row id | row id and scene key |

**Same shape, not fixed.** Each is a row in STATUS.md, section "Tiles match
their scene".

| # | Where | What happens |
|---|---|---|
| TM-1 | `store.ts:19`, `main.tsx:11` | An open page keeps its list for 5 minutes or longer and its selected snapshot until the next click. After a replacement it sends the old key, gets the new picture uncached, and the chip shows the old date. |
| TM-3 | `utils/warmup.ts:7` | The page remembers warmed row ids. A replaced scene is not warmed again in that session. The first tile is slower. |
| TM-4 | `Timeline.tsx:561`, `:614` | A failed thumbnail is remembered by row id. A replacement's thumbnail stays hidden until the card remounts. |
| TM-5 | `preview_renderer.py`, `/static/featured/{slug}.jpg` | A featured card's picture is rendered once from the parcel's latest NAIP scene and stored by slug. A replaced scene leaves it as it was until `seed_featured.py` runs again. |
| TM-6 | `scripts/remove_uncovered_snapshots.py:274` | Deletes by row id on evidence gathered earlier. This is NV-56 part 4, which had no STATUS.md row. |

**Checked, not the shape**

- `sas:{url}` and the container token key (`services/stac.py`): keyed on the
  thing that is signed.
- `autocomplete:house:{query}` and `served-house:{lat},{lon}`: keyed on the
  input.
- `ratelimit:` counters, the `parcel:` advisory lock, `get_settings`.
- Titiler's GDAL block cache: keyed on the file's URL.
- Thumbnails: item addresses, above.
- `/featured`'s `earliest_snapshot_id` and `latest_snapshot_id`: computed on
  each request. The page builds no address from them.
- `?snap={row id}` in the explore page's URL: a link to a period. After a
  replacement it opens that period's new scene, which is what a stable id is
  for (NORM-19).
- The imagery, events and demographics lists: `no-cache`.

**Found while reading, another shape**

- TM-2: `scene_key` is not in `frontend/src/types/index.ts` or in the captured
  fixture. That file was outside this batch's scope.
- TM-7: the list drops a mosaic tile it cannot sign, and the page numbers
  `?cog=N` from the shortened list. The tile proxy numbers from the stored
  list. After a dropped tile, the later ones are off by one.

**Resolved (TM-7):** `e369056`, 2026-12-26. Committed on branch `batch-7a-run-truth`, not merged, not pushed, not deployed. The list keeps one entry per stored tile, `null` where one could not be signed. *Later (2026-12-26): deployed as `faf6851`.*

## Check by eye after the deploy

*Later (2026-12-26): both steps were done by the owner, on three sources, and read as described. See the top of this file.*

1. Open any parcel on plotline.land with the Network tab open and pick an
   aerial year. Each tile request should end in `?scene=` and 16 hex digits
   (`?cog=1&scene=…` on a mosaic), and answer
   `cache-control: public, max-age=86400, immutable`. That shows both halves
   are live. If there is no `?scene=`, look at the
   `/parcels/{id}/imagery` response: no `scene_key` in it means the API is
   the old one, otherwise the page is.
2. Copy one tile address, cut `?scene=…` off, and run
   `curl -s -o /dev/null -D - '<address>' | grep -i cache-control`.
   It should print `no-cache`. That is the path an older page takes.

## Deviations

*Later (2026-12-26), by the owner: 1 and 3 stand.*

1. **The identity is a hash of the rendered files, not the scene id.** The
   reconcile says "put the scene id in". The scene id alone misses a mosaic
   whose tiles change while its primary scene stays, and `?cog=1` is rendered
   from those tiles. The served row also has no scene id, and its field set is
   frozen by a golden test. The hash is computed from fields the row already
   has.
2. **Three server-side caches, not two.** Titiler's item cache is described
   above.
3. **An address whose scene was replaced is answered, not refused.** It gets
   the row's current scene with `no-cache`. A 404 was the other choice. This
   one keeps one rule for "the address does not name the scene", which the
   deploy gap needs anyway for an address with no `scene`. Its cost is TM-1:
   an open page can show the new picture under the old date until it
   refetches. Nothing is stored under the wrong address either way. The
   callback is the exception and does refuse, because Titiler stores what it
   returns. One edge follows: for up to 300 s after a replacement, a page with
   the old key asking for a Landsat tile can get a 502, where the row cache
   still holds the old row and the callback refuses it.
4. **The Redis key drops the row id.** Two rows that serve one Landsat item
   now share one cached item.
5. **`scene_key` is declared inside `applyImageryLayer.ts`.** The shared type
   was out of scope (TM-2).
6. **Three existing test assertions were edited**, as said under "Tests".

## Session notes

- `applyImageryLayer.ts` had no changes that were not this batch's, at the
  first edit and at the commit. Its test file is new.
- No other session committed during the batch. `main` was at `4369359`
  throughout.
- No prediction was written.
