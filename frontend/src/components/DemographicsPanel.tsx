import { motion } from "framer-motion";
import { useDemographicsQuery, usePropertyEventsQuery } from "../hooks/queries";
import { useAppStore } from "../store";
import { HousingChart } from "./demographics/HousingChart";
import { IncomeValueChart } from "./demographics/IncomeValueChart";
import { NeighborhoodSnapshot } from "./demographics/NeighborhoodSnapshot";
import { PopulationChart } from "./demographics/PopulationChart";
import { PriceHistoryChart } from "./demographics/PriceHistoryChart";
import { NotCoveredBanner } from "./demographics/NotCoveredBanner";
import { UnsupportedCountyBanner } from "./demographics/UnsupportedCountyBanner";

import type { TaskCoverage, TimelineRequestTask } from "../types";

type TaskStatus = TimelineRequestTask["status"];

interface DemographicsPanelProps {
  parcelId: string;
  enabled: boolean;
  /** The run the page follows failed, so the records will not be asked for
   * on this visit. */
  runFailed?: boolean;
  /** Per-source task status, when the timeline reported one. Undefined means
   * there's no run to wait on — treat it as settled, not pending. */
  censusStatus?: TaskStatus;
  propertyStatus?: TaskStatus;
  /** Whether the county adapter was the authority for this address at all.
   * "not_covered" is neither zero records nor an error, and must not be
   * rendered as either. */
  propertyCoverage?: TaskCoverage | null;
  /** The property task's error_message, which names the county and city for
   * the not-covered case. */
  propertyMessage?: string | null;
  compact?: boolean;
}

const isPending = (status?: TaskStatus) =>
  status === "queued" || status === "processing";

