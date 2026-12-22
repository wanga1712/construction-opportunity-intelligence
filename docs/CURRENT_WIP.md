# Current WIP authority

## WIP-9.4.1 — Stage 4 document download recovery

**Status: IN_PROGRESS — sole active WIP.** User-directed scope correction, 2026-12-21/22. The user requires sequential recovery: restore and accept download first, then parsing in a separate authorized WIP. Mandatory category search is removed from the target pipeline. See [PIPELINE_CONTRACT.md](PIPELINE_CONTRACT.md). This supersedes conflicting gates in the parent WIP and historical plans. No production operation is authorized by this documentation commit.

### Inputs and evidence (dated, not live)

- Reuse the existing private S13 manifest `/home/sergey/wip94_recovery_manifest_20261221T1738MSK.jsonl`, SHA-256 `831e8ee96c3f8586e668201a41c1932d36a18cb8fee98ab2d09d6e14535ca148`: 2,857 unique CRM IDs; 2,478 CURRENT opportunity IDs, 387 accepted PRIMARY IDs, intersection 8. Initial dispositions: 1,205 REQUALIFY, 253 REUSE_PRIMARY, 1,018 EXCLUDED, 381 REVIEW_REQUIRED. These are preliminary dispositions, not approved dispatch counts. Verify checksum; recheck only affected IDs and current eligibility.
- Initial download recovery pool: 253 REUSE_PRIMARY IDs. Determine exact subset with current accepted PRIMARY, approved admission, commercial availability and missing/invalid required documents. Retain explicit hold/unknown/no-links dispositions. No new broad inventory or reconstruction of the historical 2,196 cohort.
- Manifest-wide latest queue states: COMPLETED 1,446; SKIPPED_NOT_TARGET 544; NO_QUEUE_RECORD 459; FAILED 305; NO_LINKS 84; PROCESSING 17; SKIPPED_NOISE 2. These are historical task states, not a new queue.
- Previously observed 17 PROCESSING jobs lacked a valid lease; verify current worker activity before retirement. The all-queue FAILED total of 732 jobs / 729 IDs is not the target queue size.
- Published PRIMARY cycle and allowlist: `0b631c1c2fcf6cacc5e24d517c24c5eec8325048` (16/16 focused tests reported). AWARDED timing: `0082fbdc20750fbe068ba59b0b9a3b78eacca103`. Parent checkpoint: `556715810ede80cb4675431c17334db031b713df`. Published recovery selector still restricts source_table to the two OPEN tables; correction for awarded requalification remains deferred to the separately authorized PRIMARY work. Do not start paid requalification in this WIP.

### Implementation scope

1. Reuse canonical S13 development, documented DB/service routes and the existing downloader, link resolver, throttling and persistence. No parallel downloader. Inspect only stage-4 owners and constraints; no monitoring API for read-only data queries.
2. Build the exact stage-4 plan by procurement ID using accepted PRIMARY independently of category opportunities or is_current. No mandatory category_code, category feeder or post_parse_category_jobs. Reuse valid existing documents and do not redownload solely because a local file has been intentionally retired after valid downstream processing. Determine missing work from existing verified document identity, retention, file validity and current document set; ambiguous cases remain REVIEW_REQUIRED.
3. Restore PRIMARY-to-download handoff with bounded idempotent admission. Create an explicit DOWNLOAD_ONLY execution boundary using existing components. The published legacy daemon currently combines download, parsing, matching and evidence; it must not be launched unmodified for this stage. Stop after successful download and durable stage-4 metadata or a recorded error. Do not mark full research completed solely because download completed.
4. Prepare safe queue retirement/switch and rollback for exact target IDs. Verify actual claim/lease contract, constraints, links and producer/worker ownership. Preserve original queue history, assessment history, downloaded files, parse results and evidence. No DELETE/TRUNCATE, blanket FAILED/PROCESSING-to-PENDING reset, or assumed retirement status.
5. Implement and validate in canonical development and isolated staging. Use targeted tests to prove download success, persisted files/metadata, missing links, explicit failure reason, lease release, retry/idempotency, preservation of prior valid artifacts and zero calls to parser, matching/category search, normalization or projection. Do not require full-pipeline E2E.
   Stage-4 timing uses the existing queue `created_at` and append-only `download_attempts.started_at` / `finished_at`, `duration_ms`, result, file and byte fields. Each network attempt remains an individual row; successful DOWNLOAD_ONLY completion snapshots queue wait, wall-clock stage elapsed, network duration, retries, successful/reused/failed attempt counts, file count and downloaded bytes into that queue task's `category_context.download_metrics`. This metadata means download completion only and carries `documents_ready_for_parsing=true`; it does not mark downstream research complete. Summary statistics (mean, median, P95, maximum, procurement throughput and total bytes) require an actual authorized run and are not available from mocked tests.
