/**
 * Timeline — horizontal scrollable imagery timeline with interleaved property events.
 *
 * Renders thumbnail cards for each imagery snapshot AND property event cards,
 * sorted chronologically. Clicking a card selects it and updates the map
 * imagery layer.
 *
 * Source filter toggles let users show/hide imagery sources and event types.
 * Keyboard arrow keys navigate between snapshots.
 */
import { AnimatePresence, motion } from "framer-motion";
import { Map, SplitSquareHorizontal } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  EVENT_TYPE_CONFIG,
  SOURCE_LABELS,
  TOPO_DATE_CAVEAT,
} from "../constants";
import { usePropertyEventsQuery } from "../hooks/queries";
import { useAppStore } from "../store";
import { isTimelineDelivered } from "../utils/timelineStatus";
import type {
  ImagerySnapshot,
  ImagerySource,
  PropertyEvent,
  PropertyEventType,
  TimelineRequest,
} from "../types";

// ── Source badge colours ───────────────────────────────────────────────────────

const SOURCE_COLORS: Record<ImagerySource, string> = {
  naip: "bg-emerald-600 text-emerald-100",
  landsat: "bg-blue-700 text-blue-100",
  sentinel2: "bg-violet-700 text-violet-100",
  usgs_topo: "bg-amber-700 text-amber-100",
};

// ── Unified timeline item type ───────────────────────────────────────────────

type TimelineItem =
  | { kind: "imagery"; data: ImagerySnapshot; dateStr: string }
  | { kind: "event"; data: PropertyEvent; dateStr: string };

// ── Helpers ────────────────────────────────────────────────────────────────────

function formatDate(isoDate: string): string {
  const d = new Date(isoDate + "T00:00:00");
  return d.toLocaleDateString("en-US", { month: "short", year: "numeric" });
}

// Topo rows store the publication year as Jan 1 of that year, so the
// capture-date format ("Jan 1965") would assert a month that does not exist.
function formatPublicationYear(isoDate: string): string {
  return `Published ${isoDate.slice(0, 4)}`;
}

function progressLabel(
  tasks: { source: string; status: string; items_found: number | null }[],
): string {
  const parts: string[] = [];
  for (const t of tasks) {
    const label = SOURCE_LABELS[t.source] ?? t.source;
    // A null count means the task ran no queries; it has no progress to
    // report, so it contributes nothing rather than a "(0)".
    if (t.status === "complete" && t.items_found != null)
      parts.push(`${label} (${t.items_found})`);
    else if (t.status === "processing") parts.push(`Loading ${label}...`);
  }
  return parts.join(" · ");
}

/**
 * What a refresh will do about a failed run (STATUS.md RT-3). A parcel whose
 * runs keep failing is not given a new one at every visit, so "Refresh the
 * page to try again" is said only when a refresh will.
 */
function retrySentence(run: TimelineRequest | null): string {
  if (run?.retries_exhausted) {
    return "This has failed several times in a row, so refreshing will not try again.";
  }
  const retryAt = run?.retry_at ? new Date(run.retry_at) : null;
  if (retryAt && retryAt.getTime() > Date.now()) {
    const when = retryAt.toLocaleString(undefined, {
      weekday: "short",
      hour: "numeric",
      minute: "2-digit",
    });
    return `Refreshing will not try again yet. A refresh after ${when} will.`;
  }
  return "Refresh the page to try again.";
}

function formatPrice(price: number): string {
  if (price >= 1_000_000) return `$${(price / 1_000_000).toFixed(1)}M`;
  if (price >= 1_000) return `$${(price / 1_000).toFixed(0)}K`;
  return `$${price}`;
}

// ── Event filter categories ──────────────────────────────────────────────────

type EventFilterKey = "sales" | "building_permits" | "other_permits";

const EVENT_FILTER_TYPES: Record<EventFilterKey, PropertyEventType[]> = {
  sales: ["sale"],
  building_permits: ["permit_building", "permit_demolition"],
  other_permits: [
    "permit_electrical",
    "permit_mechanical",
    "permit_plumbing",
    "permit_other",
    "zoning_change",
    "assessment",
  ],
};

