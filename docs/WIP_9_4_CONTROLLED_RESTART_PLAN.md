# WIP-9.4 — Controlled Restart Preparation Plan

> **PAUSED / PARTIAL — scope superseded 2026-12-21/22.** The following is a historical preparation record, not current execution authority. The sole active WIP is [WIP-9.4.1](CURRENT_WIP.md), limited to stage 4 download. Mandatory category search has been removed from the target [pipeline contract](PIPELINE_CONTRACT.md). Missing post_parse_category_jobs, full parse/category completion, normalization, CRM projection and whole-pipeline E2E are NOT stage-4 blockers. Preserve the manifest and published code; do not execute this old plan.

Status: DRAFT / NOT EXECUTABLE. No production service, queue, assessment, or database was changed. Basis: authorized WIP-9.4 and targeted direct read-only CRM/document DB queries on S13, 2026-12-21 MSK. No Monitoring API was used. This is a preparation record, not an authorization to mutate production.

## Primary requalification

- Keep the existing PRIMARY v2 model, prompt, validation and append-only assessment journal.
- Issue one explicit cycle identifier only after the cycle manifest is approved. Persist it in assessment JSON. Do not alter source fingerprints.
- Recheck current source lifecycle and commercial deadline before dispatch. Stored commercial_state alone is not sufficient.
- Preserve the 379 accepted PRIMARY rows only after verifying the current-stage evidence. The 8 old-medal/PRIMARY overlaps require the same check.
- Recovery selection must be a separate selector fed by an exact allowlist manifest. Do not broaden the normal OPEN candidate query. Include GOLD, SILVER, BRONZE and WOOD. AWARDED object/project work is eligible only when its current execution window passes the existing contract; missing dates/evidence are UNKNOWN.
- New cycle calls must be idempotent by procurement ID and cycle ID, even when input facts change. Existing PENDING reservations block a new paid request pending reconciliation.

## Queue freeze and rollback sequence (requires schema and service-owner verification)

1. Record the exact service units and enabled timers that can create or retry PRIMARY, download, parse, category, normalization and projection work.
2. Pause intake/retry producers first. Confirm no new jobs are being enqueued.
3. Allow active workers to finish within their verified lease. Pause claims gracefully after the drain window; record in-flight IDs and lease timestamps. Do not kill or rewrite active rows based on an assumed lease rule.
4. Save a transactionally consistent backup/export of queue rows, result rows and foreign-key/link records for the exact target IDs; record row counts, checksum and time. No production execution is authorized by this draft.
5. Produce a read-only classification of each target's first unfinished stage. Existing files and successful parse outputs remain reusable only after validity checks. Unknown category-search completion remains UNKNOWN; missing category facts alone do not prove it was skipped.
6. Only after approval, add/recover jobs through the verified idempotent writer and a small canary. Preserve old queue rows and terminal histories; never DELETE/TRUNCATE or bulk-reset statuses.
7. For rollback, pause new producers, stop new claims gracefully, and compare the current manifest with the saved pre-switch export. Revert only cycle-specific additive work using the verified row linkage. Do not undo completed documents, parse outputs or assessments.

## Historical evidence superseded by the 17:38 MSK manifest

The findings below describe an earlier slice and are retained only as history. They do not block the current ID-level manifest.

## Fresh targeted read-only evidence — 2026-12-21 MSK

- CRM currently contains 31,686 distinct procurement IDs.
- Accepted PRIMARY v2: 387 unique procurement IDs, selected by scope `primary_qualification.v2`, SUCCESS, accepted=true, latest `assessment_version`, then latest `id`. Medal distribution: GOLD 18, SILVER 169, BRONZE 52, WOOD 148.
- Current CRM category opportunity read model: 6,907 CURRENT rows / 2,478 unique procurement IDs. By medal, row/unique-ID counts are BRONZE 846/351, GOLD 173/93, SILVER 2,514/688, WOOD 3,374/1,377; IDs overlap across medal categories.
- The current opportunity set intersects accepted PRIMARY on 8 IDs. An assessment-table proxy (`is_current`, SUCCESS, medalline proposed_level) yields 4,582 IDs and is not a valid definition of the historical old-medal cohort. Its overlap with current opportunities is 1,622 and with PRIMARY is 4. These counts demonstrate that this proxy cannot replace the prior 2,196-ID set.
- At that earlier checkpoint, old-medal IDs and an exact union manifest were not established. This was superseded by the 17:38 manifest below; the 2,196 historical cohort remains an unreconciled comparison question and is not a current blocker.
- The canonical commercial timing module implements OPEN deadline scoring and AWARDED timing from award date plus explicit delivery end date. No confirmed comparable median execution-period rule for missing 223-FZ contract dates was found in the targeted project contracts/source. Awarded rows without usable execution end evidence remain UNKNOWN; absence of a 223-FZ winner alone is not an exclusion rule.
- Previous focused validation remains: 14/14 PRIMARY v2 worker tests passed in the available staging Python; `py_compile` and `git diff --check` passed. No state-changing action was performed.

## Known evidence and open blockers

