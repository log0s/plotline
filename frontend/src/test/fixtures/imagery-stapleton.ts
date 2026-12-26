/**
 * REAL captured API payload — SAS query strings redacted, see below.
 *
 * Source endpoint: GET /api/v1/parcels/{id}/imagery
 * Parcel:          70a496c7-3480-4752-b3ad-e0bdc59d8736 (8340 Northfield Blvd, Denver CO 80238 — Stapleton/Central Park)
 * Captured:        2026-12-26 from the local dev stack (docker compose)
 * Backend git SHA: 715a5d9e59082d07dc53dbaa75fe053a245733d6
 *
 * 69 snapshots: 43 landsat, 7 naip, 12 sentinel2, 7 usgs_topo. Exercises every member of the
 * ImagerySource union in one payload.
 *
 * Captured again for `scene_key` on every snapshot and `withheld` on the
 * list (STATUS.md TM-2, NV-10). `withheld` is 0: every row signed. The row
 * ids differ from the 2026-08-24 capture because the rows were rebuilt in
 * between.
 *
 * REDACTION — the ONLY hand-edit, applied mechanically:
 * 19 cog_url values carried live Azure SAS tokens (naip and sentinel2
 * blobs are signed at response time; landsat and usgs_topo are public and
 * unsigned). Everything up to and including the "?" is verbatim; the query
 * string is replaced with the literal "<SAS-REDACTED>". Tokens were
 * read-only (sp=rl) delegated SAS for Planetary Computer's public
 * containers with a ~25h expiry, so nothing of value was removed — but a
 * signature parameter does not belong in git history. cog_url is `string`
 * on both sides, so the redaction cannot affect what this fixture measures.
 *
 * Note additional_cog_urls is null on all 69 snapshots: this parcel has no
 * multi-tile NAIP mosaic, so the mosaic branch of ImagerySnapshot, and a
 * null entry inside it (STATUS.md TM-7), is declared here but not exercised.
 */
