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
  SAYS,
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
import { demographicsStapleton } from "../test/fixtures/demographics-stapleton";
import { eventsStapleton } from "../test/fixtures/events-stapleton";
import { geocodeStapleton } from "../test/fixtures/geocode-stapleton";
import { parcelStapleton } from "../test/fixtures/parcel-stapleton";
import { mapWork, shownTiles } from "../test/maplibreStub";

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
    .filter((button) => button !== control("Compare"))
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

/** The one alert that carries `text`. */
function alertSaying(text: string): HTMLElement {
  const alerts = screen
    .queryAllByRole("alert")
    .filter((alert) => alert.textContent?.includes(text));
  expect(alerts).toHaveLength(1);
  return alerts[0];
}
const tryAgainIn = (container: HTMLElement) =>
  within(container).queryByRole("button", { name: "Try again" });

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

// STATUS.md RT-3. A parcel whose full runs keep failing is not given a new
// one at every visit: inside the cooldown, or at the limit, the search and
// the trigger answer with the failed run. "Refresh the page to try again" is
// then not true, and the page says what is. An API older than the limit
// sends neither field and does retry, which is the NV-28 case above.
describe("a failed run that a refresh may not retry (RT-3)", () => {
  const AGAIN = "Refresh the page to try again.";

  /** The trigger answers with the failed run, as it does for a held parcel. */
  async function openOnHeldRun(
    retry: Pick<ReturnType<typeof run>, "retry_at" | "retries_exhausted">,
  ): Promise<HTMLElement> {
    stubFinishedParcel(api, { snapshots: [] });
    api.on(
      "POST",
      TRIGGER,
      json({ timeline_request_id: RUN, refresh_request_id: null }),
    );
    api.on("GET", status(RUN), json(run(RUN, "failed", retry)));

    openApp([fromSearch({ timelineRequestId: RUN })]);
    await screen.findByRole("region", { name: "Timeline" });
    await pass(5000);

    // Asked once, answered with the same failed run, and nothing loops.
    expect(api.sent("POST", TRIGGER)).toHaveLength(1);
    return alertSaying("We couldn't build the timeline");
  }

  it("says when a refresh will try again, inside the cooldown", async () => {
    const retryAt = new Date(Date.now() + 5 * 60 * 60 * 1000);

    const alert = await openOnHeldRun({
      retry_at: retryAt.toISOString(),
      retries_exhausted: false,
    });

    const when = retryAt.toLocaleString(undefined, {
      weekday: "short",
      hour: "numeric",
      minute: "2-digit",
    });
    expect(alert).toHaveTextContent(
      `Refreshing will not try again yet. A refresh after ${when} will.`,
    );
    expect(alert).not.toHaveTextContent(AGAIN);
  });

  it("says no refresh will try again, at the limit", async () => {
    const alert = await openOnHeldRun({
      retry_at: null,
      retries_exhausted: true,
    });

    expect(alert).toHaveTextContent(
      "This has failed several times in a row, so refreshing will not try again.",
    );
    expect(alert).not.toHaveTextContent(AGAIN);
  });

  it("says to refresh when the cooldown is already over", async () => {
    const alert = await openOnHeldRun({
      retry_at: new Date(Date.now() - 60 * 1000).toISOString(),
      retries_exhausted: false,
    });

    expect(alert).toHaveTextContent(AGAIN);
  });

  it("says to refresh when the API says a visit tries now", async () => {
    const alert = await openOnHeldRun({
      retry_at: null,
      retries_exhausted: false,
    });

    expect(alert).toHaveTextContent(AGAIN);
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

// STATUS.md NV-31. Four places said "nothing found" of a request that had
// failed or had not been sent. The wording is the finding, so these assert
// it. The retries they count are item 8: honor Retry-After, a fixed number
// of automatic tries, then a control.
describe("nothing found is said only of an answer (NV-31)", () => {
  const NO_IMAGERY = /No historical imagery found/;
  const NO_RECORDS = /No census or property records found/;
  const link = `/explore/${PARCEL}`;
  const loadingImagery = () =>
    screen.queryByRole("status", { name: "Loading imagery" });
  const loadingRecords = () =>
    screen.queryByRole("status", {
      name: "Loading census and property records",
    });

  async function open() {
    const app = openApp([link]);
    await pass(3000);
    return app;
  }

  describe("the imagery list", () => {
    const listAsked = () => api.sent("GET", IMAGERY).length;

    it("shows the API's sentence when it is refused, and still asks for the run", async () => {
      stubFinishedParcel(api);
      api.on(
        "GET",
        IMAGERY,
        refusal(503, SAYS.unsigned, { "Retry-After": "30" }),
      );

      await open();

      expect(alertSaying(SAYS.unsigned)).toBeInTheDocument();
      expect(api.sent("POST", TRIGGER)).toHaveLength(1);
      expect(screen.queryByText(NO_IMAGERY)).not.toBeInTheDocument();

      await pass(10 * 60_000);
      expect(alertSaying(SAYS.unsigned)).toBeInTheDocument();
      expect(screen.queryByText(NO_IMAGERY)).not.toBeInTheDocument();
      // The same claim as a count: "0 items" of a list that never answered.
      expect(screen.queryByText(/^0 items$/)).not.toBeInTheDocument();
      expect(loadingImagery()).not.toBeInTheDocument();
    });

    it("asks again after the wait the API names, twice, then leaves it to the visitor", async () => {
      stubFinishedParcel(api);
      api.on(
        "GET",
        IMAGERY,
        refusal(503, SAYS.unsigned, { "Retry-After": "30" }),
      );

      await open();
      await pass(20_000);
      expect(listAsked()).toBe(1);
      expect(tryAgainIn(alertSaying(SAYS.unsigned))).not.toBeInTheDocument();

      await pass(15_000);
      expect(listAsked()).toBe(2);
      await pass(30_000);
      expect(listAsked()).toBe(3);
      await pass(30 * 60_000);
      expect(listAsked()).toBe(3);

      api.on("GET", IMAGERY, json(imageryList([LANDSAT, NAIP_NEW])));
      fireEvent.click(tryAgainIn(alertSaying(SAYS.unsigned))!);
      await pass(3000);

      expect(listAsked()).toBe(4);
      expect(screen.queryByRole("alert")).not.toBeInTheDocument();
      expect(pressed()).toEqual([named(NAIP_NEW)]);
    });

    // What the page on plotline.land sees today: the API does not expose
    // Retry-After to another origin (STATUS.md ES-1).
    it("offers the try at once when it cannot read the wait", async () => {
      stubFinishedParcel(api);
      api.on("GET", IMAGERY, refusal(503, SAYS.unsigned));

      await open();

      expect(tryAgainIn(alertSaying(SAYS.unsigned))).toBeInTheDocument();
      await pass(30 * 60_000);
      expect(listAsked()).toBe(1);
    });

    it("says none was found when the run is delivered and the list is empty", async () => {
      stubFinishedParcel(api, { snapshots: [] });

      await open();

      expect(screen.getByText(NO_IMAGERY)).toBeInTheDocument();
      expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    });
  });

  describe("the trigger", () => {
    const triggersSent = () => api.sent("POST", TRIGGER).length;

    it("does not say none was found before it has answered", async () => {
      stubFinishedParcel(api, { snapshots: [] });
      api.on("POST", TRIGGER, held().reply);

      await open();

      expect(screen.queryByText(NO_IMAGERY)).not.toBeInTheDocument();
      expect(loadingImagery()).toBeInTheDocument();
    });

    it("says searches are paused when it is refused, and tries twice on the API's clock", async () => {
      stubFinishedParcel(api, { snapshots: [] });
      api.on(
        "POST",
        TRIGGER,
        refusal(503, SAYS.paused, { "Retry-After": "120" }),
      );

      await open();
      expect(alertSaying(SAYS.paused)).toBeInTheDocument();
      expect(screen.queryByText(NO_IMAGERY)).not.toBeInTheDocument();
      expect(tryAgainIn(alertSaying(SAYS.paused))).not.toBeInTheDocument();

      await pass(100_000);
      expect(triggersSent()).toBe(1);
      await pass(30_000);
      expect(triggersSent()).toBe(2);
      await pass(120_000);
      expect(triggersSent()).toBe(3);
      await pass(30 * 60_000);
      expect(triggersSent()).toBe(3);
      expect(screen.queryByText(NO_IMAGERY)).not.toBeInTheDocument();

      api.on(
        "POST",
        TRIGGER,
        json({ timeline_request_id: RUN, refresh_request_id: null }),
      );
      fireEvent.click(tryAgainIn(alertSaying(SAYS.paused))!);
      await pass(3000);

      expect(triggersSent()).toBe(4);
      expect(screen.queryByRole("alert")).not.toBeInTheDocument();
      expect(api.sent("GET", status(RUN)).length).toBeGreaterThan(0);
    });

    it("offers the try at once when the refusal names no wait", async () => {
      stubFinishedParcel(api);
      api.on("POST", TRIGGER, refusal(429, SAYS.rateLimited));

      await open();

      expect(tryAgainIn(alertSaying(SAYS.rateLimited))).toBeInTheDocument();
      expect(pressed()).toEqual([named(NAIP_NEW)]);
      await pass(30 * 60_000);
      expect(triggersSent()).toBe(1);
    });
  });

  describe("the parcel", () => {
    const parcelAsked = () => api.sent("GET", `/parcels/${PARCEL}`).length;
    const heading = (name: string) => screen.queryByRole("heading", { name });

    it('does not call a failed load "not found", and can be tried again', async () => {
      stubFinishedParcel(api);
      api.on(
        "GET",
        `/parcels/${PARCEL}`,
        refusal(500, "Internal Server Error"),
      );

      await open();
      expect(heading("Parcel not found")).not.toBeInTheDocument();
      expect(heading("Could not load this location")).toBeInTheDocument();

      await pass(30 * 60_000);
      expect(parcelAsked()).toBe(3);
      expect(heading("Parcel not found")).not.toBeInTheDocument();

      api.on("GET", `/parcels/${PARCEL}`, json(parcelStapleton));
      fireEvent.click(screen.getByRole("button", { name: "Try again" }));
      await pass(3000);

      expect(parcelAsked()).toBe(4);
      expect(pressed()).toEqual([named(NAIP_NEW)]);
    });

    // STATUS.md ES-7. An id that is not a UUID is answered 422, in FastAPI's
    // list form. It is as much "no such parcel" as a 404, and asking again
    // cannot change it.
    it('calls a malformed id "Parcel not found" too, and offers no retry', async () => {
      const malformed = json(
        {
          detail: [
            {
              type: "uuid_parsing",
              loc: ["path", "parcel_id"],
              msg: "Input should be a valid UUID, invalid character: found `n` at 1",
              input: "not-a-uuid",
            },
          ],
        },
        { status: 422 },
      );
      api.on("GET", "/parcels/not-a-uuid", malformed);
      api.on("GET", "/parcels/not-a-uuid/imagery", malformed);

      openApp(["/explore/not-a-uuid"]);
      await pass(60_000);

      expect(heading("Parcel not found")).toBeInTheDocument();
      expect(heading("Could not load this location")).not.toBeInTheDocument();
      expect(
        screen.queryByRole("button", { name: "Try again" }),
      ).not.toBeInTheDocument();
      expect(api.sent("GET", "/parcels/not-a-uuid")).toHaveLength(1);
    });

    it('calls a 404 "Parcel not found" and asks once', async () => {
      api.on("GET", `/parcels/${PARCEL}`, refusal(404, "Parcel not found"));
      api.on("GET", IMAGERY, refusal(404, "Parcel not found"));

      await open();
      await pass(60_000);

      expect(heading("Parcel not found")).toBeInTheDocument();
      expect(
        screen.queryByRole("button", { name: "Try again" }),
      ).not.toBeInTheDocument();
      expect(parcelAsked()).toBe(1);
    });
  });

  // UR-S8 is this site: these are its reproduction.
  describe("the census and property panel", () => {
    const noDemographics = { ...demographicsStapleton, snapshots: [] };
    const noEvents = { ...eventsStapleton, events: [] };

    it("does not say none were found before it has asked", async () => {
      stubFinishedParcel(api);
      api.on("POST", TRIGGER, held().reply);

      await open();

      expect(screen.queryByText(NO_RECORDS)).not.toBeInTheDocument();
      expect(loadingRecords()).toBeInTheDocument();
    });

    it("does not say it while the property records are still being asked for", async () => {
      stubFinishedParcel(api);
      api.on("GET", DEMOGRAPHICS, json(noDemographics));
      const events = held();
      api.on("GET", EVENTS, events.reply);

      await open();
      expect(screen.queryByText(NO_RECORDS)).not.toBeInTheDocument();
      expect(loadingRecords()).toBeInTheDocument();

      events.release(json(noEvents));
      await pass(1000);
      expect(screen.getByText(NO_RECORDS)).toBeInTheDocument();
    });

    it("does not say it of a run that failed", async () => {
      stubFinishedParcel(api, { snapshots: [] });
      api.on("GET", status(RUN), json(run(RUN, "processing")));
      await open();
      api.on(
        "GET",
        status(RUN),
        json(run(RUN, "failed", { error_message: "All sources failed" })),
      );
      await pass(5000);

      expect(screen.queryByText(NO_RECORDS)).not.toBeInTheDocument();
      expect(recordsAsked()).toEqual([0, 0]);
      expect(
        screen.getByText(/Couldn\u2019t load census or property records/),
      ).toBeInTheDocument();
    });
  });
});

// STATUS.md NV-10. The list leaves out rows it cannot sign and says how many
// in `withheld`. The page read only the rows. The sentence is the finding.
describe("images the list could not sign (NV-10)", () => {
  const WITHHELD = /could not be loaded right now/;
  const listAsked = () => api.sent("GET", IMAGERY).length;
  /** The one status that carries `text`. */
  function statusSaying(text: string): HTMLElement {
    const notices = screen
      .queryAllByRole("status")
      .filter((notice) => notice.textContent?.includes(text));
    expect(notices).toHaveLength(1);
    return notices[0];
  }

  async function openWithheld(withheld: number) {
    stubFinishedParcel(api);
    api.on("GET", IMAGERY, json(imageryList([TOPO, LANDSAT], withheld)));
    openApp([`/explore/${PARCEL}`]);
    await screen.findByRole("region", { name: "Timeline" });
    await pass(3000);
  }

  it("says how many, beside the rows it does have", async () => {
    await openWithheld(3);

    expect(
      statusSaying("3 images could not be loaded right now."),
    ).toBeInTheDocument();
    expect(pressed()).toEqual([named(LANDSAT)]);
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("says it of one", async () => {
    await openWithheld(1);

    expect(
      statusSaying("1 image could not be loaded right now."),
    ).toBeInTheDocument();
  });

  it("says nothing when none was left out", async () => {
    await openWithheld(0);

    expect(screen.queryByText(WITHHELD)).not.toBeInTheDocument();
  });

  it("does not ask again by itself, and asks once when told to", async () => {
    await openWithheld(2);
    const settled = listAsked();

    await pass(30 * 60_000);
    expect(listAsked()).toBe(settled);

    api.on("GET", IMAGERY, json(imageryList([TOPO, LANDSAT, NAIP_NEW], 0)));
    fireEvent.click(
      tryAgainIn(statusSaying("2 images could not be loaded right now."))!,
    );
    await pass(3000);

    expect(listAsked()).toBe(settled + 1);
    expect(screen.queryByText(WITHHELD)).not.toBeInTheDocument();
    expect(card(NAIP_NEW)).toBeInTheDocument();
  });
});

/**
 * A page on `rows` whose list will be asked for again without a reload: a
 * run is in flight above the finished one. `relist` ends that run with a
 * new list behind it, which is how a heal replaces a scene under an open
 * page.
 */
async function openBeforeRelist(rows: ImagerySnapshot[]) {
  stubFinishedParcel(api, { snapshots: rows });
  api.on(
    "POST",
    TRIGGER,
    json({ timeline_request_id: RUN, refresh_request_id: RUN_ABOVE }),
  );
  api.on("GET", status(RUN_ABOVE), json(run(RUN_ABOVE, "processing")));
  openApp([`/explore/${PARCEL}`]);
  await screen.findByRole("region", { name: "Timeline" });
  await pass(3000);
}

async function relist(rows: ImagerySnapshot[]) {
  api.on("GET", IMAGERY, json(imageryList(rows)));
  api.on("GET", status(RUN_ABOVE), json(run(RUN_ABOVE, "complete")));
  await pass(5000);
}

/** The same row after its scene was replaced: same id, another picture. */
const replaced = (row: ImagerySnapshot, date: string): ImagerySnapshot => ({
  ...row,
  capture_date: date,
  scene_key: `replacement-of-${row.scene_key}`,
  thumbnail_url: `https://thumbnails.test/${row.id}/${date}.png`,
});

// STATUS.md TM-1. The selected snapshot and both compare snapshots were
// objects in the store, replaced only by a click. After a refetch the cards
// were the fresh rows and the map still drew the old ones.
describe("the selection follows the row (TM-1)", () => {
  const rows = [LANDSAT, NAIP_OLD, NAIP_NEW];

  it("draws the selected row's new scene after the list is asked for again", async () => {
    await openBeforeRelist(rows);
    expect(shownTiles()).toEqual([[tilesOf(NAIP_NEW)]]);
    const fresh = replaced(NAIP_NEW, "2024-07-04");

    await relist([LANDSAT, NAIP_OLD, fresh]);

    expect(pressed()).toEqual([named(fresh)]);
    expect(shownTiles()).toEqual([[tilesOf(fresh)]]);
  });

  it("does not keep a selected row that is gone", async () => {
    await openBeforeRelist(rows);

    await relist([LANDSAT, NAIP_OLD]);

    expect(pressed()).toEqual([]);
    expect(shownTiles()).toEqual([[]]);
  });

  it("draws both compared rows' new scenes", async () => {
    await openBeforeRelist(rows);
    fireEvent.click(control("Compare"));
    fireEvent.click(card(LANDSAT));
    fireEvent.click(card(NAIP_NEW));
    await pass(500);
    expect(shownTiles()).toEqual([[tilesOf(LANDSAT)], [tilesOf(NAIP_NEW)]]);
    const left = replaced(LANDSAT, "1985-07-04");
    const right = replaced(NAIP_NEW, "2024-07-04");

    await relist([left, NAIP_OLD, right]);

    expect(pressed()).toEqual([named(left), named(right)]);
    expect(shownTiles()).toEqual([[tilesOf(left)], [tilesOf(right)]]);
  });

  it("does not keep a compared row that is gone", async () => {
    await openBeforeRelist(rows);
    fireEvent.click(control("Compare"));
    fireEvent.click(card(LANDSAT));
    fireEvent.click(card(NAIP_NEW));
    await pass(500);

    await relist([NAIP_OLD, NAIP_NEW]);

    expect(pressed()).toEqual([named(NAIP_NEW)]);
    expect(shownTiles().flat()).not.toContain(tilesOf(LANDSAT));
  });
});

/** The same row with its URLs signed again: same picture, new tokens. */
const resigned = (row: ImagerySnapshot): ImagerySnapshot => ({
  ...row,
  cog_url: `${row.cog_url}${row.cog_url.includes("?") ? "&" : "?"}sig=another`,
  additional_cog_urls:
    row.additional_cog_urls?.map((url) => url && `${url}&sig=another`) ?? null,
});

// STATUS.md ES-8. The list comes back as new objects for every row behind an
// inserted one, and TM-1's sync handed those to the maps, which rebuilt their
// layers: the picture dropped out and faded back in each time a source landed
// during a first run, and a Landsat or Sentinel-2 view was zoomed out again.
describe("a list refresh leaves an unchanged picture alone (ES-8)", () => {
  it("adds no source and does not move the zoom when rows land ahead of the selected one", async () => {
    await openBeforeRelist([LANDSAT, NAIP_NEW]);
    fireEvent.click(card(LANDSAT));
    await pass(500);
    expect(shownTiles()).toEqual([[tilesOf(LANDSAT)]]);
    const before = mapWork();
    expect(before[0].zoomsEased).toBeGreaterThan(0);

    await relist([TOPO, LANDSAT, NAIP_OLD, NAIP_NEW]);

    expect(card(TOPO)).toBeInTheDocument();
    expect(pressed()).toEqual([named(LANDSAT)]);
    expect(shownTiles()).toEqual([[tilesOf(LANDSAT)]]);
    expect(mapWork()).toEqual(before);
  });

  it("adds no source to either map of a compare pair", async () => {
    await openBeforeRelist([LANDSAT, NAIP_NEW]);
    fireEvent.click(control("Compare"));
    fireEvent.click(card(LANDSAT));
    fireEvent.click(card(NAIP_NEW));
    await pass(500);
    expect(shownTiles()).toEqual([[tilesOf(LANDSAT)], [tilesOf(NAIP_NEW)]]);
    const before = mapWork();

    await relist([TOPO, LANDSAT, NAIP_OLD, NAIP_NEW]);

    expect(card(TOPO)).toBeInTheDocument();
    expect(pressed()).toEqual([named(LANDSAT), named(NAIP_NEW)]);
    expect(shownTiles()).toEqual([[tilesOf(LANDSAT)], [tilesOf(NAIP_NEW)]]);
    expect(mapWork()).toEqual(before);
  });

  it("adds no source when the row comes back with its URLs signed again", async () => {
    await openBeforeRelist([LANDSAT, NAIP_OLD, NAIP_NEW]);
    const before = mapWork();

    await relist([LANDSAT, NAIP_OLD, resigned(NAIP_NEW)]);

    expect(pressed()).toEqual([named(NAIP_NEW)]);
    expect(mapWork()).toEqual(before);
  });

  it("adds one when the selected row's scene changes", async () => {
    await openBeforeRelist([LANDSAT, NAIP_OLD, NAIP_NEW]);
    const before = mapWork();
    const fresh = replaced(NAIP_NEW, "2024-07-04");

    await relist([TOPO, LANDSAT, NAIP_OLD, fresh]);

    expect(shownTiles()).toEqual([[tilesOf(fresh)]]);
    expect(mapWork()[0].sourcesAdded).toBeGreaterThan(before[0].sourcesAdded);
  });
});

// STATUS.md TM-4. A card remembered "my thumbnail failed" for as long as it
// was mounted, and a card is mounted per row id, so the replacement scene's
// thumbnail was never tried.
describe("a thumbnail that failed (TM-4)", () => {
  const thumbnail = (row: ImagerySnapshot) =>
    within(card(row)).queryByRole("img");

  it("is tried again when the row's scene changes", async () => {
    await openBeforeRelist([LANDSAT, NAIP_NEW]);
    fireEvent.error(thumbnail(NAIP_NEW)!);
    expect(thumbnail(NAIP_NEW)).not.toBeInTheDocument();
    const fresh = replaced(NAIP_NEW, "2024-07-04");

    await relist([LANDSAT, fresh]);

    expect(thumbnail(fresh)).toHaveAttribute("src", fresh.thumbnail_url);
  });

  it("stays hidden while the scene is the same", async () => {
    await openBeforeRelist([LANDSAT, NAIP_NEW]);
    fireEvent.error(thumbnail(NAIP_NEW)!);

    await relist([LANDSAT, NAIP_NEW, NAIP_OLD]);

    expect(thumbnail(NAIP_NEW)).not.toBeInTheDocument();
  });
});

// STATUS.md NV-32. The timeline listens for arrow keys on the document and
// took them from wherever the visitor was typing.
describe("arrow keys (NV-32)", () => {
  const right = (target: Element) =>
    fireEvent.keyDown(target, { key: "ArrowRight" });
  const left = (target: Element) =>
    fireEvent.keyDown(target, { key: "ArrowLeft" });

  async function openOnOldest() {
    stubFinishedParcel(api);
    const app = await openFinished([`/explore/${PARCEL}?snap=${TOPO.id}`]);
    expect(pressed()).toEqual([named(TOPO)]);
    return app;
  }

  it("step through the snapshots from the page", async () => {
    await openOnOldest();

    right(document.body);
    expect(pressed()).toEqual([named(LANDSAT)]);
    left(document.body);
    expect(pressed()).toEqual([named(TOPO)]);
  });

  it("are left alone in the search box", async () => {
    await openOnOldest();
    const box = screen.getByRole("textbox");

    const taken = !right(box);

    expect(taken).toBe(false);
    expect(pressed()).toEqual([named(TOPO)]);
  });

  it("are left alone in a textarea and in editable text", async () => {
    await openOnOldest();
    const textarea = document.body.appendChild(
      document.createElement("textarea"),
    );
    const editable = document.body.appendChild(document.createElement("div"));
    editable.setAttribute("contenteditable", "true");
    const inside = editable.appendChild(document.createElement("span"));

    expect(right(textarea)).toBe(true);
    expect(right(editable)).toBe(true);
    expect(right(inside)).toBe(true);
    expect(pressed()).toEqual([named(TOPO)]);

    textarea.remove();
    editable.remove();
  });

  // STATUS.md UR-S4, which rides with NV-32: in compare mode no visible map
  // shows the selection the keys would change.
  it("do nothing in compare mode", async () => {
    const app = await openOnOldest();
    fireEvent.click(control("Compare"));
    fireEvent.click(card(TOPO));
    fireEvent.click(card(LANDSAT));
    await pass(500);
    const address = () => app.router.state.location.search;
    const before = address();

    expect(right(document.body)).toBe(true);
    await pass(500);

    expect(pressed()).toEqual([named(TOPO), named(LANDSAT)]);
    fireEvent.click(control("Compare"));
    expect(pressed()).toEqual([]);
    expect(address()).toBe(before);
  });
});
