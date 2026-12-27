# Explore page states: queue batch 8

2026-12-26. Execute mode: built, tested, committed. **Everything here is
committed on branch `batch-8-explore-states`, cut from main at `76cadc2`. It
is not merged, not pushed and not deployed.** Seventeen commits, `715a5d9` to
this report's own.

Production was not written to. One production read was made: a `GET
/api/v1/health` with an `Origin` header, to see the API's CORS headers
(finding ES-1).

*Later (2026-12-27): **merged and deployed as `6a0e9b4`.** See "Merged and
deployed" at the end.*

*Later (2026-12-26): the owner answered this report the same day. The calls,
and what was built on them, are in "After the owner's calls" at the end. What
comes before that section is as first committed, except the notes marked
"Later".*

## The short version

1. All 16 items are built. Every finding was reproduced at HEAD with a
   failing test before it was fixed. None had stopped reproducing. NV-28, which
   the sweep marked SUSPECTED, is real.
2. The page now mounts whole under test: route table, query client, stubbed
   API, stubbed map. 47 page tests, found by role, name and request.
3. **One thing does not work in production as the brief asked, and I could not
   fix it inside the batch's limits.** The page cannot read `Retry-After`
   there. The API's CORS setup exposes no response headers, and the page and
   the API are two origins. The fix is one backend line; the batch allowed one
   backend change and this is not it. The page is safe without it: it goes
   straight to the "Try again" control. Details under "Deviations", 1.
4. The page was not opened in a real browser. No browser is installed in this
   environment. What was run is jsdom, the type checker and the build.
   *Later (2026-12-26): the owner's reviewer drove Chrome against the local
   stack. See "Real-browser pass".*

## The commits

| Commit | What |
|---|---|
| `715a5d9` | RT-1, the API: `refresh_request_id` on `POST /geocode` and `POST /parcels/{id}/timeline` |
| `963d7ac` | TM-2: types and fixtures carry what the API sends |
| `786051c` | The page test harness and the accessible handles |
| `c53bf91` | NV-27, NV-29 |
| `c0bd418` | NV-26 |
| `e61d3e7` | NV-28 |
| `6387005` | RT-1, the page |
| `fa44e86` | NV-31 and the retry policy (items 6 and 8) |
| `be24e4c` | NV-10's withheld count (item 7) |
| `d3831a8` | TM-1, TM-4 |
| `fd1de6f` | NV-33, and the NV-09 check |
| `2bf4826` | NV-32, with UR-S4 |
| `8113022` | NV-34 |
| `b71df79` | SP-1 |
| `6ed473f` | RT-5 |
| `279eeb2` | The retry rule corrected for ES-1; STATUS rows ES-1 to ES-6 |
| this one | This report, commit hashes in the STATUS rows, annotations in the findings docs |

## Item by item

"At HEAD" means the code as it stood when the item's test was first run:
main plus the commits above it in the table.

### 1. RT-1, the API (`715a5d9`)

- **At HEAD:** the two answers carried one id, the finished run's. Nothing
  named a backfill or a requeue running above it.
- **Changed:** both answers gain `refresh_request_id`, nullable. It is set
  when the id answered with is a finished run (`complete` or `partial`) and
  another run for the parcel is queued or processing, of any scope, started
  by this call or already in flight (`imagery.run_in_flight_above`). It is
  null when the page follows a run in flight, when nothing is in flight, and
  when the holder is stranded (older than `STALE_INFLIGHT`).
- **Tests:** 7 new test functions, in `test_imagery.py` and
  `test_geocode.py`.

### 2. RT-1, the page (`6387005`)

- **At HEAD:** handed a `refresh_request_id`, the page sent no request for
  that run and asked for nothing when it ended. 7 of 9 new tests failed.
- **Changed:** the page reads the id from the trigger answer or, after a
  search, from history state. It polls it (`useRunAboveQuery`). When the run
  reaches `complete`, `partial` or `failed`, the page asks for the imagery
  list, demographics and property events once. Nothing is drawn for the run:
  no progress, no skeleton, no message on failure. The list is not polled
  while it runs.
- **The poll is bounded:** it stops when the run ends, when the run is older
  than 45 minutes, and after 5 failed reads of its status.

### 3. NV-26 (`c0bd418`)

- **At HEAD:** opened from a link, the page asked for demographics and
  events before the trigger had answered. Opened from a search with a run in
  flight, one card click sent a `POST …/timeline` and asked for both. The
  sweep could not check the second trace's premise; it holds: react-router
  drops history state on a navigation that names none.
- **Changed:** the gate is "the run the page follows is delivered", decided
  once on the page and passed down as `recordsEnabled`. A refused trigger
  also opens it. The card click keeps history state. When a run the page
  watched in flight is delivered, both record queries are invalidated.

### 4. NV-27 with NV-29 (`c53bf91`)

