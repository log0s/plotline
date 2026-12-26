-- 06: what the three mockup stat cards could be computed from. Read-only.
BEGIN READ ONLY;

-- which years and datasets carry which field, across all parcels
SELECT year, dataset, count(*) AS rows,
       count(total_population)       AS has_population,
       count(median_home_value)      AS has_home_value,
       count(owner_occupied_units)   AS has_owner_units,
       count(occupied_housing_units) AS has_occupied_units,
       count(*) FILTER (WHERE owner_occupied_units IS NOT NULL AND occupied_housing_units > 0) AS owner_share_computable
FROM census_snapshots GROUP BY 1, 2 ORDER BY 1, 2;

-- first and last year per parcel, per card, summarized
WITH span AS (
  SELECT p.id,
         min(c.year) FILTER (WHERE c.total_population IS NOT NULL)                                   AS pop_first,
         max(c.year) FILTER (WHERE c.total_population IS NOT NULL)                                   AS pop_last,
         count(*)    FILTER (WHERE c.total_population IS NOT NULL)                                   AS pop_points,
         min(c.year) FILTER (WHERE c.median_home_value IS NOT NULL AND c.dataset = 'acs5')           AS value_first,
         max(c.year) FILTER (WHERE c.median_home_value IS NOT NULL AND c.dataset = 'acs5')           AS value_last,
         count(*)    FILTER (WHERE c.median_home_value IS NOT NULL AND c.dataset = 'acs5')           AS value_points,
         min(c.year) FILTER (WHERE c.owner_occupied_units IS NOT NULL AND c.occupied_housing_units > 0) AS owner_first,
         max(c.year) FILTER (WHERE c.owner_occupied_units IS NOT NULL AND c.occupied_housing_units > 0) AS owner_last,
         count(*)    FILTER (WHERE c.owner_occupied_units IS NOT NULL AND c.occupied_housing_units > 0) AS owner_points,
         count(DISTINCT c.tract_fips)                                                                AS tract_ids
  FROM parcels p LEFT JOIN census_snapshots c ON c.parcel_id = p.id
  GROUP BY p.id
)
SELECT 'population' AS card, pop_first AS first_year, pop_last AS last_year, pop_points AS points, count(*) AS parcels FROM span GROUP BY 1,2,3,4
UNION ALL SELECT 'home value', value_first, value_last, value_points, count(*) FROM span GROUP BY 1,2,3,4
UNION ALL SELECT 'owner share', owner_first, owner_last, owner_points, count(*) FROM span GROUP BY 1,2,3,4
ORDER BY 1, 5 DESC;

-- how many distinct tract ids a parcel's series carries, and where the seams fall
WITH ordered AS (
  SELECT parcel_id, year, dataset, tract_fips,
         lag(tract_fips) OVER (PARTITION BY parcel_id ORDER BY year, dataset) AS prev
  FROM census_snapshots
)
SELECT year AS seam_at_year, count(*) AS parcels
FROM ordered WHERE prev IS NOT NULL AND prev <> tract_fips GROUP BY 1 ORDER BY 1;

WITH t AS (SELECT parcel_id, count(DISTINCT tract_fips) AS tract_ids FROM census_snapshots GROUP BY 1)
SELECT tract_ids, count(*) AS parcels FROM t GROUP BY 1 ORDER BY 1;

-- two rows for one parcel in the same year (decennial + ACS overlap)?
SELECT year, count(*) AS parcels_with_two_rows FROM (
  SELECT parcel_id, year FROM census_snapshots GROUP BY 1, 2 HAVING count(*) > 1
) t GROUP BY 1 ORDER BY 1;

-- zero or non-positive values a headline would have to handle
SELECT count(*) FILTER (WHERE total_population = 0)        AS population_zero,
       count(*) FILTER (WHERE median_home_value <= 0)      AS home_value_nonpositive,
       count(*) FILTER (WHERE occupied_housing_units = 0)  AS occupied_zero,
       count(*) FILTER (WHERE dataset = 'acs5' AND median_home_value IS NULL) AS acs_home_value_null,
       count(*) FILTER (WHERE dataset = 'acs5' AND owner_occupied_units IS NULL) AS acs_owner_null
FROM census_snapshots;

-- featured parcels: the raw series the three cards would read
SELECT f.slug, c.year, c.dataset, c.tract_fips, c.total_population, c.median_home_value,
       c.owner_occupied_units, c.occupied_housing_units,
       CASE WHEN c.occupied_housing_units > 0 THEN round(100.0 * c.owner_occupied_units / c.occupied_housing_units) END AS owner_pct
FROM featured_locations f JOIN census_snapshots c ON c.parcel_id = f.parcel_id
ORDER BY f.display_order, c.year, c.dataset;

-- parcels with no census rows at all
SELECT left(p.id::text, 8) AS parcel, p.county, p.state_fips, p.census_tract_id
FROM parcels p WHERE NOT EXISTS (SELECT 1 FROM census_snapshots c WHERE c.parcel_id = p.id);

COMMIT;
