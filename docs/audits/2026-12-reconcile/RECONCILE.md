# Reconcile: the naive sweep against the ledger

**Date:** 2026-12-12.
**Mode:** report only. No code, test, config or existing document was changed.

| What | SHA |
|---|---|
| Code the sweep read | `3bef1cf055642dd6c694841bc961013e5e307946` |
| Code the backlog review read | `3bef1cf055642dd6c694841bc961013e5e307946` |
| HEAD when this session started | `89eb197`. Verdicts below are against this code. |
| Frozen sweep, committed by this session | `0febb28` (documents only) |
| Prediction table, as first committed | `4b733e8` |

## Result

**The sweep found real problems the ledger did not have.** It made 62 findings, and 45 are new. 39 had to be verified: every disputed one, and every new one rated HIGH or MEDIUM. 37 of those are confirmed, one is refuted (NV-35), and one cannot be settled here (NV-62).

1. **The worst new finding is the topographic maps (NV-05).** In the local database, 79 of 324 served topo cards show a map sheet that does not contain the address. 22 of 51 parcels are affected, and Hudson Yards has 7 wrong cards out of 9. No earlier audit could see this, because the August geometry audit excluded topo sheets as "not assessable".
2. **The next worst is county records.** A county is matched by name with no state (NV-01), a neighbour within 50 m is served as your address (NV-03), and the Navy Yard page says "-39% since first recorded sale" from sales of 16 different lots (NV-20).
3. **Two problems came from this session, not from either report.** A new search hangs after the API has slept (PB-1, simulated). 116 of 673 stored property records belong to other streets (REC-1, measured locally).
4. **The merged queue has 40 items in 11 batches:** 12 from the backlog, 26 from the sweep and 2 from this session. Four batches must land alone.
5. **The prediction was too optimistic.** The backlog review said a careful reader would find 65 of its items. The sweep found **25 of 65 (38%)**.

### Gate

| Check | Result |
|---|---|
| 1. Sweep SHA equals backlog SHA | Pass. Both name `3bef1cf`. |
| 1. No code changed between that SHA and HEAD | **Fail, waived by Ryan.** `git diff --stat 3bef1cf HEAD -- backend frontend scripts .github …` lists four files, all from `e6f86fa`: `db.py`, `services/imagery.py` and two test files. |
| 2. Backlog report unedited since it was committed | `939a655` added dated "Later" notes. Ryan ruled this is within the repo's convention. The prediction table is identical at `4b733e8` and HEAD. |
| 3. Sweep frozen and committed first | Pass, `0febb28`. |

### Counts

Every count in this section comes from the mapping table below. From this directory:

```
awk -F' [|] ' '/^\| NV-/ && NF==7 {c[$3]++; s[$2" "$3]++} END {for(k in c) print k, c[k]; for(k in s) print "  ", k, s[k]}' RECONCILE.md
awk -F' [|] ' '/^\| NV-/ && NF==7 && $3=="NEW" && $2!="LOW" {v[$5]++; d[$6]++} END {for(k in v) print k, v[k]; for(k in d) print k, d[k]}' RECONCILE.md
```

| Class | HIGH | MEDIUM | LOW | Total |
|---|---|---|---|---|
| NEW | 4 | 31 | 10 | **45** |
| REDISCOVERED | 1 | 3 | 5 | **9** |
| RE-RAISED-ACCEPT | 1 | 3 | 0 | **4** |
| REGRESSION-CANDIDATE | 0 | 1 | 2 | **3** |
| CONFLICT | 0 | 0 | 1 | **1** |
| **Total** | **6** | **38** | **18** | **62** |

| Of the 35 NEW findings rated HIGH or MEDIUM | Count |
|---|---|
| CONFIRMED | 34 |
| NOT-A-DEFECT | 1 |
| Call: FIX | 24 |
| Call: DEFER | 7 |
| Call: ACCEPT | 3 |

No regression was found. One old fix (M11) was outgrown by later work, and that row needs a fix (NV-33).

## Mapping

**How to read it.**

- A finding with several parts takes the class of the part that drives its severity. Other parts are named in the neighbour column.
- `carried` means the backlog review already verified the item, so its call is repeated here.
- `—` means not verified. New LOW findings were mapped only, as the spec asks.
- Severity is the sweep's.

| NV id | sweep severity | class | ledger id or neighbor | verdict | call | size |
|---|---|---|---|---|---|---|
| NV-01 | HIGH | NEW | none. Near CT | CONFIRMED | FIX | S |
| NV-02 | HIGH | NEW | Near H5, AA3, FV-2 | CONFIRMED | FIX | S |
| NV-03 | HIGH | NEW | Near SEC-5 | CONFIRMED | FIX | S |
| NV-04 | HIGH | REDISCOVERED | FV-1 | carried | FIX | S |
| NV-05 | HIGH | NEW | Near G1, NORM-7, L6 | CONFIRMED | FIX | M |
| NV-06 | HIGH | RE-RAISED-ACCEPT | SEC-6 | CONFIRMED | FIX | S |
| NV-07 | MEDIUM | NEW | Near NORM-18, NORM-19 | CONFIRMED | FIX | S |
| NV-08 | MEDIUM | NEW | Near M3, AA6 | CONFIRMED | FIX | S |
| NV-09 | MEDIUM | NEW | Near Y1 | CONFIRMED | FIX | S |
| NV-10 | MEDIUM | NEW | Near O1, whose fix created it | CONFIRMED | FIX | S |
| NV-11 | MEDIUM | NEW | Near Y2, NORM-14 | CONFIRMED | FIX | S |
| NV-12 | MEDIUM | NEW | Near Y3 | CONFIRMED | FIX | S |
| NV-13 | MEDIUM | NEW | Near O2, SL-5 | CONFIRMED | FIX | S |
| NV-14 | MEDIUM | NEW | Near M3 | CONFIRMED | DEFER | — |
| NV-15 | MEDIUM | NEW | Near N1. Part (a) overlaps O-HEAD | CONFIRMED | DEFER | — |
| NV-16 | MEDIUM | RE-RAISED-ACCEPT | NORM-3. Near CARD | CONFIRMED | DEFER | — |
| NV-17 | MEDIUM | NEW | Near AA3, L3 | CONFIRMED | FIX | S |
| NV-18 | MEDIUM | REDISCOVERED | M8 | carried | DEFER | — |
| NV-19 | MEDIUM | REDISCOVERED | FV-3, G6, CTY-13, NEW-3 | carried | FIX | S |
| NV-20 | MEDIUM | NEW | none | CONFIRMED | FIX | S |
| NV-21 | MEDIUM | NEW | none for (a). Part (b) is the L12-dc accept | CONFIRMED | FIX | S |
| NV-22 | MEDIUM | NEW | Near CT and the Racebrook entry | CONFIRMED | FIX | S |
| NV-23 | MEDIUM | NEW | Near SEC-2, AA4 | CONFIRMED | FIX | S |
| NV-24 | MEDIUM | NEW | Near Z6 | CONFIRMED | ACCEPT | — |
| NV-25 | MEDIUM | RE-RAISED-ACCEPT | M2 | carried | ACCEPT | — |
| NV-26 | MEDIUM | NEW | Near AA6 | CONFIRMED | FIX | S |
| NV-27 | MEDIUM | NEW | none | CONFIRMED | FIX | S |
| NV-28 | MEDIUM | NEW | none | CONFIRMED | FIX | S |
| NV-29 | MEDIUM | NEW | none | CONFIRMED | FIX | S |
| NV-30 | MEDIUM | NEW | Near O2 | CONFIRMED | DEFER | — |
| NV-31 | MEDIUM | NEW | Near M11, N4 | CONFIRMED | FIX | S |
| NV-32 | MEDIUM | NEW | none | CONFIRMED | DEFER | — |
| NV-33 | MEDIUM | REGRESSION-CANDIDATE | M11. Near Y4, Z3 | CONFIRMED | FIX | S |
| NV-34 | MEDIUM | NEW | none | CONFIRMED | FIX | S |
| NV-35 | MEDIUM | NEW | Near CONTRACT, PAGES | NOT-A-DEFECT | — | — |
| NV-36 | MEDIUM | NEW | Near Z7 | CONFIRMED | FIX | S |
| NV-37 | MEDIUM | REDISCOVERED | Z7 | carried | FIX | M |
| NV-38 | MEDIUM | RE-RAISED-ACCEPT | M10. Part (b) is new | CONFIRMED | ACCEPT | — |
| NV-39 | MEDIUM | NEW | Near SEC-22 | CONFIRMED | ACCEPT | — |
| NV-40 | MEDIUM | NEW | Near H1, DEC-2000 | CONFIRMED | DEFER | — |
| NV-41 | MEDIUM | NEW | Near G9 | CONFIRMED | FIX | S |
| NV-42 | MEDIUM | NEW | Near Y4, Z3 | CONFIRMED | ACCEPT | — |
| NV-43 | MEDIUM | NEW | Near G9 | CONFIRMED | DEFER | — |
| NV-44 | MEDIUM | NEW | Near M7. One part is CHK | CONFIRMED | DEFER | — |
| NV-45 | LOW | NEW | Near O2 | — | — | — |
| NV-46 | LOW | NEW | Near Y3, NORM-14 | — | — | — |
| NV-47 | LOW | NEW | Parts 4 and 5 are NEW-1 | — | — | — |
| NV-48 | LOW | CONFLICT | N5 | CONFIRMED | ACCEPT | — |
| NV-49 | LOW | REDISCOVERED | R1, NAVY. The Landsat 7 part is new | carried | FIX | M |
| NV-50 | LOW | REGRESSION-CANDIDATE | SEC-4, SEC-7 | CONFIRMED | ACCEPT | — |
| NV-51 | LOW | REDISCOVERED | M7, PF4 | carried | ACCEPT | — |
| NV-52 | LOW | NEW | Part 8 is SKIP, part 9 is H1 | — | — | — |
| NV-53 | LOW | NEW | Near DIGEST. The root-user part is L12-img, SEC-12 | — | — | — |
| NV-54 | LOW | NEW | none | — | — | — |
| NV-55 | LOW | REDISCOVERED | SEC-11. The public `/docs` part is new | carried | DEFER | — |
| NV-56 | LOW | NEW | Part 2 is NORM-40 | — | — | — |
| NV-57 | LOW | REDISCOVERED | M5. The database timeout part is new | carried | DEFER | — |
| NV-58 | LOW | NEW | Part 2 is L8 | — | — | — |
| NV-59 | LOW | NEW | none | — | — | — |
| NV-60 | LOW | REDISCOVERED | L12-sub | carried | FIX | S |
| NV-61 | LOW | NEW | Near EXC, O3. Part 2 is SL-6 | — | — | — |
| NV-62 | LOW | REGRESSION-CANDIDATE | L6. Part 2 is near T3 | UNVERIFIABLE-LOCALLY | — | — |

