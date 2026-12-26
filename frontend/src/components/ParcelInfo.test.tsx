import { act, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ParcelInfo } from "./ParcelInfo";
import { renderWithProviders } from "../test/utils";
import { geocodeStapleton } from "../test/fixtures/geocode-stapleton";
import { timelinePropertyFailed } from "../test/fixtures/timeline-property-failed";
import { timelinePropertyCompleteZero } from "../test/fixtures/timeline-property-complete-zero";
import { demographicsAdams } from "../test/fixtures/demographics-adams";
import { eventsAdamsZero } from "../test/fixtures/events-adams-zero";
import { getDemographics } from "../api/demographics";
import { getPropertyEvents } from "../api/events";
import type { GeocodeResponse, TimelineRequest } from "../types";

vi.mock("../api/demographics", () => ({ getDemographics: vi.fn() }));
vi.mock("../api/events", () => ({ getPropertyEvents: vi.fn() }));

beforeEach(() => {
  vi.mocked(getDemographics).mockResolvedValue(demographicsAdams as never);
  vi.mocked(getPropertyEvents).mockResolvedValue(eventsAdamsZero as never);
});

const parcel = geocodeStapleton as unknown as GeocodeResponse;

async function renderPanel(timeline: unknown, recordsEnabled = true) {
  const result = renderWithProviders(
    <ParcelInfo
      parcel={parcel}
      timelineRequestId={null}
      timelineStatus={timeline as TimelineRequest}
      snapshots={[]}
      imageryLoading={false}
      imageryLoaded
      recordsEnabled={recordsEnabled}
    />,
  );
  // ParcelInfo mounts DemographicsPanel, whose two queries resolve on a later
  // tick. Flush them before asserting so the panel is in its settled state.
  await act(async () => {});
  return result;
}

// M11 regression — Resolved (256ed32). A source that failed must stay visible
// after the run finishes; a source that completed with nothing to report must
// not be dressed up as a failure.
describe("ParcelInfo property task states", () => {
  it("surfaces a failed property source after the timeline completes", async () => {
    await renderPanel(timelinePropertyFailed);

    expect(
      screen.getByText(/property data unavailable — we'll retry/i),
    ).toBeInTheDocument();
  });

  it("shows no issue row when the property source completed with zero items", async () => {
    await renderPanel(timelinePropertyCompleteZero);

    expect(
      screen.queryByText(/property data unavailable/i),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByText(/retry on your next visit/i),
    ).not.toBeInTheDocument();
  });
});

// M3: 'partial' is terminal and serving. Crawford County 6563dedf finished
// with naip and sentinel2 failed and four sources fine; the panel must show
// those two as unavailable and must NOT put "Timeline failed" over the rest.
describe("ParcelInfo partial timeline", () => {
  const partial = {
    ...timelinePropertyFailed,
    status: "partial",
    error_message: null,
  };

  it("does not render a partial timeline as failed", async () => {
    await renderPanel(partial);

    expect(screen.queryByText(/timeline failed/i)).not.toBeInTheDocument();
    expect(
      screen.getByText(/property data unavailable — we'll retry/i),
    ).toBeInTheDocument();
  });

  // Whether a partial run lets the records be asked for is the page's call
  // now: see "asks for both when the run is partial" in ExplorePage.test.tsx.
});

type Task = (typeof timelinePropertyFailed.tasks)[number];
const withTasks = (
  change: (task: Task) => Partial<Record<keyof Task, unknown>>,
  run: Record<string, unknown> = {},
) => ({
  ...timelinePropertyFailed,
  ...run,
  tasks: timelinePropertyFailed.tasks.map((task) => ({
    ...task,
    ...change(task),
  })),
});

// STATUS.md NV-33. The worker marks the property task `partial` when some
// of a county's queries failed and writes how many. The panel listed only
// failed and skipped tasks, so a thin history read as the whole one.
describe("ParcelInfo partial property task (NV-33)", () => {
  // The worker's sentence (backend/app/tasks/timeline.py).
  const SOME_FAILED =
    "1 of 2 Denver County property queries failed; this history may be incomplete";
  const NOT_HERE = "Property data not yet available for Weld County";

  it("lists it with the worker's message", async () => {
    await renderPanel(
      withTasks((task) =>
        task.source === "property"
          ? { status: "partial", items_found: 4, error_message: SOME_FAILED }
          : {},
      ),
    );

    expect(screen.getByText(SOME_FAILED)).toBeInTheDocument();
    expect(
      screen.queryByText(/property data unavailable/i),
    ).not.toBeInTheDocument();
  });

  it("says the data may be incomplete when the worker wrote no message", async () => {
    await renderPanel(
      withTasks((task) =>
        task.source === "property"
          ? { status: "partial", items_found: 4, error_message: null }
          : {},
      ),
    );

    expect(
      screen.getByText(/property data may be incomplete/i),
    ).toBeInTheDocument();
  });

  it("lists it beside a failed source and a skipped one", async () => {
    await renderPanel(
      withTasks(
        (task) =>
          task.source === "property"
            ? { status: "partial", items_found: 4, error_message: SOME_FAILED }
            : task.source === "naip"
              ? { status: "failed", error_message: "STAC search failed" }
              : task.source === "census"
                ? { status: "skipped", error_message: NOT_HERE }
                : {},
        { status: "partial" },
      ),
    );

    expect(screen.getByText(SOME_FAILED)).toBeInTheDocument();
    expect(
      screen.getByText(/NAIP data unavailable — we'll retry/i),
    ).toBeInTheDocument();
    expect(screen.getByText(NOT_HERE)).toBeInTheDocument();
  });
});

// STATUS.md NV-09. Since batch 7a a run whose every attempted source failed
// is `failed` even with a skipped source beside them. The failed state has
// to read right with both kinds of row in it.
describe("ParcelInfo failed run with a skipped source (NV-09)", () => {
  const NOT_HERE = "Property data not yet available for Weld County";
  const ALL_FAILED = "All sources failed: census, landsat, naip, sentinel2";
  const failedWithSkipped = withTasks(
    (task) =>
      task.source === "property"
        ? { status: "skipped", items_found: null, error_message: NOT_HERE }
        : { status: "failed", items_found: 0, error_message: "failed" },
    { status: "failed", error_message: ALL_FAILED },
  );

  it("says the timeline failed, with the run's message", async () => {
    await renderPanel(failedWithSkipped, false);

    expect(
      screen.getByText(`Timeline failed \u2014 ${ALL_FAILED}`),
    ).toBeInTheDocument();
  });

  it("says the census records could not be loaded, and blames nothing on the skipped source", async () => {
    await renderPanel(failedWithSkipped, false);

    expect(
      screen.getByText(/Couldn\u2019t load census records/),
    ).toBeInTheDocument();
    expect(screen.queryByText(/No census/)).not.toBeInTheDocument();
    expect(
      screen.queryByText(/property data unavailable/i),
    ).not.toBeInTheDocument();
    expect(getDemographics).not.toHaveBeenCalled();
  });
});
