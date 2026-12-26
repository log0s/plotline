/**
 * The Explore page, mounted whole: route table, query client, the API
 * answered by a stub, the map by a stub.
 *
 * The restyle that follows batch 8 changes classes and structure, so nothing
 * here finds an element by either. The handles are roles, accessible names
 * and the requests the page sends. docs/audits/2026-12-explore-states/
 * REPORT.md lists the ones the restyle must keep.
 */
import { act, fireEvent, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  LANDSAT,
  NAIP_NEW,
  NAIP_OLD,
  NEW_RUN,
  OTHER_PARCEL,
  OTHER_ROWS,
  OTHER_RUN,
  PARCEL,
  RUN,
  RUN_ABOVE,
  TOPO,
  imageryList,
  openApp,
  pass,
  run,
  setUpPage,
  stubFinishedParcel,
  tearDownPage,
} from "../test/explorePage";
import { held, json, refusal, type FakeApi } from "../test/fakeApi";
import { SOURCE_LABELS } from "../constants";
import type { ImagerySnapshot } from "../types";
import { geocodeStapleton } from "../test/fixtures/geocode-stapleton";
import { shownTiles } from "../test/maplibreStub";

vi.mock("maplibre-gl", () => import("../test/maplibreStub"));

let api: FakeApi;

beforeEach(() => {
  api = setUpPage();
});

afterEach(() => {
  expect(api.unstubbed).toEqual([]);
  tearDownPage();
});

const timeline = () => screen.getByRole("region", { name: "Timeline" });
const control = (name: string) =>
  within(timeline()).getByRole("button", { name });
/** A snapshot card's accessible name: its source and its date. */
const named = (row: ImagerySnapshot) =>
  row.source === "usgs_topo"
    ? `USGS Topo published ${row.capture_date.slice(0, 4)}`
    : `${SOURCE_LABELS[row.source]} ${row.capture_date}`;
const card = (row: ImagerySnapshot) => control(named(row));
/** The names of the cards that are selected or hold a compare slot. */
const pressed = () =>
  within(timeline())
    .queryAllByRole("button", { pressed: true })
    .map((button) => button.getAttribute("aria-label"));
const tilesOf = (row: { id: string; scene_key: string | null }) =>
  `/api/v1/imagery/${row.id}/tiles/{z}/{x}/{y}?scene=${row.scene_key}`;

const TRIGGER = `/parcels/${PARCEL}/timeline`;
const IMAGERY = `/parcels/${PARCEL}/imagery`;
const DEMOGRAPHICS = `/parcels/${PARCEL}/demographics`;
const EVENTS = `/parcels/${PARCEL}/events`;
const status = (id: string) => `/timeline-requests/${id}`;
/** How many times the page has asked for the census and property records. */
const recordsAsked = () => [
  api.sent("GET", DEMOGRAPHICS).length,
  api.sent("GET", EVENTS).length,
];
/** The page as the search leaves it: the run's id rides in history state. */
const fromSearch = (state: Record<string, string | null>) => ({
  pathname: `/explore/${PARCEL}`,
  state,
});

type App = ReturnType<typeof openApp>;

/** A route change the visitor makes: a link, the back button, a search. */
async function go(app: App, to: string | number): Promise<void> {
  await act(async () => {
    await (typeof to === "number"
      ? app.router.navigate(to)
      : app.router.navigate(to));
  });
  await pass(1000);
}

async function openFinished(entries: Parameters<typeof openApp>[0]) {
  const app = openApp(entries);
  await screen.findByRole("region", { name: "Timeline" });
  await pass(1000);
  return app;
}

describe("a finished parcel opened from a link", () => {
  it("asks for the run once, selects the newest aerial and shows its tiles", async () => {
    stubFinishedParcel(api);

    openApp([`/explore/${PARCEL}`]);
    await screen.findByRole("region", { name: "Timeline" });
    await pass(1000);

    expect(api.sent("POST", `/parcels/${PARCEL}/timeline`)).toHaveLength(1);
    expect(api.sent("GET", `/timeline-requests/${RUN}`)).toHaveLength(1);
    expect(pressed()).toEqual([named(NAIP_NEW)]);
    expect(shownTiles()).toEqual([
      [
        `/api/v1/imagery/${NAIP_NEW.id}/tiles/{z}/{x}/{y}?scene=${NAIP_NEW.scene_key}`,
      ],
    ]);
  });
});

