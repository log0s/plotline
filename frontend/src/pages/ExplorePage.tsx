/**
 * ExplorePage — full timeline view for a parcel.
 *
 * Parcel, imagery, and timeline status are fetched via React Query
 * (see src/hooks/queries.ts). A parcel that lands here with no existing
 * imagery triggers a fresh timeline job.
 */
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { AnimatePresence, motion, useMotionValue } from "framer-motion";
import {
  useLocation,
  useNavigate,
  useParams,
  useSearchParams,
} from "react-router-dom";
import { CompareView } from "../components/CompareView";
import { ErrorBoundary } from "../components/ErrorBoundary";
import { MapView } from "../components/MapView";
import { MobileBottomSheet } from "../components/MobileBottomSheet";
import { ParcelInfo } from "../components/ParcelInfo";
import { Timeline } from "../components/Timeline";
import { useIsMobile } from "../hooks/useMediaQuery";
import {
  useImageryQuery,
  useParcelQuery,
  useRunAboveQuery,
  useTimelineRequestQuery,
  useTriggerTimelineMutation,
} from "../hooks/queries";
import { ApiRequestError } from "../api/client";
import { useAppStore } from "../store";
import type { ImagerySnapshot } from "../types";
import {
  isTimelineDelivered,
  isTimelineTerminal,
} from "../utils/timelineStatus";

