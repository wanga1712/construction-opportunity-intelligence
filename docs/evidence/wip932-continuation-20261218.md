# WIP-9.3.2 continuation checkpoint — 2026-12-18

Status: **PARTIAL / NOT ACCEPTED**. This report records a read-only checkpoint; it does not claim the full inventory or physical kiosk acceptance is complete.

## CRM population and canonical storage

- `crm_procurements`: 31,674 rows / 31,674 unique CRM IDs. Physical source-table totals: 44-FZ 19,526; 223-FZ 12,148.
- Physical lifecycle by source table: OPEN 13,048 (44-FZ 10,890; 223-FZ 2,158), commission 943 (44-FZ 0; 223-FZ 943), awarded 17,683 (44-FZ 8,636; 223-FZ 9,047). These are mutually exclusive physical source-table groups, not commercial availability.
- `crm_procurement_scope_authority`: 31,674 IDs were previously confirmed as ELIGIBLE under `BUSINESS_RESEARCH_ADMISSION_V2`; a complete status histogram was not captured in this checkpoint.
- `crm_procurement_category_opportunities`: CURRENT 6,907 rows / 2,478 unique procurement IDs; ACTIVE 2,737 rows / 1,383 IDs; CLOSED 25 / 17 IDs; FOLLOW_UP_AWARDED 4,145 / 1,078 IDs. These states can overlap at procurement level because a procurement can have multiple opportunity rows.
- `procurement_ai_assessments`: current captured scope `primary_qualification.v2` has 383 rows / 375 unique CRM IDs, of which SUCCESS is 382 rows / 375 IDs. This is not a full historical count of every AI scope.

## Existing document and normalization sources

Counts below are rows/jobs followed by unique procurement IDs; units must not be added together:

- `document_processing_queue`: COMPLETED 10,723 / 10,690; FAILED 732 / 729; NO_LINKS 5,353 / 5,353; PROCESSING 17 / 17.
- `document_processing_results`: COMPLETED 74,540 / 10,974; FAILED 2,717 / 348; SKIPPED 3,194 / 929; UNSUPPORTED 3,983 / 919.
- `structured_estimate_rows`: 4,781,556 estimate rows / 3,094 procurement IDs.
- Confirmed category facts: 10,605 rows / 524 procurement IDs.
- Latest complete normalization snapshot previously measured: COMPLETED 1,088 rows / 1,078 IDs; partial and dry-run rows are separate and do not establish commercial readiness.
- `crm_v3_canonical_procurement_cards`: 44 rows / 44 IDs (EVIDENCE_FOUND 1, NO_EVIDENCE 4, WAITING_RESEARCH 39).

These are storage-source counts, not a fully reconciled eight-stage CRM inventory. Recovery-manifest membership is not equivalent to current actionable backlog.

## Today cohort and PRIMARY-to-doc explanation

At 2026-12-18 12:24 MSK, the kiosk API observed a same-day cohort of 129 unique CRM IDs: 107 44-FZ and 22 223-FZ. It reported 129 sync, admission, and PRIMARY successes; 108 PASS and 21 REVIEW; primary medals GOLD 5, SILVER 41, BRONZE 16, WOOD 67. Download, parse, category, normalization, and CRM each reported NOT_RECEIVED for all 129.

A cross-database read-only join for those 129 IDs found no document queue rows, no downloaded files, and no completed parse results. Thus the zero at downstream stages is real for this cohort, not merely a queue-status rendering error. The current feeder/producer routes document work from its existing V3/current-opportunity or source-discovery authorities; PRIMARY persistence alone does not create a document job. This checkpoint does not establish a per-ID authoritative reason for the earlier 116 snapshot, because that snapshot has no persisted cohort boundary/list available here. Do not treat the 129 cohort as an exact substitute for that earlier 116.

## Lifecycle sync and full dry-run

- Installed sync source: `/opt/CRM_Streamlit/src/services/commercial_routing_v3/opportunity_lifecycle_sync.py`.
- `crm_procurements_sync.py` defaults `COMMERCIAL_ROUTING_V3_LIFECYCLE_SYNC_ENABLED` to disabled; absent dry-run configuration defaults to dry-run. No production lifecycle writer was run.
- The installed pure function was run against a complete captured set of 6,907 CURRENT opportunity rows, 2,196 source procurement rows, and 590 audit rows. The wrapper's default `LIMIT 5000` does not cover the set: 1,907 opportunity rows lie beyond the first page. Repeated calls without a cursor/ID partition revisit that same page.
- Full-set pure calculation proposed 6,907 row updates, including source sync metadata; 5,246 source-event changes (5,153 OPEN→AWARDED, 93 OPEN→WAITING_SOURCE_OUTCOME), 702 commercial-state changes (621 ACTIVE→FOLLOW_UP_AWARDED, 72 ACTIVE→WAITING_SOURCE_OUTCOME, 8 ACTIVE→CLOSED, 1 FOLLOW_UP_AWARDED→CLOSED), and 581 opportunity rows (282 procurement IDs) whose source was missing from the captured source set. 4,544 event changes did not change commercial state.
- 1,867 audit entries remained new after existing-audit idempotence filtering. The private 5,246-line proposed-change manifest is at `/home/sergey/wip932_lifecycle_transition_manifest.jsonl`, mode 0600; it is deliberately outside Git. It contains sensitive CRM/opportunity IDs.
- This is a pure calculation, not an approved write plan: user-visible accessibility impact and writer rollback are not established. Do not enable the writer or recurring sync.

## Commercial calculation / 223-FZ timing

- The kiosk `_commercial_result()` still contains its own lifecycle classification (including 223-FZ execution forced to zero). It is not authoritative and must not be presented as canonical commercial availability.
- `post_award_execution_timing.py::compute_execution_clock()` computes phase from actual dates or supplied remaining days. The inspected module does not select analogous GOLD/SILVER cards or calculate/persist a median execution duration. No connected median-duration implementation was found in the inspected path. Treat estimated 223-FZ execution as unavailable until the existing canonical implementation is identified; do not infer a six-month term.
- The kiosk's commission SQL currently reproduces 658 object/project opportunities (0 44-FZ, 658 223-FZ) under its explicit WAITING_SOURCE_OUTCOME + scope predicate. The prior 666/0/666 display is not reproducible from the current SQL; the previous snapshot needed to explain the eight-row difference is unavailable. The SQL does not use `NOT IN`, so NULL semantics of `NOT IN` do not explain the current law split.

## Monitoring and remaining acceptance gates

The existing operational funnel uses today's `crm_created_at` cohort; the recovery backlog is a separate manifest-based snapshot. HTML refresh, API collector cache, and recovery cache are currently independent (5s / 300s / 900s). `_event_journal()` still classifies missing downstream stages as WAITING while the funnel uses NOT_RECEIVED, so daily arrival/completion metrics are not reconciled. The required 9 weekday / 6 weekend Moscow-time poll schedule has not been installed or verified in this checkpoint. The approved kiosk design was not changed; physical acceptance, unified commercial read-model reconciliation, full manifest accounting, complete category/lifecycle distributions, and a production verification screenshot remain open.