// STATUS.md NV-29. The page is mounted once per parcel. With the list already
// in the cache, the first render has rows, so the effects that select and
// that ask for the run fired before the one that resets, and the reset undid
// both.
describe("a parcel opened again while its list is still cached (NV-29)", () => {
  it("selects one snapshot", async () => {
    stubFinishedParcel(api);
    const app = await openFinished(["/", `/explore/${PARCEL}`]);
    await go(app, -1);

    await go(app, 1);

    expect(pressed()).toEqual([named(NAIP_NEW)]);
    expect(shownTiles()).toEqual([[tilesOf(NAIP_NEW)]]);
  });

  it("asks for the run once", async () => {
    stubFinishedParcel(api);
    const app = await openFinished(["/", `/explore/${PARCEL}`]);
    await go(app, -1);
    const asked = api.sent("POST", `/parcels/${PARCEL}/timeline`).length;

    await go(app, 1);

    expect(api.sent("POST", `/parcels/${PARCEL}/timeline`).length - asked).toBe(
      1,
    );
  });

  it("honors ?snap=", async () => {
    stubFinishedParcel(api);
    const app = await openFinished(["/", `/explore/${PARCEL}`]);
    await go(app, -1);

    await go(app, `/explore/${PARCEL}?snap=${LANDSAT.id}`);

    expect(pressed()).toEqual([named(LANDSAT)]);
    expect(shownTiles()).toEqual([[tilesOf(LANDSAT)]]);
  });
});

// STATUS.md NV-27. Compare mode and its two snapshots live in a store that
// outlives the page, and only the in-app back button cleared them.
describe("leaving a parcel in compare mode (NV-27)", () => {
  it("opens the next parcel out of compare mode, on its own rows", async () => {
    stubFinishedParcel(api);
    stubFinishedParcel(api, {
      parcelId: OTHER_PARCEL,
      runId: OTHER_RUN,
      snapshots: OTHER_ROWS,
    });
    const app = await openFinished(["/", `/explore/${PARCEL}`]);
    fireEvent.click(control("Compare"));
    fireEvent.click(card(TOPO));
    fireEvent.click(card(LANDSAT));
    await pass(500);
    expect(shownTiles()).toEqual([[tilesOf(TOPO)], [tilesOf(LANDSAT)]]);

    await go(app, -1);
    await go(app, `/explore/${OTHER_PARCEL}`);

    expect(control("Compare")).toHaveAttribute("aria-pressed", "false");
    expect(pressed()).toEqual([named(NAIP_NEW)]);
    expect(shownTiles()).toEqual([[tilesOf(OTHER_ROWS[2])]]);
  });
});

// STATUS.md NV-26. The records were gated on "the run is delivered, or there
// is no run to wait on", and "no run" was also true whenever the page simply
// did not know the run yet. A mid-run answer was then kept for five minutes.
describe("census and property records wait for the run (NV-26)", () => {
  it("asks for neither before the trigger has answered", async () => {
    stubFinishedParcel(api);
    const trigger = held();
    api.on("POST", TRIGGER, trigger.reply);

    openApp([`/explore/${PARCEL}`]);
    await screen.findByRole("region", { name: "Timeline" });
    await pass(1000);
    expect(pressed()).toEqual([named(NAIP_NEW)]);
    expect(recordsAsked()).toEqual([0, 0]);

    trigger.release(
      json({ timeline_request_id: RUN, refresh_request_id: null }),
    );
    await pass(1000);
    expect(recordsAsked()).toEqual([1, 1]);
  });

  it("asks for neither while the run it follows is in flight", async () => {
    stubFinishedParcel(api);
    api.on("GET", status(RUN), json(run(RUN, "processing")));

    openApp([`/explore/${PARCEL}`]);
    await screen.findByRole("region", { name: "Timeline" });
    await pass(5000);
    expect(recordsAsked()).toEqual([0, 0]);

    api.on("GET", status(RUN), json(run(RUN, "complete")));
    await pass(5000);
    expect(recordsAsked()).toEqual([1, 1]);
  });

  // M3: "partial" is terminal and serving, a timeline with a gap in it.
  it("asks for both when the run is partial", async () => {
    stubFinishedParcel(api);
    api.on("GET", status(RUN), json(run(RUN, "partial")));

    openApp([`/explore/${PARCEL}`]);
    await screen.findByRole("region", { name: "Timeline" });
    await pass(1000);

    expect(recordsAsked()).toEqual([1, 1]);
  });

  // The other way the id was lost: selecting a card rewrites the URL, and
  // the rewrite dropped the history state that carried the id.
  it("keeps the run's id when a card is selected", async () => {
    stubFinishedParcel(api);
    api.on("GET", status(RUN), json(run(RUN, "processing")));

    openApp([fromSearch({ timelineRequestId: RUN })]);
    await screen.findByRole("region", { name: "Timeline" });
    await pass(1000);
    fireEvent.click(card(LANDSAT));
    await pass(5000);

    expect(pressed()).toEqual([named(LANDSAT)]);
    expect(api.sent("POST", TRIGGER)).toHaveLength(0);
    expect(recordsAsked()).toEqual([0, 0]);
  });

  // Records the page already holds from before the run are asked for again.
  // The way to hold them: the trigger was refused, so the page showed what
  // was on file, and a later visit in the same session followed a run.
  it("asks again when the run is delivered, for records it already held", async () => {
    stubFinishedParcel(api);
    api.on("POST", TRIGGER, refusal(503, "Paused.", { "Retry-After": "120" }));
    const app = openApp(["/", `/explore/${PARCEL}`]);
    await screen.findByRole("region", { name: "Timeline" });
    await pass(1000);
    expect(recordsAsked()).toEqual([1, 1]);

    await go(app, -1);
    api.on(
      "POST",
      TRIGGER,
      json({ timeline_request_id: RUN, refresh_request_id: null }),
    );
    api.on("GET", status(RUN), json(run(RUN, "processing")));
    await go(app, 1);
    await pass(5000);
    expect(recordsAsked()).toEqual([1, 1]);

    api.on("GET", status(RUN), json(run(RUN, "complete")));
    await pass(5000);
    expect(recordsAsked()).toEqual([2, 2]);
  });
});

