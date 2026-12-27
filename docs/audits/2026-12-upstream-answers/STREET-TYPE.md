# Queue batch 7c: wrong-building permits and the TNM fault

2026-12-27 (UTC). Branch `batch-7c-street-type`, cut from `main` at
`779dfdb`. Two commits of code and the docs commit that adds this file.
**Not merged, not pushed, not deployed.** Production runs `566fba8` on both
worker machines (`fly image show`, 06:59Z).

Production was read, never written: `SELECT`s in transactions opened with
`SET TRANSACTION READ ONLY` and rolled back, and 5 public GETs to TNM, of
which 3 answered and 2 were 504s.

Items: UA-2 (the matcher), the 4 stored rows, TNM's faulty 200 (TA-7), a
read on the 3 removed topo cards (TA-1), and the steps for after the deploy.

**Later (2026-12-27, after the deploy).** Merged and deployed as `c8a5143`.
Under the owner's one-time authorization both steps of "After the deploy"
are run: the dry run printed 4 failing rows on `64a47cd8` and the delete
removed 4; `1dc74627`'s topo requeue completed with 10 cards to 8, as
expected below. The record is `WRITES.md` beside this file, "Batch 7c".
Nothing else in this report was changed.

## Read this first

1. **UA-2 is fixed in the code.** A record whose street type the parcel's
   street lacks is no longer the parcel's street.
2. **The 4 stored rows need one write from you after the deploy.** The
   existing `recheck_property_events.py` is the guarded delete. No new
   script was written.
3. **The other way round is accepted, not changed,** and is yours to
   overturn: UA-4, 5 Denver rows.
4. **TNM's faulty 200 is asked again inside the run.**
5. **Item 4: no defect.** For each of the 3 decades that lost a card, no
   sheet in the whole answer contains the point.

## Commits

| Commit | Item |
|---|---|
| `c4f5660` | UA-2: a street type the parcel lacks is another street; UA-4 accepted |
| `b28e986` | TA-7: TNM's faulty 200 is asked again inside the run |

## 1. UA-2: the matcher

**What the matcher compared (finding, from the code at `779dfdb`).** For one
record against the parcel's address, `address_normalizer` checks four
things:

1. The house number, exactly.
2. Every word of the street name, in order.
3. The directions, in `match_records`: an extra direction is kept only where
   the county vouches for it or nothing contradicts it.
4. The street type, in `extra_directions`:
   `parcel.suffix and record.suffix and parcel.suffix != record.suffix`.

**Why a parcel street with no type kept such a record.** The fourth test
needs both sides to have a type. A parcel on a street with no type has
none, so the test was false for every record and the type a record added
was never judged. `2 BROADWAY TERRACE` read as the parcel's name, `BROADWAY`,
followed by a type, and passed. The New York query asks for
`upper(street_name) LIKE '%NAME%'`, so the matcher is the only thing between
that answer and the page.

**Who it can touch (production, 06:52Z).**

| | Count |
|---|---|
| Parcels, all with a Census address | 175 |
| Parcels on a street with no type | 16 |
| Of those, parcels holding stored property rows | 2, both New York |
| Stored rows where the record adds a type the parcel lacks | 4, all `64a47cd8` |

**The same shape the other way round (06:52Z, 2,089 stored rows).**

| Parcel's street | Record's street | Stored rows | Today |
|---|---|---|---|
| has a type | the same type | 1,987 | kept |
| has a type | a different type | 0 | rejected already |
| has a type | no type | 5, all `denver_permits`, on 3 parcels | kept |
| has no type | no type | 93 | kept |
| has no type | a type | 4 | kept: **UA-2** |
| either | a second type after the first | 0 | read as a unit |

**What changed.** `extra_directions` rejects a record whose known type is
not the parcel's: `record.suffix and record.suffix != parcel.suffix`. It
fails closed whatever is known of the county. A lone extra direction is
kept where nothing is known; a lone added type is not, because the answer
that showed this held both streets at once, 86 rows and 4.

**Decided by default: the 5 Denver rows stay kept (UA-4).** A record that
drops the parcel's type is kept, as a record that drops the parcel's
direction is. Only something a record adds that the parcel lacks names
another street outright. Each of the 3 parcels also holds rows for the same
street with the type written out, and 164 of Denver's 169 stored rows carry
the type, so these read as a clerk's omission. The assumption is a comment
at the rule: a county that leaves the type off has no second street of that
name at that number. Rejecting them would remove 5 rows that are the
parcel's own.

