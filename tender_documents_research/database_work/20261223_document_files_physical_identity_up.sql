-- WIP-9.4.1: replace legacy identity uniqueness with physical attachment identity.
-- Preconditions: writer rollout is paused/compatible; no duplicate non-null physical keys.
BEGIN;
LOCK TABLE public.document_files IN SHARE ROW EXCLUSIVE MODE;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1
          FROM public.document_files
         WHERE physical_download_key IS NOT NULL
         GROUP BY procurement_id, pipeline_generation, physical_download_key
        HAVING COUNT(*) > 1
    ) THEN
        RAISE EXCEPTION 'duplicate physical document identity; reconcile rows before migration';
    END IF;
END $$;

-- Keep lookup performance after the old unique constraints are removed.
CREATE INDEX idx_df_canonical_source_gen
    ON public.document_files (canonical_source_document_id, pipeline_generation);
CREATE INDEX idx_df_url_hash_gen
    ON public.document_files (url_hash, pipeline_generation);

CREATE UNIQUE INDEX uq_document_files_physical_key_gen
    ON public.document_files (procurement_id, pipeline_generation, physical_download_key)
    WHERE physical_download_key IS NOT NULL;

ALTER TABLE public.document_files
    DROP CONSTRAINT uq_canonical_source_file_gen,
    DROP CONSTRAINT uq_file_url_gen;
COMMIT;