// STATUS.md NV-28. The failed run's id rides in history state, which a reload
// keeps. The reloaded page followed the same failed run and asked for no new
// one, so "Refresh the page to try again" was not true.
describe("a first run that failed (NV-28)", () => {
  const failed = run(RUN, "failed", {
    error_message: "All sources failed: naip, landsat",
  });

  function stubFailedParcel() {
    stubFinishedParcel(api, { snapshots: [] });
    api.on("GET", status(RUN), json(failed));
    api.on(
      "POST",
      TRIGGER,
      json({ timeline_request_id: NEW_RUN, refresh_request_id: null }),
    );
    api.on("GET", status(NEW_RUN), json(run(NEW_RUN, "processing")));
  }

  it("asks for a new run when the page is loaded on it", async () => {
    stubFailedParcel();

    openApp([fromSearch({ timelineRequestId: RUN })]);
    await screen.findByRole("region", { name: "Timeline" });
    await pass(5000);

    expect(api.sent("POST", TRIGGER)).toHaveLength(1);
    expect(api.sent("GET", status(NEW_RUN)).length).toBeGreaterThan(0);
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(
      screen.getByRole("status", { name: "Loading imagery" }),
    ).toBeInTheDocument();
  });

  it("says to refresh when it fails while the page watches, and a refresh asks again", async () => {
    stubFailedParcel();
    api.on("GET", status(RUN), json(run(RUN, "processing")));

    const app = openApp([fromSearch({ timelineRequestId: RUN })]);
    await screen.findByRole("region", { name: "Timeline" });
    await pass(3000);
    api.on("GET", status(RUN), json(failed));
    await pass(5000);

    expect(screen.getByRole("alert")).toHaveTextContent(
      "Refresh the page to try again.",
    );
    expect(api.sent("POST", TRIGGER)).toHaveLength(0);

    // A reload: the same history entry, nothing else kept.
    app.unmount();
    openApp([fromSearch({ timelineRequestId: RUN })]);
    await screen.findByRole("region", { name: "Timeline" });
    await pass(5000);

    expect(api.sent("POST", TRIGGER)).toHaveLength(1);
  });
});