6. Report exact pool reconciliation: reusable artifacts / needs download / not eligible / review / no links, unique procurement IDs and job/file counts, staging outcomes and proposed bounded production canary with rollback. Publish scoped code and tests, verify full remote SHA. Prepare, but do not execute, production canary until separate user approval. Continue independent work on local blockers.
7. Provide stage-4 counters/evidence for later kiosk integration. Do not modify unrelated paused kiosk work.

### Explicit exclusions and acceptance

Do not restore or investigate category search as a prerequisite. No producer/consumer for post_parse_category_jobs is required. Parsing completeness, normalization and CRM projection are not acceptance gates for stage 4. Stages 5 onward, mass Gonka calls, deployment, production queue/DB/service mutations and unrelated infrastructure documentation are outside scope.

Acceptance requires exact stage-4 dry-run, staging DOWNLOAD_ONLY evidence, safe switch/rollback and published code; then user review of bounded production canary. WIP stays IN_PROGRESS until its own acceptance gates pass. Stop after stage-4 acceptance; stage 5 requires separate authorization.
Construct a fresh, isolated stage-4 validation environment directly from the current reviewed commit of the canonical repository. Use an explicitly separate test database/queue and storage directory, read-only source access and test credentials; verify isolation before starting the runtime. Do not search for, reuse or audit retired staging checkouts. Missing pre-existing staging is not a blocker to constructing this test target. Mocked tests are not runtime acceptance.

### Independent source review — 2026-12-22

The first published implementation used the wrong runtime queue repository and an unclaimed generation, and nested the admission context below the actual claim-gate keys. The reviewed correction routes DOWNLOAD_ONLY to the existing S13V2QueueRepository with an isolated generation, preserves selected backend artifact identity, fences terminal writes by a claim token and records success/failure/no-links timing. The isolated mode disables automatic stale reset and queue-wide retry; it deliberately has no time-based reclaim (NULL lease expiry, explicit reconciliation required before any abandoned claim is retried). This is NOT verified live lease/rollback acceptance. Keep legacy workers paused for stage-4 canary. New tests require execution on S13; no runtime test or production mutation was performed remotely. Verify artifact validity/reuse, all source-link failures, schema and isolated test credentials before canary. Recovery allowlist dispatch and future automatic scheduling remain gated; no inference is authorized. Follow-up source hardening: verify persisted latest accepted PRIMARY before enqueue; preserve errors from individual future/empty archive extraction instead of false partial success; reject capped links or forced reprocessing in DOWNLOAD_ONLY; report actual inserted queue count. These changes still require execution of focused tests and fresh isolated runtime validation on S13.

## Paused work

- **WIP-9.4 — PAUSED / PARTIAL.** Parent restart plan and published components remain preserved. [Historical plan](WIP_9_4_CONTROLLED_RESTART_PLAN.md). The missing category-search implementation and whole-pipeline acceptance gates in that plan are superseded for WIP-9.4.1. Historical 2,196 mismatch, review cases, awarded selector fix and later-stage reconciliation are backlog, not stage-4 blockers.
- **WIP-GOVERNANCE-04 — PAUSED / PARTIAL.** Preserve infrastructure documentation progress; do not resume without explicit authorization.
- **WIP-9.3.2-KIOSK — PAUSED_BY_USER / PARTIAL / NOT_ACCEPTED.** Preserve all dirty kiosk files, monitoring module, tests and evidence. No restart or deployment from this WIP.

## Closed work

- **WIP-GOVERNANCE-02 — CLOSED.** Published governance commit `3f9390e618aca7a2c048d7f53349bbb2f9cb8ecb`; prior verified documentation. Production-installed kiosk SHA remains unverified.

## Later recovery order (not authorized now)

Stage 4 download → stage 5 parsing/content extraction → structuring/normalization → commercial object/card projection. Mandatory category search is excluded. Preserve historical category data. No subsequent stage is authorized by this WIP.
