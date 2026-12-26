-- 02: imagery cards per parcel, by source. A "card" is one parcel_scenes row,
-- which is what GET /parcels/{id}/imagery returns (get_served_scenes). Read-only.
-- (The CTE is repeated per statement: a read-only transaction refuses CREATE TEMP VIEW.)
BEGIN READ ONLY;

-- min / median / max across all parcels, total and per source
WITH per_parcel AS (
  SELECT p.id AS parcel_id,
         count(ps.id)                                         AS total,
         count(ps.id) FILTER (WHERE ps.source = 'usgs_topo')  AS usgs_topo,
         count(ps.id) FILTER (WHERE ps.source = 'naip')       AS naip,
         count(ps.id) FILTER (WHERE ps.source = 'landsat')    AS landsat,
         count(ps.id) FILTER (WHERE ps.source = 'sentinel2')  AS sentinel2
  FROM parcels p LEFT JOIN parcel_scenes ps ON ps.parcel_id = p.id
  GROUP BY p.id
)
SELECT 'total' AS measure, min(total), percentile_cont(0.5) WITHIN GROUP (ORDER BY total) AS median, max(total), round(avg(total), 1) AS mean FROM per_parcel
UNION ALL SELECT 'usgs_topo', min(usgs_topo), percentile_cont(0.5) WITHIN GROUP (ORDER BY usgs_topo), max(usgs_topo), round(avg(usgs_topo), 1) FROM per_parcel
UNION ALL SELECT 'naip',      min(naip),      percentile_cont(0.5) WITHIN GROUP (ORDER BY naip),      max(naip),      round(avg(naip), 1)      FROM per_parcel
UNION ALL SELECT 'landsat',   min(landsat),   percentile_cont(0.5) WITHIN GROUP (ORDER BY landsat),   max(landsat),   round(avg(landsat), 1)   FROM per_parcel
UNION ALL SELECT 'sentinel2', min(sentinel2), percentile_cont(0.5) WITHIN GROUP (ORDER BY sentinel2), max(sentinel2), round(avg(sentinel2), 1) FROM per_parcel;

-- distribution of totals, in tens
WITH per_parcel AS (
  SELECT p.id AS parcel_id,
         count(ps.id)                                         AS total,
         count(ps.id) FILTER (WHERE ps.source = 'usgs_topo')  AS usgs_topo,
         count(ps.id) FILTER (WHERE ps.source = 'naip')       AS naip,
         count(ps.id) FILTER (WHERE ps.source = 'landsat')    AS landsat,
         count(ps.id) FILTER (WHERE ps.source = 'sentinel2')  AS sentinel2
  FROM parcels p LEFT JOIN parcel_scenes ps ON ps.parcel_id = p.id
  GROUP BY p.id
)
SELECT (total / 10) * 10 AS cards_from, (total / 10) * 10 + 9 AS cards_to, count(*) AS parcels
FROM per_parcel GROUP BY 1, 2 ORDER BY 1;

-- every parcel, largest first (id shortened; county for context)
WITH per_parcel AS (
  SELECT p.id AS parcel_id,
         count(ps.id)                                         AS total,
         count(ps.id) FILTER (WHERE ps.source = 'usgs_topo')  AS usgs_topo,
         count(ps.id) FILTER (WHERE ps.source = 'naip')       AS naip,
         count(ps.id) FILTER (WHERE ps.source = 'landsat')    AS landsat,
         count(ps.id) FILTER (WHERE ps.source = 'sentinel2')  AS sentinel2
  FROM parcels p LEFT JOIN parcel_scenes ps ON ps.parcel_id = p.id
  GROUP BY p.id
)
SELECT left(pp.parcel_id::text, 8) AS parcel, p.county, p.state_fips,
       pp.total, pp.usgs_topo, pp.naip, pp.landsat, pp.sentinel2,
       (SELECT min(s.capture_date) FROM parcel_scenes x JOIN scenes s ON s.id = x.scene_id WHERE x.parcel_id = pp.parcel_id) AS earliest,
       (SELECT max(s.capture_date) FROM parcel_scenes x JOIN scenes s ON s.id = x.scene_id WHERE x.parcel_id = pp.parcel_id) AS latest,
       (f.slug IS NOT NULL) AS featured
FROM per_parcel pp JOIN parcels p ON p.id = pp.parcel_id
LEFT JOIN featured_locations f ON f.parcel_id = pp.parcel_id
ORDER BY pp.total DESC, parcel;

COMMIT;