- **At HEAD:** a page opened with its list cached selected nothing, sent the
  trigger twice and ignored `?snap=`. A parcel opened after leaving another
  in compare mode opened in compare mode.
- **Changed:** the reset effect is declared above the effects that select
  and trigger, and it resets the whole store.

### 5. NV-28 (`e61d3e7`)

- **At HEAD:** a page loaded with a failed run's id in history state sent no
  trigger. So did a reload after a run failed in front of the visitor.
- **Changed:** a run that is already `failed` the first time the page sees
  it is dropped, and the page asks for one of its own. Neither the search nor
  the trigger ever answers with a failed run, so such an id can only be an
  old one. A run that fails while the page watches is kept and shown, with
  the same sentence, which is now true. One new run per page load; the page
  does not retry a failure by itself.

### 6. NV-31, all four sites (`fa44e86`, `279eeb2`)

- **At HEAD:** 10 of 11 new tests failed.
  1. A refused imagery list showed a skeleton through three retries, then
     "No historical imagery found". The trigger was never sent, because it
     waited for the list.
  2. A trigger still in flight on a parcel with no rows showed "No
     historical imagery found". So did a refused one, with no way to ask
     again.
  3. A parcel GET that answered 500 was titled "Parcel not found". A 404 was
     asked for twice.
  4. The panel said "No census or property records found" before it had
     asked, while the property answer was still out, and on a failed run.
- **Changed:**
  - The strip says "No historical imagery found" only when the list
    succeeded, the run is delivered and there are no rows.
  - The panel says "No … records found" only when both its requests
    succeeded.
  - A count of a list that never answered ("0 items") is not shown. This is
    the same shape at two sites the sweep did not list.
  - A parcel error that is not a 404 is titled "Could not load this
    location".
  - The trigger waits for the parcel, not for the list.
  - A failure shows the API's sentence from the first failed try.

### 7. NV-10's withheld count (`be24e4c`)

- **At HEAD:** given a list with `withheld: 3`, the page showed its rows and
  said nothing.
- **Changed:** the imagery hook keeps the whole answer. Above 0 the page
  says "N images could not be loaded right now." (or "1 image") beside the
  rows it has, with a "Try again" control. No poll and no automatic re-ask.

### 8. Bounded retries (`fa44e86`, `279eeb2`)

One policy in `api/client.ts`, used by the parcel GET, the imagery list and
the trigger.

| The answer | What the page does by itself | Then |
|---|---|---|
| 500, 502, 504, a timeout, a network failure | 2 more tries, 2 s and 4 s apart | "Try again" control |
| 429 or 503 **with** a `Retry-After` it can read | 2 more tries, each after that wait | "Try again" control |
| 429 or 503 **without** one | nothing | "Try again" control at once |
| Any other 4xx | nothing | the error; no retry of a 404 |

The second row is what the brief asked for. The third row is what happens in
production today (Deviations, 1).

*Later (2026-12-26): the API now exposes the header, on this branch, so the
second row is what a browser will see once that is deployed. The third row
stays as the fallback for a header that cannot be read.*

### 9. TM-1 (`d3831a8`)

- **At HEAD:** after a refetch that carried the selected row's id under a
  new scene, the map kept drawing the old scene. The same for both compare
  rows. A row that had left the list stayed selected and drawn.
- **Changed:** a sync, not ids in the store. `syncSnapshots(rows)` runs on
  every new list: each held snapshot becomes the fresh row with its id, and
  one whose row is gone becomes null.

### 10. TM-4 (`d3831a8`)

- **At HEAD:** after a thumbnail error, the same card given a new scene
  rendered no image.
- **Changed:** the card remembers which scene failed, by `scene_key`.

### 11. NV-33 (`fd1de6f`)

- **At HEAD:** a property task with status `partial` and the worker's
  message rendered no row.
- **Changed:** `partial` is listed beside `failed` and `skipped`, with the
  task's own message.
- **The NV-09 check:** a `failed` run with failed and skipped tasks together
  already read right. Nothing was changed for it. Two tests pin it.

### 12. NV-32, with UR-S4 (`2bf4826`)

- **At HEAD:** an ArrowRight in the search box was cancelled and changed the
  snapshot. The same from a textarea and from editable text. In compare mode
  it selected a snapshot no map showed and wrote `?snap=`.
- **Changed:** the document key handler returns first for those three
  targets, and returns in compare mode. UR-S4 needed only that one check.

### 13. NV-34 (`8113022`)

- **At HEAD:** at a phone's width, the largest figure any axis printed was
  $180K under a home-value line that reaches $807K (captured Stapleton rows).
- **Changed:** the right-hand axis is drawn at every width. The `compact`
  prop existed only to hide it and is removed.

### 14. SP-1 (`b71df79`)