**The fixture.** The real pair: the parcel address the repo already holds
for `64a47cd8`, and the record's street, which is that address with the one
word STATUS.md already carries. No other address was added.

**What a visitor sees.** After the deploy, a new run stores no permit of the
other street. The 4 already stored stay on `64a47cd8`'s page until the
delete in "After the deploy".

## 2. The 4 stored rows

`scripts/recheck_property_events.py` judges every stored row with the
matcher of the image it runs on. It is dry run by default and deletes only
with `--delete --expect N`, refusing if the count is not N or the DELETE
reports another number. Once the fix is deployed it finds these rows by
itself.

**Rehearsed in production, 06:59Z, read-only.** The script's own `recheck`
was run inside a read-only transaction, once as the image has it and once
with the new rule applied in memory:

| Matcher | Result |
|---|---|
| The image's (`566fba8`) | 0 of 2,089 stored rows fail |
| With the new rule | **4 of 2,089 fail, all on `64a47cd8`: 4 of its 90** |

Two tests hold the script to this shape: its dry run prints 4 of 10 for a
small copy of the parcel, and `--delete --expect 4` removes those four and
keeps the parcel's own.

## 3. TNM's faulty 200

`usgs_topo._is_faulty_answer` names the body the worker logged at
2026-12-27T06:23:22Z: a 200 whose JSON object has `error` and none of
`total`, `items`, `errors`. `_get_with_retry` now treats it as it treats a
504: asked again, sharing the four attempts and the 95 s budget with gateway
statuses and transport errors.

The three states:

- **The fault clears:** the answer is read whole.
- **It never clears:** after the attempts, the body goes to `_read_answer`,
  which fails the search and logs it as before. Never "no maps here".
- **A true empty answer** has `total` and `items`. It is an answer and is
  asked once. So is any other 200: a body with no `error` key, or an `error`
  beside an item list.

**What a visitor sees.** A topo search that meets this body once completes,
where on 2026-12-27 it failed `1dc74627`'s task.

## 4. The 3 removed cards: a read

**Question.** The whole answers removed 3 wrong cards and added no sheet.
For each decade that lost a card: does no sheet in the whole answer contain
the point, or does one and was not chosen?

**Read, 06:54Z to 06:56Z.** One public GET per parcel for its search box,
whole (`max=1000`; each came back with `total` 131 and 131 distinct
products, after one 504 each). Every product was run through the code's own
`sheet_contains_point` and `select_topo_items`, locally.

| Parcel | Decade | Products of that decade in the answer | Containing the point | Nearest miss |
|---|---|---|---|---|
| `9c35ceb0` | 1880s | 2 | **0** | about 20 m, east to west; a 15-minute sheet of 1888 |
| `9c35ceb0` | 1930s | 1 | **0** | about 20 m, east to west; the 7.5-minute sheet of 1935 |
| `e513188c` | 1930s | 1 | **0** | 1.26 km east to west, 0.24 km north to south; the same 1935 sheet |

**Answer: for all three, no sheet in the whole answer contains the point.**
Nothing was passed over, and there is no defect in the choice. The
selection run on the same answers chooses 7 decades for `9c35ceb0` and 8 for
`e513188c`, which is what production holds.

One thing to know, not a defect: `9c35ceb0` sits about 20 m outside the
edge of both sheets. The rule is containment, edge included, and it is the
owner's (NV-05). A rule with a tolerance would have kept those two cards.

## After the deploy: listed, not run

Step 0 for both: `git fetch`, then `fly image show -a plotline-worker` shows
the merge's SHA as `GH_SHA` on both machines. `<sha>` below is that SHA.

### Step A. Delete the 4 rows of the other street

Dry run. It writes nothing:

```sh
fly ssh console -a plotline-worker -C "python scripts/recheck_property_events.py"
```

**It should print:**

- under "By county", `New York, 36: 4 / 1715` and `0 /` for every other
  county;
- under "By source", `nyc_permits: 4` and nothing else;
- under "By parcel", one parcel with failing rows,
  `64a47cd8-0ff6-4250-b02a-70cb1fbe2ec1`, ending `[New York, 36]: 4 / 90`,
  with one line of `4 x nyc_permits` under it;
