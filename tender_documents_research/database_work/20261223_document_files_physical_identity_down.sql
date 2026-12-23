-- Lossless rollback. If post-migration physical rows violate either legacy key,
-- this transaction aborts without deleting or rewriting any row.
BEGIN;
SET LOCAL lock_timeout = '5s';
LOCK TABLE public.document_files IN ACCESS EXCLUSIVE MODE;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM public.document_files
         WHERE canonical_source_document_id IS NOT NULL
         GROUP BY canonical_source_document_id, pipeline_generation
        HAVING COUNT(*) > 1
    ) THEN
        RAISE EXCEPTION 'cannot restore uq_canonical_source_file_gen without data reconciliation';
    END IF;
    IF EXISTS (
        SELECT 1 FROM public.document_files
         GROUP BY url_hash, pipeline_generation
        HAVING COUNT(*) > 1
    ) THEN
        RAISE EXCEPTION 'cannot restore uq_file_url_gen without data reconciliation';
    END IF;
END $$;

ALTER TABLE public.document_files
    ADD CONSTRAINT uq_canonical_source_file_gen
        UNIQUE (canonical_source_document_id, pipeline_generation),
    ADD CONSTRAINT uq_file_url_gen
        UNIQUE (url_hash, pipeline_generation),
    DROP CONSTRAINT ck_df_v5_physical_key_required;
DROP INDEX public.uq_document_files_physical_key_gen;
DROP INDEX public.uq_df_legacy_canonical_source_gen;
DROP INDEX public.uq_df_legacy_url_gen;
DROP INDEX public.idx_df_canonical_source_gen;
DROP INDEX public.idx_df_url_hash_gen;
COMMIT;
