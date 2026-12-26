-- 04: the featured parcels, individually. Read-only.
BEGIN READ ONLY;

SELECT f.display_order, f.slug, f.name, left(f.parcel_id::text, 8) AS parcel, p.county, p.state_fips,
       count(ps.id) AS total,
       count(ps.id) FILTER (WHERE ps.source = 'usgs_topo')  AS usgs_topo,
       count(ps.id) FILTER (WHERE ps.source = 'naip')       AS naip,
       count(ps.id) FILTER (WHERE ps.source = 'landsat')    AS landsat,
       count(ps.id) FILTER (WHERE ps.source = 'sentinel2')  AS sentinel2,
       min(s.capture_date) AS earliest, max(s.capture_date) AS latest,
       count(ps.id) FILTER (WHERE s.capture_date >= DATE '2015-01-01') AS from_2015
FROM featured_locations f
JOIN parcels p ON p.id = f.parcel_id
LEFT JOIN parcel_scenes ps ON ps.parcel_id = f.parcel_id
LEFT JOIN scenes s ON s.id = ps.scene_id
GROUP BY f.display_order, f.slug, f.name, f.parcel_id, p.county, p.state_fips
ORDER BY f.display_order, f.slug;

-- featured parcels, cards per year 2015+
SELECT f.slug,
       string_agg(yr::text || ':' || n::text, ' ' ORDER BY yr) AS cards_per_year_2015_on
FROM featured_locations f
JOIN LATERAL (
  SELECT extract(year FROM s.capture_date)::int AS yr, count(*) AS n
  FROM parcel_scenes ps JOIN scenes s ON s.id = ps.scene_id
  WHERE ps.parcel_id = f.parcel_id AND s.capture_date >= DATE '2015-01-01'
  GROUP BY 1
) y ON true
GROUP BY f.slug ORDER BY f.slug;

-- featured parcels: property-event cards the strip shows by default
-- (Timeline.tsx default filters: sale, permit_building, permit_demolition; dated only)
SELECT f.slug,
       count(e.id) AS all_events,
       count(e.id) FILTER (WHERE e.event_date IS NOT NULL AND e.event_type IN ('sale','permit_building','permit_demolition')) AS default_visible_event_cards
FROM featured_locations f LEFT JOIN property_events e ON e.parcel_id = f.parcel_id
GROUP BY f.slug ORDER BY f.slug;

COMMIT;
