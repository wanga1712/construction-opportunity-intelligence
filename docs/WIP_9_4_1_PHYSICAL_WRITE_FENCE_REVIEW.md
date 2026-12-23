# WIP-9.4.1 — physical download identity write fence (review branch)

Base: ce26f083a73c8bd26a9934751bf6a22d8ea40b57. This is a review candidate, not deployed or accepted. Preserve the S13 uncommitted work. No database or queue writes performed.

## Defect and scope

The infrastructure-registry snapshot `hosts/s13/docs/databases/s13-document-intelligence-catalog-2026-12-21.json` records UNIQUE(canonical_source_document_id,pipeline_generation) and UNIQUE(url_hash,pipeline_generation) on document_files. There is no unique constraint on (procurement_id,pipeline_generation,physical_download_key). Live schema must be verified once, before any DDL. Removing only Python fallback cannot solve conflicting uniqueness. Do not silently rebind a legacy row or fabricate a URL hash. The new DOWNLOAD_ONLY-specific repository registers exact physical keys, returns document_files.id, and fences status, completion and attempt inserts by that ID, procurement and artifact generation. Old adapters are untouched. If old constraints conflict, fail closed before HTTP and preserve both history and files.

## Remaining acceptance requirements

1. Test the proposed code in the existing isolated PostgreSQL environment with the real catalog constraints. The added integration fixture uses TEMP tables and explicit STAGE4_ISOLATED_TEST_DSN. Add end-to-end actual downloader tests (including nested ZIP/RAR, same URL/canonical ID conflicts, two physical files and two attempts, and source-to-member lineage). No test claims are made by this commit.
2. Check live duplicates by physical key and dependencies on the two legacy unique constraints, including ON CONFLICT writers and result readers. Plan a separate reviewed migration to enforce unique physical identity and preserve legacy references. No DDL included; do not remove constraints or mutate production without approval. Same URL/canonical ID under distinct physical keys remains blocked until that contract is accepted. Existing legacy key-format mismatches require explicit verified mapping, not fallback.
3. Nested archive namespace within one outer archive and RAR missing/duplicate volumes still need proof. Existing archive extraction code is not rewritten by this candidate.
4. Preserve existing five COMPLETED rows. Read-only S7 manifest of 14 missing and 7 ambiguous original documents, exact physical/source IDs, historical DB row IDs and approved recovery action; no HTTP until approved. Do not start next 25.
5. Commercial-active estimate query is independent read-only work: use canonical S7 source identity and awarded execution windows, do not equate OPEN with all commercial activity. Reconcile the 1091 unmatched IDs.

This branch is separate from the active branch to avoid overwriting S13's current dirty diff. Review and reconcile only the relevant files; do not blindly merge or stash-pop over changes.

## Follow-up — executable isolated test gate

The new `scripts/run_stage4_physical_write_fence_isolated.sh <existing-test-python>` creates a fresh disposable PostgreSQL cluster with a private Unix socket, no TCP listener and independent credentials. It stops and removes its own cluster on exit. The real Downloader and adapter are exercised with deterministic archive bytes (HTTP transport stubbed). Tests assert exact file IDs on attempts, real disk sizes, reuse without another download, fail-closed old uniqueness and successful separate identities on a migrated TEMP-table fixture. No production DDL is supplied. Strict ZIP extraction now isolates sibling inner archives and rejects duplicate member paths; legacy extraction remains unchanged. Actual RAR/multipart extraction, missing-volume validation, durable legacy key mapping, real-schema dependency migration and end-to-end production recovery remain acceptance gates. The tests were prepared remotely, not executed by the author.