**What each re-raised accept adds.**

| NV id | Does the sweep add anything the accept did not consider? |
|---|---|
| NV-06 (SEC-6) | **Yes.** The accept calls these routes "cache-backed". No server code caches a tile: `_fetch_titiler` calls Titiler every time, and only the browser keeps the result. The caller picks the tile coordinates, so a script never hits a cache. The accept's other reason, surviving a Redis failure, is met by a limiter that fails open, which the read routes already use. |
| NV-16 (NORM-3) | **Yes.** The accept says the next visit retries the period. That works for a temporary failure. If the stored scene is gone for good, every retry fails, the dead card stays, and `failed` has no retry limit. |
| NV-25 (M2) | **No.** Its Fly half was tested in production on 2026-11-02 (120 × 204, 1 × 429) and does not hold there. What is left applies only to the unused production compose file (NV-39). |
| NV-38 (M10) | **Yes, one part.** Part (a) is the accepted window. Part (b) is new: an older image cannot start against a newer database. |
| NV-21 (b) (L12-dc) | **No.** Same yearly chore, due in January 2027. |

## Prediction scorecard

Source: the table "Would a careful reader find it from the source alone?" at `4b733e8`. Scored at `3bef1cf`, the commit the sweep read.

| | Found by the sweep | Missed |
|---|---|---|
| **Predicted findable (65)** | 25 | 40 |
| **Predicted not findable (22 exercised)** | 4 | 18 |

Seven more items were **not exercised**, all predicted not findable. `LOCK-REV` sits in `uv.lock`, which the sweep marks NOT-READ. The other six have no file in the sweep's coverage ledger, because they live in documents or in the database.

**Of the items predicted findable and exercised, the sweep found 25 of 65, or 38%.**

- **Rule used:** found means a finding names the item's mechanism as a defect at the item's site. A passing mention does not count.
- **How much the rule matters:** seven misses are close calls (M9, L3, L10, N4, AA3, SEC-22, EXC). Counting all seven gives 32 of 65, or 49%.
- **Where it did well:** of the nine FIX items predicted findable, it found seven. It missed AA4 and N4. Most other misses are items with no visible effect, which a reader told to trace a defect to an effect has little reason to report.
- This measures one run of one reader. It says nothing about how many defects remain.

To recount, from this directory:

```
awk -F' [|] ' '/^\| [A-Z]/ && NF==4 && $4 ~ /^(confirmed|falsified|not exercised)/ {sub(/^\| /,"",$1); f=($3 ~ /^NV-/)?"found":$3; n[$2" "f]++} END {for(k in n) print k, n[k]}' RECONCILE.md
```

<details><summary>All 94 items</summary>

| id | predicted | sweep | prediction |
|---|---|---|---|
| M2 | yes | NV-25 | confirmed |
| M5 | yes | NV-57 | confirmed |
| M7 | yes | NV-51 | confirmed |
| M8 | yes | NV-18 | confirmed |
| M9 | yes | missed | falsified |
| M10 | yes | NV-38 | confirmed |
| L1 | yes | missed | falsified |
| L3 | yes | missed | falsified |
| L6 | yes | missed | falsified |
| L8 | yes | NV-58 | confirmed |
| L10 | yes | missed | falsified |
| L12-sub | yes | NV-60 | confirmed |
| L12-url | yes | missed | falsified |
| L12-img | yes | NV-53 | confirmed |
| L12-json | yes | missed | falsified |
| L12-dc | yes | NV-21 | confirmed |
| SUM | no | not exercised | not exercised |
| H1 | yes | NV-52 | confirmed |
| CTY-13 | yes | NV-19 | confirmed |
| CTY-DC | yes | missed | falsified |
| G6 | yes | NV-19 | confirmed |
| G8 | yes | missed | falsified |
| G9-note | no | missed | confirmed |
| T3 | yes | missed | falsified |
| M3-scope | yes | missed | falsified |
| N4 | yes | missed | falsified |
| R1 | yes | NV-49 | confirmed |
| NAVY | no | NV-49 | falsified |
| SEC-PRED | no | not exercised | not exercised |
| SEC-6 | yes | NV-06 | confirmed |
| SEC-8 | yes | missed | falsified |
| SEC-11 | yes | NV-55 | confirmed |
| SEC-12 | yes | NV-53 | confirmed |
| SEC-13 | no | not exercised | not exercised |
| Z5 | yes | missed | falsified |
| Z7 | yes | NV-37 | confirmed |
| AA2 | yes | missed | falsified |
| AA3 | yes | missed | falsified |
| AA4 | yes | missed | falsified |
| NORM-3 | no | NV-16 | falsified |
| NORM-6 | no | not exercised | not exercised |
| NORM-7 | yes | missed | falsified |
| NORM-18 | yes | missed | falsified |
| NORM-19 | no | missed | confirmed |
| NORM-22 | yes | missed | falsified |
| NORM-28 | no | not exercised | not exercised |
| NORM-32 | yes | missed | falsified |
| NORM-33 | no | missed | confirmed |
| NORM-34 | yes | missed | falsified |
| NORM-35 | no | missed | confirmed |
| NORM-36 | no | missed | confirmed |
| NORM-40 | yes | NV-56 | confirmed |
| PF4 | yes | NV-51 | confirmed |
| PF5 | yes | missed | falsified |
| PF6 | no | missed | confirmed |
| SEC-17r | no | missed | confirmed |
| SEC-18 | yes | missed | falsified |
| SEC-22 | yes | missed | falsified |
| SEC-23 | yes | missed | falsified |
| TIT-W | no | missed | confirmed |
| FLY-HC | yes | missed | falsified |
| CI-PR | yes | missed | falsified |
| LOCK-REV | no | not exercised | not exercised |
| SL-3 | no | missed | confirmed |
| SL-5 | no | missed | confirmed |
| SL-6 | no | NV-61 | falsified |
| VENV | yes | missed | falsified |
| CHK | no | NV-44 | falsified |
| ACS-YR | no | missed | confirmed |
| DEC-2000 | yes | missed | falsified |
| CT | no | missed | confirmed |
| FEAT | yes | missed | falsified |
| EXC | yes | missed | falsified |
| BACKFILL-T | no | missed | confirmed |
| PAGES | yes | missed | falsified |
| CONTRACT | no | missed | confirmed |
| PET | yes | missed | falsified |
| FV-1 | yes | NV-04 | confirmed |
| FV-2 | no | missed | confirmed |
| FV-3 | yes | NV-19 | confirmed |
| FV-4 | yes | missed | falsified |
| FV-5 | yes | missed | falsified |
| FV-6 | no | missed | confirmed |
| FV-8 | yes | missed | falsified |
| O-429 | yes | missed | falsified |
| O-SODA | no | missed | confirmed |
| O-GRP | yes | missed | falsified |
| O-HEAD | yes | NV-15 | confirmed |
| O-IDX | no | not exercised | not exercised |
| SKIP | yes | NV-52 | confirmed |
| NEW-1 | yes | NV-47 | confirmed |
| NEW-2 | no | missed | confirmed |
| NEW-3 | yes | NV-19 | confirmed |
| NEW-4 | yes | missed | falsified |

</details>

**Every falsified row, and why.** The reasons for misses are this session's reading of `SWEEP.md`, not something the sweep states.