export default function ExplorePage() {
  const { parcelId } = useParams<{ parcelId: string }>();
  const location = useLocation();
  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();

  const { setSelectedSnapshot, compareMode, selectedEvent } = useAppStore();
  const isMobile = useIsMobile();
  const sheetY = useMotionValue(9999);

  // The run the page follows comes from either:
  //   (a) a search: the geocode answer, carried in history state
  //   (b) the trigger this page sent, when it arrived without one
  // Either answer can also name a run in flight above that one (RT-1).
  const nav = location.state as {
    timelineRequestId?: string | null;
    refreshRequestId?: string | null;
  } | null;
  const navTimelineRequestId = nav?.timelineRequestId ?? null;
  const trigger = useTriggerTimelineMutation();
  const { mutate: sendTrigger, reset: forgetTrigger } = trigger;
  const triggered = trigger.data ?? null;
  const triggeredRequestId = triggered?.timeline_request_id ?? null;
  // Set by the first refusal and kept through the automatic tries, so the
  // page says what the API said while it waits to ask again.
  const triggerRefusal = trigger.failureReason;
  // `?? null`: an API older than the field does not send it.
  const refreshRequestId = triggered
    ? (triggered.refresh_request_id ?? null)
    : (nav?.refreshRequestId ?? null);
  const [runWasInFlight, setRunWasInFlight] = useState(false);

  const queryClient = useQueryClient();
  const parcelQuery = useParcelQuery(parcelId);
  const timelineRequestQuery = useTimelineRequestQuery(
    triggeredRequestId ?? navTimelineRequestId,
  );

  // History state survives a reload, so a page can arrive holding the id of
  // a run that has already failed. The page drops it and asks the trigger,
  // which is what makes "Refresh the page to try again" true (NV-28). The
  // trigger starts a run, or answers with the failed one when the parcel is
  // waiting out its failures (RT-3); a run the trigger named is kept, and
  // the timeline then says when a refresh will try again. A run that fails
  // while the page watches is kept too: that is the failure to show.
  const arrivedOnFailedRun =
    triggeredRequestId == null &&
    timelineRequestQuery.data?.status === "failed" &&
    !runWasInFlight;
  const timelineRequestId = arrivedOnFailedRun
    ? null
    : (triggeredRequestId ?? navTimelineRequestId);
  const timelineStatus = arrivedOnFailedRun
    ? null
    : (timelineRequestQuery.data ?? null);
  const runStatus = timelineStatus?.status;

  const timelineActive =
    timelineRequestId != null &&
    !timelineRequestQuery.isError &&
    !isTimelineTerminal(runStatus);
  const imageryQuery = useImageryQuery(parcelId, timelineActive);

  // A parcel change clears what the last parcel left behind. This effect is
  // declared above every effect that selects a snapshot or asks for the run:
  // effects run in declaration order, and a page mounted with its list
  // already cached has rows on the first render, so a reset that ran last
  // undid the selection and sent the trigger twice (NV-29). Compare mode and
  // its two snapshots live in the store too, and outlive the page (NV-27).
  const triggeredForRef = useRef<string | null>(null);
  const autoSelectedForRef = useRef<string | null>(null);
  const snapParamApplied = useRef(false);
  useEffect(() => {
    autoSelectedForRef.current = null;
    triggeredForRef.current = null;
    snapParamApplied.current = false;
    setRunWasInFlight(false);
    forgetTrigger();
    useAppStore.getState().reset();
  }, [parcelId, forgetTrigger]);

  // A page that arrived without a run asks for one: the trigger answers with
  // the parcel's finished run, or starts one. It waits for the parcel and
  // for nothing else. It used to wait for the imagery list, so a list that
  // was refused also meant no run was ever asked for (NV-31).
  const parcelLoaded = parcelQuery.isSuccess;
  useEffect(() => {
    if (!parcelId || !parcelLoaded) return;
    if (triggeredForRef.current === parcelId) return;
    if (timelineRequestId) return;
    triggeredForRef.current = parcelId;
    sendTrigger(parcelId);
  }, [parcelId, parcelLoaded, timelineRequestId, sendTrigger]);

  // No run yet and no refusal: the trigger is unsent or unanswered.
  const awaitingRun = timelineRequestId == null && triggerRefusal == null;

  // Census and property records wait for the run the page follows (NV-26).
  // "No run to wait on" used to open this gate, and it was also true whenever
  // the page did not know the run yet: before the trigger answered, or after
  // a card click dropped the id. A mid-run answer was then kept as fresh.
  // A refused trigger opens it: there is no run to learn of, so the page
  // shows what is on file.
  const recordsEnabled =
    isTimelineDelivered(runStatus) || triggerRefusal != null;

  const reloadRecords = useCallback(() => {
    for (const key of ["demographics", "propertyEvents"]) {
      void queryClient.invalidateQueries({ queryKey: [key, parcelId] });
    }
  }, [queryClient, parcelId]);

  useEffect(() => {
    if (runStatus === "queued" || runStatus === "processing") {
      setRunWasInFlight(true);
      return;
    }
    if (!isTimelineDelivered(runStatus)) return;
    // Records held from before a run this page watched finish are from
    // before it (NV-26).
    if (runWasInFlight) reloadRecords();
    const t = setTimeout(() => {
      // A list that has just been refused is not asked for again by this:
      // the refusal is showing, with its own tries and its control.
      const list = queryClient.getQueryState(["imagery", parcelId]);
      if (list?.status !== "error") void imageryQuery.refetch();
    }, 500);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- only re-run when status transitions, not on every refetch identity change
  }, [runStatus]);

  // A run in flight above the finished one: a backfill, a heal. The page
  // already shows everything the finished run serves, so nothing waits on
  // this one and nothing is drawn for it. When it ends, however it ends, the
  // list and the records are asked for again, once (RT-1). Queries that hold
  // an answer keep showing it while they ask.
  const runAboveStatus = useRunAboveQuery(refreshRequestId).data?.status;
  useEffect(() => {
    if (!refreshRequestId || !isTimelineTerminal(runAboveStatus)) return;
    void imageryQuery.refetch();
    reloadRecords();
    // eslint-disable-next-line react-hooks/exhaustive-deps -- runs when the run above changes state, not when a refetch changes the query's identity
  }, [refreshRequestId, runAboveStatus]);

  const snapshots = useMemo(
    () => imageryQuery.data?.snapshots ?? [],
    [imageryQuery.data],
  );
  // Rows the list left out because it could not sign them just now (NV-10).
  const withheld = imageryQuery.data?.withheld ?? 0;

  // The store holds copies of rows. Each new list replaces them (TM-1).
  // Declared above the effects that select, so a first selection is made
  // from the list it is synced against.
  const listAnswered = imageryQuery.data != null;
  useEffect(() => {
    if (listAnswered) useAppStore.getState().syncSnapshots(snapshots);
  }, [listAnswered, snapshots]);

  const imageryLoading = imageryQuery.isLoading;
  // "None found" and a count of zero are claims about an answer (NV-31).
  const imageryLoaded = imageryQuery.isSuccess;
  // Set by the first failed try and kept through the automatic ones.
  const imageryProblem = imageryQuery.failureReason;

  // Auto-select the most recent NAIP snapshot (or most recent overall)
  // the first time snapshots arrive for this parcel.
  useEffect(() => {
    if (!parcelId) return;
    if (autoSelectedForRef.current === parcelId) return;
    if (snapshots.length === 0) return;
    autoSelectedForRef.current = parcelId;
    // If a ?snap= deep-link is present, that effect wins.
    if (searchParams.get("snap")) return;
    const latest =
      snapshots.filter((s) => s.source === "naip").at(-1) ??
      snapshots.at(-1) ??
      null;
    if (latest) setSelectedSnapshot(latest);
  }, [parcelId, snapshots, setSelectedSnapshot, searchParams]);

  // Apply ?snap= query param on initial load (deep link support).
  useEffect(() => {
    if (snapParamApplied.current || snapshots.length === 0) return;
    const snapId = searchParams.get("snap");
    if (!snapId) return;
    const match = snapshots.find((s) => s.id === snapId);
    if (match) {
      setSelectedSnapshot(match);
      snapParamApplied.current = true;
    }
  }, [snapshots]); // eslint-disable-line react-hooks/exhaustive-deps -- one-shot deep-link apply; including setSelectedSnapshot/searchParams would re-trigger

  // User-driven snapshot selection: updates store AND URL.
  // Auto-select and deep-link paths bypass this and only touch store state,
  // so the URL only reflects explicit user intent.
  const handleSnapshotSelect = useCallback(
    (snap: ImagerySnapshot | null) => {
      setSelectedSnapshot(snap);
      setSearchParams(
        (prev) => {
          const next = new URLSearchParams(prev);
          if (snap) next.set("snap", snap.id);
          else next.delete("snap");
          return next;
        },
        // The run's id rides in history state. A navigation that names no
        // state clears it, and the page then forgot the run it was following
        // (NV-26).
        { replace: true, state: location.state as unknown },
      );
    },
    [setSelectedSnapshot, setSearchParams, location.state],
  );

  const parcel = parcelQuery.data ?? null;
  const parcelProblem = parcelQuery.failureReason;

  // "Not found" is a 404, or the 422 an id that is not a UUID gets: neither
  // can be asked again to any purpose (ES-7). Every other failed load says
  // what failed, from its first failure, and can be tried again once the
  // automatic tries are spent (NV-31).
  if (parcelProblem && !parcel) {
    const notFound =
      parcelProblem instanceof ApiRequestError &&
      [404, 422].includes(parcelProblem.status);
    return (
      <div className="flex flex-col items-center justify-center min-h-dvh px-4">
        <h2 className="text-2xl font-bold text-white mb-4">
          {notFound ? "Parcel not found" : "Could not load this location"}
        </h2>
        <p className="text-slate-400 mb-6">{parcelProblem.message}</p>
        <div className="flex gap-3">
          {!notFound && parcelQuery.isError && (
            <button
              onClick={() => void parcelQuery.refetch()}
              className="px-4 py-2 rounded-xl bg-amber-500 hover:bg-amber-400 text-navy-950 font-medium transition-colors"
            >
              Try again
            </button>
          )}
          <button
            onClick={() => void navigate("/")}
            className="px-4 py-2 rounded-xl bg-amber-500 hover:bg-amber-400 text-navy-950 font-medium transition-colors"
          >
            Search a different address
          </button>
        </div>
      </div>
    );
  }

  if (parcelQuery.isLoading || !parcel) {
    return (
      <div className="flex items-center justify-center min-h-dvh">
        <div className="flex items-center gap-3 text-slate-400">
          <svg
            className="animate-spin w-5 h-5 text-amber-400"
            fill="none"
            viewBox="0 0 24 24"
          >
            <circle
              className="opacity-25"
              cx="12"
              cy="12"
              r="10"
              stroke="currentColor"
              strokeWidth="4"
            />
            <path
              className="opacity-75"
              fill="currentColor"
              d="M4 12a8 8 0 018-8v8z"
            />
          </svg>
          <span>Loading parcel...</span>
        </div>
      </div>
    );
  }

  return (
    <motion.div
      key="map"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.4 }}
      className="relative w-full h-dvh flex flex-col"
    >
      <div className="relative flex-1 min-h-0 overflow-hidden md:overflow-visible">
        <ErrorBoundary
          fallback={
            <div className="flex flex-col items-center justify-center min-h-[300px] px-4">
              <h2 className="text-xl font-bold text-white mb-2">
                Map failed to load
              </h2>
              <p className="text-sm text-slate-400 text-center max-w-md">
                The map encountered an error. Try refreshing the page.
              </p>
            </div>
          }
        >
          {compareMode ? (
            <CompareView parcel={parcel} />
          ) : (
            <MapView parcel={parcel} sheetY={isMobile ? sheetY : undefined} />
          )}
        </ErrorBoundary>

        <button
          onClick={() => {
            useAppStore.getState().reset();
            void navigate("/");
          }}
          className="absolute top-4 left-4 z-10 flex items-center gap-2 px-3 py-2 rounded-xl bg-navy-900/90 backdrop-blur-sm border border-navy-700/60 hover:border-amber-500/40 transition-colors"
          title="Back to search"
        >
          <svg
            className="w-4 h-4 text-amber-400"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={2}
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M15 19l-7-7 7-7"
            />
          </svg>
          <span className="text-sm font-semibold text-white">
            Plot<span className="text-amber-400">line</span>
          </span>
        </button>

        {!compareMode && !isMobile && (
          <AnimatePresence>
            <ParcelInfo
              key={parcel.parcel_id}
              parcel={parcel}
              timelineRequestId={timelineRequestId}
              timelineStatus={timelineStatus}
              snapshots={snapshots}
              imageryLoading={imageryLoading}
              imageryLoaded={imageryLoaded}
              recordsEnabled={recordsEnabled}
            />
          </AnimatePresence>
        )}

        {!compareMode && isMobile && (
          <MobileBottomSheet
            expandTrigger={selectedEvent}
            y={sheetY}
            resetKey={parcel.parcel_id}
          >
            <ParcelInfo
              key={parcel.parcel_id}
              parcel={parcel}
              timelineRequestId={timelineRequestId}
              timelineStatus={timelineStatus}
              snapshots={snapshots}
              imageryLoading={imageryLoading}
              imageryLoaded={imageryLoaded}
              recordsEnabled={recordsEnabled}
            />
          </MobileBottomSheet>
        )}
      </div>

      <div className="border-t border-navy-700/60">
        {imageryProblem && (
          <div
            role="alert"
            className="flex items-center gap-2 px-4 py-2 text-xs text-red-400 bg-red-500/5 border-b border-red-500/10"
          >
            <span className="w-2 h-2 rounded-full bg-red-400 shrink-0" />
            <span>Could not load imagery: {imageryProblem.message}</span>
            {imageryQuery.isError && (
              <button
                type="button"
                onClick={() => void imageryQuery.refetch()}
                className="underline hover:text-red-300"
              >
                Try again
              </button>
            )}
          </div>
        )}
        {withheld > 0 && (
          // A notice, and no poll: the list is asked again when the visitor
          // says so, and at the moments it is asked again anyway.
          <div
            role="status"
            className="flex items-center gap-2 px-4 py-2 text-xs text-slate-400 border-b border-navy-800/60"
          >
            <span className="w-1.5 h-1.5 rounded-full bg-amber-400/60 shrink-0" />
            <span>
              {withheld} image{withheld !== 1 ? "s" : ""} could not be loaded
              right now.
            </span>
            <button
              type="button"
              onClick={() => void imageryQuery.refetch()}
              className="underline hover:text-white"
            >
              Try again
            </button>
          </div>
        )}
        {triggerRefusal && (
          <div
            role="alert"
            className="flex items-center gap-2 px-4 py-2 text-xs text-red-400 bg-red-500/5 border-b border-red-500/10"
          >
            <span className="w-2 h-2 rounded-full bg-red-400 shrink-0" />
            <span>Could not start timeline: {triggerRefusal.message}</span>
            {trigger.isError && (
              <button
                type="button"
                onClick={() => sendTrigger(parcel.parcel_id)}
                className="underline hover:text-red-300"
              >
                Try again
              </button>
            )}
          </div>
        )}
        <Timeline
          parcelId={parcel.parcel_id}
          snapshots={snapshots}
          timelineRequestId={timelineRequestId}
          timelineStatus={timelineStatus}
          imageryLoading={imageryLoading}
          imageryLoaded={imageryLoaded}
          awaitingRun={awaitingRun}
          recordsEnabled={recordsEnabled}
          onSnapshotSelect={handleSnapshotSelect}
        />
      </div>
    </motion.div>
  );
}
