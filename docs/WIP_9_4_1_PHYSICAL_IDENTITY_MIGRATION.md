# WIP-9.4.1 — physical identity migration preparation

Status: V5 migration and exact supplemental recovery integrated at 19b4e0b4cba1f1e935edc8de76dc76563bc4b353; production execution remains unauthorized. No production DDL or data mutation. The live preflight invalidated global physical-key uniqueness. Migration files:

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

## Accepted exact recovery and next production readiness gate (2026-12-23)

The operator reports targeted selector acceptance 10/10 at revision 05917da89dcc16bab2252c6a5614a7da664febd2, integrated canonical HEAD 19b4e0b4cba1f1e935edc8de76dc76563bc4b353. All 21 acquisition source identities selected, eight retained registry references confirmed, five original tasks COMPLETED, five current PRIMARY/ELIGIBLE previously accepted, no extra documents. S7 access confirmed. Accepted normalized private plan: `/home/sergey/wip941_exact_supplemental_recovery_normalized_20261223.json`, SHA-256 `fae0f3ac231cbcd32da3a3e994efe2f70e87be9d801055e1e00c06678783a4ea`. No re-audit of accepted source identity or retained bytes. The plan is not permission to enqueue or download.

Read-only production preflight only (before user authorization to execute):
- Reuse the approved S13 document DB read-only route; determine current schema against the exact reviewed up/down SQL, legacy constraint names, V5 namespace occupancy, existing index name conflicts and current ownership/admin role capability from catalog metadata. No DDL probe, no repeated historical collision scan. Record up/down SQL SHA-256.
- Identify actual document_files writer units/processes and admission scheduler from existing service registry and targeted runtime status. Record which need to stop/drain and which independent services must remain untouched. Count current PROCESSING tasks by generation and distinguish stale historical rows from actual live writers. No stop, restart, reset, or queue changes.
- Use relation sizes and available space for an explicit restricted backup path and estimate; verify existing backup tooling availability/authorized invocation and restoration approach. No full backup until approved execution, no copying credentials. Backup must cover the four listed relations and schema/dependency evidence; verify integrity before DDL. Plan a consistent backup after writer drain, before migration.
- Check deployed runtime path and file versions against accepted code without changing the working tree. Identify the exact scoped release/deployment procedure; preserve unrelated dirty kiosk and state_repository.py changes and do not deploy them implicitly. Verify the accepted normalized plan checksum, distinguish this file's SHA from the actual manifest_sha256 embedded in each normalized recovery payload used by the worker claim fence. Do not invent new keys or substitute the file checksum for the persisted claim value.
- Return READY/BLOCKED per migration, backup, writer drain, deployment and scoped supplemental dispatch preparation. Provide the exact proposed sequence and unresolved prerequisites only. No production DDL, backup execution, worker/admission stops, deployment, queue insert, HTTP or parsing in this preflight. Obtain explicit user authorization for the exact reviewed migration and writer stop/deployment before execution; separately authorize supplemental dispatch. Do not repeat previously accepted tests unless code dependencies changed.

## Operational runbook

See [S13 production operation runbook](WIP_9_4_1_S13_PRODUCTION_RUNBOOK.md) for exact proposed commands and the one-time capability checks. Its execution remains separately authorized; the earlier preflight report supplied stop candidates only, not proof of readiness.
