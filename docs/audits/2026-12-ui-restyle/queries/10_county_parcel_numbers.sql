-- 10: could a county's own parcel number be derived from stored event rows? Read-only.
-- The number is not a column anywhere; it survives only inside property_events.raw_data,
-- under a different key per source. Values are not printed, only counted.
BEGIN READ ONLY;

WITH ids AS (
  SELECT e.parcel_id, p.county, e.source,
         CASE e.source
           WHEN 'denver_permits'   THEN e.raw_data::jsonb ->> 'SCHEDNUM'
           WHEN 'dc_permits'       THEN e.raw_data::jsonb ->> 'SSL'
           WHEN 'dc_sales'         THEN e.raw_data::jsonb ->> 'SSL'
           WHEN 'san_jose_permits' THEN e.raw_data::jsonb ->> 'ASSESSORS_PARCEL_NUMBER'
           WHEN 'nyc_permits'      THEN (e.raw_data::jsonb ->> 'block') || '-' || (e.raw_data::jsonb ->> 'lot')
         END AS county_parcel_no
  FROM property_events e JOIN parcels p ON p.id = e.parcel_id
),
per_parcel AS (
  SELECT parcel_id, county,
         count(*) AS events,
         count(*) FILTER (WHERE nullif(btrim(county_parcel_no), '') IS NULL) AS events_without_number,
         count(DISTINCT nullif(btrim(county_parcel_no), '')) AS distinct_numbers
  FROM ids GROUP BY 1, 2
)
SELECT county, left(parcel_id::text, 8) AS parcel, events, events_without_number, distinct_numbers
FROM per_parcel ORDER BY county, distinct_numbers DESC, parcel;

-- parcels in adapter counties with no event rows at all (no number derivable)
SELECT p.county, count(*) AS parcels,
       count(*) FILTER (WHERE NOT EXISTS (SELECT 1 FROM property_events e WHERE e.parcel_id = p.id)) AS with_no_events
FROM parcels p
WHERE lower(p.county) IN ('denver', 'adams', 'district of columbia', 'santa clara', 'new york')
GROUP BY 1 ORDER BY 1;

COMMIT;