| id | why |
|---|---|
| M9 | NV-25 mentions the shared rate limit on `/stac`, not the missing authentication. |
| L1 | Not mentioned. The task time limit hides any effect. |
| L3 | NV-04 names the odd anchor, as FV-1. The escaper is not mentioned. |
| L6 | NV-19 covers county caps only. A capped topo answer is recorded as `indeterminate`, so it reads as handled. |
| L10 | NV-50 notes that stored errors are served, as a route for secrets, not as a defect. |
| L12-url | Fails loudly at boot. No wrong result to trace. |
| L12-json | A column type with no effect. |
| CTY-DC | An unused column with no effect. |
| G8 | NV-15 and NV-16 read the same code. The missing sort is not mentioned. |
| T3 | Same as L6. |
| M3-scope | A cost on a rare path. NV-46 reads the census status, not the scope. |
| N4 | NV-58 found the browser half, and NV-47 the crash beside it. The API returning `[]` is not named. |
| NAVY | **Found, against the prediction.** Only the symptom is in the image. The cause is readable code (NV-49). |
| SEC-8 | NV-06 lists unlimited routes. These have a per-visitor limit, so they were left out. |
| Z5 | A missing optimisation, not a wrong result. |
| AA2 | NV-01 objects to the same gate for lacking a state, not for reading a mailing city. |
| AA3 | NV-17 and NV-19 show its effect in two cases, not the short pattern itself. |
| AA4 | NV-23 reads the same fallback for its error message. A bare place name is not mentioned. |
| NORM-3 | **Found, against the prediction.** NV-16 reads the rule straight from the reconcile function. |
| NORM-7 | A comment says the field is left unset on purpose. |
| NORM-18 | The docstring states it as a decision. |
| NORM-22 | Signing is discussed in NV-15 and NV-47. The 2 s budget is not. |
| NORM-32 | Local development only. |
| NORM-34 | Duplicate code with no effect. |
| PF5 | A missing feature. Nothing needs it yet. |
| SEC-18 | The config comment explains it. Not raised. |
| SEC-22 | NV-39 reports the same ports, but for the production override. |
| SEC-23 | NV-53 checked the install scripts and called them clean. |
| FLY-HC | An absence. The Fly files were read and this was not raised. |
| CI-PR | An absence. The workflow was read and this was not raised. |
| SL-6 | **Found, against the prediction.** NV-61 knew that setting an unchanged value sends no `UPDATE`. |
| VENV | Local development only. |
| CHK | **Found, against the prediction.** NV-44 says a migration that drops a constraint would pass. |
| DEC-2000 | NV-22 uses the same map. A long comment there explains the missing year. |
| FEAT | NV-31 finds the same pattern at four other sites. `FeaturedCards.tsx` is not one of them. |
| EXC | NV-61 cites four of the eight sites, for hiding the time limit rather than for being broad. |
| PAGES | NV-35 reads the same job and objects to something else. |
| PET | Two unused type members with no effect. |
| FV-4 | Same as T3. |
| FV-5 | NV-56 reads the same script for its exit code. |
| FV-8 | Same as DEC-2000. |
| O-429 | A missing log line. Not raised. |
| O-GRP | A command-line trap. Not raised. |
| NEW-4 | NV-46 covers the bookkeeping next to it, not the dropped row. |

The collapsed table is also the reverse view: it covers all 94 items the backlog review confirmed.

## Verified findings

Every check ran on the local database (51 parcels, read-only) or in a scratch copy. Local counts are a sample, not production. Line numbers are at HEAD unless marked.

`e6f86fa` touches two application files. In `services/imagery.py` it changes one function (two hunks, 6 lines), and in `db.py` only the Redis clients and a named constant. The cited code in every finding below is the same at both commits, except NV-61 part 2, which `e6f86fa` fixes.

### Regression candidates and the conflict

**NV-33, against M11. CONFIRMED, FIX S.** M11's fix (`256ed32`, 2026-08-03) lists `failed` and `skipped` sources after a run. The `partial` task status arrived later (`48b7fd8`, 2026-08-27), and `ParcelInfo.tsx:140-142` never learned it. So M11 did not regress. It was outgrown. A failed permit lookup beside a working sales lookup shows a green dot and no notice, although the backend writes a message.
- The green dot was a recorded choice (`2026-08-property-outcomes/REPORT.md:268-270`). Dropping the message was not.
- Local occurrence: none, no task is `partial`.

**NV-50, against SEC-4 and SEC-7. CONFIRMED, ACCEPT.** Not a regression. `key=`, `sig=` and `user:password@` are still masked. Running `redact()` confirmed four shapes that get through: a password with no username, a password containing `/`, a signature nested inside an encoded URL, and a Python dict.
- Accept because no code path was found that logs any of them. The sweep's trace does not happen: the app never raises an error from a Titiler status, and the HTTP library's own request log is switched off (`logging_config.py:85`). The nested signature would be a short-lived read token for public imagery.

**NV-62 part 1, against L6. UNVERIFIABLE-LOCALLY.** Not a regression for the case L6 fixed. A product with no `sourceId` key is still skipped. But if the key is present and null, `extract_source_id` returns the text `"None"`, which passes the guard. Whether USGS ever sends null is an upstream fact. None of the 153 local topo scenes has that id. The production check is listed below. The one-line fix can ride with NV-05.
**Resolved:** `3800376`, 2026-12-26. Committed on branch `batch-5-6-imagery`, not merged, not pushed, not deployed. *Later (2026-12-26): the production check was run at 08:25Z and reads 0, so a null `sourceId` has not been stored there.*

*Later (2026-12-26, evening): deployed 2026-12-26 as `0718df2` (API built 09:30:30Z). After the requeue production still holds no scene with the id `None`.*

**NV-48, against N5. CONFIRMED, ACCEPT. The ledger and the backlog review are right.** N5 closed five paths and they are closed. The sweep names two others:
- `/stac` signs the item's band addresses without the host check (`imagery.py:820-829`). True. The item comes from an allowlisted host, so this needs Planetary Computer itself to be compromised.
- `list_imagery` signs whatever is stored. True, but it fetches nothing. The address goes to the browser, and the tile proxy checks it again.

### New findings rated HIGH

**NV-01. County chosen by name alone. CONFIRMED, FIX S.** `get_adapter_for_county("Adams")` returns the Colorado adapter whatever the state, and its city check passes "GETTYSBURG" and "QUINCY". The page then says the county is supported and has no records.
- Tried to refute: `state_fips` is stored but never read here, and no test covers another state.
- Local occurrence: none. The one Adams parcel is in Colorado.

**Resolved:** `bfaaed2`, 2026-12-25. Committed, not pushed. All four callers pass the state. Report: `../2026-12-county-answers/REPORT.md`.

**NV-02. The address matcher accepts another street. CONFIRMED with a correction, FIX S for half of it.** Two separate behaviours:
1. **One different word in a longer name passes.** `100 MARTIN LUTHER KING BLVD` matches `100 MARTIN LUTHER QUEEN BLVD`, and `100 E MAIN ST N` matches `100 E OAK ST N`. Fix this: every street-name word must match. The same rule covers FV-2's Parkway case if the suffix is left out of the comparison.
2. **A missing direction passes. The sweep would reject it, and that is wrong.** The Census drops directions that Denver's records keep. 98 correct local permits match only because of this rule (39 at `1600 N BROADWAY`, 52 at `1437 N BANNOCK`). It let in one wrong row, `1600 S BROADWAY`. The docstring records it as deliberate. Better rule, not yet tested: when one response holds both directions of a street, keep one.

**Resolved:** word half `e477f25`, direction half `9cf0b0a`, 2026-12-25. Committed, not pushed. *Later (2026-12-25): item 2's "that is wrong" was replaced by the owner's decision of 2026-12-24, never keep both directions of one street. The rule that picks is per county: Denver's records write the N and E that the Census leaves off. It keeps the 98 permits named here and drops `1600 S BROADWAY`. It also drops a second wrong local row this entry did not count, `1500 S PEARL ST 100` on `1500 PEARL ST`.*

**NV-03. A neighbour within 50 m is returned as your address. CONFIRMED, FIX S.** `find_nearby_parcel` returns the nearest parcel with no address comparison. A point 22 m from 1437 Bannock returned 1437 Bannock. The page then shows the neighbour's address, sales and permits.
- Tried to refute: 50 m comes from the original design, which says only "dedupe by proximity" (`prompts/ORIGINAL_PROMPT.md:106`). No record considers address-keyed data.
- Watch for spelling variants. A strict comparison would recreate NORM-6's duplicates, so compare house numbers first.

**Resolved:** `e260b7f`, 2026-12-25. Deployed 2026-12-26T04:30Z as `1c65be3`. *Later (2026-12-25): the rule is the owner's, of 2026-12-24: the house numbers match, and where either side has none, only an equal normalized address is the same. The street is not compared. Tested on real PostGIS in `test_parcels_postgres.py`. Report: `../2026-12-search-right-place/REPORT.md`.*

**NV-05. Topo sheets that do not contain the address. CONFIRMED, FIX M. The worst new finding.** `select_topo_items` (`usgs_topo.py:132-163`) ranks by extent and date. Nothing checks that the sheet contains the point.

