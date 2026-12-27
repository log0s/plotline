"""Reading the M4 ledger: latest outcome per group, and what to retry.

``year_ledger.py`` writes the ledger. This reads it, and it is the one place
that answers the two questions every heal path used to answer for itself:

* **What is the latest outcome for this (parcel, source, group)?** One query,
  shared by ``scripts/ledger_gaps.py`` (the report), ``maybe_refetch_for_backfill``
  (the self-running path) and ``scripts/requeue_parcels.py --from-ledger``
  (the operator path), so a heal cannot select on a different definition of
  "latest" than the report the operator read before running it.
* **Is that outcome worth another attempt?** A table keyed on
  ``(outcome, reason)``, in code rather than in an argument, because it is a
  property of the vocabulary: a new reason cannot be added without
  classifying it, and the classification is testable without a database.
  What stays per-invocation is the *change* that makes a "retry after a fix"
  class eligible — the operator asserting "I deployed the thing that makes
  this different" (INVESTIGATION §3.4).
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import Uuid, bindparam, select
from sqlalchemy import text as sa_text
from sqlalchemy.orm import Session

from app.models.parcels import TimelineRequest, TimelineRequestTask
from app.services.imagery import attempted_group_keys

logger = logging.getLogger(__name__)


# ── Ledger source ↔ task source ───────────────────────────────────────────────

# The ledger's ``source`` is finer-grained than the task's: one ``census``
# task writes ``census_decennial`` and ``census_acs5`` rows, so a selection
# that says "retry census_decennial 2000" has to ask for a ``census`` task.
_LEDGER_TO_TASK_SOURCE = {
    "census_decennial": "census",
    "census_acs5": "census",
}


def task_source_for(ledger_source: str) -> str:
    """The ``timeline_requests.sources`` entry that would re-run this."""
    return _LEDGER_TO_TASK_SOURCE.get(ledger_source, ledger_source)


# ── Latest outcome per (parcel, source, group_key) ────────────────────────────

# "Latest" is by the timeline request's created_at, tie-broken by the ledger
# row's own created_at.
#
# Not by task id: task ids are uuid4 (``default=uuid.uuid4`` in the ORM,
# ``gen_random_uuid()`` as the server default), so they are random rather
# than monotonic and carry no ordering whatsoever — sorting by one would pick
# an arbitrary run's answer, and would do it differently on every insert.
# The request's created_at is the only column in the join that means "when
# this attempt happened".
#
# ``attempts`` counts every run that recorded an opinion on the triple. It is
# trustworthy only for runs that created their own request: an in-place
# re-run against an existing request upserts on (task_id, group_key) and
# collapses two attempts into one row without moving created_at. That pattern
# had exactly one instance in the tree, ``heal_tract_vintage_gaps.py``, and
# M3 deletes it — every path now goes through a new request.
#
# ``failed_streak`` is how many runs in a row, counting back from the latest,
# recorded ``failed``. ``settled`` counts the rows from the newest down to
# each one that are not ``failed``, so the rows where it is still zero are
# that streak. ``attempts`` cannot stand in for it: three good runs and one
# bad one is four attempts and a streak of one.
_LATEST_SQL = """
WITH ranked AS (
    SELECT r.parcel_id            AS parcel_id,
           y.source               AS source,
           y.group_key            AS group_key,
           y.outcome              AS outcome,
           y.reason               AS reason,
           y.detail               AS detail,
           r.created_at           AS run_at,
           r.deployed_sha         AS recorded_sha,
           ROW_NUMBER() OVER newest_first AS rn,
           COUNT(*) OVER (
               PARTITION BY r.parcel_id, y.source, y.group_key
           ) AS attempts,
           SUM(CASE WHEN y.outcome = 'failed' THEN 0 ELSE 1 END) OVER (
               newest_first ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
           ) AS settled
    FROM timeline_task_years y
    JOIN timeline_request_tasks t ON t.id = y.task_id
    JOIN timeline_requests r      ON r.id = t.timeline_request_id
    {parcel_filter}
    WINDOW newest_first AS (
        PARTITION BY r.parcel_id, y.source, y.group_key
        ORDER BY r.created_at DESC, y.created_at DESC
    )
),
streaked AS (
    SELECT ranked.*,
           SUM(CASE WHEN settled = 0 THEN 1 ELSE 0 END) OVER (
               PARTITION BY parcel_id, source, group_key
           ) AS failed_streak
    FROM ranked
)
SELECT parcel_id, source, group_key, outcome, reason, detail, run_at, recorded_sha,
       attempts, failed_streak
