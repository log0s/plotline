-- 08: thumbnail URL shape per source, as stored (before the API signs or bounds it). Read-only.
BEGIN READ ONLY;

SELECT ps.source,
       count(*) AS cards,
       count(s.thumbnail_url) AS with_thumbnail,
       count(*) FILTER (WHERE s.thumbnail_url IS NULL) AS without_thumbnail
FROM parcel_scenes ps JOIN scenes s ON s.id = ps.scene_id
GROUP BY 1 ORDER BY 1;

-- host + path shape of the stored thumbnail URL
SELECT ps.source,
       substring(s.thumbnail_url FROM '^https?://([^/]+)') AS host,
       regexp_replace(substring(s.thumbnail_url FROM '^https?://[^/]+(/[^?]*)'), '/[^/]+\.(jpg|jpeg|png|tif)$', '/<file>.\1') ~ '<file>' AS is_file_path,
       CASE WHEN s.thumbnail_url LIKE '%/api/data/v1/item/preview.png%' THEN 'pc rendered_preview'
            WHEN s.thumbnail_url ~ '\.(jpg|jpeg)(\?|$)' THEN 'static jpg'
            WHEN s.thumbnail_url ~ '\.png(\?|$)' THEN 'static png'
            ELSE 'other' END AS kind,
       count(*) AS cards
FROM parcel_scenes ps JOIN scenes s ON s.id = ps.scene_id
WHERE s.thumbnail_url IS NOT NULL
GROUP BY 1, 2, 3, 4 ORDER BY 1, 5 DESC;

-- one sample per source and kind
SELECT DISTINCT ON (ps.source, split_part(s.thumbnail_url, '?', 1) ~ 'preview.png')
       ps.source, left(s.thumbnail_url, 230) AS sample
FROM parcel_scenes ps JOIN scenes s ON s.id = ps.scene_id
WHERE s.thumbnail_url IS NOT NULL
ORDER BY ps.source, split_part(s.thumbnail_url, '?', 1) ~ 'preview.png', s.capture_date DESC;

-- thumbnails per parcel that are NOT self-signing previews (each one costs a sign call in list_imagery)
WITH t AS (
  SELECT ps.parcel_id,
         count(*) FILTER (WHERE s.thumbnail_url IS NOT NULL) AS thumbs,
         count(*) FILTER (WHERE s.thumbnail_url IS NOT NULL AND s.thumbnail_url NOT LIKE '%/api/data/v1/item/preview.png%') AS need_signing,
         count(*) FILTER (WHERE s.thumbnail_url IS NULL) AS placeholders
  FROM parcel_scenes ps JOIN scenes s ON s.id = ps.scene_id GROUP BY 1
)
SELECT min(thumbs) AS min_thumbs, percentile_cont(0.5) WITHIN GROUP (ORDER BY thumbs) AS median_thumbs, max(thumbs) AS max_thumbs,
       min(need_signing) AS min_signed, max(need_signing) AS max_signed,
       min(placeholders) AS min_placeholders, percentile_cont(0.5) WITHIN GROUP (ORDER BY placeholders) AS median_placeholders, max(placeholders) AS max_placeholders
FROM t;

-- mosaic components (extra tile layers per NAIP card, not thumbnails)
SELECT ps.source, coalesce(array_length(ps.mosaic_scene_ids, 1), 0) AS extra_cogs, count(*) AS cards
FROM parcel_scenes ps GROUP BY 1, 2 ORDER BY 1, 2;

COMMIT;