| Local served cards | Cards | Not containing the parcel |
|---|---|---|
| `usgs_topo` | 324 | **79, on 22 parcels** |
| `landsat` | 2193 | 0 |
| `naip` | 368 | 0 |
| `sentinel2` | 611 | 0 |

- 69 of the 79 miss by more than 200 m, and the worst by 1,610 m, so map-datum shifts do not explain them.
- Featured parcels: Hudson Yards 7 of 9, 2901 Blake 3 of 7, Navy Yard 1 of 7, 8340 Northfield 1 of 7.
- Why nobody saw it: `2026-08-geometry-audit/FINDINGS.md:20` excluded topo as "not assessable", but `bbox` is filled on all 324.
- The sweep's fix is only half. Filtering stops new wrong cards, but reconcile never deletes a period the run did not select. The topo path must also pass the rejected sheets as `suppressed`, as NAIP does. Then requeue topo.
- Some decades will lose their card. That is correct, and the prediction should say so.

**Resolved:** `190fb6e` (the selection) and `4bca9d1` (the stored cards), 2026-12-26, with `1af8622`. Committed on branch `batch-5-6-imagery`, not merged, not pushed, not deployed. The requeue that applies it is the owner's and has not run. *Later (2026-12-26): replayed locally against that day's TNM answers, 68 of the 79 are replaced by a containing sheet of the same decade and 7 are removed. 4 stay, on the three parcels whose answer is cut at TNM's 100-product cap: a cut answer removes nothing (`1af8622`), because Hudson Yards' 1880s has a containing sheet past the cut. Ten local decades have no containing sheet. Production, read 2026-12-26T08:25Z before the fix: 203 of 1,090 cards, on 67 of 175 parcels. No prediction was written, by the owner's instruction. Report: `../2026-12-topo-and-aerial/REPORT.md`.*

*Later (2026-12-26, evening): deployed 2026-12-26 as `0718df2` (API built 09:30:30Z). The topo requeue ran that evening for all 175 parcels: production went from 203 wrong cards on 67 parcels to 5 on 3 parcels, with 153 replaced and 45 removed. The 5 are on the parcels whose answer is cut at the cap; paging is batch 7. `../2026-12-topo-and-aerial/WRITES.md`.*

### New findings rated MEDIUM: fixes

**NV-07. Cached tiles outlive the scene they came from.** A replaced scene keeps its id. The server keeps the old file address for up to 300 s and the old Landsat item for up to an hour. Browsers keep old tiles for 24 hours, marked `immutable`. So the new date appears over the old picture. Nothing clears these caches. **Land it before NV-05 and R1**, whose requeues replace many scenes at once.

**Resolved:** `efb7d96` (API) and `6da6ebd` (page), 2026-12-26. Committed on branch `batch-4-tiles`, not merged, not pushed, not deployed. The scene's key is in the tile address, in both cache keys, and in the URL that keys Titiler's item cache, a third cache this paragraph does not name. Thumbnails do not have the fault. Report: `../2026-12-tiles-match-scene/REPORT.md`. *Later (2026-12-26): merged and deployed as `3a2ba2c`, API built 07:45:41Z; seen working in production by the owner, 07:50Z to 07:53Z (STATUS.md, "Tiles match their scene").*

**NV-08. A small backfill hides a finished page. Confirmed with a correction.** Opening a link is mostly safe, because data loads before the trigger answers. Searching for the address is not: `POST /geocode` returns the backfill's id. In a page test, a failed Landsat-only backfill on a healthy parcel gave "Timeline failed" and never requested demographics or events. Fix: return the full run's id.

**Resolved:** `b8b149d` and `b09e8d0`, 2026-12-26. Committed on branch `batch-7a-run-truth`, not merged, not pushed, not deployed. The search and the trigger answer with the parcel's newest finished full run whenever it has one. *The second commit covers two cases this entry does not name: a full-scope backfill, and a full run already in flight over a finished one.* *Later (2026-12-26): deployed as `faf6851`.*

**NV-09. Everything failed, recorded as `partial`.** `aggregate_request_status` on five failed sources and one skipped returns `partial`. Only `failed` gets a fresh run straight away. A `partial` one is reused, and the gaps wait for the six-hour backfill. Y1 settled that "skipped is not a failure" and did not consider this case. No test covers it. Local occurrence: none.

**Resolved:** `772ca60`, 2026-12-26. Committed on branch `batch-7a-run-truth`, not merged, not pushed, not deployed. Skipped tasks are left out of the count. *Later (2026-12-26): deployed as `faf6851`.*

**NV-10. Missing pictures with no notice.** Rows that cannot be signed are dropped and the response is still 200. O1 chose to omit them, and no record considers telling the client. If all rows drop, the page says the place has no imagery. That breaks the project's own rule that "failed" and "zero" differ. Fix: return 503 when nothing could be signed, and a flag when some could not.

**Resolved:** `df43265`, 2026-12-26. Committed on branch `batch-7a-run-truth`, not merged, not pushed, not deployed. 503 when rows exist and none is left to list; otherwise 200 with `withheld`. *Landsat and topo rows need no signature at list time, so a dead signer still lists them. The page reads neither the status nor the count yet: batch 8.* *Later (2026-12-26): deployed as `faf6851`.*

**NV-11. A failed source that is never retried.** If saving fails, the rollback also discards the per-year ledger rows. The retry logic reads only those rows for imagery, so nothing asks again. The code accepts that loss on purpose because "the next run redoes it" (`timeline.py:742-749`), but nothing schedules a next run. Y2 fixed the same symptom on the search path only. Local occurrence since the ledger began (2026-08-28): none.

**Resolved:** `0eba405`, 2026-12-26. Committed on branch `batch-7a-run-truth`, not merged, not pushed, not deployed. The trigger reads the failed task row. *The ledger still holds no row for a failed save (STATUS.md RT-4).* *Later (2026-12-26): deployed as `faf6851`.*

**NV-12. One topo failure, then a re-run every six hours.** A failed search writes the whole-source key `*`. A success writes only decades, so `*` stays failed, and `failed` has no retry limit. Each visit after the cooldown starts another run. Local occurrence: 0 failed `*` rows.

**Resolved:** `f293473` (a success records `*` as `ok`) and `9f99126` (three failed runs in a row is the limit), 2026-12-26. Committed on branch `batch-7a-run-truth`, not merged, not pushed, not deployed. *"Local occurrence: 0" no longer describes production: 14 parcels on this date. The fix rewrites no stored row; each is replaced by the parcel's next topo run on the new worker.* *Later (2026-12-26): deployed as `faf6851`. The owner's requeue of the 14 ran 22:05Z to 22:10Z: 14 complete, 0 failed, and no `*` row is `failed`.*

**NV-13. Stranded work blocks new searches.** The janitor runs only when the worker boots (`celery_app.py:116`), and the limit of 30 counts stranded rows of any age. Thirty of them would refuse every new address. PB-1 below creates them.
- **This also corrects the backlog review's accept for SL-5.** It says the janitor makes a lost message visible "after 45 minutes". It does so only at the next worker boot, or when someone revisits that parcel.

**Resolved (the cap):** `6aebcde`, 2026-12-24 — committed, **not deployed**. The janitor is unchanged: STATUS.md DS-1 and DS-2.

**NV-17. Search words break on some streets. Confirmed with a correction.** Real output: `500 E ST SW` becomes `500, ST`. `10 WEST ST` becomes `10, ST`. `1200 COURT PL` becomes `1200, CT`. `100 AVENUE OF THE AMERICAS` becomes `100, AVE`. The sweep's "Park Ave" example is wrong: `245 PARK AVE` gives `PARK`. Washington's lettered streets are the common case.

**Resolved:** `84e6eef`, 2026-12-25. Committed, not pushed. The four examples now give `E`, `WEST`, `COURT` and `AVENUE`; `245 PARK AVE` still gives `PARK`.

**NV-20. Price change across different homes.** The summary compares the first and last sale whatever the unit. The featured Navy Yard address shows **"-39% since first recorded sale"** over 16 sales of 16 different lots. The chart line joins them too.

**Resolved:** `f5df0ee`, 2026-12-25. Committed, not pushed. A change is stated only between two sales of one unit, and the chart joins only one unit's sales.

**NV-21 part (a). Permit fee shown as "Valuation".** The DC adapter stores `FEES_PAID` as the permit's value. 162 of 162 local DC permits carry one, up to $78,338. `SUPPORTED_COUNTIES.md:85` documents the mapping, but no record justifies it. Stored rows need a one-line `UPDATE`.

**Resolved:** `60fdbcd`, 2026-12-25, in the adapter and on the page. Committed, not pushed. *Stored rows still carry the fee until the owner's `UPDATE` runs. Production held 77 such rows on 2026-12-25.*

*Later (2026-12-26): deployed as `e6ebe59`. The `UPDATE` ran at 04:01:00Z under the owner's one-time authorization: 72 rows expected, 72 changed, 0 left.*

**NV-22. A county renumbering described as a boundary change.** The sweep could not settle this without upstream calls. The repo already has the answer: `census.py:160-170` and the Racebrook report record that Connecticut's `09009157100` became `09170157100`, the same tract. Given that series, the code says "before the 2023 tract boundary change" and leaves 2023 out. No local parcel is in Connecticut.

