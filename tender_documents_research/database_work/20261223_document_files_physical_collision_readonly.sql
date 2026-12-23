-- WIP-9.4.1: exact scope of the failed physical uniqueness preflight.
-- Run only via the approved S13 document DB read-only route. No DDL/DML.
BEGIN READ ONLY;
SET LOCAL statement_timeout = '60s';

WITH collision_groups AS (
    SELECT procurement_id, pipeline_generation, physical_download_key,
           count(*) AS row_count,
           count(canonical_source_document_id) AS canonical_rows,
           count(DISTINCT canonical_source_document_id) AS canonical_ids,
           count(DISTINCT url_hash) AS url_hashes,
           count(DISTINCT local_path) AS saved_paths,
           count(*) FILTER (WHERE local_path IS NOT NULL) AS rows_with_path
    FROM public.document_files
    WHERE physical_download_key IS NOT NULL
    GROUP BY procurement_id, pipeline_generation, physical_download_key
    HAVING count(*) > 1
), classified AS (
    SELECT *,
           CASE
             WHEN canonical_rows = 1 THEN 'ONE_CANONICAL_WITH_NULLS'
             WHEN canonical_rows = 0 THEN 'NO_CANONICAL_ID'
             WHEN canonical_rows > 1 THEN 'MULTIPLE_CANONICAL_ROWS'
           END AS shape
    FROM collision_groups
)
SELECT pipeline_generation, shape,
       count(*) AS groups,
       count(DISTINCT procurement_id) AS procurements,
       sum(row_count) AS affected_file_rows,
       sum(row_count - 1) AS excess_over_one_row,
       count(*) FILTER (WHERE url_hashes > 1) AS distinct_url_hash_groups,
       count(*) FILTER (WHERE saved_paths > 1) AS distinct_saved_path_groups,
       count(*) FILTER (WHERE rows_with_path > saved_paths) AS shared_saved_path_groups
FROM classified
GROUP BY pipeline_generation, shape
ORDER BY pipeline_generation, shape;

-- Only the existing five recovery IDs: no broad file-level dump.
SELECT procurement_id, pipeline_generation,
       count(*) AS groups, sum(row_count) AS affected_file_rows
FROM (
    SELECT procurement_id, pipeline_generation, physical_download_key,
           count(*) AS row_count
    FROM public.document_files
    WHERE procurement_id IN (329187,473936,486451,486664,486242)
      AND physical_download_key IS NOT NULL
    GROUP BY procurement_id, pipeline_generation, physical_download_key
    HAVING count(*) > 1
) g
GROUP BY procurement_id, pipeline_generation
ORDER BY procurement_id, pipeline_generation;
ROLLBACK;
