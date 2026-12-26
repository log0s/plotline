/**
 * The Explore page, mounted whole: route table, query client, the API
 * answered by a stub, the map by a stub.
 *
 * The restyle that follows batch 8 changes classes and structure, so nothing
 * here finds an element by either. The handles are roles, accessible names
 * and the requests the page sends. docs/audits/2026-12-explore-states/
 * REPORT.md lists the ones the restyle must keep.
 */
import { screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  NAIP_NEW,
  PARCEL,
  RUN,
  openApp,
  pass,
  setUpPage,
  stubFinishedParcel,
  tearDownPage,
} from "../test/explorePage";
import type { FakeApi } from "../test/fakeApi";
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
const card = (name: RegExp | string) =>
  within(timeline()).getByRole("button", { name });

describe("a finished parcel opened from a link", () => {
  it("asks for the run once, selects the newest aerial and shows its tiles", async () => {
    stubFinishedParcel(api);

    openApp([`/explore/${PARCEL}`]);
    await screen.findByRole("region", { name: "Timeline" });
    await pass(1000);

    expect(api.sent("POST", `/parcels/${PARCEL}/timeline`)).toHaveLength(1);
    expect(api.sent("GET", `/timeline-requests/${RUN}`)).toHaveLength(1);
    expect(card(`NAIP ${NAIP_NEW.capture_date}`)).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    expect(shownTiles()).toEqual([
      [
        `/api/v1/imagery/${NAIP_NEW.id}/tiles/{z}/{x}/{y}?scene=${NAIP_NEW.scene_key}`,
      ],
    ]);
  });
});