**Resolved:** `299d5e5`, 2026-12-26, for the sentences. Committed on branch `batch-7a-run-truth`, not merged, not pushed, not deployed. *The charts still compare whole FIPS codes (`chart-constants.ts:36`): STATUS.md RT-5, batch 8.* *Later (2026-12-26): deployed as `faf6851`.*

**NV-23. An outage described as a typo.**
- (a) When the Census geocoder is down and the coordinates were not served by autocomplete, the user gets "check the spelling" instead of the outage message. The example chips always take this path.
- (b) Picking a suggestion sends the typed text when it starts with a number. The Census does resolve incomplete addresses to another place: the local database has `1600 Pennsylvania Ave, Washington DC` stored as `1600 PENNSYLVANIA AVE SE`.

**Resolved:** `1c65be3`, 2026-12-25, for the landing page. API deployed 2026-12-26T04:30Z; the browser half was not checked. *Later (2026-12-25): (b) is still open in `SearchInput.tsx:55`, the explore page's box, which was outside the batch's scope (STATUS.md SP-1). Production holds six parcels that look like (b)'s wrong place (SP-3).* *Later (2026-12-25), by the owner: SP-1 is batch 8.*

**NV-26 to NV-29. Four page-state faults, all reproduced** in a scratch copy of the frontend:

| id | What the test did | What happened |
|---|---|---|
| NV-26 | Clicked a thumbnail during a run | The run id was lost, demographics and events were fetched early, and nothing refetches them when the run ends |
| NV-27 | Entered compare on parcel A, opened parcel B | B's compare view opened holding A's snapshot |
| NV-28 | Opened the page with a failed run in history | "Refresh the page to try again" showed, and 0 new runs were requested |
| NV-29 | Opened a parcel already in the cache | Nothing was selected and the run was requested twice. A fresh load selects one and requests once |

Fix NV-27 and NV-29 together, because both are in the same effect.

**NV-31. Failure shown as "nothing here". Confirmed with a correction.** The page does show a banner for a failed imagery load or a refused run. But the false text still appears: after a refused run, "No historical imagery found". The panel says "No census or property records found" before it has asked. Every parcel error, including a server fault, is titled "Parcel not found".

**NV-34. A phone chart with a missing scale.** On phones the right-hand axis is hidden (`IncomeValueChart.tsx:77-78`) but the home-value line still uses it. The line is read against the income scale.

**NV-36. A settings-only push does not deploy. Seen in production.** The sweep had only GitHub's documentation. Run `24850635284` (`c6213d5`, 2026-04-23) changed only `fly.toml`: the run was green, `test` was skipped, and `deploy-api` was skipped. The filters have the same gap today (`deploy.yml:115-128`). The December sleep settings did deploy, because the same push also carried backend code (STATUS.md:1463).

**NV-41. A mistyped id requeues other parcels. Confirmed with a correction.** A dry run with one unknown id selected 4 other parcels. It selects every parcel with something to retry, not the whole fleet. The batches below use this script, so fix it first.

**Resolved:** `e67e6fd`, 2026-12-25. Committed, not pushed. An unknown id selects nothing and says so.

### New findings rated MEDIUM: not fixes

| id | Verdict in one line | Call, and what would change it |
|---|---|---|
| NV-14 | Fetches 4,107 ledger rows to keep 77. Median 51 ms locally. The docstring's reason for not filtering is wrong | DEFER. Add the filter when NV-12 edits that code |
| NV-15 | A throttled check (429) is recorded as a broken file, after 20 tries. It is not permanent: `failed` is retried | DEFER until the production ledger holds `validation_failed` rows. Local count is 0 |
| NV-16 | True. **Do not use the sweep's fix yet:** with NV-15 unfixed, one throttled run would delete good cards | DEFER until a served card's ledger says `validation_failed`. Fix NV-15 first |
| NV-24 | 62 s of server tries against a 30 s browser limit | ACCEPT. It fails visibly and a second try finds the parcel |
| NV-30 | Part (a) needs a stranded run. Part (b) recovers by itself | DEFER. NV-13 removes the main cause |
| NV-32 | Reproduced: the arrow key is blocked in the search box | DEFER. Include it when NV-28 and NV-31 edit `Timeline.tsx` |
| NV-38 (b) | Reproduced offline: without `0019`'s file, startup stops with "Can't locate revision" | ACCEPT. To roll back past a migration, revert the code and keep the migration file |
| NV-39 | Reproduced: Compose rejects the file. With the volume declared, all the ports are published | ACCEPT. `make prod` fails at once and production is on Fly. Deleting it is better than repairing it |
| NV-40 | True. If run, it would overwrite good rows with values for the wrong tract | DEFER to the census ingest (H1). Do not run it before then |
| NV-42 | True, and its docstring accepts re-running. It also takes visitors' queue slots, because it omits `origin="heal"` (`:166`) | ACCEPT. Use `requeue_parcels.py` |
| NV-43 | True: exit 0 when the queue is down, and a failed Landsat run counts as done | DEFER to the next Landsat revalidation |
| NV-44 | True. The table-constraint part is CHK | DEFER. NV-03's fix needs one real PostGIS test, so start there |

**NV-35. NOT-A-DEFECT.** The harm it describes, type drift reaching users, is already covered or already accepted. `npm run build` is `tsc && vite build` (`package.json:11`), STATUS.md:2876-2880 names that as the gate, and a failed Pages build leaves the old site up (STATUS.md:1354-1357). What the contract test leaves out is the accepted CONTRACT item. One loose end: the Pages build command is not in the repo.

### Found by this session: REC-1

**Old wrong property rows are still served. CONFIRMED locally, data fix.** The address matcher was fixed on 2026-08-03 (`add8102`, H5). Stored rows were never re-checked. Saving skips existing rows and nothing deletes them.

- **116 of 673** local rows are rejected by today's matcher: 77 DC permits, 36 NYC permits, 2 DC sales, 1 Denver permit.
- The featured Navy Yard address, `1300 4TH ST SE`, holds 33 permits for `1300 44TH ST NE` and 21 for `1300 4TH ST NE`.
- H5's row does not mention existing rows. The production count is unknown. A check is listed below.

**Tool built:** `764e349`, 2026-12-25, `scripts/recheck_property_events.py`. Committed, not pushed. *Not resolved: the rows are still stored, and the delete is the owner's.* *Later (2026-12-25): with the final matcher the local count is 118 of 673, not 116. Three rows joined and one left; the report lists them. Production, read the same day: 6 of 429.*

**Resolved in production:** 2026-12-26T03:46:54Z, on worker image `e6ebe59`. Six rows expected, six deleted, under the owner's one-time authorization. Afterwards 0 of 423 stored rows fail the matcher, and 0 of 542 after the requeue. Record: `../2026-12-county-answers/WRITES.md`.

## Post-base: `e6f86fa`

*Neither report saw this commit. Nothing here is mapped or scored.*

I read the whole diff. Both changes do what they claim.

**STATUS.md was updated for it.** SL-6 names the commit and the deploy, SL-7 notes the Redis half, and SL-8 is new. No row is missing. The rows do not name the tests, so here they are. Each fix was removed in a scratch copy and the two test files were run (57 tests, all passing before):

| Fix removed | Test that fails |
|---|---|
| `request.updated_at = func.now()` | `test_redelivered_run_is_not_mistaken_for_the_attempt_that_died` |
| Replacing an idle Redis client | `test_idle_async_redis_skips_dead_connections_without_waiting`, `test_idle_sync_redis_is_replaced` |

**PB-1 (post-base). The fix covers two Redis clients, and there is a third.** CONFIRMED by simulation, FIX S. `db.py` protects the cache and rate-limit clients. The API also holds a connection for sending jobs to the worker, through Celery. It has no timeout: `broker_transport_options` is not set, and the library's default is none.

- **Simulated:** the first job sent in 0.2 s. After the connection went silent, as it does after a suspend, the second had **not finished after 60 s**. With a 2 s timeout set, it finished in 2.06 s.
- **What a visitor would see:** the API wakes, the search passes the rate limiter, then hangs until the browser gives up at 30 s. The request stays `queued` for as long as the dead connection takes to fail, and it counts against the limit (NV-13).
- **When it applies:** the API has sent at least one job since it started, has slept, and then gets a new address or a backfill.
- **Not seen in production.** The cold-load tests read existing parcels, so they never send a job.
- The gap is older than `e6f86fa`. It began when suspend was turned on (`bfef9df`).
- **Before building:** the same setting reaches the worker's own waiting read. Confirm an idle local worker stays connected for 10 minutes.

**Resolved:** `d883ed5`, 2026-12-24 — committed, **not deployed**. The timeout is set on the publisher's connection only, so it does not reach the worker. `../2026-12-dispatch-after-sleep/REPORT.md`.

Three other points were considered and are not findings: idleness counts from the last time a client was handed out, replaced clients are left for the garbage collector, and a short lock is taken on the event loop.

## The merged fix queue