- **At HEAD:** with "1600 Penn" typed and the suggestion picked, the box
  sent `address: "1600 Penn"`. With autocomplete failing it showed nothing.
- **Changed:** the two changes `SearchBar.tsx` took. SA-7 goes with the
  first.

### 15. RT-5 (`6ed473f`)

- **At HEAD:** for Orange CT (`09009157100` through 2021, `09170157100`
  after, one `geography`) `findTractBreakYears` marked 2023.
- **Changed:** it compares `geography`.

### 16. TM-2 and the types (`963d7ac`)

- **At HEAD:** `scene_key`, `withheld`, `geography` and the new id were not
  in `types/index.ts`, and `additional_cog_urls` did not allow null entries.
- **Changed:** all five are typed. Four fixtures were recaptured from the
  local stack at backend SHA `715a5d9`, by their header rules, and two were
  added (`parcel-stapleton.ts`, `trigger-stapleton.ts`). The in-flight
  fixtures were not recaptured: nothing in them changed.

## Delete the fix

Each row removes one fix from the final code, runs the tests, and puts the
code back. "Fails" names the tests that failed. Frontend rows ran
`vitest run src/pages src/api src/components`; type rows ran `tsc --noEmit`;
backend rows ran `pytest` in the `api` container.

| Item | Fix removed | Fails |
|---|---|---|
| RT-1 API | The trigger answer omits the field | 3 tests in `test_imagery.py` |
| RT-1 API | `run_in_flight_above` returns None | 3 tests |
| RT-1 API | No finished-status guard | `test_a_first_run_in_flight_has_no_second_run` |
| RT-1 API | No stale-holder check | `test_a_stranded_run_is_not_named_as_the_second_run` |
| RT-1 API | The geocode answer omits the field | `test_geocode_names_the_run_in_flight_above_the_finished_one` |
| TM-2 | Type without `scene_key`, `withheld`, `geography` or `refresh_request_id` (four runs) | `tsc`: "EXTRA KEYS IN FIXTURE" in the contract test, each time |
| TM-2 | Type without null mosaic entries | `tsc`: TS2322 in `applyImageryLayer.test.ts` |
| TM-2 | Nulls filtered before tiles are numbered | "numbers mosaic tiles by position, past one that could not be signed" |
| NV-29 | The reset effect runs after the effects that select | "selects one snapshot", "honors ?snap=" |
| NV-27 | The reset clears the selection only | "opens the next parcel out of compare mode, on its own rows" |
| NV-26 | "No run known" opens the records gate | "asks for neither before the trigger has answered", "…while the run it follows is in flight" |
| NV-26 | A card click drops history state | "keeps the run's id when a card is selected" |
| NV-26 | Held records are not invalidated on delivery | "asks again when the run is delivered, for records it already held" |
| NV-28 | A run failed on arrival is followed | "asks for a new run when the page is loaded on it", "says to refresh … and a refresh asks again" |
| NV-28 | A run that fails while watched is dropped too | "says to refresh when it fails while the page watches…" |
| RT-1 page | The run above is not polled | 7 RT-1 tests |
| RT-1 page | Nothing is asked for again when it ends | 4 RT-1 tests |
| RT-1 page | Asked again only when delivered, not when failed | "asks once when it fails, and says nothing" |
| RT-1 page | Records reset, not refreshed in place | "covers nothing it already shows while it asks again" |
| RT-1 page | The search does not carry the id | "follows the one the search names" |
| RT-1 page | Failed reads do not stop the poll | "stops asking about it when its status cannot be read" |
| RT-1 page | Age does not stop the poll | "stops asking about one that never ends" |
| NV-31 list | The trigger waits for the list | "shows the API's sentence when it is refused, and still asks for the run" |
| NV-31 list | The old empty-state rule | that test, and "says searches are paused…" |
| NV-31 list | The banner waits for the last automatic try | 2 list tests |
| NV-31 list | No control on the list banner | "asks again after the wait the API names, twice, then leaves it to the visitor" |
| NV-31 list | A count of a list that never answered | "shows the API's sentence when it is refused…" |
| NV-31 trigger | An unanswered trigger is not shown as loading | "does not say none was found before it has answered" |
| NV-31 trigger | The refusal shows only after the last try | "says searches are paused when it is refused…" |
| NV-31 trigger | No control on the trigger banner | that test, and "offers the try at once when the refusal names no wait" |
| NV-31 parcel | Every parcel error is "not found" | "does not call a failed load "not found", and can be tried again" |
| NV-31 panel | The panel does not wait to be asked | "does not say none were found before it has asked" |
| NV-31 panel | The panel does not wait for both answers | "does not say it while the property records are still being asked for" |
| NV-31 panel | The panel does not know the run failed | "does not say it of a run that failed" |
| Item 8 | `Retry-After` is not read | 2 unit tests, 2 page tests |
| Item 8 | No bound on automatic tries | 1 unit test, 4 page tests |
| Item 8 | A 4xx is asked again | 3 unit tests, "calls a 404 "Parcel not found" and asks once" |
| Item 8 | The list keeps its own three retries | "asks again after the wait the API names…" |
| Item 8 | The parcel keeps the default retry | both parcel tests |
| Item 8 | The trigger is not tried again by itself | "says searches are paused…" |
| Item 8 | A 503 with no readable wait is retried on a guess | 1 unit test, "offers the try at once when it cannot read the wait" |
| Item 8 | The run-delivered refetch asks a refused list again | "offers the try at once when it cannot read the wait" |
| NV-10 | The page drops the count | 3 NV-10 tests |
| NV-10 | One is counted as several | "says it of one" |
| NV-10 | The list is polled while rows are withheld | "does not ask again by itself, and asks once when told to" |
| NV-10 | No control on the notice | the same test |
| TM-1 | The page does not sync the store | all 4 TM-1 tests |
| TM-1 | A row that is gone is kept | both "does not keep…" tests |
| TM-1 | The compare rows are not synced | both compare tests |
| TM-4 | The failure is remembered whatever the scene | "is tried again when the row's scene changes" |
| TM-4 | A failure is not remembered at all | both TM-4 tests |
| NV-33 | A partial task is not listed | 3 NV-33 tests |
| NV-33 | A partial task with no message reads "isn't available here" | "says the data may be incomplete when the worker wrote no message" |
| NV-32 | No check of where the key was pressed | "are left alone in the search box", "…in a textarea and in editable text" |
| NV-32 | Only inputs are checked | "are left alone in a textarea and in editable text" |
| UR-S4 | No compare-mode check | "do nothing in compare mode" |
| NV-34 | The right axis is hidden on a phone | "prints that scale on a phone" |
| SP-1 | A pick sends the typed text | "sends the suggestion's address, not the typed text" |
| SP-1 | The hook's error is not shown | "says suggestions are unavailable and leaves search usable" |
| RT-5 | The codes are compared | "marks nothing where only the code changed", "goes by the area, not by the code" |