FROM streaked
WHERE rn = 1
ORDER BY parcel_id, source, group_key
"""

# Every window above is partitioned by parcel, so reading one parcel's rows
# ranks them exactly as reading the fleet's does. The page trigger asks about
# one parcel on every visit (NV-14).
_LATEST_FLEET = sa_text(_LATEST_SQL.format(parcel_filter=""))
_LATEST_FOR_PARCEL = sa_text(
    _LATEST_SQL.format(parcel_filter="WHERE r.parcel_id = :parcel_id")
).bindparams(bindparam("parcel_id", type_=Uuid()))


@dataclass(frozen=True)
class LedgerGroup:
    """One (parcel, source, group) triple's latest recorded outcome."""

    parcel_id: uuid.UUID
    source: str
    group_key: str
    outcome: str
    reason: str | None
    detail: str | None
    run_at: datetime | None
    attempts: int
    # The deployed_sha of the request that wrote this outcome. Defaults to
    # None so existing keyword-only LedgerGroup(...) call sites (tests that
    # predate Y7) do not need updating for a field they have no opinion on.
    recorded_sha: str | None = None
    # How many runs in a row, ending with the latest, recorded ``failed``.
    failed_streak: int = 0

    @property
    def task_source(self) -> str:
        return task_source_for(self.source)


def latest_outcomes(
    db: Session,
    *,
    parcel_id: uuid.UUID | None = None,
    sources: set[str] | None = None,
) -> list[LedgerGroup]:
    """Latest outcome for every group, optionally narrowed.

    ``sources`` filters on the *ledger* source (``census_decennial``), not on
    the task source (``census``); use ``task_source_for`` to bridge.

    ``parcel_id`` narrows the query itself. ``sources`` is applied to the
    rows that come back: it is the operator's filter, on a list already cut
    to one row per group.
    """
    if parcel_id is None:
        rows = db.execute(_LATEST_FLEET).mappings().all()
    else:
        rows = db.execute(_LATEST_FOR_PARCEL, {"parcel_id": parcel_id}).mappings().all()
    result: list[LedgerGroup] = []
    for raw in rows:
        source = str(raw["source"])
        if sources is not None and source not in sources:
            continue
        result.append(
            LedgerGroup(
                parcel_id=uuid.UUID(str(raw["parcel_id"])),
                source=source,
                group_key=str(raw["group_key"]),
                outcome=str(raw["outcome"]),
                reason=raw["reason"],
                detail=raw["detail"],
                run_at=raw["run_at"],
                recorded_sha=raw["recorded_sha"],
                attempts=int(raw["attempts"]),
                failed_streak=int(raw["failed_streak"]),
            )
        )
    return result


# ── Retry policy ──────────────────────────────────────────────────────────────

RETRY = "retry"
NEVER = "never"
RETRY_ONCE = "retry_once"
NEEDS_CLOUD_FLAG = "needs_cloud_flag"
NEEDS_ABSENT_API_FLAG = "needs_absent_api_flag"