const EVENT_FILTER_LABELS: Record<EventFilterKey, string> = {
  sales: "Sales",
  building_permits: "Permits",
  other_permits: "Other",
};

// ── Component ──────────────────────────────────────────────────────────────────

interface TimelineProps {
  parcelId: string;
  snapshots: ImagerySnapshot[];
  timelineRequestId: string | null;
  timelineStatus: TimelineRequest | null;
  imageryLoading: boolean;
  /** The list was asked for and answered. "None found" and a count are
   * claims about that answer, and are made of nothing else (NV-31). */
  imageryLoaded: boolean;
  /** The page has no run to follow yet and has not been refused one. */
  awaitingRun: boolean;
  /** Whether property events may be asked for yet. The page decides: it
   * knows whether the run it follows has been delivered. */
  recordsEnabled: boolean;
  onSnapshotSelect: (snap: ImagerySnapshot | null) => void;
}

export function Timeline({
  parcelId,
  snapshots,
  timelineRequestId,
  timelineStatus,
  imageryLoading,
  imageryLoaded,
  awaitingRun,
  recordsEnabled,
  onSnapshotSelect,
}: TimelineProps) {
  const {
    selectedSnapshot,
    selectedEvent,
    setSelectedEvent,
    compareMode,
    compareSnapshots,
    setCompareMode,
    setCompareSnapshot,
  } = useAppStore();

  const { data: propertyEvents } = usePropertyEventsQuery(
    parcelId,
    recordsEnabled,
  );

  const [activeFilters, setActiveFilters] = useState<Set<ImagerySource>>(
    new Set(["naip", "landsat", "sentinel2", "usgs_topo"]),
  );

  const [activeEventFilters, setActiveEventFilters] = useState<
    Set<EventFilterKey>
  >(new Set(["sales", "building_permits"]));
  const scrollContainerRef = useRef<HTMLDivElement>(null);

  // Build unified timeline — memoized: this component re-renders every
  // poll tick while processing, and the cards are AnimatePresence children.
  const items: TimelineItem[] = useMemo(() => {
    const visibleEventTypes = new Set<PropertyEventType>();
    for (const key of activeEventFilters) {
      for (const t of EVENT_FILTER_TYPES[key]) {
        visibleEventTypes.add(t);
      }
    }

    const result: TimelineItem[] = [];

    // Add visible imagery snapshots
    for (const snap of snapshots) {
      if (!activeFilters.has(snap.source)) continue;
      result.push({ kind: "imagery", data: snap, dateStr: snap.capture_date });
    }

    // Add visible property events (hidden in compare mode)
    if (!compareMode && propertyEvents?.events) {
      for (const evt of propertyEvents.events) {
        if (!visibleEventTypes.has(evt.event_type)) continue;
        if (evt.event_date) {
          result.push({ kind: "event", data: evt, dateStr: evt.event_date });
        }
      }
    }

    // Sort chronologically
    result.sort((a, b) => a.dateStr.localeCompare(b.dateStr));
    return result;
  }, [
    snapshots,
    propertyEvents,
    activeFilters,
    activeEventFilters,
    compareMode,
  ]);

  // Imagery-only items for keyboard nav
  const visibleSnapshots = useMemo(
    () =>
      items
        .filter(
          (i): i is TimelineItem & { kind: "imagery" } => i.kind === "imagery",
        )
        .map((i) => i.data),
    [items],
  );

  // Keyboard navigation (imagery only)
  const handleKeyDown = useCallback(
    (e: KeyboardEvent) => {
      // The listener is on the document, so it hears keys meant for
      // something else. Where the visitor is typing, the arrows move the
      // caret (NV-32).
      if (
        e.target instanceof Element &&
        e.target.closest(
          'input, textarea, [contenteditable]:not([contenteditable="false"])',
        )
      ) {
        return;
      }
      // In compare mode no map shows a single selection (UR-S4).
      if (compareMode) return;
      if (!visibleSnapshots.length) return;
      const idx = selectedSnapshot
        ? visibleSnapshots.findIndex((s) => s.id === selectedSnapshot.id)
        : -1;

      if (e.key === "ArrowRight") {
        const next =
          visibleSnapshots[Math.min(idx + 1, visibleSnapshots.length - 1)];
        if (next) onSnapshotSelect(next);
        e.preventDefault();
      } else if (e.key === "ArrowLeft") {
        const prev = visibleSnapshots[Math.max(idx - 1, 0)];
        if (prev) onSnapshotSelect(prev);
        e.preventDefault();
      }
    },
    [visibleSnapshots, selectedSnapshot, onSnapshotSelect, compareMode],
  );

  useEffect(() => {
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [handleKeyDown]);

  // Scroll selected card to center of the timeline strip.
  // Uses offsetLeft (immune to Framer Motion layout transforms) and
  // re-fires when items change (snapshots arrive, events load, filters toggle).
  const itemCount = items.length;
  useEffect(() => {
    if (!selectedSnapshot || !scrollContainerRef.current) return;
    const container = scrollContainerRef.current;
    const timer = setTimeout(() => {
      const el = container.querySelector<HTMLElement>(
        `[data-snapshot-id="${selectedSnapshot.id}"]`,
      );
      if (!el) return;
      const scrollTarget =
        el.offsetLeft - container.clientWidth / 2 + el.offsetWidth / 2;
      container.scrollTo({ left: scrollTarget, behavior: "smooth" });
    }, 250);
    return () => clearTimeout(timer);
  }, [selectedSnapshot, itemCount]);

  // Middle-mouse-button drag to scroll the timeline horizontally
  useEffect(() => {
    const container = scrollContainerRef.current;
    if (!container) return;

    let isDragging = false;
    let startX = 0;
    let scrollLeft = 0;

    const onMouseDown = (e: MouseEvent) => {
      if (e.button !== 1) return; // only middle mouse button
      e.preventDefault();
      isDragging = true;
      startX = e.clientX;
      scrollLeft = container.scrollLeft;
      container.style.cursor = "grabbing";
      container.style.userSelect = "none";
    };

    const onMouseMove = (e: MouseEvent) => {
      if (!isDragging) return;
      const dx = e.clientX - startX;
      container.scrollLeft = scrollLeft - dx;
    };

    const onMouseUp = (e: MouseEvent) => {
      if (!isDragging) return;
      if (e.button === 1) e.preventDefault();
      isDragging = false;
      container.style.cursor = "";
      container.style.userSelect = "";
    };

    // Convert vertical scroll wheel into horizontal scroll on the timeline
    const onWheel = (e: WheelEvent) => {
      if (e.deltaY === 0) return;
      e.preventDefault();
      container.scrollLeft += e.deltaY;
    };

    container.addEventListener("mousedown", onMouseDown);
    document.addEventListener("mousemove", onMouseMove);
    document.addEventListener("mouseup", onMouseUp);
    const hasFinePointer = window.matchMedia("(pointer: fine)").matches;
    if (hasFinePointer) {
      container.addEventListener("wheel", onWheel, { passive: false });
    }
    const onAuxClick = (e: MouseEvent) => {
      if (e.button === 1) e.preventDefault();
    };
    container.addEventListener("auxclick", onAuxClick);

    return () => {
      container.removeEventListener("mousedown", onMouseDown);
      document.removeEventListener("mousemove", onMouseMove);
      document.removeEventListener("mouseup", onMouseUp);
      container.removeEventListener("auxclick", onAuxClick);
      if (hasFinePointer) {
        container.removeEventListener("wheel", onWheel);
      }
    };
  }, []);

  const toggleFilter = (source: ImagerySource) => {
    setActiveFilters((prev) => {
      const next = new Set(prev);
      if (next.has(source)) {
        if (next.size > 1) next.delete(source);
      } else {
        next.add(source);
      }
      return next;
    });
  };

  const toggleEventFilter = (key: EventFilterKey) => {
    setActiveEventFilters((prev) => {
      const next = new Set(prev);
      if (next.has(key)) {
        next.delete(key);
      } else {
        next.add(key);
      }
      return next;
    });
  };

  const isProcessing =
    imageryLoading ||
    timelineStatus?.status === "queued" ||
    timelineStatus?.status === "processing" ||
    ((awaitingRun || (timelineRequestId != null && timelineStatus == null)) &&
      snapshots.length === 0);

  const isFailed = timelineStatus?.status === "failed";
  // "No historical imagery found" says a search ran and the list answered
  // with nothing. It used to be said of everything that was neither
  // processing nor failed: a list that was refused, a run that was never
  // started (NV-31).
  const isEmpty =
    imageryLoaded &&
    isTimelineDelivered(timelineStatus?.status) &&
    snapshots.length === 0;

  const hasEvents = (propertyEvents?.events?.length ?? 0) > 0;

  const compareSlotsSelected =
    (compareSnapshots[0] ? 1 : 0) + (compareSnapshots[1] ? 1 : 0);
  const compareAwaiting = compareMode && compareSlotsSelected < 2;

  // Clicking a snapshot: select/deselect in normal mode, assign/unassign slots in compare mode
  const handleSnapshotClick = useCallback(
    (snap: ImagerySnapshot) => {
      if (!compareMode) {
        // Toggle: deselect if already selected
        onSnapshotSelect(selectedSnapshot?.id === snap.id ? null : snap);
        return;
      }
      // Compare mode: toggle slot if already assigned, otherwise fill next open slot
      if (compareSnapshots[0]?.id === snap.id) {
        setCompareSnapshot(0, null);
      } else if (compareSnapshots[1]?.id === snap.id) {
        setCompareSnapshot(1, null);
      } else if (!compareSnapshots[0]) {
        setCompareSnapshot(0, snap);
      } else if (!compareSnapshots[1]) {
        setCompareSnapshot(1, snap);
      } else {
        // Both filled — replace B
        setCompareSnapshot(1, snap);
      }
    },
    [
      compareMode,
      compareSnapshots,
      selectedSnapshot,
      onSnapshotSelect,
      setCompareSnapshot,
    ],
  );

  return (
    <div
      role="region"
      aria-label="Timeline"
      className="flex flex-col bg-navy-950/95 border-t border-navy-700/60 select-none"
    >
      {/* Header bar */}
      <div className="flex items-center justify-between px-4 py-2 border-b border-navy-800/60">
        {/* Status / progress text */}
        <div className="hidden md:flex items-center gap-2 min-w-0">
          {isProcessing && (
            <span className="inline-block w-2 h-2 rounded-full bg-amber-400 animate-pulse shrink-0" />
          )}
          <span className="text-xs text-slate-400 truncate">
            {isProcessing
              ? timelineStatus?.tasks?.length
                ? progressLabel(timelineStatus.tasks)
                : "Searching for historical imagery\u2026"
              : imageryLoaded
                ? `${items.length} item${items.length !== 1 ? "s" : ""}`
                : ""}
          </span>
        </div>

        {/* Filter toggles + Compare */}
        <div className="flex items-center gap-1.5 flex-1 min-w-0 md:flex-none md:shrink-0 md:ml-3">
          {/* Scrollable filter toggles */}
          <div className="relative flex-1 min-w-0 md:flex-none">
            <div className="flex items-center gap-1.5 overflow-x-auto md:overflow-visible scrollbar-none pr-6 md:pr-0">
              {/* Imagery source toggles */}
              {snapshots.length > 0 &&
                (
                  [
                    "usgs_topo",
                    "naip",
                    "landsat",
                    "sentinel2",
                  ] as ImagerySource[]
                ).map((src) => {
                  const hasItems = snapshots.some((s) => s.source === src);
                  if (!hasItems) return null;
                  const active = activeFilters.has(src);
                  return (
                    <button
                      key={src}
                      onClick={() => toggleFilter(src)}
                      className={`px-2 py-0.5 rounded text-[10px] font-medium whitespace-nowrap transition-opacity ${
                        active
                          ? SOURCE_COLORS[src]
                          : "bg-navy-800 text-slate-500"
                      }`}
                      title={`${active ? "Hide" : "Show"} ${SOURCE_LABELS[src]}`}
                    >
                      {SOURCE_LABELS[src]}
                    </button>
                  );
                })}

              {/* Event filter toggles (hidden in compare mode) */}
              {hasEvents && !compareMode && (
                <>
                  <span className="w-px h-4 bg-navy-700/60 mx-1" />
                  {(Object.keys(EVENT_FILTER_LABELS) as EventFilterKey[]).map(
                    (key) => {
                      const active = activeEventFilters.has(key);
                      return (
                        <button
                          key={key}
                          onClick={() => toggleEventFilter(key)}
                          className={`px-2 py-0.5 rounded text-[10px] font-medium whitespace-nowrap transition-opacity ${
                            active
                              ? "bg-amber-500/20 text-amber-400 border border-amber-500/30"
                              : "bg-navy-800 text-slate-500"
                          }`}
                          title={`${active ? "Hide" : "Show"} ${EVENT_FILTER_LABELS[key]}`}
                        >
                          {EVENT_FILTER_LABELS[key]}
                        </button>
                      );
                    },
                  )}
                </>
              )}
            </div>
            {/* Fade hint for scroll overflow (mobile only) */}
            <div
              className="pointer-events-none absolute inset-y-0 right-0 w-6 md:hidden"
              style={{
                background:
                  "linear-gradient(to left, rgba(8,13,26,0.95), transparent)",
              }}
            />
          </div>

          {/* Compare toggle — pinned outside scroll area */}
          {snapshots.length >= 2 && (
            <>
              <span className="hidden md:block w-px h-4 bg-navy-700/60 mx-1" />
              <button
                onClick={() => setCompareMode(!compareMode)}
                aria-pressed={compareMode}
                className={`flex items-center justify-center gap-1 px-2 py-0.5 rounded text-[10px] font-medium transition-all shrink-0 min-w-[32px] min-h-[32px] ${
                  compareMode
                    ? "bg-amber-500 text-navy-950 font-semibold"
                    : "border border-amber-500/40 text-amber-400/70 hover:border-amber-500 hover:text-amber-400"
                }`}
                title={
                  compareMode ? "Exit compare mode" : "Compare two snapshots"
                }
              >
                <SplitSquareHorizontal size={12} />
                <span className="hidden md:inline">Compare</span>
              </button>
            </>
          )}
        </div>
      </div>

      {/* Scrollable timeline strip */}
      <div
        ref={scrollContainerRef}
        className="flex items-end gap-3 px-4 py-3 overflow-x-auto scrollbar-thin scrollbar-thumb-navy-700 scrollbar-track-transparent"
        style={{ minHeight: "96px" }}
      >
        {isEmpty && (
          <div
            role="status"
            className="flex items-center justify-center w-full py-4 text-xs text-slate-500 text-center px-8"
          >
            No historical imagery found for this location.
            <br />
            This can happen for very rural areas or outside the continental US.
          </div>
        )}

        {isFailed && snapshots.length === 0 && (
          <div
            role="alert"
            className="flex items-center justify-center w-full py-4 text-xs text-red-400 text-center px-8"
          >
            We couldn't build the timeline for this location
            {timelineStatus?.error_message
              ? ` (${timelineStatus.error_message})`
              : ""}
            .
            <br />
            {retrySentence(timelineStatus)}
          </div>
        )}

        {isProcessing && snapshots.length === 0 && (
          <div
            role="status"
            aria-label="Loading imagery"
            className="flex items-center gap-3 py-2"
          >
            {[1, 2, 3, 4, 5].map((i) => (
              <div
                key={i}
                className="flex flex-col items-center gap-1 shrink-0"
              >
                <div
                  className="w-16 h-16 rounded-md bg-navy-800 animate-pulse"
                  style={{ animationDelay: `${i * 100}ms` }}
                />
                <div
                  className="h-[15px] w-10 rounded bg-navy-800/50 animate-pulse"
                  style={{ animationDelay: `${i * 100}ms` }}
                />
                <div
                  className="h-[13px] w-12 rounded bg-navy-800/30 animate-pulse"
                  style={{ animationDelay: `${i * 100}ms` }}
                />
              </div>
            ))}
          </div>
        )}

        {/* Compare mode instruction — outer div stretches to card height, pill aligned to thumbnail center */}
        {compareAwaiting && (
          <div className="self-stretch shrink-0 flex items-center pb-[30px]">
            <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-full border border-dashed border-amber-500/30 bg-amber-500/5">
              <span className="relative flex h-1.5 w-1.5">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-amber-400 opacity-75" />
                <span className="relative inline-flex rounded-full h-1.5 w-1.5 bg-amber-400" />
              </span>
              <span className="text-[10px] text-amber-400/80 whitespace-nowrap">
                {compareSlotsSelected === 0
                  ? "Select two images"
                  : "Select a second image"}
              </span>
            </div>
          </div>
        )}

        <AnimatePresence initial={false}>
          {items.map((item) =>
            item.kind === "imagery" ? (
              <SnapshotCard
                key={`img-${item.data.id}`}
                snapshot={item.data}
                isSelected={selectedSnapshot?.id === item.data.id}
                onSelect={handleSnapshotClick}
                compareAwaiting={
                  compareAwaiting &&
                  compareSnapshots[0]?.id !== item.data.id &&
                  compareSnapshots[1]?.id !== item.data.id
                }
                compareSlot={
                  compareMode
                    ? compareSnapshots[0]?.id === item.data.id
                      ? "A"
                      : compareSnapshots[1]?.id === item.data.id
                        ? "B"
                        : null
                    : null
                }
              />
            ) : (
              <EventCard
                key={`evt-${item.data.id}`}
                event={item.data}
                isSelected={selectedEvent?.id === item.data.id}
                onSelect={(evt) =>
                  setSelectedEvent(selectedEvent?.id === evt.id ? null : evt)
                }
              />
            ),
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}

// ── Snapshot card ─────────────────────────────────────────────────────────────

interface SnapshotCardProps {
  snapshot: ImagerySnapshot;
  isSelected: boolean;
  onSelect: (snap: ImagerySnapshot) => void;
  compareSlot?: "A" | "B" | null;
  compareAwaiting?: boolean;
}

function SnapshotCard({
  snapshot,
  isSelected,
  onSelect,
  compareSlot,
  compareAwaiting,
}: SnapshotCardProps) {
  // The failure belongs to a scene, not to the card: a card is mounted per
  // row id and outlives the scene it first showed (TM-4).
  const scene = snapshot.scene_key ?? snapshot.thumbnail_url;
  const [failedScene, setFailedScene] = useState<string | null>(null);
  const imgError = failedScene != null && failedScene === scene;
  const source = snapshot.source;
  const isTopo = source === "usgs_topo";

  return (
    <motion.button
      data-snapshot-id={snapshot.id}
      layout
      initial={{ opacity: 0, scale: 0.9 }}
      animate={{ opacity: 1, scale: 1 }}
      exit={{ opacity: 0, scale: 0.9 }}
      transition={{ duration: 0.2 }}
      onClick={() => onSelect(snapshot)}
      aria-label={`${SOURCE_LABELS[source]} ${
        isTopo
          ? formatPublicationYear(snapshot.capture_date).toLowerCase()
          : snapshot.capture_date
      }`}
      aria-pressed={isSelected || compareSlot != null}
      className={`relative flex flex-col items-center gap-1 shrink-0 group focus:outline-none`}
      title={
        isTopo
          ? `${SOURCE_LABELS[source]} \u00b7 ${formatPublicationYear(
              snapshot.capture_date,
            )} \u00b7 ${TOPO_DATE_CAVEAT}`
          : `${SOURCE_LABELS[source]} \u00b7 ${snapshot.capture_date}${
              snapshot.cloud_cover_pct != null
                ? ` \u00b7 ${snapshot.cloud_cover_pct.toFixed(0)}% cloud`
                : ""
            }`
      }
    >
      {/* Thumbnail */}
      <div
        className={`relative w-16 h-16 rounded-md overflow-hidden transition-all duration-150 ${
          compareSlot
            ? "ring-2 ring-amber-400 ring-offset-1 ring-offset-navy-950"
            : compareAwaiting
              ? "ring-2 ring-amber-500/40 group-hover:ring-amber-400/70"
              : isSelected
                ? "ring-2 ring-amber-400 ring-offset-1 ring-offset-navy-950"
                : isTopo
                  ? "ring-1 ring-amber-800/60 group-hover:ring-amber-700/80"
                  : "ring-1 ring-navy-700 group-hover:ring-navy-500"
        }`}
      >
        {snapshot.thumbnail_url && !imgError ? (
          <img
            src={snapshot.thumbnail_url}
            alt={`${source} ${snapshot.capture_date}`}
            className="w-full h-full object-cover"
            loading="lazy"
            decoding="async"
            onError={() => setFailedScene(scene)}
          />
        ) : (
          <div
            className={`w-full h-full flex flex-col items-center justify-center gap-0.5 ${isTopo ? "bg-amber-950/40" : "bg-navy-800"}`}
          >
            {isTopo && <Map size={14} className="text-amber-600/70" />}
            <span
              className={`text-[9px] font-mono leading-tight text-center px-1 ${isTopo ? "text-amber-600/70" : "text-slate-500"}`}
            >
              {snapshot.capture_date.slice(0, 4)}
            </span>
          </div>
        )}

        {/* Selected overlay */}
        {isSelected && (
          <div className="absolute inset-0 bg-amber-400/10 pointer-events-none" />
        )}

        {/* Compare slot badge */}
        {compareSlot && (
          <div className="absolute top-0.5 right-0.5 w-4 h-4 rounded-full bg-amber-500 flex items-center justify-center">
            <span className="text-[8px] font-bold text-navy-950">
              {compareSlot}
            </span>
          </div>
        )}
      </div>

      {/* Source badge */}
      <span
        className={`px-1.5 py-0.5 rounded text-[10px] md:text-[9px] font-medium leading-none ${SOURCE_COLORS[source]}`}
      >
        {SOURCE_LABELS[source]}
      </span>

      {/* Date label */}
      <span className="text-[10px] md:text-[9px] font-mono text-slate-500 leading-none">
        {isTopo
          ? formatPublicationYear(snapshot.capture_date)
          : formatDate(snapshot.capture_date)}
      </span>
    </motion.button>
  );
}

// ── Event card ────────────────────────────────────────────────────────────────

interface EventCardProps {
  event: PropertyEvent;
  isSelected: boolean;
  onSelect: (event: PropertyEvent) => void;
}

function EventCard({ event, isSelected, onSelect }: EventCardProps) {
  const config =
    EVENT_TYPE_CONFIG[event.event_type] ?? EVENT_TYPE_CONFIG.permit_other;
  const Icon = config.icon;

  return (
    <motion.button
      layout
      initial={{ opacity: 0, scale: 0.9 }}
      animate={{ opacity: 1, scale: 1 }}
      exit={{ opacity: 0, scale: 0.9 }}
      transition={{ duration: 0.2 }}
      onClick={() => onSelect(event)}
      className="relative flex flex-col items-center gap-1 shrink-0 group focus:outline-none"
      title={event.description ?? config.label}
    >
      {/* Icon card */}
      <div
        className={`relative w-16 h-16 rounded-md overflow-hidden transition-all duration-150 flex flex-col items-center justify-center gap-1 ${
          isSelected
            ? "ring-2 ring-amber-400 ring-offset-1 ring-offset-navy-950 bg-navy-800"
            : "ring-1 ring-navy-700 group-hover:ring-navy-500 bg-navy-850"
        }`}
        style={{ backgroundColor: isSelected ? undefined : "rgb(20 27 45)" }}
      >
        <Icon size={18} className="text-slate-300" />
        {event.event_type === "sale" && event.sale_price ? (
          <span className="text-[9px] font-mono font-bold text-amber-400 leading-none">
            {formatPrice(event.sale_price)}
          </span>
        ) : (
          <span className="text-[8px] text-slate-500 leading-none text-center px-0.5">
            {config.label}
          </span>
        )}
      </div>

      {/* Event type badge */}
      <span
        className={`px-1.5 py-0.5 rounded text-[10px] md:text-[9px] font-medium leading-none ${config.color}`}
      >
        {config.label}
      </span>

      {/* Date label */}
      <span className="text-[10px] md:text-[9px] font-mono text-slate-500 leading-none">
        {event.event_date ? formatDate(event.event_date) : "No date"}
      </span>
    </motion.button>
  );
}