export const imageryStapleton = {
  parcel_id: "70a496c7-3480-4752-b3ad-e0bdc59d8736",
  snapshots: [
    {
      id: "477d7384-0c76-4ca0-9824-3e0930bcb522",
      source: "usgs_topo",
      capture_date: "1890-01-01",
      cog_url:
        "https://prd-tnm.s3.amazonaws.com/StagedProducts/Maps/HistoricalTopo/GeoTIFF/CO/CO_East%20Denver_402931_1890_125000_geo.tif",
      additional_cog_urls: null,
      bbox: [-105.0, 39.5, -104.5, 40.0],
      thumbnail_url: null,
      resolution_m: null,
      cloud_cover_pct: null,
      stac_item_id: "604ea84ad34eb12031203797",
      stac_collection: "usgs-historical-topo",
      scene_key: "4d9b65910a877e39",
    },
    {
      id: "b0dd4f5d-e4a8-460d-89d5-253ca8293813",
      source: "usgs_topo",
      capture_date: "1938-01-01",
      cog_url:
        "https://prd-tnm.s3.amazonaws.com/StagedProducts/Maps/HistoricalTopo/GeoTIFF/CO/CO_Derby_232799_1938_24000_geo.tif",
      additional_cog_urls: null,
      bbox: [-105.0, 39.75, -104.875, 39.875],
      thumbnail_url: null,
      resolution_m: null,
      cloud_cover_pct: null,
      stac_item_id: "5a8a37fae4b00f54eb3df529",
      stac_collection: "usgs-historical-topo",
      scene_key: "e49b0023308cc535",
    },
    {
      id: "fff37fe4-32e1-4a09-9f0f-35c1b09fba9c",
      source: "usgs_topo",
      capture_date: "1940-01-01",
      cog_url:
        "https://prd-tnm.s3.amazonaws.com/StagedProducts/Maps/HistoricalTopo/GeoTIFF/CO/CO_Derby_402536_1940_31680_geo.tif",
      additional_cog_urls: null,
      bbox: [-105.0, 39.75, -104.875, 39.875],
      thumbnail_url: null,
      resolution_m: null,
      cloud_cover_pct: null,
      stac_item_id: "5a8a502ee4b00f54eb4093a2",
      stac_collection: "usgs-historical-topo",
      scene_key: "6511884041a56f18",
    },
    {
      id: "d999e52e-f107-4299-8d49-63aace5afc17",
      source: "usgs_topo",
      capture_date: "1950-01-01",
      cog_url:
        "https://prd-tnm.s3.amazonaws.com/StagedProducts/Maps/HistoricalTopo/GeoTIFF/CO/CO_Derby_232802_1950_24000_geo.tif",
      additional_cog_urls: null,
      bbox: [-105.0, 39.75, -104.875, 39.875],
      thumbnail_url: null,
      resolution_m: null,
      cloud_cover_pct: null,
      stac_item_id: "5a8a37fae4b00f54eb3df52e",
      stac_collection: "usgs-historical-topo",
      scene_key: "5cc9986c8258fa79",
    },
    {
      id: "247d1e61-08c6-41d4-b7d5-8af5316fb34c",
      source: "usgs_topo",
      capture_date: "1965-01-01",
      cog_url:
        "https://prd-tnm.s3.amazonaws.com/StagedProducts/Maps/HistoricalTopo/GeoTIFF/CO/CO_Commerce%20City_232616_1965_24000_geo.tif",
      additional_cog_urls: null,
      bbox: [-105.0, 39.75, -104.875, 39.875],
      thumbnail_url: null,
      resolution_m: null,
      cloud_cover_pct: null,
      stac_item_id: "5a8a3797e4b00f54eb3ded3f",
      stac_collection: "usgs-historical-topo",
      scene_key: "c32a61d47fc44cad",
    },
    {
      id: "d2088135-96d4-4d62-95d1-de67eb46de16",
      source: "usgs_topo",
      capture_date: "1972-01-01",
      cog_url:
        "https://prd-tnm.s3.amazonaws.com/StagedProducts/Maps/HistoricalTopo/GeoTIFF/CO/CO_Long%20Branch_233644_1972_24000_geo.tif",
      additional_cog_urls: null,
      bbox: [-104.875, 39.75, -104.75, 39.875],
      thumbnail_url: null,
      resolution_m: null,
      cloud_cover_pct: null,
      stac_item_id: "5a8a3ab7e4b00f54eb3e3c96",
      stac_collection: "usgs-historical-topo",
      scene_key: "a5195b5857ebfa8d",
    },
    {
      id: "172143e1-a0a7-4037-8b22-122df950fe98",
      source: "usgs_topo",
      capture_date: "1981-01-01",
      cog_url:
        "https://prd-tnm.s3.amazonaws.com/StagedProducts/Maps/HistoricalTopo/GeoTIFF/CO/CO_Denver%20East_403027_1981_100000_geo.tif",
      additional_cog_urls: null,
      bbox: [-105.0, 39.5, -104.0, 40.0],
      thumbnail_url: null,
      resolution_m: null,
      cloud_cover_pct: null,
      stac_item_id: "5a8a2690e4b00f54eb3c25d3",
      stac_collection: "usgs-historical-topo",
      scene_key: "6130d96a1d6181a2",
    },
    {
      id: "92af5a93-d411-41f4-afba-e2e73af1dde1",
      source: "landsat",
      capture_date: "1984-06-22",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_033032_19840622_02_T1",
      additional_cog_urls: null,
      bbox: [-105.64036406, 39.35854492, -102.83151094, 41.29510508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_033032_19840622_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_033032_19840622_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "d2c02a269c4414a8",
    },
    {
      id: "b0473bf3-794a-4345-bdba-aac5b5c508b7",
      source: "landsat",
      capture_date: "1985-10-15",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_033032_19851015_02_T1",
      additional_cog_urls: null,
      bbox: [-105.67263408, 39.36457492, -102.86722093, 41.29762508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_033032_19851015_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_033032_19851015_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "eed6b78ebe05d79e",
    },
    {
      id: "51c42220-de3f-482e-b1cb-f37a61fdebf6",
      source: "landsat",
      capture_date: "1986-08-15",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_033032_19860815_02_T1",
      additional_cog_urls: null,
      bbox: [-105.71207408, 39.36525492, -102.90651092, 41.30008508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_033032_19860815_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_033032_19860815_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "fa855888dc0ed68c",
    },
    {
      id: "7091de4a-8cbb-4bb0-b5fa-50cf01026b0f",
      source: "landsat",
      capture_date: "1987-10-21",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_033032_19871021_02_T1",
      additional_cog_urls: null,
      bbox: [-105.56497401, 39.33816492, -102.74974099, 41.27928508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_033032_19871021_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_033032_19871021_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "d271e145690c9d02",
    },
    {
      id: "8209750a-305e-4dce-8db4-9d24a73c5655",
      source: "landsat",
      capture_date: "1988-10-23",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_033032_19881023_02_T1",
      additional_cog_urls: null,
      bbox: [-105.63672403, 39.34761492, -102.82453095, 41.28972508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_033032_19881023_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_033032_19881023_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "c8700dc5b9caa728",
    },
    {
      id: "69eff279-606a-491e-b6d9-fbafe6cfa538",
      source: "landsat",
      capture_date: "1989-10-10",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_033032_19891010_02_T1",
      additional_cog_urls: null,
      bbox: [-105.73005407, 39.36279492, -102.92066091, 41.30538508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_033032_19891010_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_033032_19891010_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "997ecc67511c4180",
    },
    {
      id: "2a9b16e2-6a00-482e-8eb3-626aa9e75354",
      source: "landsat",
      capture_date: "1990-10-29",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_033032_19901029_02_T1",
      additional_cog_urls: null,
      bbox: [-105.70499407, 39.36236492, -102.8955109, 41.30823508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_033032_19901029_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_033032_19901029_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "c77a7783ef44513b",
    },
    {
      id: "1e9f5a9b-c404-4503-ae74-9759e9994bb6",
      source: "landsat",
      capture_date: "1991-10-16",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_033032_19911016_02_T1",
      additional_cog_urls: null,
      bbox: [-105.70132404, 39.35143492, -102.88861092, 41.30015508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_033032_19911016_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_033032_19911016_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "a2c70dbbeab43364",
    },
    {
      id: "d0d8c7d6-ccdc-4e67-9ada-b622fee3270f",
      source: "landsat",
      capture_date: "1992-12-21",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_033032_19921221_02_T1",
      additional_cog_urls: null,
      bbox: [-105.65830403, 39.34541492, -102.85290093, 41.29770508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_033032_19921221_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_033032_19921221_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "332f5f0db3f80ca7",
    },
    {
      id: "b515213b-e28b-4417-8123-8cab67eb558d",
      source: "landsat",
      capture_date: "1993-10-21",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_033032_19931021_02_T2",
      additional_cog_urls: null,
      bbox: [-105.64749401, 39.33951492, -102.82444095, 41.29236508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_033032_19931021_02_T2&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_033032_19931021_02_T2",
      stac_collection: "landsat-c2-l2",
      scene_key: "c282a94d051662bc",
    },
    {
      id: "bcaacc2b-df98-45e5-a72d-26ec79543635",
      source: "landsat",
      capture_date: "1994-09-06",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_033032_19940906_02_T1",
      additional_cog_urls: null,
      bbox: [-105.70502406, 39.35948492, -102.88468089, 41.31094508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_033032_19940906_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_033032_19940906_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "82a557089cefe410",
    },
    {
      id: "42c2a098-ef86-4f55-86d5-b1ff03b46fb1",
      source: "landsat",
      capture_date: "1995-11-03",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_034032_19951103_02_T1",
      additional_cog_urls: null,
      bbox: [-107.23823399, 39.33029496, -104.4000909, 41.31153504],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_034032_19951103_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_034032_19951103_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "b4594a8fa25329f1",
    },
    {
      id: "a988486b-37cb-4ead-ac9c-7673316d5552",
      source: "landsat",
      capture_date: "1996-08-17",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_034032_19960817_02_T1",
      additional_cog_urls: null,
      bbox: [-107.08699392, 39.30321495, -104.24272097, 41.28358505],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_034032_19960817_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_034032_19960817_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "ccb07dfd8af14630",
    },
    {
      id: "6787e66f-a075-4eca-b76c-41e91728d3ef",
      source: "landsat",
      capture_date: "1997-10-16",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_033032_19971016_02_T1",
      additional_cog_urls: null,
      bbox: [-105.56500397, 39.31925492, -102.74965098, 41.28198508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_033032_19971016_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_033032_19971016_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "b1d475516af0b533",
    },
    {
      id: "33448853-4248-4ad3-9c66-ab2d26f446a1",
      source: "landsat",
      capture_date: "1998-09-17",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_033032_19980917_02_T1",
      additional_cog_urls: null,
      bbox: [-105.62249401, 39.33642492, -102.80269093, 41.30060508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_033032_19980917_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_033032_19980917_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "27111ece3e8a6c48",
    },
    {
      id: "9e106364-5b5d-415e-8648-23faaacc08b3",
      source: "landsat",
      capture_date: "1999-11-23",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_033032_19991123_02_T1",
      additional_cog_urls: null,
      bbox: [-105.63348407, 39.36369492, -102.81620086, 41.32486508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_033032_19991123_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_033032_19991123_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "dda1e927ea78a7b4",
    },
    {
      id: "f6fd6b46-42ab-493b-880b-ed9a60dc1669",
      source: "landsat",
      capture_date: "2000-11-25",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_033032_20001125_02_T1",
      additional_cog_urls: null,
      bbox: [-105.672664, 39.33461492, -102.85281092, 41.30032508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_033032_20001125_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_033032_20001125_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "4f97bffa1b335ac4",
    },
    {
      id: "837c535e-f66c-435c-8a8c-0897ca96f30a",
      source: "landsat",
      capture_date: "2001-11-28",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_033032_20011128_02_T1",
      additional_cog_urls: null,
      bbox: [-105.70505404, 39.34873492, -102.88818089, 41.31364508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_033032_20011128_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_033032_20011128_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "ac23e29d5e22301b",
    },
    {
      id: "a9d95245-de46-4c59-8a00-81f8d9846c3e",
      source: "landsat",
      capture_date: "2002-10-21",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_034032_20021021_02_T1",
      additional_cog_urls: null,
      bbox: [-107.29203402, 39.34011496, -104.42516089, 41.31436504],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_034032_20021021_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 1.0,
      stac_item_id: "LT05_L2SP_034032_20021021_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "c92d25254fc7d831",
    },
    {
      id: "f8ec89b4-5002-480a-bcd8-8abe099768cf",
      source: "landsat",
      capture_date: "2003-10-17",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_033032_20031017_02_T1",
      additional_cog_urls: null,
      bbox: [-105.65108403, 39.34465492, -102.81013095, 41.29234508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_033032_20031017_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_033032_20031017_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "e72250757a781a15",
    },
    {
      id: "1bf78434-f833-4e9c-a307-b3d4b1a30931",
      source: "landsat",
      capture_date: "2004-09-17",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_033032_20040917_02_T1",
      additional_cog_urls: null,
      bbox: [-105.61881402, 39.34144492, -102.78158096, 41.28981508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_033032_20040917_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_033032_20040917_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "e8e7366386c3822a",
    },
    {
      id: "2ded1b9f-d19d-429a-b1d9-cc1bfaa7ed4b",
      source: "landsat",
      capture_date: "2005-11-23",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_033032_20051123_02_T1",
      additional_cog_urls: null,
      bbox: [-105.59375403, 39.34375492, -102.76002095, 41.29265508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_033032_20051123_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_033032_20051123_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "63d2264fe09384cb",
    },
    {
      id: "66ad753f-f01e-42f1-a2bd-dc647efe3267",
      source: "landsat",
      capture_date: "2006-12-03",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_034032_20061203_02_T1",
      additional_cog_urls: null,
      bbox: [-107.30654403, 39.34524496, -104.43945088, 41.31984504],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_034032_20061203_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_034032_20061203_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "a5ad3ecd2058c063",
    },
    {
      id: "c0267d0d-7bc0-49c3-b971-b08368965ca3",
      source: "landsat",
      capture_date: "2007-09-26",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_033032_20070926_02_T1",
      additional_cog_urls: null,
      bbox: [-105.67613402, 39.34208492, -102.81737095, 41.28949508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_033032_20070926_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_033032_20070926_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "b7c5f1454589c6a2",
    },
    {
      id: "aef1c34e-7a87-490d-b564-c8236c44b69b",
      source: "landsat",
      capture_date: "2008-10-30",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_033032_20081030_02_T1",
      additional_cog_urls: null,
      bbox: [-105.76943406, 39.36015492, -102.92433091, 41.30242508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_033032_20081030_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_033032_20081030_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "8d1dc005945716f8",
    },
    {
      id: "1d868e35-4eca-47e9-a692-fdb1fb036058",
      source: "landsat",
      capture_date: "2009-11-18",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_033032_20091118_02_T1",
      additional_cog_urls: null,
      bbox: [-105.66894401, 39.33912492, -102.80315096, 41.28683508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_033032_20091118_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_033032_20091118_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "cc2c7c394a29968c",
    },
    {
      id: "0ccedbcd-6327-4a6d-a30f-5f0d0dc696d8",
      source: "landsat",
      capture_date: "2010-11-05",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_033032_20101105_02_T1",
      additional_cog_urls: null,
      bbox: [-105.69407403, 39.34485492, -102.82086095, 41.29209508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_033032_20101105_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_033032_20101105_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "3c45aac9e8e856c7",
    },
    {
      id: "ab7a5fef-c689-4845-a5e9-be409e719190",
      source: "naip",
      capture_date: "2011-07-23",
      cog_url:
        "https://naipeuwest.blob.core.windows.net/naip/v002/co/2011/co_100cm_2011/39104/m_3910409_se_13_1_20110723.tif?<SAS-REDACTED>",
      additional_cog_urls: null,
      bbox: [-104.941114, 39.747196, -104.871316, 39.815297],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=naip&item=co_m_3910409_se_13_1_20110723_20110901&assets=image&asset_bidx=image%7C1%2C2%2C3&format=png&max_size=128",
      resolution_m: 1.0,
      cloud_cover_pct: null,
      stac_item_id: "co_m_3910409_se_13_1_20110723_20110901",
      stac_collection: "naip",
      scene_key: "8de99ce7f9f98403",
    },
    {
      id: "2a45efcb-6d50-4046-ad44-03daecafc6c4",
      source: "landsat",
      capture_date: "2011-10-23",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LT05_L2SP_033032_20111023_02_T1",
      additional_cog_urls: null,
      bbox: [-105.68693403, 39.34736492, -102.81003094, 41.29483508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LT05_L2SP_033032_20111023_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LT05_L2SP_033032_20111023_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "f3ad416ae69a124c",
    },
    {
      id: "6398b36a-7b44-403e-8678-73918b4475c1",
      source: "landsat",
      capture_date: "2012-10-08",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LE07_L2SP_034032_20121008_02_T1",
      additional_cog_urls: null,
      bbox: [-107.24907402, 39.34090496, -104.32122089, 41.31380504],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LE07_L2SP_034032_20121008_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LE07_L2SP_034032_20121008_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "2abc8505e3404ccb",
    },
    {
      id: "5c0c89df-0922-4731-9167-709b52285f02",
      source: "naip",
      capture_date: "2013-07-16",
      cog_url:
        "https://naipeuwest.blob.core.windows.net/naip/v002/co/2013/co_100cm_2013/39104/m_3910409_se_13_1_20130716.tif?<SAS-REDACTED>",
      additional_cog_urls: null,
      bbox: [-104.941067, 39.747232, -104.871363, 39.815261],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=naip&item=co_m_3910409_se_13_1_20130716_20130917&assets=image&asset_bidx=image%7C1%2C2%2C3&format=png&max_size=128",
      resolution_m: 1.0,
      cloud_cover_pct: null,
      stac_item_id: "co_m_3910409_se_13_1_20130716_20130917",
      stac_collection: "naip",
      scene_key: "3dbb00169e52a68d",
    },
    {
      id: "7fdcac16-3c75-4f1f-862b-e32f7e7399a4",
      source: "landsat",
      capture_date: "2013-09-26",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LC08_L2SP_033032_20130926_02_T1",
      additional_cog_urls: null,
      bbox: [-105.5982038, 39.25331492, -102.83563069, 41.38720508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LC08_L2SP_033032_20130926_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.01,
      stac_item_id: "LC08_L2SP_033032_20130926_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "b768d2622a89b563",
    },
    {
      id: "db846c57-4e46-42cd-a2ac-2081644ecebb",
      source: "landsat",
      capture_date: "2014-11-16",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LC08_L2SP_033033_20141116_02_T1",
      additional_cog_urls: null,
      bbox: [-106.0350904, 37.82810489, -103.32707446, 39.95445511],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LC08_L2SP_033033_20141116_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.06,
      stac_item_id: "LC08_L2SP_033033_20141116_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "a4c3c4abd14a4773",
    },
    {
      id: "eb49bc04-9fe3-40a3-ae5b-054c4e72be70",
      source: "naip",
      capture_date: "2015-09-10",
      cog_url:
        "https://naipeuwest.blob.core.windows.net/naip/v002/co/2015/co_100cm_2015/39104/m_3910409_se_13_1_20150910.tif?<SAS-REDACTED>",
      additional_cog_urls: null,
      bbox: [-104.941289, 39.747133, -104.871245, 39.815396],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=naip&item=co_m_3910409_se_13_1_20150910_20151102&assets=image&asset_bidx=image%7C1%2C2%2C3&format=png&max_size=128",
      resolution_m: 1.0,
      cloud_cover_pct: null,
      stac_item_id: "co_m_3910409_se_13_1_20150910_20151102",
      stac_collection: "naip",
      scene_key: "17b9f2802f1b4fd0",
    },
    {
      id: "a9a6add9-4a5b-4877-99f1-c1408dc00ba4",
      source: "landsat",
      capture_date: "2015-11-03",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LC08_L2SP_033032_20151103_02_T1",
      additional_cog_urls: null,
      bbox: [-105.6053838, 39.25344492, -102.84280069, 41.38717508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LC08_L2SP_033032_20151103_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.04,
      stac_item_id: "LC08_L2SP_033032_20151103_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "5a99dcd655100516",
    },
    {
      id: "aaaa759d-9215-46b2-8903-015076365fef",
      source: "sentinel2",
      capture_date: "2015-12-16",
      cog_url:
        "https://sentinel2l2a01.blob.core.windows.net/sentinel2-l2/13/T/EE/2015/12/16/S2A_MSIL2A_20151216T175252_N0300_R098_T13TEE_20210526T043020.SAFE/GRANULE/L2A_T13TEE_A002526_20151216T175254/IMG_DATA/R10m/T13TEE_20151216T175252_TCI_10m.tif?<SAS-REDACTED>",
      additional_cog_urls: null,
      bbox: [-105.00023656, 39.65455731, -103.70165934, 40.65085652],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=sentinel-2-l2a&item=S2A_MSIL2A_20151216T175252_R098_T13TEE_20210526T043020&assets=visual&asset_bidx=visual%7C1%2C2%2C3&nodata=0&format=png&max_size=128",
      resolution_m: 10.0,
      cloud_cover_pct: 0.001751,
      stac_item_id: "S2A_MSIL2A_20151216T175252_R098_T13TEE_20210526T043020",
      stac_collection: "sentinel-2-l2a",
      scene_key: "dc0c31149379cfc9",
    },
    {
      id: "7257b65f-7774-4f06-a562-ea41b32495be",
      source: "landsat",
      capture_date: "2016-10-20",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LC08_L2SP_033033_20161020_02_T1",
      additional_cog_urls: null,
      bbox: [-106.0386004, 37.82814489, -103.33058446, 39.95442511],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LC08_L2SP_033033_20161020_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.02,
      stac_item_id: "LC08_L2SP_033033_20161020_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "e65afb3199985774",
    },
    {
      id: "9002bea7-55c5-436a-aec9-1158dadfa4b2",
      source: "sentinel2",
      capture_date: "2016-11-10",
      cog_url:
        "https://sentinel2l2a01.blob.core.windows.net/sentinel2-l2/13/T/EE/2016/11/10/S2A_MSIL2A_20161110T175252_N0212_R098_T13TEE_20210414T034820.SAFE/GRANULE/L2A_T13TEE_A007245_20161110T175253/IMG_DATA/R10m/T13TEE_20161110T175252_TCI_10m.tif?<SAS-REDACTED>",
      additional_cog_urls: null,
      bbox: [
        -105.00023438069769, 39.6545573069827, -103.71751759315202,
        40.01715582389984,
      ],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=sentinel-2-l2a&item=S2A_MSIL2A_20161110T175252_R098_T13TEE_20210414T034820&assets=visual&asset_bidx=visual%7C1%2C2%2C3&nodata=0&format=png&max_size=128",
      resolution_m: 10.0,
      cloud_cover_pct: 0.088098,
      stac_item_id: "S2A_MSIL2A_20161110T175252_R098_T13TEE_20210414T034820",
      stac_collection: "sentinel-2-l2a",
      scene_key: "dd02e396bca66019",
    },
    {
      id: "b163ae56-c777-4ab0-a531-98fbe09ac0ee",
      source: "naip",
      capture_date: "2017-09-02",
      cog_url:
        "https://naipeuwest.blob.core.windows.net/naip/v002/co/2017/co_100cm_2017/39104/m_3910409_se_13_1_20170902.tif?<SAS-REDACTED>",
      additional_cog_urls: null,
      bbox: [-104.941242, 39.747133, -104.871199, 39.815378],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=naip&item=co_m_3910409_se_13_1_20170902_20171017&assets=image&asset_bidx=image%7C1%2C2%2C3&format=png&max_size=128",
      resolution_m: 1.0,
      cloud_cover_pct: null,
      stac_item_id: "co_m_3910409_se_13_1_20170902_20171017",
      stac_collection: "naip",
      scene_key: "3f223bcea65669c8",
    },
    {
      id: "71016f80-4550-4a82-ae67-cc11794e9f3e",
      source: "landsat",
      capture_date: "2017-09-21",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LC08_L2SP_033033_20170921_02_T1",
      additional_cog_urls: null,
      bbox: [-106.0245504, 37.82796489, -103.31653446, 39.95454511],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LC08_L2SP_033033_20170921_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LC08_L2SP_033033_20170921_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "a95b1a9243995ba2",
    },
    {
      id: "2f521b94-205d-404b-b86c-8fc9e8908c38",
      source: "sentinel2",
      capture_date: "2017-11-30",
      cog_url:
        "https://sentinel2l2a01.blob.core.windows.net/sentinel2-l2/13/T/EE/2017/11/30/S2B_MSIL2A_20171130T174659_N0212_R098_T13TEE_20201014T231309.SAFE/GRANULE/L2A_T13TEE_A003842_20171130T174655/IMG_DATA/R10m/T13TEE_20171130T174659_TCI_10m.tif?<SAS-REDACTED>",
      additional_cog_urls: null,
      bbox: [
        -105.0002365638915, 39.6545573069827, -103.70165933840751,
        40.650856515774606,
      ],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=sentinel-2-l2a&item=S2B_MSIL2A_20171130T174659_R098_T13TEE_20201014T231309&assets=visual&asset_bidx=visual%7C1%2C2%2C3&nodata=0&format=png&max_size=128",
      resolution_m: 10.0,
      cloud_cover_pct: 0.100305,
      stac_item_id: "S2B_MSIL2A_20171130T174659_R098_T13TEE_20201014T231309",
      stac_collection: "sentinel-2-l2a",
      scene_key: "5a515ce0d1840b21",
    },
    {
      id: "ea9f79f5-9b1f-408e-8854-b6fe9136d11a",
      source: "landsat",
      capture_date: "2018-09-15",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LC08_L2SP_034032_20180915_02_T1",
      additional_cog_urls: null,
      bbox: [-107.16591377, 39.24248495, -104.37418066, 41.39787505],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LC08_L2SP_034032_20180915_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.03,
      stac_item_id: "LC08_L2SP_034032_20180915_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "f85f1a449d98af83",
    },
    {
      id: "919a90d9-6054-4bf7-8d80-b3f6b96253d4",
      source: "sentinel2",
      capture_date: "2018-12-18",
      cog_url:
        "https://sentinel2l2a01.blob.core.windows.net/sentinel2-l2/13/T/EE/2018/12/18/S2B_MSIL2A_20181218T175739_N0212_R141_T13TEE_20201008T111706.SAFE/GRANULE/L2A_T13TEE_A009319_20181218T175738/IMG_DATA/R10m/T13TEE_20181218T175739_TCI_10m.tif?<SAS-REDACTED>",
      additional_cog_urls: null,
      bbox: [-105.000244, 39.6579798298449, -103.98859, 40.650856515774606],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=sentinel-2-l2a&item=S2B_MSIL2A_20181218T175739_R141_T13TEE_20201008T111706&assets=visual&asset_bidx=visual%7C1%2C2%2C3&nodata=0&format=png&max_size=128",
      resolution_m: 10.0,
      cloud_cover_pct: 0.109537,
      stac_item_id: "S2B_MSIL2A_20181218T175739_R141_T13TEE_20201008T111706",
      stac_collection: "sentinel-2-l2a",
      scene_key: "992991f51624e563",
    },
    {
      id: "16857fab-0f35-452b-9012-ae55c9668756",
      source: "naip",
      capture_date: "2019-08-03",
      cog_url:
        "https://naipeuwest.blob.core.windows.net/naip/v002/co/2019/co_60cm_2019/39104/m_3910409_se_13_060_20190803.tif?<SAS-REDACTED>",
      additional_cog_urls: null,
      bbox: [-104.939934, 39.748144, -104.872509, 39.814369],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=naip&item=co_m_3910409_se_13_060_20190803_20191121&assets=image&asset_bidx=image%7C1%2C2%2C3&format=png&max_size=128",
      resolution_m: 0.6,
      cloud_cover_pct: null,
      stac_item_id: "co_m_3910409_se_13_060_20190803_20191121",
      stac_collection: "naip",
      scene_key: "2aab0c7515256f47",
    },
    {
      id: "f8f44b25-5cf8-436a-b21e-ba1dfbcfe81c",
      source: "landsat",
      capture_date: "2019-10-13",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LC08_L2SP_033033_20191013_02_T1",
      additional_cog_urls: null,
      bbox: [-106.0315804, 37.82805489, -103.32356446, 39.95448511],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LC08_L2SP_033033_20191013_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.04,
      stac_item_id: "LC08_L2SP_033033_20191013_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "bad54c921c839b7c",
    },
    {
      id: "4d4248a1-17ab-4173-b0eb-4790e12fd18f",
      source: "sentinel2",
      capture_date: "2019-11-18",
      cog_url:
        "https://sentinel2l2a01.blob.core.windows.net/sentinel2-l2/13/T/EE/2019/11/18/S2A_MSIL2A_20191118T175631_N0212_R141_T13TEE_20201003T174115.SAFE/GRANULE/L2A_T13TEE_A023018_20191118T175629/IMG_DATA/R10m/T13TEE_20191118T175631_TCI_10m.tif?<SAS-REDACTED>",
      additional_cog_urls: null,
      bbox: [-105.000244, 39.65805102591974, -104.00105, 40.650856515774606],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=sentinel-2-l2a&item=S2A_MSIL2A_20191118T175631_R141_T13TEE_20201003T174115&assets=visual&asset_bidx=visual%7C1%2C2%2C3&nodata=0&format=png&max_size=128",
      resolution_m: 10.0,
      cloud_cover_pct: 0.090079,
      stac_item_id: "S2A_MSIL2A_20191118T175631_R141_T13TEE_20201003T174115",
      stac_collection: "sentinel-2-l2a",
      scene_key: "be19ac0afccc83ff",
    },
    {
      id: "bbf0026e-452e-4c4b-aac8-94dae8123de1",
      source: "landsat",
      capture_date: "2020-09-29",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LC08_L2SP_033033_20200929_02_T1",
      additional_cog_urls: null,
      bbox: [-106.0315804, 37.82805489, -103.32356446, 39.95448511],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LC08_L2SP_033033_20200929_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.01,
      stac_item_id: "LC08_L2SP_033033_20200929_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "d3776c9799795446",
    },
    {
      id: "5d96d16a-fc6a-4852-be3f-ef5d5fa27503",
      source: "sentinel2",
      capture_date: "2020-11-27",
      cog_url:
        "https://sentinel2l2a01.blob.core.windows.net/sentinel2-l2/13/T/EE/2020/11/27/S2B_MSIL2A_20201127T175709_N0212_R141_T13TEE_20201128T162535.SAFE/GRANULE/L2A_T13TEE_A019472_20201127T175823/IMG_DATA/R10m/T13TEE_20201127T175709_TCI_10m.tif?<SAS-REDACTED>",
      additional_cog_urls: null,
      bbox: [
        -105.0002365638915, 39.65801382178425, -103.99556772969079,
        40.650856515774606,
      ],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=sentinel-2-l2a&item=S2B_MSIL2A_20201127T175709_R141_T13TEE_20201128T162535&assets=visual&asset_bidx=visual%7C1%2C2%2C3&nodata=0&format=png&max_size=128",
      resolution_m: 10.0,
      cloud_cover_pct: 0.618522,
      stac_item_id: "S2B_MSIL2A_20201127T175709_R141_T13TEE_20201128T162535",
      stac_collection: "sentinel-2-l2a",
      scene_key: "e845b230fa8b2289",
    },
    {
      id: "d908f8bb-9c86-411b-b6f4-796624d4ca38",
      source: "naip",
      capture_date: "2021-07-28",
      cog_url:
        "https://naipeuwest.blob.core.windows.net/naip/v002/co/2021/co_060cm_2021/39104/09/m_3910409_se_13_060_20210728.tif?<SAS-REDACTED>",
      additional_cog_urls: null,
      bbox: [-104.939934, 39.748144, -104.872509, 39.814369],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=naip&item=co_m_3910409_se_13_060_20210728&assets=image&asset_bidx=image%7C1%2C2%2C3&format=png&max_size=128",
      resolution_m: 0.6,
      cloud_cover_pct: null,
      stac_item_id: "co_m_3910409_se_13_060_20210728",
      stac_collection: "naip",
      scene_key: "eb72f52b9db57aba",
    },
    {
      id: "82ba6f31-5eae-4c01-9218-ddbceec3b490",
      source: "landsat",
      capture_date: "2021-11-07",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LC09_L2SP_033033_20211107_02_T1",
      additional_cog_urls: null,
      bbox: [-105.6698504, 37.82854488, -102.99012447, 39.95714512],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LC09_L2SP_033033_20211107_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.1,
      stac_item_id: "LC09_L2SP_033033_20211107_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "ea723197fff1709f",
    },
    {
      id: "4240f54f-66b8-473a-aaaa-3d830a3fb880",
      source: "sentinel2",
      capture_date: "2021-12-02",
      cog_url:
        "https://sentinel2l2a01.blob.core.windows.net/sentinel2-l2/13/T/EE/2021/12/02/S2B_MSIL2A_20211202T175719_N0300_R141_T13TEE_20211203T065332.SAFE/GRANULE/L2A_T13TEE_A024763_20211202T180003/IMG_DATA/R10m/T13TEE_20211202T175719_TCI_10m.tif?<SAS-REDACTED>",
      additional_cog_urls: null,
      bbox: [-105.000244, 39.65802413, -103.99594, 40.65085652],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=sentinel-2-l2a&item=S2B_MSIL2A_20211202T175719_R141_T13TEE_20211203T065332&assets=visual&asset_bidx=visual%7C1%2C2%2C3&nodata=0&format=png&max_size=128",
      resolution_m: 10.0,
      cloud_cover_pct: 0.179785,
      stac_item_id: "S2B_MSIL2A_20211202T175719_R141_T13TEE_20211203T065332",
      stac_collection: "sentinel-2-l2a",
      scene_key: "cab7ffeba95a07d6",
    },
    {
      id: "59bd8205-e6a9-4d4f-8aa7-5bb8e9bae6e0",
      source: "sentinel2",
      capture_date: "2022-11-22",
      cog_url:
        "https://sentinel2l2a01.blob.core.windows.net/sentinel2-l2/13/T/DE/2022/11/22/S2A_MSIL2A_20221122T175641_N0400_R141_T13TDE_20221123T050707.SAFE/GRANULE/L2A_T13TDE_A038748_20221122T175828/IMG_DATA/R10m/T13TDE_20221122T175641_TCI_10m.tif?<SAS-REDACTED>",
      additional_cog_urls: null,
      bbox: [-106.18317, 39.6557526, -104.88455, 40.6507988],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=sentinel-2-l2a&item=S2A_MSIL2A_20221122T175641_R141_T13TDE_20221123T050707&assets=visual&asset_bidx=visual%7C1%2C2%2C3&nodata=0&format=png&max_size=128",
      resolution_m: 10.0,
      cloud_cover_pct: 0.015899,
      stac_item_id: "S2A_MSIL2A_20221122T175641_R141_T13TDE_20221123T050707",
      stac_collection: "sentinel-2-l2a",
      scene_key: "3072ad1594443d7a",
    },
    {
      id: "78a33374-3b81-4d57-b6b5-f9e93ca3f2ab",
      source: "landsat",
      capture_date: "2022-11-30",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LC09_L2SP_033032_20221130_02_T1",
      additional_cog_urls: null,
      bbox: [-105.60894381, 39.25620492, -102.84648069, 41.38445508],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LC09_L2SP_033032_20221130_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.05,
      stac_item_id: "LC09_L2SP_033032_20221130_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "fbe6f47ed8967ae8",
    },
    {
      id: "b60c677f-d771-4ac8-b266-82e25a0a0648",
      source: "naip",
      capture_date: "2023-09-25",
      cog_url:
        "https://naipeuwest.blob.core.windows.net/naip/v002/co/2023/co_030cm_2023/39104/m_3910409_se_13_030_20230925_20240104.tif?<SAS-REDACTED>",
      additional_cog_urls: null,
      bbox: [-104.941059, 39.747242, -104.871375, 39.815256],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=naip&item=co_m_3910409_se_13_030_20230925_20240104&assets=image&asset_bidx=image%7C1%2C2%2C3&format=png&max_size=128",
      resolution_m: 0.3,
      cloud_cover_pct: null,
      stac_item_id: "co_m_3910409_se_13_030_20230925_20240104",
      stac_collection: "naip",
      scene_key: "6172de1bf50f6d68",
    },
    {
      id: "2b829e0b-bb9b-4809-a281-8f227d2359b1",
      source: "landsat",
      capture_date: "2023-10-16",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LC09_L2SP_033033_20231016_02_T1",
      additional_cog_urls: null,
      bbox: [
        -106.06669040220638, 37.83117489028675, -103.35515446380039,
        39.95416510971325,
      ],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LC09_L2SP_033033_20231016_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.01,
      stac_item_id: "LC09_L2SP_033033_20231016_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "8a6702fb4cccb493",
    },
    {
      id: "b92e2fbb-e7f1-463c-9b08-74e1fd2b2290",
      source: "sentinel2",
      capture_date: "2023-12-17",
      cog_url:
        "https://sentinel2l2a01.blob.core.windows.net/sentinel2-l2/13/T/DE/2023/12/17/S2A_MSIL2A_20231217T175741_N0510_R141_T13TDE_20231220T075806.SAFE/GRANULE/L2A_T13TDE_A044325_20231217T175740/IMG_DATA/R10m/T13TDE_20231217T175741_TCI_10m.tif?<SAS-REDACTED>",
      additional_cog_urls: null,
      bbox: [-106.1831726, 39.6557526, -104.8845569, 40.6507988],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=sentinel-2-l2a&item=S2A_MSIL2A_20231217T175741_R141_T13TDE_20231220T075806&assets=visual&asset_bidx=visual%7C1%2C2%2C3&nodata=0&format=png&max_size=128",
      resolution_m: 10.0,
      cloud_cover_pct: 0.002362,
      stac_item_id: "S2A_MSIL2A_20231217T175741_R141_T13TDE_20231220T075806",
      stac_collection: "sentinel-2-l2a",
      scene_key: "819faab0823d0433",
    },
    {
      id: "753674e3-9a20-4cd9-99d5-69c72d38d801",
      source: "landsat",
      capture_date: "2024-10-02",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LC09_L2SP_033033_20241002_02_T1",
      additional_cog_urls: null,
      bbox: [
        -106.04562040201917, 37.83094488993814, -103.33760446401124,
        39.954365110061865,
      ],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LC09_L2SP_033033_20241002_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.0,
      stac_item_id: "LC09_L2SP_033033_20241002_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "fdfb42203677e569",
    },
    {
      id: "154f354f-2465-4def-a208-8b058a56139c",
      source: "sentinel2",
      capture_date: "2024-12-06",
      cog_url:
        "https://sentinel2l2a01.blob.core.windows.net/sentinel2-l2/13/T/EE/2024/12/06/S2B_MSIL2A_20241206T175639_N0511_R141_T13TEE_20241206T211053.SAFE/GRANULE/L2A_T13TEE_A040493_20241206T180051/IMG_DATA/R10m/T13TEE_20241206T175639_TCI_10m.tif?<SAS-REDACTED>",
      additional_cog_urls: null,
      bbox: [-105.0002366, 39.6580283, -103.9970918, 40.6508565],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=sentinel-2-l2a&item=S2B_MSIL2A_20241206T175639_R141_T13TEE_20241206T211053&assets=visual&asset_bidx=visual%7C1%2C2%2C3&nodata=0&format=png&max_size=128",
      resolution_m: 10.0,
      cloud_cover_pct: 0.00252,
      stac_item_id: "S2B_MSIL2A_20241206T175639_R141_T13TEE_20241206T211053",
      stac_collection: "sentinel-2-l2a",
      scene_key: "96bb52814424b386",
    },
    {
      id: "d4523269-32e4-43eb-885b-d7fd3c3c3b59",
      source: "landsat",
      capture_date: "2025-09-27",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LC08_L2SP_033032_20250927_02_T1",
      additional_cog_urls: null,
      bbox: [
        -105.6161438012832, 39.253564917906395, -102.84997068722838,
        41.38711508209361,
      ],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LC08_L2SP_033032_20250927_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.04,
      stac_item_id: "LC08_L2SP_033032_20250927_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "c024b6df8875d9e5",
    },
    {
      id: "eecc35bd-3fd1-40e1-b201-c0e0d38593ac",
      source: "sentinel2",
      capture_date: "2025-11-13",
      cog_url:
        "https://sentinel2l2a01.blob.core.windows.net/sentinel2-l2/13/T/EE/2025/11/13/S2C_MSIL2A_20251113T174611_N0511_R098_T13TEE_20251113T204309.SAFE/GRANULE/L2A_T13TEE_A006217_20251113T174800/IMG_DATA/R10m/T13TEE_20251113T174611_TCI_10m.tif?<SAS-REDACTED>",
      additional_cog_urls: null,
      bbox: [-105.0002366, 39.6545573, -103.7016593, 40.6508565],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=sentinel-2-l2a&item=S2C_MSIL2A_20251113T174611_R098_T13TEE_20251113T204309&assets=visual&asset_bidx=visual%7C1%2C2%2C3&nodata=0&format=png&max_size=128",
      resolution_m: 10.0,
      cloud_cover_pct: 0.00069,
      stac_item_id: "S2C_MSIL2A_20251113T174611_R098_T13TEE_20251113T204309",
      stac_collection: "sentinel-2-l2a",
      scene_key: "7448b02ae98dfbd4",
    },
    {
      id: "cf54f21d-2b18-483e-bacd-c1eb852968b4",
      source: "landsat",
      capture_date: "2026-08-05",
      cog_url:
        "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2/items/LC09_L2SP_033033_20260805_02_T1",
      additional_cog_urls: null,
      bbox: [
        -106.05265040209255, 37.83103489005537, -103.3446244639239,
        39.95429510994463,
      ],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=landsat-c2-l2&item=LC09_L2SP_033033_20260805_02_T1&assets=red&assets=green&assets=blue&color_formula=gamma+RGB+2.7%2C+saturation+1.5%2C+sigmoidal+RGB+15+0.55&format=png&max_size=128",
      resolution_m: 30.0,
      cloud_cover_pct: 0.05,
      stac_item_id: "LC09_L2SP_033033_20260805_02_T1",
      stac_collection: "landsat-c2-l2",
      scene_key: "6fb04d5abaa28390",
    },
    {
      id: "b035b3d0-a7b1-45ae-9aee-1b401225dd67",
      source: "sentinel2",
      capture_date: "2026-08-20",
      cog_url:
        "https://sentinel2l2a01.blob.core.windows.net/sentinel2-l2/13/T/EE/2026/08/20/S2C_MSIL2A_20260820T173901_N0512_R098_T13TEE_20260820T223509.SAFE/GRANULE/L2A_T13TEE_A010221_20260820T174731/IMG_DATA/R10m/T13TEE_20260820T173901_TCI_10m.tif?<SAS-REDACTED>",
      additional_cog_urls: null,
      bbox: [-105.0002366, 39.6545573, -103.7016593, 40.6508565],
      thumbnail_url:
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=sentinel-2-l2a&item=S2C_MSIL2A_20260820T173901_R098_T13TEE_20260820T223509&assets=visual&asset_bidx=visual%7C1%2C2%2C3&nodata=0&format=png&max_size=128",
      resolution_m: 10.0,
      cloud_cover_pct: 0.000206,
      stac_item_id: "S2C_MSIL2A_20260820T173901_R098_T13TEE_20260820T223509",
      stac_collection: "sentinel-2-l2a",
      scene_key: "425ae5c30f3bd276",
    },
  ],
  withheld: 0,
} as const;