# Keyed on (outcome, reason). A ``None`` reason is the outcome-wide fallback,
# consulted only when no exact pair matches. An outcome with neither an exact
# pair nor a fallback is a **policy gap**: never retried, and logged, because
# a reason added to year_ledger.REASONS without a decision here must announce
# itself rather than be silently swept into "no".
RETRY_POLICY: dict[tuple[str, str | None], str] = {
    # The fetch was attempted and did not complete. Nothing about the world
    # has to change for a retry to be worth making — this is the whole reason
    # the outcome exists, and 33 of Crawford County 6563dedf's groups are it.
    # Bounded by FAILED_RETRY_LIMIT below.
    ("failed", None): RETRY,
    # A candidate existed and was deliberately not served. Retrying
    # re-suppresses; the answer is reconciliation, not a refetch
    # (reconcile_source_snapshots' suppressed-delete).
    ("suppressed", None): NEVER,
    # The search covered the period and the catalogue is empty. New scenes
    # for 1987 do not arrive. Only a collection-extent change or a new source
    # makes this stale, and both are code events, not time events.
    ("absent", "no_scenes"): NEVER,
    # Items existed, none contained the point. Geometry does not change.
    ("absent", "no_covering_item"): NEVER,
    # Same request, same answer, until the 40% eo:cloud_cover filter moves.
    ("absent", "all_cloud_filtered"): NEEDS_CLOUD_FLAG,
    # The API answered and had nothing for the geography we asked about.
    # Retrying the identical request is guaranteed-identical work — it is
    # eligible exactly when the request changed, which is what the decennial
    # 2000 six-character tract trim did. Making absence retryable is a
    # decision, so it takes an explicit flag rather than a default.
    ("absent", "api_no_data"): NEEDS_ABSENT_API_FLAG,
    # The code could not tell absence from truncation at that site. The
    # instances are response caps, where re-running under the same cap
    # reproduces the same uncertainty, and a TNM answer with no products for
    # a parcel with no topo card (TA-7), which may be a fault. So one retry
    # to rule out a transient, then it is a code fix (raise the cap,
    # paginate) or a person's read of the logged body, and not a retry.
    ("indeterminate", None): RETRY_ONCE,
    ("ok", None): NEVER,
}


# A source that has failed this many runs in a row is not asked again by
# anything that runs by itself (NV-12). Without a limit, a search that can
# never succeed started a run on every visit after the cooldown, for ever.
# The same number bounds a failed group here and a failed task in
# ``failed_task_streaks``. A run that succeeds resets the count, and so an
# operator's requeue is what brings an exhausted source back.
#
# Each run already retries its own requests, so three runs is a dozen or so
# refusals, at least twelve hours apart end to end at the six-hour cooldown.
FAILED_RETRY_LIMIT = 3


def retry_policy(outcome: str, reason: str | None) -> str:
    """Classify one outcome. Unknown pairs are a logged policy gap."""
    exact = RETRY_POLICY.get((outcome, reason))
    if exact is not None:
        return exact
    fallback = RETRY_POLICY.get((outcome, None))
    if fallback is not None:
        return fallback
    logger.warning(
        "Retry policy gap — outcome classified as never by default",
        extra={"outcome": outcome, "reason": reason},
    )
    return NEVER


def is_stale(group: LedgerGroup) -> bool:
    """Whether current code would ever attempt this group again.

    A group outside ``attempted_group_keys(group.source)`` cannot be turned
    into ``ok`` by any run of current code — the census 1990 endpoint that
    ``e6afa9b`` stopped asking about is the instance this exists for (Y3).
    Distinct from the retry policy: an outcome can be policy-retryable and
    still stale, and the stale group is what ``ledger_gaps.py`` reports
    separately rather than silently dropping.
    """
    return group.group_key not in attempted_group_keys(group.source)


def same_deployed_sha(group: LedgerGroup, current_sha: str | None) -> bool:
    """Whether ``group`` was recorded under the SHA now running.

    A ``None`` recorded SHA (pre-0013 request) is never "same" — it counts as
    "changed", which is what lets the first post-deploy run still select
    every pre-existing absent group once. Once that run creates a new request,
    the row it writes carries the current SHA, and the next run correctly
    reads it as unchanged. ``current_sha`` being ``None`` (SHA not baked into
    this process, e.g. local dev) is likewise never "same" as a recorded SHA,
    so it never suppresses a group either.
    """
    return group.recorded_sha is not None and group.recorded_sha == current_sha


def is_exhausted(group: LedgerGroup) -> bool:
    """Whether a ``failed`` group has used up its retries."""
    return (
        retry_policy(group.outcome, group.reason) == RETRY
        and group.failed_streak >= FAILED_RETRY_LIMIT
    )


def is_retryable(
    group: LedgerGroup,
    *,
    include_cloud_filtered: bool = False,
    include_absent_api: bool = False,
    include_exhausted: bool = False,
    current_sha: str | None = None,
) -> bool:
    """Whether this group is worth another attempt under the given flags.

    ``include_exhausted`` is the operator saying the upstream is worth asking
    again. Nothing self-running passes it.

    ``current_sha`` gates the two flagged policies on top of the flag itself:
    an absent/* group recorded under the SHA now running has already been
    retried since the code last changed, so re-selecting it on every run
    would just repeat the same failed request forever (Y7). It does nothing
    for ``RETRY`` / ``RETRY_ONCE`` — those are worth another attempt whether
    or not the code changed.
    """
    if is_stale(group):
        return False
    policy = retry_policy(group.outcome, group.reason)
    if policy == RETRY:
        return include_exhausted or not is_exhausted(group)
    if policy == RETRY_ONCE:
        return group.attempts <= 1
    if policy == NEEDS_CLOUD_FLAG:
        return include_cloud_filtered and not same_deployed_sha(group, current_sha)
    if policy == NEEDS_ABSENT_API_FLAG:
        return include_absent_api and not same_deployed_sha(group, current_sha)
    return False