Three things about this table:

1. The rows for commits before `fa44e86` were run twice: once when the fix
   was made, and again against the final code, because later commits
   reshaped those lines. They fail both times.
2. One test changed sides. "asks for the run once" (NV-29) failed without
   the fix at `c53bf91`. Against the final code the same removal no longer
   fails it, because the trigger now goes through a mutation that the reset
   also clears. The two other NV-29 tests still catch the removal.
3. These tests are guards, not regression tests. They pass with any single
   fix removed and are there to stop an over-correction: "works against an
   API that does not send the field", "says none was found when the run is
   delivered and the list is empty", "says nothing when none was left out",
   "step through the snapshots from the page", the search box's "does not
   sit beside a geocode error", and the two NV-09 tests.

## What the restyle session must keep

### Behaviors

1. **Effect order in `ExplorePage.tsx`.** The reset effect is declared above
   every effect that selects or triggers. The store sync is declared above
   the effects that select. Moving either breaks NV-29 or TM-1.
2. **One gate for the records.** `recordsEnabled` is decided on the page and
   passed to `ParcelInfo` and `Timeline`. Neither works it out again.
3. **`setSearchParams` keeps `location.state`.** Any new navigation that
   rewrites the URL of the Explore page must pass `state` through.
4. **Empty states need an answer.** `imageryLoaded` and `awaitingRun` feed
   the strip; `enabled`, `runFailed` and both queries feed the panel.
5. **A failure shows from its first failed try** (`failureReason`), and the
   "Try again" control appears only when the automatic tries are spent
   (`isError`).
6. **Nothing is drawn for the run above.** No status, no skeleton.
7. **The store's snapshots are synced, never cached elsewhere.** A component
   that keeps its own copy of a row brings TM-1 back.
   *Later (2026-12-26): and a map effect never runs on the row object. It
   runs on `useLayerSnapshot(row)`, which changes only when the layer would.
   An effect on the object brings ES-8 back. See "After the review at
   `77b871e`", 1.*
8. **The thumbnail failure is per scene.**
9. **The key handler's two early returns.**
10. **The right-hand axis on the income and home-value chart, at every
    width.**

### Handles the tests find things by

| Handle | Where |
|---|---|
| `role="region"`, name "Timeline" | the strip's root |
| Card button name: source and date ("NAIP 2023-09-25"); a topo is "USGS Topo published 1890" | `SnapshotCard` |
| `aria-pressed` on a card: selected, or holding a compare slot | `SnapshotCard` |
| Button "Compare", `aria-pressed` = compare mode | the strip's header |
| `role="status"`, name "Loading imagery" | the strip's skeleton |
| `role="status"`, name "Loading census and property records" | the panel's skeleton |
| `role="status"` on the strip's empty state | `Timeline` |
| `role="alert"` on the failed-run message, the imagery banner, the trigger banner | `Timeline`, `ExplorePage` |
| `role="status"` on the withheld notice | `ExplorePage` |
| Button "Try again" inside each banner and the notice, and on the parcel error screen | `ExplorePage` |
| Headings "Parcel not found" and "Could not load this location" | `ExplorePage` |
| The one `textbox` on the page is the search box | `SearchInput` |
| A thumbnail is an `img` inside its card | `SnapshotCard` |
| `role="status"` on the "Suggestions are unavailable" note | `SearchInput` |

