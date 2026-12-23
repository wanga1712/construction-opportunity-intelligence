# WIP-9.4.1 — physical identity migration preparation

Status: prepared only; no production DDL or data mutation. Migration files:

- `tender_documents_research/database_work/20261223_document_files_physical_identity_up.sql`
- `tender_documents_research/database_work/20261223_document_files_physical_identity_down.sql`

## Verified dependencies

The 2026-12-21 document-intelligence catalog snapshot records `document_files` with primary key `id`, the two legacy unique constraints, and nullable `canonical_source_document_id` / `physical_download_key`. The direct foreign keys referencing `document_files` are `document_matches.file_id` and `document_processing_results.file_id`; both reference `document_files(id)`. They need no rewrite when unique secondary constraints change. `download_attempts.file_id` is present but has no FK in the captured schema; the migration leaves it and its historical rows unchanged.

Direct legacy-key UPSERT writers found in code are `tender_documents_research/document_processor/backends/s13_results.py:S13V2ResultStore.persist_file` and `src/services/result_repository.py:S13V2ResultRepository.persist_file`. Both specify `ON CONFLICT (url_hash, pipeline_generation)`. They must be disabled or replaced with physical-identity-aware writes before production migration; dropping `uq_file_url_gen` makes either conflict target invalid. `state_repository.py` also contains URL/canonical fallback selectors and URL-scoped updates; the strict `PhysicalDownloadStateRepository` is used for DOWNLOAD_ONLY, while the inherited compatibility adapter is not safe for multiple rows sharing a URL. Keep legacy writers stopped for the migration and require an identity-aware release before resuming them.

Other `ON CONFLICT` targets in this module/repository concern queue, match, extraction, or category tables and do not depend on either `document_files` constraint.

## Migration behavior

The up migration takes a table write lock, fails if verified physical keys are already duplicated, adds non-unique lookup indexes for the legacy key columns, adds a partial unique index on `(procurement_id, pipeline_generation, physical_download_key)`, and drops only `uq_canonical_source_file_gen` / `uq_file_url_gen`. It does not update, merge, delete, or renumber records. The PK and all referencing FKs remain intact.

Rollback restores the two old unique constraints only when current data satisfies both old keys. If post-migration rows make that impossible, it aborts transactionally and preserves every row; no automatic deletion or winner selection is permitted. Reconcile rows explicitly before retrying rollback.

## Production sequence (not authorized for execution)

1. Back up `document_files`, dependent `document_matches` and `document_processing_results`, plus `download_attempts`; record row counts, ID ranges and checksums/identity snapshots. Confirm the current catalog and constraint names from the approved read-only runtime connection.
2. Stop admission and drain/stop all writers to `document_files`, including the two legacy result writers and old S13_V2 state adapter. Keep production download and parse operations stopped during the DDL window.
3. Deploy the identity-aware application release and verify all write paths use a registered `document_files.id` or the physical key. Ensure no old `ON CONFLICT (url_hash,pipeline_generation)` writer can start.
4. Run the up SQL in a single controlled transaction through the approved DDL owner route. Do not run until the owner and route are verified for this database.
5. Verify the physical unique index, both retained lookup indexes, the same primary key and FK definitions, unchanged historical row/reference counts, and zero orphaned attempt `file_id` values. Exercise one bounded isolated transaction before reopening workers.
6. Resume only the explicitly authorized DOWNLOAD_ONLY worker. Parsing and other writers require their separately reviewed identity-aware release.
7. Roll back by stopping all writers and running the down SQL. If preflight rejects restoration, preserve data and leave the physical-key schema in place until an explicit reconciliation plan is accepted.

Production DDL, service changes, data changes, downloads and parsing remain unperformed.