40 items: 12 from the backlog review, 26 from the sweep, 2 from this session (PB-1, REC-1). Five more sweep findings repeat backlog items (NV-04, NV-19, NV-37, NV-49, NV-60) and are listed under the backlog id.

**Reasons:** (a) a wrong answer, or a failure recorded as success. (b) reachable security or cost exposure. (c) blocks queued work.
**Sizes:** S is under an hour with tests. M is about half a day. L is more.

| # | Batch | Items | Size | Reason | Lands |
|---|---|---|---|---|---|
| 1 | Searching after a sleep | PB-1, NV-13 | S | (a) | **Alone** |
| 2 | County property answers | NV-01, NV-02 (word half), NV-17, FV-1, FV-2, FV-3, G6, NV-20, NV-21 (a), NV-41, then REC-1 | L | (a) | Together |
| 3 | Search finds the right place | NV-03, AA4, NV-23, N4, L8 | M | (a), (c) for AA4 | Together |
| 4 | Tiles match their scene | NV-07 | S | (a), (c) for 5 and 6 | Before 5 and 6 |
| 5 | Topo sheets | NV-05 | M | (a), 24% of local topo cards | **Alone** |
| 6 | Aerial mosaic gaps | R1, NAVY | M | (a), 15% of local aerial cards | **Alone** |
| 7 | Runs report the truth | NV-08, NV-09, NV-10, NV-11, NV-12 | M | (a), (b) for NV-12 | Together |
| 8 | Explore page states | NV-26, NV-27, NV-28, NV-29, NV-31, NV-33, NV-34 | M | (a) | Together, after 7 |
| 9 | False wording | L12-sub, NV-22, FV-6 | S | (a) | With any batch |
| 10 | Deploys that do not happen | Z7, NV-36 | M | (a), both seen in production | **Alone** |
| 11 | Limit on tiles and lists | NV-06 | S | (b) | With any batch, if Ryan agrees |

*Later (2026-12-25): on 2026-12-24 the owner changed this order and dropped batch 11. The order in force is in STATUS.md, the "Queue order" row of its "Naive sweep reconcile" section. Do not work from the table above.*

**Order inside rank.** Batches 1 to 10 are wrong answers or hidden failures, ranked by how many visitors they reach. Batch 11 is the only pure exposure. AA4 and NV-07 are also blockers and sit with the work they unblock.

### Files, traps and what must come first

1. **Searching after a sleep.** `celery_app.py`, `admission.py`. *Check first:* an idle local worker with the timeout set, for 10 minutes. Alone, because it changes how the worker connects.
2. **County property answers.** `county_adapters.py`, `address_normalizer.py`, `property_events.py`, `events.py`, `timeline.py`, `requeue_parcels.py`. One commit per concern.
   - Carry both backlog corrections. FV-3 must filter out zero prices, and its cap must exceed 245 (the layer allows 2000). FV-1's wider pattern returned up to 596 rows, so NYC's cap of 200 must rise.
   - FV-1's test address must be `350 W 42ND ST`, not `450 W 33RD ST`.
   - `get_adapter_for_county` has four callers, and all must pass the state.
   - After deploy: a full-scope requeue of affected parcels. REC-1 comes last, because the final matcher decides which rows are wrong. The deletes and the DC `UPDATE` are Ryan's.
   - *Investigate first:* the missing-direction half of NV-02, and REC-1's production count.
3. **Search finds the right place.** `parcels.py`, `geocode.py`, `SearchBar.tsx`, `api/geocode.ts`, `useAddressAutocomplete.ts`. *Decide first:* what counts as the same address for NV-03. NV-03 needs one real PostGIS test, because every current test replaces the query.
4. **Tiles match their scene.** `imagery.py` (API), `applyImageryLayer.ts`. Put the scene id in the tile address and in both cache keys.
5. **Topo sheets.** `usgs_topo.py`, `timeline.py`. Needs a written prediction, then a topo requeue. *Investigate first:* how many decades have no containing sheet at all. That needs one USGS read. The null-id line (NV-62) can ride along.
6. **Aerial mosaic gaps.** As the backlog review says, with its own prediction and NAIP requeue. Do not run it together with batch 5's requeue, or neither can be scored.
7. **Runs report the truth.** `services/imagery.py`, `ledger.py`, `timeline.py`, both API routes. Add NV-14's filter while in `ledger.py`.
8. **Explore page states.** `ExplorePage.tsx`, `Timeline.tsx`, `ParcelInfo.tsx`, `DemographicsPanel.tsx`, `IncomeValueChart.tsx`, `queries.ts`. NV-32 rides along. It comes after batch 7 because NV-08 and NV-10 change what the page receives.
9. **False wording.** `demographics.py`, `seed_featured.py`, `README.md`, one production `UPDATE`. Delete the old `.sql` script here (NORM-40).
10. **Deploys that do not happen.** `deploy.yml`, `test_workflow_pins.py`. The sweep adds one fact to Z7: the requeue scripts' `--require-sha` check also asks only the API, so it passes while the worker is stale.
11. **Limit on tiles and lists.** `imagery.py` (API). This reverses a recorded accept (SEC-6), so it is Ryan's decision. Use the fail-open limiter, with a limit well above one busy map session.

*Later (2026-12-26), from batch 4, by the owner. Batches 5 and 6: batch 4 is deployed (`3a2ba2c`), so they no longer wait on it; after their requeue the featured previews are rendered again (STATUS.md TM-5); and if their steps use `remove_uncovered_snapshots.py`, its delete on stale evidence is theirs (TM-6). Batch 7 takes TM-7, the `?cog=N` shift after a dropped mosaic tile. Batch 8 takes TM-1, TM-2 and TM-4.*

## STATUS.md rows, ready to apply

Not applied. Line numbers are at `0febb28`.

*Later (2026-12-24): applied in `2de4058`. Do not apply again. What was placed by judgment is listed in `../2026-12-dispatch-after-sleep/REPORT.md`.*

### A. New section

Place it before `## Accepted, with reasons` (line 1560).