export function DemographicsPanel({
  parcelId,
  enabled,
  runFailed,
  censusStatus,
  propertyStatus,
  propertyCoverage,
  propertyMessage,
  compact,
}: DemographicsPanelProps) {
  const selectedYear = useAppStore((s) => s.selectedYear);
  const {
    data: demographics,
    isLoading: demographicsLoading,
    isError: demoFailed,
    error: demoError,
  } = useDemographicsQuery(parcelId, enabled);
  const {
    data: propertyEvents,
    isSuccess: eventsLoaded,
    isError: eventsFailed,
    error: eventsError,
  } = usePropertyEventsQuery(parcelId, enabled);

  const hasDemo = demographics && demographics.snapshots.length > 0;
  const hasPropertyData = propertyEvents && propertyEvents.events.length > 0;
  const showUnsupported = propertyEvents && !propertyEvents.supported;
  const nothingToShow = !hasDemo && !hasPropertyData && !showUnsupported;

  const stillProcessing = isPending(censusStatus) || isPending(propertyStatus);
  const sourcesFailed =
    runFailed || censusStatus === "failed" || propertyStatus === "failed";
  // Not asked, and nothing known that says it will not be: the page is still
  // finding out which run to wait for.
  const notAskedYet = !enabled && !stillProcessing && !sourcesFailed;
  // Asked, and one answer is still out. "No records found" is a claim about
  // both answers (NV-31).
  const answerPending =
    enabled && nothingToShow && !eventsLoaded && !eventsFailed;

  if (demographicsLoading || notAskedYet || answerPending) {
    return (
      <div
        role="status"
        aria-label="Loading census and property records"
        className="flex flex-col gap-3 p-4 animate-pulse"
      >
        <div className="h-3 w-32 bg-navy-800 rounded" />
        <div className="h-32 bg-navy-800/50 rounded-lg" />
        <div className="h-32 bg-navy-800/50 rounded-lg" />
      </div>
    );
  }

  if (demoFailed && eventsFailed) {
    return (
      <div className="flex items-center gap-2 px-4 py-3 text-xs text-red-400">
        <span className="w-2 h-2 rounded-full bg-red-400 shrink-0" />
        <span>Could not load demographics or property data</span>
      </div>
    );
  }

  if (nothingToShow && !demoFailed && !eventsFailed) {
    const notCovered = propertyCoverage === "not_covered";

    return (
      <div className="flex flex-col items-center justify-center gap-3 p-6 text-center">
        <p className="text-xs text-slate-500">
          {stillProcessing ? (
            <>
              No census or property data available yet.
              <br />
              Data will appear once the timeline finishes processing.
            </>
          ) : sourcesFailed ? (
            <>
              Couldn&rsquo;t load{" "}
              {censusStatus === "failed" && propertyStatus !== "failed"
                ? "census records"
                : propertyStatus === "failed" && censusStatus !== "failed"
                  ? "property records"
                  : "census or property records"}
              .
              <br />
              We&rsquo;ll retry on your next visit.
            </>
          ) : notCovered ? (
            // "No records found" would claim we looked. We did not: the
            // county is not the permit authority for this address.
            <>No census records found for this address.</>
          ) : (
            <>No census or property records found for this address.</>
          )}
        </p>
        {notCovered && <NotCoveredBanner message={propertyMessage ?? null} />}
      </div>
    );
  }

  const snapshots = demographics?.snapshots ?? [];
  const subtitles = demographics?.subtitles ?? [];
  const notes = demographics?.notes;

  const popSubtitle = subtitles.find((s) =>
    s.toLowerCase().includes("population"),
  );
  const valueSubtitle = subtitles.find((s) =>
    s.toLowerCase().includes("home value"),
  );
  const ownerSubtitle = subtitles.find((s) =>
    s.toLowerCase().includes("owner"),
  );

  return (
    <div className="flex flex-col gap-4 p-4 overflow-y-auto scrollbar-thin scrollbar-thumb-navy-700 scrollbar-track-transparent">
      {demoFailed && !eventsFailed && (
        <div className="flex items-center gap-2 text-xs text-red-400">
          <span className="w-2 h-2 rounded-full bg-red-400 shrink-0" />
          <span>
            Could not load demographics: {demoError?.message ?? "unknown error"}
          </span>
        </div>
      )}
      {eventsFailed && !demoFailed && (
        <div className="flex items-center gap-2 text-xs text-red-400">
          <span className="w-2 h-2 rounded-full bg-red-400 shrink-0" />
          <span>
            Could not load property data:{" "}
            {eventsError?.message ?? "unknown error"}
          </span>
        </div>
      )}
      {/* Source fetched and failed — the data isn't coming, but the rest of
          the panel is fine, so keep this informative rather than alarming. */}
      {censusStatus === "failed" && !demoFailed && (
        <div className="flex items-center gap-2 text-xs text-slate-400">
          <span className="w-1.5 h-1.5 rounded-full bg-amber-400/60 shrink-0" />
          <span>
            Census data unavailable — we&rsquo;ll retry on your next visit.
          </span>
        </div>
      )}
      {propertyCoverage === "not_covered" && (
        <NotCoveredBanner message={propertyMessage ?? null} />
      )}
      {propertyStatus === "failed" && !eventsFailed && (
        <div className="flex items-center gap-2 text-xs text-slate-400">
          <span className="w-1.5 h-1.5 rounded-full bg-amber-400/60 shrink-0" />
          <span>
            Property records unavailable — we&rsquo;ll retry on your next visit.
          </span>
        </div>
      )}
      {subtitles.length > 0 && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="flex flex-wrap gap-2"
        >
          {subtitles.slice(0, 3).map((s) => (
            <span
              key={s}
              className="text-[10px] text-amber-400/70 bg-amber-400/5 border border-amber-400/10 rounded-full px-2.5 py-0.5"
            >
              {s}
            </span>
          ))}
        </motion.div>
      )}

      {hasPropertyData && propertyEvents && (
        <PriceHistoryChart
          propertyEvents={propertyEvents}
          selectedYear={selectedYear}
        />
      )}

      {showUnsupported && !hasPropertyData && (
        <UnsupportedCountyBanner
          county={propertyEvents?.county ?? null}
          supportedCounties={propertyEvents?.supported_counties}
        />
      )}

      {hasDemo && (
        <>
          <PopulationChart
            snapshots={snapshots}
            selectedYear={selectedYear}
            subtitle={popSubtitle}
          />

          <HousingChart
            snapshots={snapshots}
            selectedYear={selectedYear}
            subtitle={ownerSubtitle}
          />

          <IncomeValueChart
            snapshots={snapshots}
            selectedYear={selectedYear}
            subtitle={valueSubtitle}
            compact={compact}
          />

          <NeighborhoodSnapshot snapshots={snapshots} />
        </>
      )}

      {notes && (
        <p className="text-[9px] text-slate-600 leading-relaxed mt-1">
          {notes}
        </p>
      )}
    </div>
  );
}