### Wording the tests assert, because the wording is the finding

- "Refresh the page to try again."
- "No historical imagery found" and "No census or property records found"
  (asserted absent, and present in the one true case each)
- "Couldn't load census or property records"
- "Could not load this location" and "Parcel not found"
- "N images could not be loaded right now." and "1 image could not be
  loaded right now."
- "Try again"
- The API's own sentences, passed through unchanged (`SAYS` in
  `src/test/explorePage.ts`)
- "Suggestions are unavailable. You can still type the full address."

The class names and the layout are free. One test file reads class names,
and they are the chart library's, not the app's: `HousingChart.test.tsx`
reads Recharts' tick classes, as it did before this batch. The new chart
test reads ticks by their text.

## What to check on production after the deploy

The API and the page deploy separately. Steps 1 to 3 need only the API.

1. **The API is on the merge.** `curl -s
   https://log0s-plotline-api.fly.dev/api/v1/health` shows the merge's SHA.
2. **The list still answers as batch 7a left it.** For any parcel id:
   `curl -s https://log0s-plotline-api.fly.dev/api/v1/parcels/<id>/imagery |
   jq '.withheld, (.snapshots | length)'`. Expect `0` and a count.
3. **ES-1 is still open, or closed.** `curl -sI -H "Origin:
   https://plotline.land"
   https://log0s-plotline-api.fly.dev/api/v1/health | grep -i expose`.
   No output means the page cannot read `Retry-After`.
   *Later (2026-12-26): after this branch is deployed, expect
   `access-control-expose-headers: Retry-After`.*
4. **The page is the new build.** `curl -s https://plotline.land/ | grep -o
   'assets/index-[^"]*\.js'`, then fetch that file and `grep -c "could not be
   loaded right now"`. Expect 1.
5. **Page load, from a link** (`/explore/<a featured parcel's id>`), with
   the network panel open:
   - one snapshot is selected and its tiles load
   - one `POST …/timeline`; its answer has a `refresh_request_id` key
   - `demographics` and `events` are requested after the
     `timeline-requests/<id>` answer, not before
6. **Page load, then a card click.** No second `POST …/timeline`. The URL
   gains `?snap=`.
7. **The search box on that page.** Type a few characters and press the
   left arrow: the caret moves and the snapshot does not change.
8. **Compare, then another parcel.** Enter compare mode, pick two, press the
   browser's back button, open another parcel: it opens out of compare mode.
9. **A phone's width** (the device toolbar is enough): the "Income & Home
   Value" chart has a dollar scale on its right edge.
10. **An id that does not exist.**
    `/explore/00000000-0000-4000-8000-000000000000` reads "Parcel not found",
    after one `GET /parcels/…`.

Not checkable by a GET or a page load: the run above (it needs a backfill or
a requeue in flight on a parcel you have open), the refused trigger, the
refused list and the withheld notice. Each needs the API in a state you
would have to cause.

## Deviations

1. **`Retry-After` is honored only where the page can read it, and in
   production it cannot.** `plotline.land` and
   `log0s-plotline-api.fly.dev` are two origins. A browser shows a
   cross-origin page only the response headers the API lists in
   `Access-Control-Expose-Headers`. `backend/app/main.py` configures
   `CORSMiddleware` with no `expose_headers`, and the live health route
   confirms none is sent. So the 30 and the 120 reach the browser and not the
   page. The tests cannot see this: a stubbed `fetch` has no CORS.
   - **What I built instead:** without a readable wait, a 429 or a 503 gets
     no automatic try at all. The page shows the API's sentence and the
     control at once. It does not guess a wait against a server that has just
     said it is busy.
   - **What closes it:** `expose_headers=["Retry-After"]` in that
     middleware. The page then behaves as the brief asked, with no frontend
     change.
   - **Why I did not make it:** the brief allows one backend change and
     excludes any other. STATUS.md ES-1.
   - *Later (2026-12-26): the owner's call is to add it here. It is added;
     see "After the owner's calls", 1.*
2. **The control appears when the automatic tries are spent, not before.**
   A control shown earlier would let a click undercut `Retry-After`. With a
   readable 120 s that is four minutes of banner before the control. A
   reload is open to the visitor throughout.