- `TOTAL: 4 of 2089 stored row(s) fail the matcher.`

The stored totals (1,715 for New York: 1,713 permits and 2 sales; 2,089 in
all, read 06:30Z and 06:59Z) move if a visit stores a row first. The 4, the
one parcel and the one source are what must hold.

Only if it prints 4, on that parcel alone:

```sh
fly ssh console -a plotline-worker -C "python scripts/recheck_property_events.py --delete --expect 4"
```

It should print `Deleted 4 row(s).` A dry run afterwards prints `TOTAL: 0`.

**To check afterwards:** `64a47cd8` holds 86 `nyc_permits` rows, all of one
building. The delete does not correct the item count its finished task row
shows (90); a property requeue of the parcel does, and it comes after the
delete, not before.

### Step B. Topo requeue for `1dc74627`

1. Probe TNM first, twice, a few seconds apart. The box below is a small
   one drawn over central Denver for this probe, not a parcel's:

   ```sh
   curl -s -m 40 -o /dev/null -w "%{http_code} in %{time_total}s\n" -G "https://tnmaccess.nationalmap.gov/api/v1/products" --data-urlencode "datasets=Historical Topographic Maps" --data-urlencode "bbox=-105.01,39.73,-104.98,39.76" --data-urlencode "max=5"
   ```

   Go on when both answer 200 in a few seconds. A 504 after 29 s means
   wait and probe again.

2. Dry run. It prints `Re-queuing 1 parcel(s).` and one `would re-queue`
   line, `[usgs_topo]`:

   ```sh
   fly ssh console -a plotline-worker -C "python scripts/requeue_parcels.py --sources usgs_topo --require-sha <sha> --dry-run 1dc74627-6967-4656-a016-50647a5f6e14"
   ```

3. Then the same command without `--dry-run`.

**To check afterwards.** Its whole answer was read at 06:59Z: 100 products,
which is why the old cap called it cut. The selection run on it chooses the
8 decades from the 1890s to the 1970s, each the sheet the parcel holds now,
and nothing for the 1980s and 1990s: 1 and 2 products, none containing the
point. So expect the task `complete`, the latest whole-source row `ok`,
**10 cards to 8**, and the 1980s and 1990s cards removed as `suppressed` /
`topo_no_point_coverage`, with no wrong card left on any parcel.

## Delete-the-fix

| Item | Changed back | Tests | Result |
|---|---|---|---|
| UA-2 | the old condition, `parcel.suffix and record.suffix and …` | the pair at the matcher (4), production's answer (2), all the other street (1), the recheck script (2), the property task (2) | 11 failed |
| TA-7 | `_is_faulty_answer` not consulted | asked again and whole; never clears; inside the budget; shares the attempts with a 504 | 4 failed |

Tests that pass either way hold a limit and not a fix: a parcel on a street
with no type keeps its own records; a record that drops the parcel's type
is kept and a different type is not (UA-4); only the faulty shape is asked
again.

**The three states.** For the matcher: the parcel's own rows are kept (86 of
90), an answer of only the other street is complete with zero at the task,
and the failed state is untouched. For TNM: whole after the fault clears,
failed when it does not, and a true empty answer asked once.

## Found and not fixed

| What | Where | Why not here |
|---|---|---|
| `9c35ceb0` is about 20 m outside two sheets and holds no card for those decades | `usgs_topo.sheet_contains_point` | The containment rule is the owner's (NV-05). In the TA-1 row |
| The worker still reads `566fba8` though `main` is `779dfdb` | deploy | `779dfdb` changes docs only. Named so the after-deploy steps check the SHA and do not assume it |

## Checks run

At `b28e986`, the second code commit. The docs commit above it changes
markdown only.

| Check | Result |
|---|---|
| `pytest`, whole repository mounted, Postgres tests on | 1,309 passed, 1 skipped (`GIT_SHA=dev`). That is 1,287 plus 22 new |
| `pytest`, compose `api` container | 1,241 passed, 69 skipped (the repo-root and Postgres tests) |
| `ruff check app tests` and `scripts/recheck_property_events.py` | clean |
| `ruff format --check app tests` | clean, 95 files |
| `mypy app` | clean, 49 files |
| Frontend | not run: no frontend file changed |

No new dependency. No migration. No address in this file beyond what the
repo already holds.
