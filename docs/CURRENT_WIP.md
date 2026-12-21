# Current WIP authority

## WIP-GOVERNANCE-04 — Unified infrastructure documentation

Status: IN_PROGRESS, authorized by the user on 2026-12-21. Scope: documentation for Windows, S7 and S13, including machine/project/database/service registries, topology/data flow, and module navigation. This WIP is documentation-only; application code, production state, databases, services, SSH configuration and credentials are not to be changed. Record coverage and unresolved sources before acceptance.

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