// STATUS.md RT-1. The search and the trigger answer with the parcel's
// finished run, so the page shows everything that run serves and stops
// looking. A backfill or a heal running above it then lands rows no open
// page ever asks for. The API names that run in `refresh_request_id`.
describe("a run in flight above the finished one (RT-1)", () => {
  const before = [LANDSAT, NAIP_OLD, NAIP_NEW];
  const after = [TOPO, ...before];
  /** How many times the page has asked for the list and the two records. */
  const asked = () => [api.sent("GET", IMAGERY).length, ...recordsAsked()];
  const polls = () => api.sent("GET", status(RUN_ABOVE)).length;
  const loading = () => screen.queryAllByRole("status", { name: /^Loading/ });

  function stubRunAbove() {
    stubFinishedParcel(api, { snapshots: before });
    api.on(
      "POST",
      TRIGGER,
      json(
        { timeline_request_id: RUN, refresh_request_id: RUN_ABOVE },
        { status: 202 },
      ),
    );
    api.on("GET", status(RUN_ABOVE), json(run(RUN_ABOVE, "processing")));
  }

  function endRunAbove(as: "complete" | "partial" | "failed") {
    api.on("GET", IMAGERY, json(imageryList(after)));
    api.on("GET", status(RUN_ABOVE), json(run(RUN_ABOVE, as)));
  }

  async function openOnRunAbove() {
    stubRunAbove();
    const app = openApp([`/explore/${PARCEL}`]);
    await screen.findByRole("region", { name: "Timeline" });
    await pass(3000);
    return app;
  }

  it("polls it, and asks for nothing else while it runs", async () => {
    await openOnRunAbove();
    const settled = asked();
    const polled = polls();

    await pass(20_000);

    expect(polls()).toBeGreaterThan(polled + 5);
    expect(asked()).toEqual(settled);
    expect(loading()).toEqual([]);
    expect(pressed()).toEqual([named(NAIP_NEW)]);
  });

  it.each(["complete", "partial"] as const)(
    "asks for the list and the records once when it ends %s",
    async (end) => {
      await openOnRunAbove();
      const settled = asked();

      endRunAbove(end);
      await pass(5000);

      expect(asked()).toEqual(settled.map((n) => n + 1));
      expect(card(TOPO)).toBeInTheDocument();

      const polled = polls();
      await pass(60_000);
      expect(asked()).toEqual(settled.map((n) => n + 1));
      expect(polls()).toBe(polled);
    },
  );

  it("covers nothing it already shows while it asks again", async () => {
    await openOnRunAbove();
    api.on("GET", IMAGERY, held().reply);
    api.on("GET", DEMOGRAPHICS, held().reply);
    api.on("GET", EVENTS, held().reply);

    api.on("GET", status(RUN_ABOVE), json(run(RUN_ABOVE, "complete")));
    await pass(5000);

    expect(recordsAsked()).toEqual([2, 2]);
    expect(loading()).toEqual([]);
    expect(pressed()).toEqual([named(NAIP_NEW)]);
  });

  it("asks once when it fails, and says nothing", async () => {
    await openOnRunAbove();
    const settled = asked();

    endRunAbove("failed");
    await pass(5000);

    expect(asked()).toEqual(settled.map((n) => n + 1));
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(loading()).toEqual([]);
    expect(card(TOPO)).toBeInTheDocument();
  });

  it("follows the one the search names", async () => {
    stubFinishedParcel(api);
    stubFinishedParcel(api, {
      parcelId: OTHER_PARCEL,
      runId: OTHER_RUN,
      snapshots: OTHER_ROWS,
    });
    api.on("GET", "/geocode/autocomplete", json([]));
    api.on(
      "POST",
      "/geocode",
      json({
        ...geocodeStapleton,
        parcel_id: OTHER_PARCEL,
        timeline_request_id: OTHER_RUN,
        refresh_request_id: RUN_ABOVE,
      }),
    );
    api.on(
      "GET",
      status(RUN_ABOVE),
      json(run(RUN_ABOVE, "processing", { parcel_id: OTHER_PARCEL })),
    );
    const app = openApp([`/explore/${PARCEL}`]);
    await screen.findByRole("region", { name: "Timeline" });
    await pass(1000);

    const box = screen.getByRole("textbox");
    fireEvent.change(box, { target: { value: geocodeStapleton.address } });
    fireEvent.submit(box);
    await pass(5000);

    expect(app.router.state.location.pathname).toBe(`/explore/${OTHER_PARCEL}`);
    expect(polls()).toBeGreaterThan(0);
    expect(api.sent("POST", `/parcels/${OTHER_PARCEL}/timeline`)).toEqual([]);
  });

  // The poll for the run above is new in this batch, and no new poll may
  // run for as long as the tab is open.
  it("stops asking about it when its status cannot be read", async () => {
    stubRunAbove();
    api.on("GET", status(RUN_ABOVE), refusal(500, "Internal Server Error"));
    openApp([`/explore/${PARCEL}`]);
    await screen.findByRole("region", { name: "Timeline" });

    await pass(5 * 60_000);
    const polled = polls();
    await pass(10 * 60_000);

    expect(polled).toBeGreaterThan(0);
    expect(polls()).toBe(polled);
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("stops asking about one that never ends", async () => {
    await openOnRunAbove();

    await pass(50 * 60_000);
    const polled = polls();
    await pass(10 * 60_000);

    expect(polls()).toBe(polled);
  });

  // The page and the API deploy at different times.
  it("works against an API that does not send the field", async () => {
    stubFinishedParcel(api);
    api.on(
      "POST",
      TRIGGER,
      json({ timeline_request_id: RUN }, { status: 202 }),
    );

    openApp([`/explore/${PARCEL}`]);
    await screen.findByRole("region", { name: "Timeline" });
    await pass(5000);

    expect(pressed()).toEqual([named(NAIP_NEW)]);
    expect(recordsAsked()).toEqual([1, 1]);
    expect(
      api.requests
        .filter((r) => r.path.startsWith("/timeline-requests/"))
        .every((r) => r.path === status(RUN)),
    ).toBe(true);
  });
});
