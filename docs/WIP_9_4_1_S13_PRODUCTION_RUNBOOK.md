# WIP-9.4.1 — S13 production operation runbook

Accepted code: `19b4e0b4cba1f1e935edc8de76dc76563bc4b353`. Canonical documentation base: `46208fe7cc901a12ef3277dce8fe876f48dd75d8`. The following is a proposed execution route, not confirmation of OS permissions, backup existence, deployment, or user authorization to execute production changes. S13 execution agent verifies only missing capabilities, then uses a single operator-approved execution window. Do not rediscover S7 or repeat accepted tests.

## Operator authorization (2026-12-23)

Operator explicit approval received 2026-12-23 for WIP-9.4.1 production transition A–E in this runbook, at documentation revision 47bcf3591911060a60c512db7a9bc5f3b91ad174 and accepted application revision 19b4e0b4cba1f1e935edc8de76dc76563bc4b353. Scope includes one-time administrative capability checks, relevant admission/timer pause, writer drain/stop, verified database backup and isolated restore rehearsal, exact hash-pinned accepted-file deployment, reviewed V5 up migration and post-migration integrity verification (matching down rollback only if needed and compatible). No extra approval between passed gates. If a prerequisite fails, stop dependent operations and report concrete evidence; preserve unrelated work and data. No schema changes outside reviewed migration, new roles or grants, credentials changes, sudo configuration, queue insertion, HTTP downloads, parser, ordinary worker restart, or unrelated service changes. F remains explicitly unauthorized. Finish with all affected writers safely stopped and report actual service state, backup/restore evidence, deployed hashes and schema verification. Permission is not evidence of successful execution.

## A. One-time capability check (read-only)

On S13 use the already confirmed document DB administrative read-only connection, no new identity:
```bash
sudo -n -u postgres psql -X -w -v ON_ERROR_STOP=1 -d document_intelligence <<'SQL'
BEGIN READ ONLY;
SET LOCAL statement_timeout='30s';
SELECT current_database(), current_user, r.rolsuper
FROM pg_roles r WHERE r.rolname=current_user;
SELECT pg_get_userbyid(c.relowner) AS owner,
       pg_total_relation_size(c.oid) AS bytes
FROM pg_class c WHERE c.oid='public.document_files'::regclass;
SELECT pg_database_size(current_database()) AS database_bytes;
ROLLBACK;
SQL
sudo -n -u postgres pg_dump --version
pg_restore --version
df -P /data/tender-documents
```
The psql route is already confirmed; the role capability, pg_dump command permission and disk capacity are the new information. If postgres is superuser, no further owner access discovery is necessary. If not superuser, prove actual ownership/DDL authority for the exact objects before proceeding. No DDL test in production. If pg_dump invocation is denied, use an existing authorized administrator to run the exact backup; no new sudo rules. Do not read protected env files or print credentials.

## B. Writer boundary (execution requires explicit approval)

Operator-reported stop candidates:
```bash
sudo -n systemctl stop tender-docs-dedup-sweeper.timer tender-docs-retention.timer
sudo -n systemctl stop tender-docs-band-bronze.service tender-docs-band-gold-1.service \
  tender-docs-band-gold-2.service tender-docs-band-wood.service \
  tender-docs-band-silver.service tender-docs-daemon-open-2.service \
  tender-docs-daemon-open-3.service
```
This list is not proof of all writers. Before execution, use systemctl show (ActiveState, SubState, MainPID, WorkingDirectory, FragmentPath; do not print Environment), targeted process and DB activity evidence, and the service registry to include only actual additional document_files writers, active sweeper/retention service instances and admission feeders. Check documented open/awarded daemon units if present. Save prior unit states and restart policy; stop relevant admission/timers first, drain in-flight work, then stop writers. Never reset historical PROCESSING rows to force a zero count. Confirm no live writers, no active retention/dedup jobs and no unreviewed automatically restarting writer. Leave CRM/UI, models and unrelated workloads untouched. If actual writer inventory or stop authority cannot be established, block DDL.

## C. Backup (after drain, before DDL; explicit approval)

Use standard PostgreSQL native tools, not src/services/backup_tables.py (that module backs up unrelated CRM/S7 tables with CREATE TABLE). The preferred backup is a consistent custom-format dump of the entire document_intelligence database to preserve all dependencies. Check disk capacity for dump plus isolated restore as appropriate; if insufficient, stop and obtain approval for a different destination/scope rather than silently reducing the backup. No S7 or CRM database backup required by this migration.