- Prior read-only slice: target group 2,176; with documents and successful parsing 1,426; parse without currently saved file 231; files without successful parse 34; neither confirmed 485; confirmed category facts 96; complete normalization 1,001.
- 17 document queue rows in PROCESSING were previously reported without active leases: 16 had NULL lease and heartbeat; one had an expired lease. Do not infer the legal transition from the count alone; verify the deployed worker's claim/lease contract first.
- 732 failed download rows / 729 procurement IDs were previously grouped by error text, but target-applicable task IDs and exact stage reasons must be rejoined to the unavailable ID manifest.
- Parse failures: 2,717 rows / 348 procurement IDs, all with blank error_message in the prior slice. Root causes cannot be reconstructed from that field alone.
- No post_parse_category_jobs rows were found in the prior slice. The current dev source search did not establish the producer or a complete search/no-match terminal contract.
- Staging path /opt/CRM_Streamlit_wip34_s2 is a non-Git isolated copy with older code layout; primary qualification is under primary_qualification_staging, not the current src/services implementation. No files were altered there.
- Reversible queue status transition cannot be specified safely until the deployed queue constraints, foreign-key linkage and status writer/claim SQL are reconciled. The WIP's prohibition on DELETE/TRUNCATE and mass PENDING reset remains controlling.
- Targeted source/runtime check: the S13 v2 queue claim path selects only PENDING/PRE_RESEARCH_WAITING rows, locks with FOR UPDATE SKIP LOCKED, then changes selected rows to PROCESSING. The same repository exposes broad helpers that move all FAILED rows back to PENDING and stale PROCESSING rows back to PENDING; these are unsafe for recovery and must not be used. No evidence yet maps a specific recovery writer to a reversible retirement status or proves deployed constraints/linkage.
- Systemd unit files identify crm-ai-assessment-runner.timer as an enabled 45-second resume timer and document workers under tender-docs-daemon-open*, tender-docs-daemon-awarded, and tender-docs-band-{gold-1,gold-2,silver,bronze,wood}. Exact runtime enablement/active state and any other producers still require a targeted pre-switch snapshot; no service was changed.
- Exact manifest generation is complete from the two approved source groups, but historical old-medal membership for the 2,196 control cohort is still unreconciled. This discrepancy is non-blocking and must not be used to fabricate membership. The remaining stage dry-run is incomplete.

## Acceptance still required

A prepared manifest with exact IDs and reasons; current contractual availability evidence; per-stage ID intersections; closed/unknown dispositions; a diverse bounded test cohort; staging validation; queue switch and rollback details; and a user review before any production canary.

## Checkpoint — fresh ID-level recovery manifest (2026-12-21 17:38 MSK)

A fresh direct read-only CRM and document database slice was generated without Monitoring API. The manifest is on S13 at `/home/sergey/wip94_recovery_manifest_20261221T1738MSK.jsonl`, mode 0600, SHA-256 `831e8ee96c3f8586e668201a41c1932d36a18cb8fee98ab2d09d6e14535ca148`. It contains 2,857 unique CRM IDs: 2,478 with CURRENT category-opportunity records, 387 with the latest accepted PRIMARY v2, and 8 in both sets. Historical 2,196 remains a separate unreconciled question.

Initial date-supported classification (not dispatch authorization): 1,205 REQUALIFY; 253 REUSE_PRIMARY; 1,018 EXCLUDED where a recorded submission/execution deadline had passed; 381 REVIEW_REQUIRED where evidence is incomplete. Unknown is not treated as excluded. Awarded records with a future recorded delivery end are retained; missing comparable median execution-period implementation remains a limitation. Scope and admission evidence are retained per ID for review.

For this union, 1,637 IDs have completed file records; 1,783 have at least one completed parser result file ID (some parser results have no currently saved completed file); 1,070 have complete normalization coverage; 55 have at least one CURRENT active, confirmed commercial category row. The document database has no `post_parse_category_jobs` rows, so category-search completion remains UNKNOWN and is not inferred from absence/presence of category facts. Among target IDs, latest queue state is COMPLETED 1,446, SKIPPED_NOT_TARGET 544, NO_QUEUE_RECORD 459, FAILED 305, NO_LINKS 84, PROCESSING 17, SKIPPED_NOISE 2. These target counts are not the all-queue 732 FAILED total.

The manifest is a private working artifact and is not staged for GitHub because it contains procurement IDs and operational records. New requalification code was separately tested and published as scoped commit `0b631c1c2fcf6cacc5e24d517c24c5eec8325048`. Remaining gates: verify date-based commercial disposition with exact contracts; establish full parse/category completion and commercial projection joins; test the AWARDED object-project reevaluation change (full pytest unavailable in accessible environments; two direct targeted awarded timing assertions passed under the existing staging venv); prepare canary/rollback; keep production and paid inference untouched.


## Checkpoint — recovery code publication (2026-12-21)

- PRIMARY cycle ID + exact allowlist component: `0b631c1c2fcf6cacc5e24d517c24c5eec8325048` (published, remote SHA matched; 16/16 focused unittest passed).
- AWARDED object-project timing component: `0082fbdc20750fbe068ba59b0b9a3b78eacca103` (published, remote SHA matched; two direct tests cover dated-current WOOD and missing-date UNKNOWN). No production workers or inference were invoked.
- Recovery manifest is private on S13 at `/home/sergey/wip94_recovery_manifest_20261221T1738MSK.jsonl`, mode 0600, SHA-256 `831e8ee96c3f8586e668201a41c1932d36a18cb8fee98ab2d09d6e14535ca148`. It is not in Git because it contains procurement IDs.
- Staging queue switch and end-to-end replay remain unverified. Category jobs have no records; category terminal completion and full parse completeness cannot be inferred. No production reset, paid Gonka call, service change or queue write was performed.

## Source-scope check — 2026-12-21

A targeted search of the published src, 	ests, and deploy tree found no producer or consumer implementation for post_parse_category_jobs; the only matches were dashboard/metrics references in paused kiosk files. No kiosk files are part of WIP-9.4. The table had zero rows in the previously authorized read-only slice, so category completion remains UNKNOWN. This is a concrete implementation/evidence gap, not proof that no search ever ran.
