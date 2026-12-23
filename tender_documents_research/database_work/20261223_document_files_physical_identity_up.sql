-- WIP-9.4.1 revision 2: new artifact namespace; keep legacy uniqueness and rows.
-- Supersedes global physical uniqueness reviewed at ce8951e5.
-- All document_files writers must be stopped; deploy only the reviewed code.
BEGIN;
SET LOCAL lock_timeout = '5s';
LOCK TABLE public.document_files IN ACCESS EXCLUSIVE MODE;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM public.document_files
        WHERE pipeline_generation = 'S13_V5_PHYSICAL_IDENTITY'
          AND (physical_download_key IS NULL OR btrim(physical_download_key) = '')
    ) OR EXISTS (
        SELECT 1 FROM public.document_files
        WHERE pipeline_generation = 'S13_V5_PHYSICAL_IDENTITY'
        GROUP BY procurement_id, pipeline_generation, physical_download_key
        HAVING count(*) > 1
    ) THEN
        RAISE EXCEPTION 'invalid physical identities in V5 namespace; reconcile before migration';
    END IF;
END $$;

-- Keep the old uniqueness semantics for EVERY generation except V5.
-- Create replacements before dropping the old global constraints.
CREATE UNIQUE INDEX uq_df_legacy_canonical_source_gen
    ON public.document_files (canonical_source_document_id, pipeline_generation)
    WHERE pipeline_generation <> 'S13_V5_PHYSICAL_IDENTITY';
CREATE UNIQUE INDEX uq_df_legacy_url_gen
    ON public.document_files (url_hash, pipeline_generation)
    WHERE pipeline_generation <> 'S13_V5_PHYSICAL_IDENTITY';

CREATE INDEX idx_df_canonical_source_gen
    ON public.document_files (canonical_source_document_id, pipeline_generation);
CREATE INDEX idx_df_url_hash_gen
    ON public.document_files (url_hash, pipeline_generation);

CREATE UNIQUE INDEX uq_document_files_physical_key_gen
    ON public.document_files (procurement_id, pipeline_generation, physical_download_key)
    WHERE pipeline_generation = 'S13_V5_PHYSICAL_IDENTITY';

ALTER TABLE public.document_files
    ADD CONSTRAINT ck_df_v5_physical_key_required CHECK (
        pipeline_generation <> 'S13_V5_PHYSICAL_IDENTITY' OR
        (physical_download_key IS NOT NULL AND btrim(physical_download_key) <> '')
    ),
    DROP CONSTRAINT uq_canonical_source_file_gen,
    DROP CONSTRAINT uq_file_url_gen;
COMMIT;