```bash
set -euo pipefail
umask 077
BACKUP="$(mktemp -d /data/tender-documents/wip941-db-backup.XXXXXXXX)"
sudo -n -u postgres pg_dump -w -Fc -d document_intelligence > "$BACKUP/document_intelligence.dump.partial"
test -s "$BACKUP/document_intelligence.dump.partial"
pg_restore --list "$BACKUP/document_intelligence.dump.partial" > "$BACKUP/restore.list"
mv "$BACKUP/document_intelligence.dump.partial" "$BACKUP/document_intelligence.dump"
sha256sum "$BACKUP/document_intelligence.dump" > "$BACKUP/SHA256SUMS"
sha256sum -c "$BACKUP/SHA256SUMS"
```
If the target directory is not writable, the authorized administrator selects a restricted existing backup location with sufficient capacity. No chmod/chown of shared directories to work around permissions. Verify the TOC contains schema/data for document_files, document_matches, document_processing_results and download_attempts. Capture pre-DDL schema/index/FK definitions and count/ID-range/reference baselines for these four tables after drain. Capture deterministic row-content fingerprints using server-side streaming/hashing (no raw output into model); post-DDL compare the same snapshot. Restore rehearsal uses the existing disposable PostgreSQL test mechanism (scripts/run_stage4_physical_write_fence_isolated.sh documents cluster setup) or an approved isolated restore target, never the live DB. List/checksum alone do not prove restore success. If restore readiness is not verified, stop before DDL. Keep backups mode 0600/directory 0700; report path/hash/size/status only.

## D. Exact release deployment (after drain; explicit approval)

Reuse the existing hash-pinned file apply/rollback mechanism in `scripts/wip84/deploy_http_boundary.py` (historically HTTP-specific paths/manifest). Do not run that script as-is against its old backup. Reuse its verified hash preconditions, per-file snapshot, atomic replacement and rollback behavior; parameterize the existing helper for this release if needed, not a second parallel deploy system. Stage an explicit file list and immutable bytes from git show at accepted SHA 19b4e0b4cba1f1e935edc8de76dc76563bc4b353. Compare actual runtime destinations (resolve symlinks, confirm effective module paths and owner/permissions), not an assumed copy of the repo. Document runtime /opt/tender_documents_research; CRM runtime /opt/CRM_Streamlit; canonical dev /opt/construction-opportunity-intelligence. Only affected accepted modules and their required dependencies may be deployed. Include the current strict state/result, resolver, router, task pipeline, daemon, queue and factory paths actually required; use the producer from accepted checkout for one-shot dispatch unless its live deployment is explicitly needed. No rsync entire tree, no environment changes, no pip install, no kiosk deployment, no copying uncommitted state_repository.py. Existing unrelated runtime differences require explicit handling; no overwrite by default. Save runtime originals with permissions and before/after hashes, verify all destinations and STOP guard, keep workers stopped, verify imports with existing runtime Python (no service start). The actual file mapping and administrator write capability are still unknown; inspect only affected paths and report concrete discrepancies. Do not use historical scratch setup scripts.

## E. Reviewed migration (after backup and code staging; explicit approval)

From canonical checkout on S13:
```bash
cd /opt/construction-opportunity-intelligence
git show 19b4e0b4cba1f1e935edc8de76dc76563bc4b353:tender_documents_research/database_work/20261223_document_files_physical_identity_up.sql | \
  sudo -n -u postgres psql -X -w -v ON_ERROR_STOP=1 -d document_intelligence
```
Run only with pipefail enabled, after verifying exact SQL hash against the accepted revision, expected current schema, confirmed admin capability, drained writers, verified backup, and scoped deployment ready. Use the approved migration file as a whole; it contains its own transaction. Verify exact index definitions/predicates, validated V5 check, legacy uniqueness replacements, unchanged PK/FKs/counts/content fingerprints and attempts references. Verify startup schema guard and import against actual runtime without opening claims. Keep all writers stopped at the migration acceptance boundary. No old writer restart. Rollback uses the matching accepted down SQL through the same route with writers stopped; if down preflight refuses, preserve data and backups, do not force drop/delete. Roll back code only to a schema-compatible version.

## F. Supplemental dispatch (separately authorized, after migration acceptance)

