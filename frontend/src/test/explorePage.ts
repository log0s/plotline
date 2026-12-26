/**
 * Mounts the app at a route, as main.tsx does: the real route table, the
 * real query client defaults, and the API answered by `fakeApi`.
 *
 * Tests built on this find things by role and accessible name, and assert on
 * the requests the page sends. Nothing here knows a class name or where an
 * element sits in the tree.
 */
import { QueryClientProvider } from "@tanstack/react-query";
import { act, render } from "@testing-library/react";
import { MotionGlobalConfig } from "framer-motion";
import { createElement } from "react";
import { createMemoryRouter, RouterProvider } from "react-router-dom";
import { vi } from "vitest";
import { createQueryClient } from "../queryClient";
import { routes } from "../router";
import { useAppStore } from "../store";
import type {
  ImageryListResponse,
  ImagerySnapshot,
  TimelineRequest,
  TimelineRequestTask,
} from "../types";
import { demographicsStapleton } from "./fixtures/demographics-stapleton";
import { eventsStapleton } from "./fixtures/events-stapleton";
import { imageryStapleton } from "./fixtures/imagery-stapleton";
import { parcelStapleton } from "./fixtures/parcel-stapleton";
import { timelinePropertyCompleteZero } from "./fixtures/timeline-property-complete-zero";
import { triggerStapleton } from "./fixtures/trigger-stapleton";
import { installFakeApi, json, type FakeApi } from "./fakeApi";
import { resetMaps } from "./maplibreStub";

// Exit and enter animations would otherwise hold a route change open for as
// long as they run.
MotionGlobalConfig.skipAnimations = true;

export const PARCEL = parcelStapleton.id;
/** The parcel's finished full run: the id the search and the trigger name. */
export const RUN = triggerStapleton.timeline_request_id;
/** A run started after that one failed. Not a captured id. */
export const NEW_RUN = "5d7c1a52-3c44-4f0e-8a51-7b6e0c9d2e11";
/** A run in flight above it. Not a captured id: no capture had one. */
export const RUN_ABOVE = "0b2f6f4e-6f0b-4e6c-9d0c-5a1c2d3e4f50";

const captured = imageryStapleton.snapshots as unknown as ImagerySnapshot[];

/** The first captured row of each kind, by capture date. */
export const TOPO = captured.find((s) => s.source === "usgs_topo")!;
export const LANDSAT = captured.find((s) => s.source === "landsat")!;
export const NAIP_OLD = captured.filter((s) => s.source === "naip").at(0)!;
export const NAIP_NEW = captured.filter((s) => s.source === "naip").at(-1)!;

export function imageryList(
  snapshots: ImagerySnapshot[],
  withheld = 0,
  parcelId: string = PARCEL,
): ImageryListResponse {
  return { parcel_id: parcelId, snapshots, withheld };
}

/** A timeline request in a given state, on the captured task rows. */
export function run(
  id: string,
  status: TimelineRequest["status"],
  overrides: Partial<TimelineRequest> = {},
): TimelineRequest {
  const base = timelinePropertyCompleteZero as unknown as TimelineRequest;
  const finished = status !== "queued" && status !== "processing";
  return {
    ...base,
    id,
    parcel_id: PARCEL,
    status,
    // A run in flight is polled only while it is young, so it is born now.
    created_at: finished ? base.created_at : new Date().toISOString(),
    completed_at: finished ? base.completed_at : null,
    tasks: finished
      ? base.tasks
      : base.tasks.map(
          (task): TimelineRequestTask => ({
            ...task,
            status: "processing",
            completed_at: null,
          }),
        ),
    ...overrides,
  };
}

/** The API's own sentences, as backend/app sends them. */
export const SAYS = {
  /** GET /parcels/{id}/imagery, 503: rows exist and none could be signed. */
  unsigned:
    "This location has imagery, but it could not be prepared for viewing right now. Please try again shortly.",
  /** POST /parcels/{id}/timeline, 503: admission is refusing new runs. */
  paused:
    "Plotline is busy right now and new address searches are paused. Existing timelines are still available \u2014 please try again in a few minutes.",
  /** Any rate-limited route, 429. It carries no Retry-After. */
  rateLimited:
    "Too many requests \u2014 please slow down and try again shortly.",
} as const;

