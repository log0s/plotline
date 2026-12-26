-- 09: strip items on first render = imagery cards + default-visible event cards. Read-only.
-- Default event filters are sales + building permits (Timeline.tsx:143-145), dated events only (:170).
BEGIN READ ONLY;

WITH s AS (
  SELECT p.id,
         (SELECT count(*) FROM parcel_scenes ps WHERE ps.parcel_id = p.id) AS imagery,
         (SELECT count(*) FROM parcel_scenes ps WHERE ps.parcel_id = p.id AND ps.source = 'usgs_topo') AS topo,
         (SELECT count(*) FROM property_events e WHERE e.parcel_id = p.id AND e.event_date IS NOT NULL
            AND e.event_type IN ('sale','permit_building','permit_demolition')) AS events_default,
         (SELECT count(*) FROM property_events e WHERE e.parcel_id = p.id AND e.event_date IS NOT NULL) AS events_all
  FROM parcels p
)
SELECT 'imagery only' AS strip, min(imagery), percentile_cont(0.5) WITHIN GROUP (ORDER BY imagery) AS median, max(imagery) FROM s
UNION ALL SELECT 'imagery + default events', min(imagery + events_default), percentile_cont(0.5) WITHIN GROUP (ORDER BY imagery + events_default), max(imagery + events_default) FROM s
UNION ALL SELECT 'imagery + all events', min(imagery + events_all), percentile_cont(0.5) WITHIN GROUP (ORDER BY imagery + events_all), max(imagery + events_all) FROM s;

-- the parcels with the longest strips, with their topo count (topo labels are wider)
SELECT * FROM (
  SELECT left(p.id::text, 8) AS parcel, p.county,
         (SELECT count(*) FROM parcel_scenes ps WHERE ps.parcel_id = p.id) AS imagery,
         (SELECT count(*) FROM parcel_scenes ps WHERE ps.parcel_id = p.id AND ps.source = 'usgs_topo') AS topo,
         (SELECT count(*) FROM property_events e WHERE e.parcel_id = p.id AND e.event_date IS NOT NULL
            AND e.event_type IN ('sale','permit_building','permit_demolition')) AS events_default
  FROM parcels p
) t ORDER BY imagery + events_default DESC, parcel LIMIT 6;

-- parcels at the median strip length (70 items) and the median imagery count (69)
SELECT * FROM (
  SELECT left(p.id::text, 8) AS parcel, p.county,
         (SELECT count(*) FROM parcel_scenes ps WHERE ps.parcel_id = p.id) AS imagery,
         (SELECT count(*) FROM parcel_scenes ps WHERE ps.parcel_id = p.id AND ps.source = 'usgs_topo') AS topo,
         (SELECT count(*) FROM property_events e WHERE e.parcel_id = p.id AND e.event_date IS NOT NULL
            AND e.event_type IN ('sale','permit_building','permit_demolition')) AS events_default
  FROM parcels p
) t WHERE imagery + events_default IN (69, 70) ORDER BY parcel;

COMMIT;