def retryable_groups(
    db: Session,
    *,
    parcel_id: uuid.UUID | None = None,
    sources: set[str] | None = None,
    include_cloud_filtered: bool = False,
    include_absent_api: bool = False,
    include_exhausted: bool = False,
    current_sha: str | None = None,
) -> list[LedgerGroup]:
    """``latest_outcomes`` narrowed to what the policy says to retry."""
    return [
        group
        for group in latest_outcomes(db, parcel_id=parcel_id, sources=sources)
        if is_retryable(
            group,
            include_cloud_filtered=include_cloud_filtered,
            include_absent_api=include_absent_api,
            include_exhausted=include_exhausted,
            current_sha=current_sha,
        )
    ]


def group_by_task_source(groups: list[LedgerGroup]) -> dict[str, list[LedgerGroup]]:
    """Fold selected groups onto the task sources that would re-run them."""
    by_source: dict[str, list[LedgerGroup]] = {}
    for group in groups:
        by_source.setdefault(group.task_source, []).append(group)
    return by_source


# ── Per-source dispatch history ───────────────────────────────────────────────


def last_attempt_by_source(db: Session, parcel_id: uuid.UUID) -> dict[str, datetime]:
    """When each source was last *dispatched* for this parcel.

    "Dispatched", not "attempted": the cooldown stays anchored on request
    creation, as it always was. What changes is that it is now per source —
    a census-only backfill fired at T no longer blocks a landsat backfill
    until T+6h, which is what a single per-parcel timestamp did.

    Folded in Python rather than asked as ``:source = ANY(sources)`` because
    the array is ``TEXT[]`` on PostgreSQL and a JSON array on the SQLite test
    database, and a parcel holds a handful of requests, not thousands. The
    columns come through the ORM so ``created_at`` arrives as a datetime on
    both, which a raw text SELECT does not guarantee on SQLite.
    """
    rows = db.execute(
        select(TimelineRequest.created_at, TimelineRequest.sources)
        .where(TimelineRequest.parcel_id == parcel_id)
        .order_by(TimelineRequest.created_at.desc())
    ).all()

    latest: dict[str, datetime] = {}
    for created_at, sources in rows:
        if created_at is None:
            continue
        for source in sources or ():
            latest.setdefault(str(source), created_at)
    return latest


# A task that ended with a known hole. ``partial`` is property's: some of the
# county's queries failed.
_DEGRADED_TASK_STATUSES = ("failed", "partial")


def failed_task_streaks(db: Session, parcel_id: uuid.UUID) -> dict[str, int]:
    """Per source: how many of the parcel's latest runs in a row ended degraded.

    Counted back from the newest request that ran the source, across every
    request of the parcel, and stopped by anything else: a run that completed,
    was skipped, or is still in flight. A source absent from the result has a
    streak of zero.

    This is the task-level twin of ``LedgerGroup.failed_streak``. It exists
    because not every failure reaches the ledger: property writes no ledger
    rows, and a source that fails while saving loses the rows it staged.

    Folded in Python for ``last_attempt_by_source``'s reason: a parcel holds
    a handful of requests.
    """
    rows = db.execute(
        select(TimelineRequestTask.source, TimelineRequestTask.status)
        .join(TimelineRequest, TimelineRequest.id == TimelineRequestTask.timeline_request_id)
        .where(TimelineRequest.parcel_id == parcel_id)
        .order_by(TimelineRequest.created_at.desc())
    ).all()

    streaks: dict[str, int] = {}
    settled: set[str] = set()
    for source, status in rows:
        if source in settled:
            continue
        if status in _DEGRADED_TASK_STATUSES:
            streaks[source] = streaks.get(source, 0) + 1
        else:
            settled.add(source)
    return streaks
