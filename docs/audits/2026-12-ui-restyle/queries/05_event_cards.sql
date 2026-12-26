-- 05: property-event cards, which share the strip with imagery cards. Read-only.
BEGIN READ ONLY;

WITH ev AS (
  SELECT p.id,
         count(e.id) AS all_events,
         count(e.id) FILTER (WHERE e.event_date IS NOT NULL) AS dated,
         count(e.id) FILTER (WHERE e.event_date IS NOT NULL AND e.event_type IN ('sale','permit_building','permit_demolition')) AS default_visible
  FROM parcels p LEFT JOIN property_events e ON e.parcel_id = p.id
  GROUP BY p.id
)
SELECT count(*) AS parcels,
       count(*) FILTER (WHERE all_events > 0) AS parcels_with_events,
       min(default_visible) AS min_default, percentile_cont(0.5) WITHIN GROUP (ORDER BY default_visible) AS median_default, max(default_visible) AS max_default,
       max(dated) AS max_all_filters_on
FROM ev;

-- the parcels with the most event cards
SELECT left(p.id::text, 8) AS parcel, p.county,
       count(e.id) AS all_events,
       count(e.id) FILTER (WHERE e.event_date IS NOT NULL AND e.event_type IN ('sale','permit_building','permit_demolition')) AS default_visible,
       (SELECT count(*) FROM parcel_scenes ps WHERE ps.parcel_id = p.id) AS imagery_cards
FROM parcels p JOIN property_events e ON e.parcel_id = p.id
GROUP BY p.id, p.county ORDER BY default_visible DESC, all_events DESC LIMIT 10;

SELECT event_type, count(*), count(*) FILTER (WHERE event_date IS NULL) AS undated FROM property_events GROUP BY 1 ORDER BY 2 DESC;

COMMIT;
