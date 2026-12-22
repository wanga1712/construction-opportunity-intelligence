# Current WIP authority

## WIP-9.4.1 — Download Recovery

Status: IN_PROGRESS; sole active WIP as of 2026-12-22. Scope is download recovery only: determine exact REUSE_PRIMARY IDs requiring documents, enqueue them after accepted PRIMARY without a category prerequisite, implement DOWNLOAD_ONLY on the existing downloader, and validate staging/canary/rollback. Parsing, category search, normalization, CRM projection and mass Gonka reassessment are outside scope. Do not start production canary before the prepared plan is reviewed.

Use the existing private manifest /home/sergey/wip94_recovery_manifest_20261221T1738MSK.jsonl on S13; do not regenerate it. Preserve all prior documents, parse results and queue history. No queue mass reset, deletion, service restart or production write is authorized by this WIP.

### WIP-9.4.1 acceptance gates
- Publish the exact set/count from the 253 REUSE_PRIMARY IDs that need document downloads, using existing manifest evidence.
- Decouple download queue eligibility from category opportunity presence while requiring accepted PRIMARY and the scoped recovery manifest.
- Implement and test DOWNLOAD_ONLY using the existing downloader; prove no parser/category/normalization/projection path runs.
- Prepare safe old-queue handling that preserves task and document history; validate in isolated staging and provide bounded production canary and rollback steps.
- Publish only reviewed WIP-9.4.1 changes and record full local/remote SHA.

## WIP-9.4 — Controlled Pipeline Restart / Preparation

Status: PAUSED / PARTIAL. The 2026-12-21 manifest and the published code components remain as evidence. Do not resume its broader pipeline scope under this WIP.

## WIP-GOVERNANCE-04 — Unified Infrastructure Documentation

Status: PAUSED. Preserve its existing documents and checkpoint; do not continue its broader audit under this WIP.


## Historical checkpoint — WIP-9.4 - Controlled Pipeline Restart / Preparation

Superseded status: PAUSED / PARTIAL. No production writes, queue/worker changes, paid Gonka calls or service operations have occurred. Kiosk work remains paused and untouched by this WIP.

### Verified progress - 2026-12-21
- Fresh direct read-only CRM and document DB manifest at `/home/sergey/wip94_recovery_manifest_20261221T1738MSK.jsonl` on S13, mode 0600, SHA-256 `831e8ee96c3f8586e668201a41c1932d36a18cb8fee98ab2d09d6e14535ca148`. It has 2,857 unique IDs: 2,478 current opportunity IDs, 387 accepted PRIMARY IDs, intersection 8. The historical 2,196 mismatch is recorded separately and no longer blocks the manifest.
- Initial date-supported classification: 1,205 REQUALIFY, 253 REUSE_PRIMARY, 1,018 EXCLUDED by a recorded expired deadline, 381 REVIEW_REQUIRED. These are preparation dispositions, not dispatch approval; unknown evidence is not excluded.
- PRIMARY cycle ID and exact recovery allowlist were published as `0b631c1c2fcf6cacc5e24d517c24c5eec8325048`; 16/16 focused unittest cases passed.
- AWARDED object-project timing preserving a known current execution window was published as `0082fbdc20750fbe068ba59b0b9a3b78eacca103`. Two direct checks and py_compile passed; full pytest is unavailable in accessible environments.
- In the manifest union, 1,637 IDs have completed file records, 1,783 have at least one completed parser result file ID, 1,070 have complete normalization coverage, and 55 have an active confirmed commercial category row. `post_parse_category_jobs` has no records, so category-search completion remains UNKNOWN.

### Remaining gates
- Verify date-supported commercial disposition and object/project scope for recovery candidates, and resolve the 381 review cases.
- Reconcile file/result validity, category-search terminal contract, normalization and CRM projection by ID; prepare first-unfinished-stage dry-run.
- Complete isolated end-to-end staging validation and a reversible switch/rollback plan. No production reset or paid inference until user acceptance.

See `docs/WIP_9_4_CONTROLLED_RESTART_PLAN.md`. WIP-9.4 remains IN_PROGRESS.


## Historical checkpoint — WIP-GOVERNANCE-04 — Unified infrastructure documentation

Superseded status: PAUSED, authorized by the user on 2026-12-21. Scope: documentation for Windows, S7 and S13, including machine/project/database/service registries, topology/data flow, and module navigation. This WIP is documentation-only; application code, production state, databases, services, SSH configuration and credentials are not to be changed. Record coverage and unresolved sources before acceptance.

## WIP-GOVERNANCE-02 — instruction consolidation

Status: CLOSED; governance documentation was validated and published. Remaining implementation gaps are recorded as UNVERIFIED in BUSINESS_RULES.md and PIPELINE_CONTRACT.md and must be investigated only within their respective authorized production WIPs. No application, commercial logic, database, queue, service or monitoring changes were authorized by this WIP.

Published governance commit: 3f9390e618aca7a2c048d7f53349bbb2f9cb8ecb; full remote SHA was verified. Link existence, UTF-8, staged scope and diff whitespace were checked. Production-installed kiosk SHA remains unverified pending an explicitly authorized kiosk WIP.

## Stopped work: WIP-9.3.2-KIOSK

Status: PAUSED_BY_USER / PARTIAL / NOT_ACCEPTED. Do not resume absent separate explicit authorization. Preserve all working changes. Latest known S13 tree has modified kiosk timer/HTML/runtime/metrics/recovery files and untracked monitoring module, test, evidence and logs/patch artifacts. No kiosk file is part of this governance scope. Acceptance work still listed in REFACTORING_PLAN.md continuation: complete CRM/storage inventory, complete recovery-manifest disposition, reconcile canonical commercial read-model IDs, lifecycle write rollback plan, monitoring schedule, physical kiosk acceptance and full report.

## Planned sequence (not authorized by this WIP)

1. Complete and accept kiosk.
2. Establish quantitative CRM baseline.
3. Reconcile commercial lifecycle using canonical mechanisms.
4. Determine commercially active/available requalification scope.
5. Requalify medals through Gonka, including WOOD.
6. Restore missing document processing sequentially.
7. Restore category assignment sequentially.
8. Complete normalization and commercial projection.
9. Verify user-facing results.

Each stage requires its own authorized WIP and quantitative acceptance.

### WIP-9.4 checkpoint ? 2026-12-21
- Fresh private ID-level manifest generated from direct read-only CRM/document DB at 17:38 MSK: `/home/sergey/wip94_recovery_manifest_20261221T1738MSK.jsonl`; 2,857 IDs; SHA-256 `831e8ee96c3f8586e668201a41c1932d36a18cb8fee98ab2d09d6e14535ca148`. Counts: 2,478 current opportunity IDs, 387 accepted PRIMARY, intersection 8. Old 2,196 cohort discrepancy remains separate and does not block this manifest.
- Date-supported initial dispositions: 1,205 REQUALIFY; 253 REUSE_PRIMARY; 1,018 EXCLUDED by recorded past deadline; 381 REVIEW_REQUIRED. The manifest preserves unknowns and evidence; it does not authorize dispatch.
- Scoped PRIMARY cycle/allowlist implementation was published separately: `0b631c1c2fcf6cacc5e24d517c24c5eec8325048`. Focused unittest passed 16/16 in the existing staging venv. No Gonka call or production change occurred.
- Remaining evidence and test gates are recorded in `docs/WIP_9_4_CONTROLLED_RESTART_PLAN.md`. WIP-9.4 remains IN_PROGRESS. Kiosk remains paused.