Existing canonical entrypoint: `src.services.s13_v2_queue_producer.S13V2QueueProducer.enqueue_accepted_primary_download(row, assessment_id, projection, recovery=plan)`. Use the accepted private normalized plan at /home/sergey/wip941_exact_supplemental_recovery_normalized_20261223.json (SHA-256 fae0f3ac231cbcd32da3a3e994efe2f70e87be9d801055e1e00c06678783a4ea). Load actual JSON structure locally, verify totals 5/21/8 and checksum, use current approved PRIMARY/ELIGIBLE authority already consumed by this producer, call only this entrypoint for exact approved five IDs. Never handwrite INSERT, use discovery loop, or reset completed rows. Reuse the existing trusted runtime configuration mechanism for the producer's CRM_DB_* and S13_DOCUMENT_DB_* connections; a one-shot invocation may require a thin CLI wrapper invoking the existing producer with reviewed plan structure. Do not source or print protected env from an unauthorized shell. Actual approved runtime execution route is not confirmed; verify from existing service metadata (paths/identity only) and obtain explicit authorization before invoking any new transient unit or command. No live enqueue as part of migration. After explicit dispatch approval, record exactly five new queue IDs and the embedded recovery manifest_sha256 (not the normalized file hash unless identical). Claim only those five procurement IDs plus embedded manifest hash using DOWNLOAD_ONLY_PROCUREMENT_IDS and DOWNLOAD_ONLY_RECOVERY_MANIFEST_SHA256; require strict V5 DOWNLOAD_ONLY factory. Do not start ordinary workers or parser. No HTTP until separate dispatch gate.

## Acceptance / stop
The next user-authorized production WIP may combine A–E in one session if all prerequisites pass, without asking for intermediate reconfirmation of already approved steps. Failure of any mandatory gate stops dependent writes. Return exact gate and sanitized error; continue independent authorized checks. No repeated historical audits. F is separate. The explicit A–E authorization above is now in effect. Follow the sequence without further confirmation for the approved operations, but never skip mandatory checks. F and any scope expansion remain unauthorized.

## Continuation after partial production acceptance (2026-12-23)

Operator report: A READY; B READY (admission paused, seven document workers and three relevant timers stopped, no live operations at stop); C data restore accepted but schema catalog mismatch unresolved; D blocked by four dirty runtime modules, /opt/tender_documents_research resolves into /opt/CRM_Streamlit; E not run. No application deployment, V5 DDL, queue inserts, HTTP, parser or worker restart. Existing backup `/data/tender-documents/wip941-db-backup.JOlWeJIC/document_intelligence.dump`, SHA-256 `946f1518570b20e6bc61bcef6dc188fb38aa4c7f266219170a4832edce2cfd4a`. Counts, ID ranges and content fingerprints of document_files, document_matches, document_processing_results, download_attempts matched after common timezone comparison. Reuse this evidence; no repeated full dump or full data restore unless concrete new evidence invalidates it.

1. C — resolve SCHEMA_CATALOG_MISMATCH. Reuse the saved baseline and restored catalog, or the existing restored temporary cluster. Compare catalog entries by qualified object name and logical definition, not database-local OID, relfilenode or incidental ordering. Keep raw diff in restricted evidence, report counts and at most 10 exact differences. Include column types/nullability/defaults/identity, constraints/FKs (including referenced names/actions/validation), index keys/expressions/predicates/uniqueness/validity and relevant sequence/ownership/ACL/extension dependencies. Identify whether differences are harmless representation/restore-option effects with evidence or real missing/different schema. Do not simply suppress ownership/ACL/validation differences or declare PASS from data fingerprints alone. If original temporary cluster/catalog is gone, use pg_restore --schema-only from the same dump into an isolated cluster with necessary roles/extensions and compare against the saved pre-DDL baseline. No repeat of large COPY/data restore unless new evidence requires it. Do not change production schema or restore over live DB. If the pre-DDL baseline is missing, compare current read-only production catalog while writer fence and unchanged state are confirmed. Acceptance requires documented explanation and equivalence of relevant schema/dependencies.
2. D — resolve only the four dirty runtime files. Record resolved path, actual Git base blob, current byte hash, accepted 19b4e0b4 blob hash, mode/owner. Save exact current files and scoped diffs privately with hashes before any change. Use git diff against the real runtime HEAD and compare that base and current bytes with the accepted blob (three-way, no whole-tree diff). Identify whether local changes are already represented, non-overlapping required behavior, or conflicting/unrelated. If accepted bytes preserve the required local behavior, the existing authorization permits exact hash-pinned deployment after snapshot, under the existing runbook. If required local changes would be lost, do not overwrite: prepare a minimal reconciled candidate in the canonical development checkout/review branch, preserve originals, run only affected tests and report exact diff and new SHA for review before deployment. Do not reset, stash, checkout or sync the entire dirty runtime, nor silently copy unrelated changes. Reuse existing deployment helper and rollback protocol.
3. Confirm only that the existing admission/writer fence is still in effect and no data/schema change invalidated the accepted backup while services were stopped. Do not redo A/B from scratch. Complete C and D independently. If both pass, proceed directly with already authorized deployment and E, exact reviewed up SQL and post-check. If either fails, stop dependent production changes; report actual blocker, which services remain stopped, and safe options for returning to unchanged legacy service if further intervention is required. No unapproved restart and no indefinite background promise. F remains unauthorized.

