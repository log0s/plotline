-- 07: what the panel could show as identifiers. Read-only.
BEGIN READ ONLY;

-- parcels by county: is a tract and a county present?
SELECT coalesce(p.state_fips, '-') AS state, coalesce(p.county, '(null)') AS county,
       count(*) AS parcels,
       count(p.census_tract_id) AS with_tract,
       count(*) FILTER (WHERE EXISTS (SELECT 1 FROM property_events e WHERE e.parcel_id = p.id)) AS with_events
FROM parcels p
GROUP BY 1, 2 ORDER BY 3 DESC, 1, 2;

-- tract id shape
SELECT length(census_tract_id) AS tract_len, count(*) FROM parcels GROUP BY 1 ORDER BY 1;

-- property_events columns (is a county parcel number stored anywhere?)
SELECT column_name, data_type FROM information_schema.columns
WHERE table_schema = 'public' AND table_name = 'property_events' ORDER BY ordinal_position;

-- event sources per county, and what their source_record_id looks like
SELECT p.county, e.source, e.event_type, count(*) AS events,
       min(e.source_record_id) AS sample_source_record_id
FROM property_events e JOIN parcels p ON p.id = e.parcel_id
GROUP BY 1, 2, 3 ORDER BY 1, 2, 3;

-- keys present in raw_data per source (where a county's own parcel number would live, if kept)
SELECT e.source, k.key, count(*) AS rows_with_key
FROM property_events e, LATERAL jsonb_object_keys(e.raw_data::jsonb) AS k(key)
GROUP BY 1, 2 ORDER BY 1, 3 DESC, 2;

-- parcels whose id is not a random UUID (test fixtures?)
SELECT id, address, county, census_tract_id, created_at::date FROM parcels
WHERE id::text ~ '^(.)\1{7}-' ORDER BY id;

COMMIT;