3. **The withheld notice makes no automatic re-ask.** The brief asks for "a
   small fixed number of automatic tries" for item 7 and also "a notice, no
   polling". A 200 carries no `Retry-After`, so any automatic re-ask is a
   timer the page invents. I chose zero.
4. **The field is `refresh_request_id`**, and the page types it as optional,
   because the page can meet an API without it.
5. **A stranded holder is not named.** Nothing would ever end that run for
   the page to see.
6. **The panel's two requests got no "Try again" control.** Item 8 covers
   items 6 and 7; the panel keeps the query client's single retry and says
   its failure in red, as before. STATUS.md ES-5.
7. **`main.tsx` and `router.tsx` changed** by a few lines, so the tests can
   mount the app as it runs: `createQueryClient()` and an exported `routes`.
   No behavior change.
8. **STATUS rows got their commit hashes in this last commit**, not in the
   commit of each fix. A commit cannot contain its own hash. Each fix's
   commit did carry its row's text.
9. **No new dependency**, runtime or dev.
10. **Copy added beyond what the items name:** "Could not load this
    location", "Try again", "… data may be incomplete." (a partial task with
    no message; the worker always writes one). Class and layout changes are
    limited to the new banners' controls, the notice, and the second button
    on the parcel error screen. They reuse the red-dot banner and the
    amber-dot note the page already has.

## Found and not fixed

All in STATUS.md, section "Explore page states".

| # | What |
|---|---|
| ES-1 | The page cannot read `Retry-After` in production. One backend line. **Yours to decide.** |
| ES-2 | The selected property event is a copy in the store, as the snapshot was. Low. |
| ES-3 | A `?snap=` that names a row the list does not have selects nothing. Low. |
| ES-4 | A page loaded again from a search's history entry sends no trigger. True before this batch. |
| ES-5 | The panel's requests have no retry control. Accepted, with the reason. |
| ES-6 | With the map focused, an arrow key pans the map and changes the snapshot. Low. |
| ES-7 | A malformed parcel id (a 422) reads "Could not load this location" with a "Try again" that cannot help. Low. |

*Later (2026-12-26): ES-1 and ES-7 are fixed on this branch by the owner's
call, and ES-5 is accepted by the owner. See "After the owner's calls".*

Also recorded in their own rows, not as new ones:

- While a run is processing, a task that already ended `partial` shows a
  green dot in the task list (M11's row).
- UR-S3 and UR-S10 were not reached and wait for build 1.
- NV-30 is untouched. The followed run's poll still has no terminal state on
  the page, and the status endpoint's failure is still not rendered.
- The sweep's entries NV-08 to NV-12 carry no "Resolved" annotation from
  batch 7a. I annotated only what this batch fixed.

## The checks

Run at the branch's head, before this report's commit.

| Check | Result |
|---|---|
| `npm test` (vitest) | 15 files, 108 passed, 1 expected fail (H1's decennial half, as before) |
| `npm run typecheck` | clean |
| `npm run lint` (eslint, `--max-warnings 0`) | clean |
| `prettier --check src` | clean |
| `npm run build` | built; the chunk-size warning is the same one main has |
| `pytest`, whole suite, throwaway container with the repository mounted | 1168 passed, 1 skipped (main: 1158 passed, 1 skipped) |
| `ruff check app/ tests/` | clean |
| `ruff format --check app/ tests/` | 93 files already formatted |
| `mypy app/` | no issues in 48 files |

The page tests print React "not wrapped in act(...)" warnings to stderr.
They come from timers the fake clock fires between assertions and do not
fail anything.

## After the owner's calls (2026-12-26)

Added after the report was first committed. Same branch, same state: not
merged, not pushed, not deployed.
*Later (2026-12-27): merged and deployed as `6a0e9b4`.*

### 1. ES-1: the API exposes `Retry-After` (`df9af2e`)

- **The call:** add it on this branch, with a test that sends an `Origin`
  and fails without the line. The page must keep working when the header
  cannot be read.
- **Changed:** `expose_headers=["Retry-After"]` on the `CORSMiddleware` in
  `backend/app/main.py`. It is the batch's second backend change, by that
  call.
- **Test:** `test_a_refusal_lets_a_page_on_another_origin_read_its_wait`
  (`test_admission.py`). It posts a trigger that admission refuses, with an
  `Origin`, and reads `Retry-After: 120` and
  `Access-Control-Expose-Headers` off the 503.
- **Delete the fix:** without the line the test fails with a `KeyError` on
  `access-control-expose-headers`.
- **The page is not changed.** It already waits on a `Retry-After` it can
  read and goes straight to the control when it cannot; "offers the try at
  once when it cannot read the wait" still pins the second case. Until the
  API is deployed, production is that second case.

### 2. ES-7: a malformed id is "Parcel not found" (`2ad8f7e`)

- **The call:** a parcel GET answered 404 or 422 reads as not found, with no
  retry control. This batch had made that case worse.
- **At the branch head before the fix:** `/explore/not-a-uuid` read "Could
  not load this location", printed the validation message, and showed "Try
  again".
- **Changed:** one condition in `ExplorePage.tsx`: a 404 or a 422 on the
  parcel is "Parcel not found", and that screen has no retry control. The
  422 was already not asked again automatically.
- **Test:** "calls a malformed id "Parcel not found" too, and offers no
  retry", with the 422 in the list form FastAPI sends.
- **Delete the fix:** with only a 404 counted, that test fails. With a 500
  counted as well, "does not call a failed load "not found", and can be
  tried again" fails, so the line is pinned from both sides.
- **For the production check list:** `/explore/not-a-uuid` reads "Parcel not
  found", after one `GET /parcels/not-a-uuid`.

### 3. Accepted as built

By the owner, with no change to the code:

- **ES-5:** the census and property panel's two requests have no retry
  control (Deviations, 6).
- **The withheld notice's single manual control**, with no automatic re-ask
  (Deviations, 3).
- **The `main.tsx` and `router.tsx` changes** (Deviations, 7).

### 4. Before the merge

The owner drives a real browser against the local stack. This report's
fourth point in "The short version" stands until then: no browser has seen
the page.

*Later (2026-12-26): done. See "Real-browser pass".*

### 5. The checks at the new head

Run at `4908dcf`, after the three commits above (`df9af2e`, `2ad8f7e`,
`4908dcf`). They replace the table in "The checks".

| Check | Result |
|---|---|
| `npm test` (vitest) | 15 files, 109 passed, 1 expected fail |
| `npm run typecheck` | clean |
| `npm run lint` | clean |
| `prettier --check src` | clean |
| `npm run build` | built |
| `pytest`, whole suite, throwaway container | 1169 passed, 1 skipped |
| `ruff check`, `ruff format --check`, `mypy app/` | clean |

The local stack was then brought up on this head for the owner's browser
session, with one local test parcel made for it. Nothing about that session
is in the repository.

## After the review at `77b871e` (2026-12-26)

The owner's reviewer read the branch at `77b871e` and drove Chrome against
the local stack. One defect was found, and fixed on this branch.

### 1. ES-8: a list refresh rebuilt the map layer (`549d47b`)

- **Found in the browser:** on a local parcel during a first run, with one
  NAIP row selected and nothing touched, the map made 0 tile requests for
  24 s. Then the list went from 26 to 69 rows and 80 tiles were requested
  again in under a second. The same at 14 to 26 rows. The picture dropped
  out and faded back in each time a source landed.
- **This batch made it.** It came with TM-1's sync (`d3831a8`).
- **Cause, checked:** the query's structural sharing matches array items by
  index, so a row inserted ahead of the selected one gives every later row a
  new object. `syncSnapshots` handed that object to the store, the two map
  effects ran on the object, and `applyImageryLayer` removes and re-adds its
  sources. For Landsat and Sentinel-2 the same effect eased the zoom back
  to 13.
- **Reproduced first:** three new page tests failed at `77b871e`. The stub
  map counted one more `addSource` and one more `easeTo` after the refresh.
- **Changed:** the map effects run on what the layer is built from.
  `imageryLayerKey` is the row's id, `scene_key`, mosaic count and bounds:
  everything `applyImageryLayer` reads. `useLayerSnapshot` gives a map the
  same object for as long as that key is the same. `MapView` and
  `CompareView` each take one line. The store still holds the fresh rows.
- **Why the key and not a whole-row comparison in the store:** the list's
  `cog_url` and mosaic URLs are signed, and a token changes when its cache
  entry expires. A whole-row comparison would rebuild the layer on a
  refresh that changed no tile address.
- **TM-1 still holds:** a new `scene_key` is a new key, and the layer is
  rebuilt.
- **Not seen in a browser.** The tests run in jsdom against a stub map.
  *Later (2026-12-27): seen in a local browser at `6a0e9b4`. See "Merged and
  deployed", 4.*

| Fix removed | Fails |
|---|---|
| The maps run on the row object again | "adds no source and does not move the zoom when rows land ahead of the selected one", "adds no source to either map of a compare pair", "adds no source when the row comes back with its URLs signed again" |
| Only the main map is keyed | the compare-pair test |
| Only the compare maps are keyed | the first and the third |
| The key is the whole row | the signed-again page test, and the unit test "is the same for a row whose URLs were signed again" |
| The key leaves the scene out | TM-1's "draws the selected row's new scene…" and "draws both compared rows' new scenes", "adds one when the selected row's scene changes", and the unit test "changes with the row, the scene, the mosaic and the bounds" |
| The key leaves the mosaic count out, or the bounds | that unit test |

### 2. The dev server sends the trigger twice. Not a defect

On the dev server a parcel reopened from cache sends `POST …/timeline`
twice. The parcel is cached, so the trigger effect fires at mount.
`StrictMode` then runs the effects a second time: the reset effect clears
the guard and the trigger fires again. A production build runs effects once,
and the API answers both calls with the same run. The page tests mount
without `StrictMode`, so NV-29's "asks for the run once" does not see it.
Recorded on NV-29's row. The owner's reviewer counts the POSTs on production
after the deploy.

*Later (2026-12-27): counted. Production sends one. See "Merged and
deployed", 3.*

### 3. Owner's calls

ES-2, ES-3, ES-4 and ES-6 are accepted as low. The rest of the diff is
accepted as built.

### 4. The checks at the new head

Run at `549d47b`. They replace the earlier tables.

| Check | Result |
|---|---|
| `npm test` (vitest) | 15 files, 115 passed, 1 expected fail |
| `npm run typecheck` | clean |
| `npm run lint` | clean |
| `prettier --check src` | clean |
| `npm run build` | built |
| `pytest`, whole suite, throwaway container | 1169 passed, 1 skipped |
| `ruff check`, `ruff format --check`, `mypy app/` | clean |

## Real-browser pass

Chrome against the local stack at `77b871e`, 2026-12-26, by the owner's
reviewer. This section is the reviewer's account, recorded as given.

**Passed**

- The page mounts and draws the selected scene on four parcels, with no
  console errors.
- Every tile request carries `scene`.
- A thumbnail click moves the selection, `?snap=` and the map, with no other
  API call.
- Arrow keys move the caret in the search box, and the selection outside it.
- `?snap=` is honored on a full load, with one trigger POST.
- Compare on one parcel does not carry to the next.
- On a live run no records were asked for until the status read complete.
  Then both were, and polling stopped.
- A thumbnail click mid-run kept the run id.
- A real reload keeps the run id in history state.
- Malformed and unknown ids read "Parcel not found", with no retry.
- At 386 px the income chart draws both axes.
- `refresh_request_id` arrives through CORS.

**Not seen in a browser**

- A failed run plus reload (NV-28)
- A refused trigger
- The list's 503
- The withheld notice
- A run above in flight
- A replaced scene
- A partial property task

These rest on the jsdom tests alone.

**Found**

- ES-8, above. Its fix came after the pass, so a browser has not seen the
  fix either. *Later (2026-12-27): it has, locally. See "Merged and
  deployed", 4.*

## Merged and deployed (2026-12-27)

Items 2 to 4 are the owner's and the reviewer's accounts, recorded as given.
The worker's SHA in item 1 was read by this session.

### 1. The deploy

- Main is `6a0e9b4`, a fast-forward of the branch. Every hash in this report
  holds.
- Deploy #178 (run 52037643980) was green in 2m 58s. `test`,
  `test-frontend`, `deploy-api` and `deploy-worker` passed. `deploy-titiler`
  was skipped.
- The API's `/api/v1/health` reads `6a0e9b4`, built 2026-12-27T01:25:57Z.
- Both worker machines read `GH_SHA=6a0e9b4` by `fly image show -a
  plotline-worker` at 01:32Z, on one image digest.

### 2. ES-1 on production

An `OPTIONS` to `/api/v1/health` on the API's own origin answered 405 with
`access-control-expose-headers: Retry-After`, 2026-12-27 01:28Z.

### 3. Production pass

The owner's reviewer, Chrome on plotline.land, 2026-12-27 01:28Z to 01:30Z,
on the Stapleton featured parcel.

- The new build is live.
- The page mounts and draws NAIP 2023-09-25, with no console errors.
- The trigger answered 202 once, with `refresh_request_id` null.
- The list had 68 rows, `withheld` 0, and 68 scene keys.
- Every tile carried `scene`, and none was asked for twice.
- The same parcel reopened from cache in one session sent one trigger POST
  and selected a snapshot. That closes the `StrictMode` note beside NV-29:
  production sends one.

### 4. ES-8's fix in a real browser

Local stack at `6a0e9b4`, 2026-12-26. On a first run of a new local parcel,
rows landed ahead of the selected one twice: index 12 to 20, then 20 to 59,
the list growing to 68. 125 tile requests, 125 unique, and none after the
first load ended.

### 5. Not seen in any browser

Local or production. Each of these is deployed and rests on its jsdom tests
alone.

| State | Finding |
|---|---|
| A failed run plus a reload | NV-28 |
| A refused trigger | NV-31; ES-1's wait as the page reads it |
| The list's 503 | NV-31 |
| The withheld notice | NV-10 |
| A run above in flight | RT-1, the page's half |
| A replaced scene | TM-1, TM-4; ES-8's "still redraws" |
| A partial property task | NV-33 |

Also not looked at in either browser pass: SP-1 (the Explore search box's
two fixes), RT-5 (the boundary line) and UR-S4 (arrow keys in compare mode).
