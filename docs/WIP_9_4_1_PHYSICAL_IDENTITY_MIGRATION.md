# WIP-9.4.1 — physical identity migration preparation

Status: revision 2 review candidate; no production DDL or data mutation. The live preflight invalidated global physical-key uniqueness. Migration files:

- `tender_documents_research/database_work/20261223_document_files_physical_identity_up.sql`
- `tender_documents_research/database_work/20261223_document_files_physical_identity_down.sql`

## Verified dependencies

The 2026-12-21 document-intelligence catalog snapshot records `document_files` with primary key `id`, the two legacy unique constraints, and nullable `canonical_source_document_id` / `physical_download_key`. The direct foreign keys referencing `document_files` are `document_matches.file_id` and `document_processing_results.file_id`; both reference `document_files(id)`. They need no rewrite when unique secondary constraints change. `download_attempts.file_id` is present but has no FK in the captured schema; the migration leaves it and its historical rows unchanged.

The direct result writers (`S13V2ResultStore.persist_file` and `S13V2ResultRepository.persist_file`) now require `physical_download_key`, serialize by physical identity, and select or insert by `(procurement_id, pipeline_generation, physical_download_key)`; they no longer use `ON CONFLICT` on either legacy key. The active DOWNLOAD_ONLY path uses `PhysicalDownloadStateRepository`, whose writes are fenced by registered `document_files.id`. Keep legacy workers and any compatibility adapter that performs URL-scoped writes stopped through migration and targeted validation.

Other `ON CONFLICT` targets in this module/repository concern queue, match, extraction, or category tables and do not depend on either `document_files` constraint.

## Live evidence and revised migration scope (2026-12-23)

All 6,228 collision groups are in `S13_V4_EXHAUSTIVE_CONTEXT`: 5,495 one canonical row plus NULL rows (78,548 files), 708 multiple canonical rows (3,683 files, 680 groups with shared paths), 25 no canonical IDs (203 files). Total affected rows: 82,434. The archive-member registration at 2d5364ac assigned the parent physical key; group shape is not proof of actual bytes or lineage. No historical file IDs or paths may be merged or rewritten.

- Keep existing queue generation `S13_V2_DOWNLOAD_ONLY`; use the new artifact generation `S13_V5_PHYSICAL_IDENTITY` for strict stage-4 state and result backends only. Other factory modes retain their artifact generations. A startup schema check blocks stage-4 claims unless the three expected partial unique indexes and validated key check are present and old global constraints absent. Full index definitions must still be verified in preflight.
- The up SQL retains the old URL and canonical-ID uniqueness semantics for ALL non-V5 generations via partial unique indexes. The V5 namespace requires nonblank physical keys and unique (procurement_id, pipeline_generation, physical_download_key); equal URLs/canonical IDs are metadata, not identity. Legacy uniqueness constraints are replaced transactionally after replacement indexes are created. No existing rows are modified. No global physical-key duplicate scan is necessary.
- Rollback restores the original global constraints only when compatible; otherwise the SQL aborts without deleting or rewriting rows. Existing historical collisions in physical keys do not themselves block rollback.
- Existing legacy UPSERT statements using the old global conflict target cannot rely on the partial indexes. Keep all unreviewed writers stopped; no automatic reactivation. The new index scope does not make the old state adapter safe for historical V4 collision groups.
- Do not blindly replay the five original queue tasks or all their sources. The 8 independently verified old artifacts stay in place. Before supplemental acquisition, resolve the exact 21 source IDs/keys against current S7, create an explicitly bounded supplemental job/recovery plan with new queue IDs, and record exact historical artifact references for the 8 retained sources. Do not copy ambiguous historical paths or claim old rows are V5. Cross-generation reuse/combined parser handoff is NOT implemented by this migration; no HTTP dispatch until that recovery gate is accepted. Future batches require a verified reuse plan, not automatic historical redownload.

The old global up SQL was tested on clean fixtures but rejected by live preflight. Revision 2 tests model all three V4 collision shapes and check retained IDs, paths, links, legacy uniqueness, V5 uniqueness/required key and fail-closed rollback. S13 operator acceptance report for exact code revision `2f7004aa019497279982771964e22300be5e0d66`: 13/13 isolated physical write fence tests and 11/11 download-only tests passed. The latter required the existing worktree runtime PYTHONPATH; no code fix was necessary. This is isolated acceptance, not production DDL authorization or supplemental recovery acceptance.

## Production sequence (not authorized for execution)

1. Back up `document_files`, dependent `document_matches` and `document_processing_results`, plus `download_attempts`; record row counts, ID ranges and checksums/identity snapshots. Confirm the current catalog and constraint names from the approved read-only runtime connection.
2. Stop admission and drain/stop all writers to `document_files`, including the two legacy result writers and old S13_V2 state adapter. Keep production download and parse operations stopped during the DDL window.
3. Deploy the identity-aware application release and verify all write paths use a registered `document_files.id` or the physical key. Ensure no old `ON CONFLICT (url_hash,pipeline_generation)` writer can start.
4. Run the up SQL in a single controlled transaction through the approved DDL owner route. Do not run until the owner and route are verified for this database.
5. Verify the three partial unique indexes and exact predicates, both retained lookup indexes, the V5 nonblank-key check, the same primary key and FK definitions, unchanged historical row/reference counts, and zero new orphaned attempt `file_id` values (compare existing baseline). Exercise one bounded isolated transaction before reopening workers.
6. Keep all writers stopped until the separately approved supplemental queue/reuse plan is ready. Resume only the explicitly authorized V5 DOWNLOAD_ONLY worker and exact source allowlist. Parsing and other writers require their separately reviewed identity-aware release.
7. Roll back by stopping all writers and running the down SQL. If preflight rejects restoration, preserve data and leave the physical-key schema in place until an explicit reconciliation plan is accepted.

Production DDL, service changes, data changes, downloads and parsing remain unperformed.

## Next gate: exact supplemental recovery (read-only preparation)

Existing producer `enqueue_accepted_primary_download` excludes procurements with any existing DOWNLOAD_ONLY task. Existing `TaskPipeline.prefetch_task` recomputes the target selection from all current source links; it does not enforce an approved per-source recovery allowlist. The five original completed tasks must not be replayed or reset. The existing procurement-level claim allowlist alone is insufficient for the 21-source recovery.

Before implementing a supplemental queue/claim contract, use the current S7 resolver for only the five procurement IDs in the published recovery list. Match each of the 21 exact pairs (canonical source document ID, physical download key), report missing/changed/ambiguous pairs and complete multipart sets. Separately identify the eight previously retained source artifacts by exact document_files.id, generation, source ID/key, path validity and path uniqueness; verify actual local bytes using the existing validator and compute SHA-256 without printing content. Produce a restricted server-side manifest (no source URLs or secrets in agent output) with the 21 expected acquisition items and eight retained references, report counts and discrepancies only. If an item no longer resolves, do not substitute by filename or URL; keep it blocked. No HTTP, DDL, queue inserts or worker restart. Integration of the accepted V5 patch and read-only source reconciliation may proceed independently; supplemental writes require their own reviewed code and explicit authorization.
