-- 01: what the local database holds. Read-only.
BEGIN READ ONLY;

SELECT version_num FROM alembic_version;

SELECT
  (SELECT count(*) FROM parcels)                                   AS parcels,
  (SELECT count(DISTINCT parcel_id) FROM parcel_scenes)            AS parcels_with_cards,
  (SELECT count(*) FROM parcel_scenes)                             AS cards,
  (SELECT count(*) FROM scenes)                                    AS scenes,
  (SELECT count(*) FROM featured_locations)                        AS featured,
  (SELECT count(DISTINCT parcel_id) FROM census_snapshots)         AS parcels_with_census,
  (SELECT count(DISTINCT parcel_id) FROM property_events)          AS parcels_with_events;

-- group_key shape per source: is anything still keyed by quarter?
SELECT ps.source,
       CASE WHEN ps.group_key ~ 'Q[1-4]$' THEN 'quarter'
            WHEN ps.group_key ~ 's$'      THEN 'decade'
            ELSE 'year' END                AS key_shape,
       count(*)                            AS cards,
       min(s.capture_date)                 AS earliest,
       max(s.capture_date)                 AS latest
FROM parcel_scenes ps JOIN scenes s ON s.id = ps.scene_id
GROUP BY 1, 2 ORDER BY 1, 2;

-- more than one card for the same parcel, source and calendar year?
SELECT source, max(n) AS max_cards_in_one_parcel_year, count(*) FILTER (WHERE n > 1) AS parcel_years_with_more_than_one
FROM (
  SELECT ps.parcel_id, ps.source, extract(year FROM s.capture_date) AS yr, count(*) AS n
  FROM parcel_scenes ps JOIN scenes s ON s.id = ps.scene_id
  GROUP BY 1, 2, 3
) t GROUP BY 1 ORDER BY 1;

-- when were the parcels' last runs?
SELECT status, count(*), min(created_at)::date AS first, max(created_at)::date AS last
FROM timeline_requests GROUP BY 1 ORDER BY 1;

COMMIT;