/** A second parcel, for tests that leave one page for another. */
export const OTHER_PARCEL = "e032a469-d6c9-49d6-927e-e26779cea3a6";
export const OTHER_RUN = "7090d5ad-d252-44ea-8010-3ddfb32592e3";
/** Its rows: the same pictures under ids of their own. */
export const OTHER_ROWS: ImagerySnapshot[] = [TOPO, LANDSAT, NAIP_NEW].map(
  (row, i) => ({ ...row, id: `0000000${i}-0000-4000-8000-00000000000${i}` }),
);

export interface ParcelStubs {
  parcelId?: string;
  runId?: string;
  snapshots?: ImagerySnapshot[];
}

/**
 * A parcel that is finished and healthy: every route the page asks for
 * answers. A test replaces the routes its case is about.
 */
export function stubFinishedParcel(
  api: FakeApi,
  {
    parcelId = PARCEL,
    runId = RUN,
    snapshots = [TOPO, LANDSAT, NAIP_OLD, NAIP_NEW],
  }: ParcelStubs = {},
): void {
  api.on(
    "GET",
    `/parcels/${parcelId}`,
    json({ ...parcelStapleton, id: parcelId }),
  );
  api.on(
    "GET",
    `/parcels/${parcelId}/imagery`,
    json(imageryList(snapshots, 0, parcelId)),
  );
  api.on(
    "POST",
    `/parcels/${parcelId}/timeline`,
    json(
      { timeline_request_id: runId, refresh_request_id: null },
      { status: 202 },
    ),
  );
  api.on(
    "GET",
    `/timeline-requests/${runId}`,
    json(run(runId, "complete", { parcel_id: parcelId })),
  );
  api.on(
    "GET",
    `/parcels/${parcelId}/demographics`,
    json({ ...demographicsStapleton, parcel_id: parcelId }),
  );
  api.on(
    "GET",
    `/parcels/${parcelId}/events`,
    json({ ...eventsStapleton, parcel_id: parcelId }),
  );
}

/** Call from `beforeEach`. Returns the API the page will talk to. */
export function setUpPage(): FakeApi {
  // The page's clock is faked: polls, retries and delays. setImmediate is
  // left real, because a Response body is read on the real event loop.
  vi.useFakeTimers({
    shouldAdvanceTime: true,
    toFake: [
      "setTimeout",
      "clearTimeout",
      "setInterval",
      "clearInterval",
      "Date",
    ],
  });
  // MapView asks a canvas for WebGL before it builds a map.
  vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue(
    {} as never,
  );
  const api = installFakeApi();
  api.on("POST", /^\/imagery\/[^/]+\/warmup$/, json({}));
  api.on("GET", "/featured", json({ locations: [] }));
  return api;
}

/** Call from `afterEach`. */
export function tearDownPage(): void {
  vi.useRealTimers();
  vi.unstubAllGlobals();
  resetMaps();
  useAppStore.getState().reset();
}

type Entry = string | { pathname: string; search?: string; state?: unknown };

/** Open the app with `entries` as its history, on the last one. */
export function openApp(entries: Entry[]) {
  const router = createMemoryRouter(routes, { initialEntries: entries });
  const queryClient = createQueryClient();
  const view = render(
    createElement(
      QueryClientProvider,
      { client: queryClient },
      createElement(RouterProvider, { router }),
    ),
  );
  return { router, queryClient, ...view };
}

// Node's, which the DOM typings do not declare.
const realTurn = (
  globalThis as unknown as { setImmediate: (fn: () => void) => void }
).setImmediate;

/**
 * Let `ms` of the page's own clock pass: polls, retries, delayed refetches.
 *
 * In slices, each its own `act` with a turn of the real event loop: an
 * answer leads to a render that leads to the next request with no timer in
 * between. React renders when an `act` ends, and reading a Response body
 * takes a real turn.
 */
export async function pass(ms: number): Promise<void> {
  const slices = 40;
  for (let i = 0; i < slices; i++) {
    await act(async () => {
      await vi.advanceTimersByTimeAsync(ms / slices);
      await new Promise<void>((resolve) => realTurn(resolve));
    });
  }
}
