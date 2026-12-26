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
  OTHER_PARCEL,
  OTHER_ROWS,
  OTHER_RUN,
  PARCEL,
  RUN,
  TOPO,
  openApp,
  pass,
  setUpPage,
  stubFinishedParcel,
  tearDownPage,
} from "../test/explorePage";
import type { FakeApi } from "../test/fakeApi";
import { SOURCE_LABELS } from "../constants";
import type { ImagerySnapshot } from "../types";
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