```markdown
## Naive sweep reconcile (2026-12-12)

Sweep: `../2026-12-naive-sweep/SWEEP.md` (frozen, `0febb28`). Verdicts and
evidence: `../2026-12-reconcile/RECONCILE.md`. Local counts are from a
51-parcel development database, not production. Ids are the sweep's. PB-1 and
REC-1 were found while reconciling.

| # | Status | Where it stands |
|---|---|---|
| PB-1 | **Open. FIX, batch 1.** | **The first job after a suspend can hang.** Celery's publisher in the API has no socket timeout (`celery_app.py`), so a connection that died during sleep blocks `.delay()`. Simulated: 0.2 s live, over 60 s dead, 2.06 s with a 2 s timeout. SL-7 and `e6f86fa` cover the other two Redis clients only. Not yet seen in production. |
| REC-1 | **Open. Data fix, batch 2.** | **Wrong property rows from before H5 are still served.** `add8102` fixed the matcher, but saving is `DO NOTHING` and nothing deletes. 116 of 673 local rows fail today's matcher, 59 of them on the featured Navy Yard address. Production count unknown. |
| NV-01 | **Open. FIX, batch 2.** | **A county is matched by name without its state.** Any "Adams" county gets Colorado's data source (`county_adapters.py:972-984`). No local occurrence. |
| NV-02 | **Open. FIX for one half, batch 2.** | **The address matcher accepts a different street when one word of a longer name differs.** The other half, a missing direction, is deliberate and must stay: 98 correct local Denver permits depend on it, against 1 wrong row. |
| NV-03 | **Open. FIX, batch 3.** | **Any parcel within 50 m is returned for a new address**, with its address, sales and permits (`parcels.py:66-135`). |
| NV-05 | **Open. FIX, batch 5, alone.** | **A topo sheet can be served that does not contain the address.** 79 of 324 local cards, on 22 of 51 parcels. `select_topo_items` never checks. The geometry audit excluded topo. The fix must filter and also pass the rejected sheets as `suppressed`, then requeue. |
| NV-07 | **Open. FIX, batch 4.** | **Caches outlive a replaced scene.** The served id is stable, so tiles stay wrong for up to 24 h in browsers and 1 h in Redis. Must land before the NV-05 and R1 requeues. |
| NV-08 | **Open. FIX, batch 7.** | **Searching an address can return a small backfill's id as the page's run.** If that backfill fails, a healthy page says "Timeline failed" and never loads its records. |
| NV-09 | **Open. FIX, batch 7.** | **Five failed sources and one skipped read as `partial`.** `aggregate_request_status` counts skipped tasks in the total. Y1 did not consider this case. |
| NV-10 | **Open. FIX, batch 7.** | **The imagery list drops what it cannot sign and returns 200.** The omission is O1's decision. Telling nobody is not. |
| NV-11 | **Open. FIX, batch 7.** | **An imagery source that fails while saving is never retried.** The rollback also discards the ledger rows that retries depend on. Y2 covered the search path only. No local occurrence since the ledger began. |
| NV-12 | **Open. FIX, batch 7.** | **One failed topo search causes a topo run every cooldown, without end.** Success never overwrites the `*` row. No local occurrence. |
| NV-13 | **Open. FIX, batch 1.** | **Stranded requests count against the limit of 30 until a worker boots.** The janitor (O2) runs only then. |
| NV-14 | **Deferred.** Trigger: NV-12's edit. | **Each trigger reads the whole fleet's ledger and filters in Python.** 4,107 rows read to keep 77, 51 ms locally. The docstring's reason is wrong: the window is already split by parcel. |
| NV-15 | **Deferred.** Trigger: any `validation_failed` row in the production ledger. | **A throttled file check is recorded as a broken file, after up to 20 tries.** Retried later, so not permanent. |
| NV-17 | **Open. FIX, batch 2.** | **`extract_search_terms` loses the street name** for lettered streets and names that look like suffixes: `500 E ST SW` becomes `500, ST`. |
| NV-20 | **Open. FIX, batch 2.** | **Appreciation compares sales of different lots.** The local Navy Yard page shows -39% over 16 lots. |
| NV-21 | **Open. FIX, batch 2, plus a production `UPDATE`.** | **DC permit fees are shown as "Valuation"** (`county_adapters.py`, `EventDetail.tsx:86-92`). |
| NV-22 | **Open. FIX, batch 9.** | **Connecticut's 2022 county renumbering is described as a tract boundary change**, and 2023 is left out of every trend. |
| NV-23 | **Open. FIX, batch 3.** | **A geocoder outage can read as "check the spelling"**, and picking a suggestion sends the typed text instead. |
| NV-24 | **Accepted.** | The server may try the geocoder for 62 s while the browser stops at 30 s. It fails visibly, and a second try finds the parcel that was created. |
| NV-26 | **Open. FIX, batch 8.** | **Clicking a thumbnail during a run loads records early and never refreshes them.** |
| NV-27 | **Open. FIX, batch 8, with NV-29.** | **Compare mode carries parcel A's pictures onto parcel B.** |
| NV-28 | **Open. FIX, batch 8.** | **"Refresh the page to try again" never tries again**, because the failed run id survives a refresh. |
| NV-29 | **Open. FIX, batch 8, with NV-27.** | **A cached page opens with nothing selected and asks for the run twice.** |
| NV-30 | **Deferred.** Trigger: a stranded run reported after NV-13. | **The page polls a stranded run for as long as the tab is open.** |
| NV-31 | **Open. FIX, batch 8.** | **Failed or unsent requests are worded as "nothing found".** The banners are right, the text below them is not. |
| NV-32 | **Deferred.** Trigger: batch 8's edit of `Timeline.tsx`. | **Arrow keys are taken from the search box.** |
| NV-34 | **Open. FIX, batch 8.** | **On phones the home-value line has no scale of its own.** |
| NV-36 | **Open. FIX, batch 10, with Z7.** | **A push that changes only `fly.toml` or `fly.worker.toml` does not deploy, and CI is green.** Happened on 2026-04-23, run `24850635284`. |
| NV-39 | **Accepted.** | `docker-compose.prod.yml` is invalid, so `make prod` stops at once. Production is on Fly. If it is ever repaired, it would publish the database and Redis ports. Prefer deleting it. |
| NV-40 | **Deferred.** Trigger: the census ingest (H1). **Do not run the script before then.** | **`backfill_census_housing.py` would overwrite good rows with values for the wrong tract**, and it reports failures as healed. |
| NV-41 | **Open. FIX, batch 2, before any requeue.** | **`requeue_parcels.py --from-ledger` with only unknown ids selects every retryable parcel.** A local dry run selected 4. |
| NV-42 | **Accepted.** | `requeue_empty_property.py` selects the same empty parcels every time, as its docstring says, and takes visitors' queue slots. Use `requeue_parcels.py`. |
| NV-43 | **Deferred.** Trigger: the next Landsat revalidation. | **`revalidate_landsat.py` exits 0 when the queue is down, and counts a failed Landsat run as done.** |
| NV-44 | **Deferred.** Trigger: NV-03's fix, which needs a real PostGIS test. | **Foreign keys, locks and spatial queries are tested on a hand-written SQLite copy.** Includes CHK. |
```

### B. Changes to existing rows, from this report

| Row (line) | Text to append |
|---|---|
| H5 (104) | *Later (2026-12-12): rows stored before this fix were never re-checked. See REC-1.* |
| M11 (122) | *Later (2026-12-12): the `partial` task status (`48b7fd8`) came after this fix, and `ParcelInfo.tsx:140-142` does not list it. **Open again for `partial` only:** NV-33, FIX, batch 8.* |
| O2 (181) | *Later (2026-12-12): the janitor runs only at worker boot, so stranded rows count against admission until then. See NV-13.* |
| N5 (375) | Status to **Resolved (`52b0223`)**. *Later (2026-12-12): the five paths are closed. The `/stac` band addresses are a sixth, accepted: the item comes from an allowlisted host, so it takes a compromised Planetary Computer (NV-48).* |
| SEC-4 (452) | *Later (2026-12-12): four other secret shapes pass through `redact()`. Accepted: no code path logs them (NV-50).* |
| SEC-6 (454) | *Later (2026-12-12): "cache-backed" is true only of the visitor's browser. No server code caches tiles. **Reopened for Ryan's decision:** a fail-open limit on the tile proxy and the list (NV-06).* |
| NORM-3 (678) | *Later (2026-12-12): the retry helps only a temporary failure. A scene gone for good stays served. Deferred until a served card's ledger says `validation_failed` (NV-16).* |
| NORM-7 (682) | *Later (2026-12-12): topo sheets do have a `bbox`, and it shows wrong cards. See NV-05.* |
| Z7 (586) | *Later (2026-12-12): `--require-sha` in the requeue scripts also reads the API only, so it passes while the worker is stale (NV-37).* |
| L6 (134) | *Later (2026-12-12): a product whose `sourceId` is present but null would be stored as `"None"`. None locally. One line, with NV-05 (NV-62).* |
| SL-5 (1459) | *Later (2026-12-12): the janitor makes a lost message visible at the next worker boot, not after 45 minutes. See NV-13.* |
| Accepted, M10 (1657) | *Later (2026-12-12): to roll back past a migration, revert the code and keep the migration file. Without it the older image stops at boot (NV-38).* |

### C. Changes to existing rows, carried from the backlog review

The review listed these without exact text. SL-1, SL-2, SL-6 and SL-7 were on its list and are already up to date.

| Row (line) | Text to append, or change |
|---|---|
| M7-5 (118) | Status to **Resolved (`1f7e398`)**. *Later (2026-12-12): the names now match the database. No test guards them.* |
| SEC-1 (449) | Status to **Resolved (`52b0223`)**. *The token was seen set in production on 2026-11-02.* |
| SEC-20 (854) | Status to **Resolved (`c013408`, `5ac31a0`, `be2e297`)**. |
| SEC-21 (855) | Status to **Resolved (`fb9430a`)**, deployed. *The missing content policy is SEC-11.* |
| Y4 (555) | Status to **Resolved (`48b7fd8`)**. *`partial` records it. The ledger half is not needed.* |
| NORM-27 (702), NORM-29 (704) | Status to **Resolved (`1b59af7`)**, deployed. |
| M4 (2068), `socrata.py` 404 (2339), NAIP card (2385) | *Closed: `0814d7e` and `ae740cf`; `2c3f468`; healed 2026-08-27 (G1).* |
| NORM-5, 8, 12, 15, 17 (680, 683, 687, 690, 692) | Status to **Closed, kept as notes**. |
| R1 (408, 2026) | *Later (2026-12-12): not only untested, wrong. It double-counts overlap and stops at three tiles. 56 of 368 local cards miss over 5% of the view. Queue batch 6.* |
| Navy Yard corner (1397) | *Later (2026-12-12): this is R1, not the choice of snapshot.* |
| AA4 (615) | *Later (2026-12-12): bare streets are accepted too. 7 of 51 local parcels have no house number. Queue batch 3.* |
| NORM-6 (681) | *Later (2026-12-12): two duplicate pairs. The three Lemay rows have no house number, so they are AA4.* |
| AA3 (614) | **Accepted.** *Later (2026-12-12): extra rows are harmless only when the cap is not reached. The cases where it is are FV-1, FV-3 and NV-17.* |
| L3 (131) | **Accepted.** *An unescaped `%` or `_` only widens the search, and the matcher rejects the extra rows. NV-02 and FV-3 cover the cases where that fails.* |
| N4 (374) | *Later (2026-12-12): the browser hides the failure too, and a non-JSON reply becomes a raw 500 (NEW-1). Queue batch 3.* |
| L8 (136) | *Later (2026-12-12): the 429 is dropped in `api/geocode.ts:37`, before the hook. Queue batch 3.* |
| L12 (140) | *Later (2026-12-12): "declined 0%" is at `demographics.py:271` and `:286`. Queue batch 9. The other parts are accepted or deferred in the backlog review.* |
| M7 (117) | **Accepted.** *The list omits `idx_timeline_requests_parcel_full_scope` (`0012:131`). Never run autogenerate without reading this row.* |
| M9 (120) | **Callback login accepted.** *It hands out tokens the vendor gives anyone. The 600 per minute limit bounds the cost.* |
| L1 (129) | **Accepted.** *Only the worker runs it, and its 1800 s limit ends a runaway loop.* |
| Z5 (584) | **Accepted.** *A cached search would let a requeue read an old "nothing there" as new.* |
| `/featured` outage (2398) | **Accepted.** *The fallback cards are true and their links report the outage.* |
| SEC-17 residual (851) | **Deferred**, not "fix soon". *Trigger: a stock Titiler release after 2.4.0.* |
| Accepted, L6 (1666) | **Deferred.** *The reason is false: two production queries reached the 100 cap (T3). Trigger: a missing decade that USGS lists.* |
| Accepted, M10 (1657) | Remove "Migrations to date are additive". *`0019` dropped a table. The accept rests on the short window.* |
| T4 (342) | Replace the SQL with `SELECT count(*) FROM timeline_task_years WHERE source = 'naip' AND outcome = 'indeterminate'`. |
| G4 (323) | *Later (2026-12-12): the log line is now "SAS signing failed".* |
| Z7 (586) | *Later (2026-12-12): a manual run also skips Titiler. Queue batch 10.* |
| NORM-28 (703) | *Later (2026-12-12): the API has one machine now. The worker has two, so the risk moved there.* |
| NORM-34 (710) | *Later (2026-12-12): two decoders, not three.* |
| NORM-40 (716) | *Later (2026-12-12): T6 still names this script. Delete it in queue batch 9.* |
| Decennial 2000 (2357) | *Later (2026-12-12): locally 10 of 12 parcels with a result have no 2000 data, not one.* |
| Dead references (842, 831, 1760, 1998, 2944) | Source landscape is `docs/research/SOURCELANDSCAPE202608.md`. The dependency report and ADR 0002 were never committed. |

