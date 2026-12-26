-- 03: imagery cards per calendar year, 2015 onward and the decades before. Read-only.
BEGIN READ ONLY;

-- per year, 2015+: cards across all 51 parcels by source, and the
-- min / median / max number of cards a single parcel shows in that year
WITH py AS (
  SELECT p.id AS parcel_id, y.yr,
         count(ps.id) FILTER (WHERE x.source = 'naip')      AS naip,
         count(ps.id) FILTER (WHERE x.source = 'landsat')   AS landsat,
         count(ps.id) FILTER (WHERE x.source = 'sentinel2') AS sentinel2,
         count(ps.id)                                       AS total
  FROM parcels p
  CROSS JOIN generate_series(2015, 2026) AS y(yr)
  LEFT JOIN (
    SELECT ps.id, ps.parcel_id, ps.source, extract(year FROM s.capture_date)::int AS yr
    FROM parcel_scenes ps JOIN scenes s ON s.id = ps.scene_id
  ) x ON x.parcel_id = p.id AND x.yr = y.yr
  LEFT JOIN parcel_scenes ps ON ps.id = x.id
  GROUP BY p.id, y.yr
)
SELECT yr,
       sum(naip) AS naip, sum(landsat) AS landsat, sum(sentinel2) AS sentinel2, sum(total) AS all_cards,
       min(total) AS min_per_parcel,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY total) AS median_per_parcel,
       max(total) AS max_per_parcel
FROM py GROUP BY yr ORDER BY yr;

-- share of each source in the 2015+ cards
SELECT ps.source, count(*) AS cards_2015_on,
       round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS pct
FROM parcel_scenes ps JOIN scenes s ON s.id = ps.scene_id
WHERE s.capture_date >= DATE '2015-01-01'
GROUP BY 1 ORDER BY 2 DESC;

-- cards per parcel falling on/after 2015 vs before
WITH t AS (
  SELECT p.id,
         count(ps.id) FILTER (WHERE s.capture_date >= DATE '2015-01-01') AS from_2015,
         count(ps.id) FILTER (WHERE s.capture_date <  DATE '2015-01-01') AS before_2015
  FROM parcels p LEFT JOIN parcel_scenes ps ON ps.parcel_id = p.id LEFT JOIN scenes s ON s.id = ps.scene_id
  GROUP BY p.id
)
SELECT min(from_2015) AS min_from_2015, percentile_cont(0.5) WITHIN GROUP (ORDER BY from_2015) AS median_from_2015, max(from_2015) AS max_from_2015,
       min(before_2015) AS min_before, percentile_cont(0.5) WITHIN GROUP (ORDER BY before_2015) AS median_before, max(before_2015) AS max_before
FROM t;

-- the whole span by decade (what a linear time axis has to hold)
SELECT (extract(year FROM s.capture_date)::int / 10) * 10 AS decade,
       count(*) FILTER (WHERE ps.source = 'usgs_topo') AS usgs_topo,
       count(*) FILTER (WHERE ps.source = 'naip')      AS naip,
       count(*) FILTER (WHERE ps.source = 'landsat')   AS landsat,
       count(*) FILTER (WHERE ps.source = 'sentinel2') AS sentinel2
FROM parcel_scenes ps JOIN scenes s ON s.id = ps.scene_id
GROUP BY 1 ORDER BY 1;

-- capture-date precision actually stored: day-of-year spread per source
SELECT ps.source,
       count(*) AS cards,
       count(*) FILTER (WHERE extract(month FROM s.capture_date) = 1 AND extract(day FROM s.capture_date) = 1) AS on_jan_1,
       count(DISTINCT to_char(s.capture_date, 'MM-DD')) AS distinct_month_days
FROM parcel_scenes ps JOIN scenes s ON s.id = ps.scene_id
GROUP BY 1 ORDER BY 1;

-- two cards of one parcel on the same date (a tick collision on the axis)
SELECT count(*) AS same_date_pairs FROM (
  SELECT ps.parcel_id, s.capture_date FROM parcel_scenes ps JOIN scenes s ON s.id = ps.scene_id
  GROUP BY 1, 2 HAVING count(*) > 1
) t;

COMMIT;
