import type maplibregl from "maplibre-gl";
import { describe, expect, it } from "vitest";
import type { ImagerySnapshot } from "../types";
import { applyImageryLayer, imageryLayerKey } from "./applyImageryLayer";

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
  scene_key: null,
};

function withKey(scene_key: string | null): ImagerySnapshot {
  return { ...snapshot, scene_key };
}

/** The snapshot as an API from before the field sent it: no key at all. */
function withoutKey(): ImagerySnapshot {
  const legacy: Partial<ImagerySnapshot> = { ...snapshot };
  delete legacy.scene_key;
  return legacy as ImagerySnapshot;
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

  // STATUS.md TM-7. The list puts null where a mosaic tile could not be
  // signed, so that position N is still `?cog=N` at the proxy. Delete-the-fix:
  // filter the nulls out before numbering and the third tile is asked for as
  // cog=2, which is another tile.
  it("numbers mosaic tiles by position, past one that could not be signed", () => {
    const mosaic: ImagerySnapshot = {
      ...withKey("aaaa1111"),
      additional_cog_urls: ["https://example.com/a2.tif", null, "a4.tif"],
    };

    expect(tileAddresses(mosaic)).toMatchObject({
      "plotline-imagery-cog-1": `${TILES}?cog=1&scene=aaaa1111`,
      "plotline-imagery-cog-3": `${TILES}?cog=3&scene=aaaa1111`,
    });
  });

  // The page and the API deploy at different times. A list from an API that
  // predates the field must still produce the address that API serves.
  it("keeps the old address when the list carries no scene key", () => {
    expect(tileAddresses(withoutKey())).toEqual({
      "plotline-imagery": TILES,
      "plotline-imagery-cog-1": `${TILES}?cog=1`,
    });
    expect(tileAddresses(withKey(null))).toEqual(tileAddresses(withoutKey()));
  });
});

// STATUS.md ES-8. The maps rebuild their layers when this key changes and
// only then, so it has to change with everything the layers are built from
// and with nothing else.
describe("imageryLayerKey", () => {
  const keyed = withKey("naip:a");

  it("is the same for a row whose URLs were signed again", () => {
    const resigned: ImagerySnapshot = {
      ...keyed,
      cog_url: "https://example.com/a.tif?sig=another",
      additional_cog_urls: ["https://example.com/a2.tif?sig=another"],
      thumbnail_url: "https://example.com/a.png?sig=another",
    };

    expect(imageryLayerKey(resigned)).toBe(imageryLayerKey(keyed));
    expect(tileAddresses(resigned)).toEqual(tileAddresses(keyed));
  });

  it("changes with the row, the scene, the mosaic and the bounds", () => {
    const others: ImagerySnapshot[] = [
      { ...keyed, id: "row-2" },
      { ...keyed, scene_key: "naip:b" },
      { ...keyed, additional_cog_urls: null },
      { ...keyed, bbox: [-105, 39, -104, 40] },
    ];

    for (const other of others) {
      expect(imageryLayerKey(other)).not.toBe(imageryLayerKey(keyed));
    }
    expect(imageryLayerKey(null)).not.toBe(imageryLayerKey(keyed));
  });
});