Rows to add from the backlog review, in the same new section:

```markdown
| FV-1 | **Open. FIX, batch 2.** | **The NYC sales query misses streets with a direction or an ordinal.** `350 W 42ND ST` finds 0 sales today and 271 with the corrected pattern. The cap of 200 must rise too. |
| FV-2 | **Open. FIX, batch 2.** | **San Jose's `PY` (Parkway) is unknown to `SUFFIX_MAP`.** One local parcel: 4 rows returned, 0 matched, `complete`. |
| FV-3 | **Open. FIX, batch 2. Same query as G6.** | **The DC sales query keeps 20 unordered rows.** `1300 %4%` matches 324, 245 with a price. Filter on price and raise the cap above that. |
| FV-5 | **Accepted.** | The seed script accepts only addresses the Census geocoder knows. Choose those. |
| FV-6 | **Open. FIX, batch 9.** | **Three sentences claim census data back to 2000:** `seed_featured.py:55`, `:59`, `README.md:28`. |
| NEW-1 | **Accepted.** Batch 3 fixes the geocode half. | A non-JSON 200 becomes a raw 500 (`geocode.py:87`, `api/v1/imagery.py:803`). |
| NEW-2 | **Accepted.** | A search refused with 403 is recorded `failed` and retried later. Promote it if production shows any that persist. |
| NEW-3 | **Deferred.** Trigger: a row-cap warning after batch 2. | A capped county answer is only logged, and the task still says `complete`. |
| NEW-4 | **Deferred.** Trigger: `rows_matched` above the stored count. | A property row with no id is dropped silently (`timeline.py:1452`). |
```

FV-4 is a note on T3 (341) and FV-8 a note on the decennial 2000 entry (2357). Dated reminder: the DC 2027 permit layer, January 2027.

## Not verified, and not settled

### New LOW findings: mapped only

| NV id | Claim | Worth knowing |
|---|---|---|
| NV-45 | The limit of 30 and the parcel match can be raced | Overshoots by the number of simultaneous requests |
| NV-46 | Three small ledger and status errors | Part 2: census reads `complete` with up to eight failed years |
| NV-47 | Narrow error lists let some failures through | Parts 4 and 5 are NEW-1 |
| NV-52 | Tests that cannot fail for the reason they name | Cheap to fix, worth a read |
| NV-53 | Unpinned build inputs, no update requests for actions and lockfiles | A remote value is also pasted into a deploy script |
| NV-54 | Map styles load from another site, for an older version | One import replaces it |
| NV-56 | Script exit codes and dry runs | Part 4: a delete can act on stale evidence |
| NV-58 | Four small page faults | Part 2 is L8 |
| NV-59 | An abandoned search may still change the page | The sweep only suspected it |
| NV-61 | Time-limit and redelivery behaviour | Part 2 was fixed by `e6f86fa`. Part 1 could strand runs (NV-13) |

The new parts of carried LOW rows were not verified either: the Landsat 7 order in NV-49, public `/docs` in NV-55, and database timeouts in NV-57.

### Checks Ryan can run

Only NV-62 needs one for its verdict. The others measure how often a confirmed defect happens in production. Each query ran without error on the local database first. The wrapper is the backlog review's and was not run against Fly. Keep the space after `<SQL>`, because some queries end in a quote:

```
fly ssh console -a plotline-worker -C "python -c \"
from sqlalchemy import text
from app.db import SessionLocal
s = SessionLocal()
s.execute(text('SET TRANSACTION READ ONLY'))
print(s.execute(text('''<SQL> ''')).fetchall())\""
```

| id | SQL | Reading | Local |
|---|---|---|---|
| NV-62 | `SELECT count(*) FROM scenes WHERE source='usgs_topo' AND item_id='None'` | Above zero confirms it | 0 |
| NV-05 | `SELECT count(*), count(*) FILTER (WHERE NOT ST_Covers(s.bbox, p.point)) FROM parcel_scenes ps JOIN scenes s ON s.id=ps.scene_id JOIN parcels p ON p.id=ps.parcel_id WHERE ps.source='usgs_topo'` | Second number is the wrong cards. Needed for the prediction | 324, 79 |
| REC-1 | `SELECT e.raw_data->>'FULL_ADDRESS', count(*) FROM property_events e JOIN parcels p ON p.id=e.parcel_id WHERE p.normalized_address LIKE '1300 4TH ST SE%' AND e.source='dc_permits' GROUP BY 1 ORDER BY 2 DESC LIMIT 4` | Any `44TH ST NE` row confirms it in production | 33 |
| REC-1 | `SELECT source, count(*) FROM property_events WHERE created_at < '2026-08-04' GROUP BY 1` | The most rows that could be affected | 532 |
| PB-1, NV-13 | `SELECT count(*) FROM timeline_requests WHERE status IN ('queued','processing') AND updated_at < now() - interval '45 minutes'` | Stranded requests now | 0 |
| NV-01 | `SELECT county, state_fips, count(*) FROM parcels WHERE lower(county) IN ('adams','denver','santa clara','new york') GROUP BY 1,2` | Any state other than 08, 08, 06, 36 is affected | none |
| NV-12 | `SELECT count(DISTINCT r.parcel_id) FROM timeline_task_years y JOIN timeline_request_tasks t ON t.id=y.task_id JOIN timeline_requests r ON r.id=t.timeline_request_id WHERE y.source='usgs_topo' AND y.group_key='*' AND y.outcome='failed'` | Parcels that re-run topo without end | 0 |
| NV-15, NV-16 | `SELECT source, outcome, count(*) FROM timeline_task_years WHERE reason='validation_failed' GROUP BY 1,2` | Any row promotes both | none |

NV-03 cannot be counted from the database, because the address the visitor typed is not stored when a neighbour is returned.

## Deviations from the spec

1. **Gate check 1 failed and Ryan waived it.** Mapping and scoring use `3bef1cf`. Verification uses HEAD. Findings in the four changed files were checked at both, and none gets a FIX call for something `e6f86fa` already fixed.
2. **SL-6 is scored at `3bef1cf`,** where it was still open, although it is fixed at HEAD.
3. **The prediction is cited from `4b733e8`.** The later FV-1 and FV-3 corrections are carried into the queue.
4. **Added by Ryan:** the full read of `e6f86fa`, reported apart as post-base, and the check that STATUS.md was updated for it. It was.
5. **Tests ran in an idle container,** not through `docker compose exec api`. Starting the API requests Planetary Computer tokens, which the spec forbids. The container used the same image and code: 768 passed, 26 skipped, before and after the checks.
6. **The local database was read,** always in read-only transactions. Postgres was started for this and stopped afterwards.
7. **Scratch copies were changed, the repo was not.** The delete-the-fix checks used a copy inside the container. The page-state tests used a copy of the frontend outside the repo. Neither is committed.
8. **Three read-only GitHub lookups** were made with `gh`, for NV-36. That is this repo's own build history, not an upstream data service.
9. **One class per finding.** Several findings bundle parts with different classes. The main part decides the class, and the others are named beside it.
10. **Two items have no NV or ledger id.** PB-1 and REC-1 were found while checking others. They are in the queue, marked as this session's.
11. **Two of the sweep's fixes are rejected:** the direction rule in NV-02 and the delete rule in NV-16. The reasons are in their entries.
12. **NV-06 gets a FIX call although it was already accepted,** because one of the accept's two reasons is not true. It stays Ryan's decision.
13. **Carried rows were not verified again.** Their verdicts are the backlog review's.
