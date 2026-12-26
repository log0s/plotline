import type maplibregl from "maplibre-gl";
import { describe, expect, it } from "vitest";
import type { ImagerySnapshot } from "../types";
import { applyImageryLayer } from "./applyImageryLayer";

const TILES = "/api/v1/imagery/row-1/tiles/{z}/{x}/{y}";

const snapshot: ImagerySnapshot = {
  id: "row-1",
  source: "naip",
  capture_date: "2021-06-01",
  cog_url: "https://example.com/a.tif",
  additional_cog_urls: ["https://example.com/a2.tif"],
  bbox: null,
  thumbnail_url: null,
  resolution_m: 1,
  cloud_cover_pct: null,
  stac_item_id: "naip_a",
  stac_collection: "naip",
};

/** The snapshot as the list sends it once the API knows the field. */
function withKey(scene_key: string | null): ImagerySnapshot {
  const keyed = { ...snapshot, scene_key };
  return keyed;
}

/** The tile address of every raster source the call adds, by source id. */
function tileAddresses(snap: ImagerySnapshot): Record<string, string> {
  const added: Record<string, string> = {};
  const map = {
    getStyle: () => ({ layers: [], sources: {} }),
    getLayer: () => undefined,
    getSource: () => undefined,
    addSource: (id: string, source: { tiles: string[] }) => {
      added[id] = source.tiles[0];
    },
    addLayer: () => undefined,
    setPaintProperty: () => undefined,
  } as unknown as maplibregl.Map;
  applyImageryLayer(map, snap);
  return added;
}

// STATUS.md NV-07. A re-run replaces a row's scene and keeps its id, and the
// browser keeps a tile for a day under its address. Delete-the-fix: build the
// two addresses from `snapshot.id` alone and the first two tests fail.
describe("applyImageryLayer tile addresses", () => {
  it("names the scene in the primary and in every mosaic address", () => {
    expect(tileAddresses(withKey("aaaa1111"))).toEqual({
      "plotline-imagery": `${TILES}?scene=aaaa1111`,
      "plotline-imagery-cog-1": `${TILES}?cog=1&scene=aaaa1111`,
    });
  });

  it("gives a replaced scene a new address under the same row id", () => {
    const before = tileAddresses(withKey("aaaa1111"));
    const after = tileAddresses(withKey("bbbb2222"));

    expect(after["plotline-imagery"]).not.toBe(before["plotline-imagery"]);
    expect(after["plotline-imagery-cog-1"]).not.toBe(
      before["plotline-imagery-cog-1"],
    );
  });

  // The page and the API deploy at different times. A list from an API that
  // predates the field must still produce the address that API serves.
  it("keeps the old address when the list carries no scene key", () => {
    expect(tileAddresses(snapshot)).toEqual({
      "plotline-imagery": TILES,
      "plotline-imagery-cog-1": `${TILES}?cog=1`,
    });
    expect(tileAddresses(withKey(null))).toEqual(tileAddresses(snapshot));
  });
});
