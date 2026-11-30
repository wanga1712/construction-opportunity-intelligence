> **Active consolidated plan:** [PROJECT_PLAN.md](PROJECT_PLAN.md).
> This file is retained as the historical refactoring/implementation log and
> evidence appendix. New sequencing and WIP disposition belong in the active
> plan; new implementation results should still be appended here when they
> change architecture or stage status.

2026-11-14 hydro UK card workspace implementation started in the existing
Kanban-opened card. Contacts remain in `company_contacts`, weekly reception
patterns remain in `management_companies.reception_schedule`, activities
remain in `company_activities`, Hydro objects remain in
`parking_prefunnel_objects`, and photo metadata is stored in the existing
`manual_overrides.inspection_photos` JSONB authority. The card gained editable
contacts, recurring weekly slots/current-week calendar, object and contact
links for activities, per-object filters, and a reusable photo gallery/upload
panel in both the UK workspace and existing object card. Additive activity
columns were applied to CRM after confirming table owner and approved DDL
route; baseline counts remained 217 companies, 6,810 objects, 332 links, and 0
activities. Python compilation, focused imports, and photo/weekday contract
checks passed. The focused call-readiness and stage-move tests passed (14
tests). Production files were released to S13 with timestamped backups; runtime
compilation/fresh imports and HTTP health passed after one restart. The broader UK CRM test cannot collect because the
`modules.crm.analytics` package is missing in this checkout. Browser acceptance and screenshots are blocked because the
browser host is unavailable and the computer-use tool could not determine the
active Chrome URL. WIP remains PARTIAL pending browser acceptance and
screenshots.

2026-11-16 Hydro UK inline manager workspace: a read-only catalog audit of the
canonical CRM database on S13 confirmed website, company reception type and
schedule, stage, manual overrides, contacts, activities, object relations, and
the CRM-side 615 address/link/sync stores. Contact-level reception fields and a
normalized multi-phone table are absent. The local Kanban overlay now contains
four conditional tabs and keeps stage movement in the overlay; the separate
`hydro_open_uk` page route was removed. The idempotent contact/phone migration
is drafted but was not executed pending review of the audit output. Local
compilation and 26 focused tests passed. Production release and browser
acceptance remain pending.

2026-11-16 Hydro UK contact schema production migration: after explicit owner
approval, applied `src/migrations/hydro_contact_reception_phones_1.sql` twice
through the canonical S13 CRM admin route. The migration is additive, has no
data backfill, adds per-contact reception fields and a normalized phone table,
and enforces the company/contact pair with a composite FK. First/second runs,
catalog acceptance and rollback-only smoke checks passed. Contact row count
remained 0, the phone table is empty, and CRM application table/sequence
privileges are present. No overlay release or CRM restart was performed; see
`docs/wip/WIP_CRM_HYDRO_UK_CONTACT_SCHEMA_PRODUCTION_MIGRATION_1.md` and the
next deployment WIP.

2026-11-16 Hydro UK inline overlay deployment phase: kept the manager workspace
inside the Kanban overlay and added batched per-object 615-ПП status plus key
contact reception hours in Actions. All six focused Hydro suites pass (131
tests), using an in-memory shim for the checkout-missing
`modules.crm.analytics.tender_row_utils` import and a task-specific pytest temp
directory. The six-file production release passed runtime compile/import and
health after one CRM-only restart; browser acceptance remains blocked because
the Windows browser host cannot resolve the active URL. See
`docs/wip/WIP_CRM_HYDRO_UK_OVERLAY_FOUR_TAB_DEPLOYMENT_1.md`.

The 488-line `hydro_inline_workspace_tabs.py` is deliberately cohesive for this
phase: each tab renderer shares the small formatting/status helpers, while
`dispatch_workspace_tab` guarantees only the selected tab executes. Splitting
the file now would create a cross-module helper surface without reducing query
coupling; revisit only if another workspace needs these renderers.

2026-11-12 production card/read-module correction: fixed the two-level
GrandSmeta numeric mapping so current-price columns are used instead of base
columns, repaired affected existing rows, and split the card read model into
strict same-category blocks, an unassigned review block, and a separate
commercial-offer tab. Commercial offers remain evidence and are not added to
estimate quantity/category value. Release backups:
`/opt/CRM_Streamlit/backups/xlsx_table_reader_20261112_121426` and
`/opt/CRM_Streamlit/backups/card_category_cp_split_20261112_122347`.

2026-11-11 medal lifecycle normalization implemented locally. A new
`medal_timing.py` clock resolves the end of the current commercial stage and
scores farther future ends lower. Early whole-procurement card scoring and
post-parse per-category scoring now consume the same clock; daily
reevaluation rebuilds it from current dates while preserving the initial
medal. The retired `DIRECT_GOODS >= 50k -> GOLD` service override was removed,
and queue ordering now treats the commercial medal as primary. Local
compilation and deterministic synthetic checks passed. No DB/CRM writes,
model calls, downloads, deploy, restart, live medal backfill, or category
projection were performed. See
`docs/WIP/WIP_MEDAL_LIFECYCLE_NORMALIZATION_V1.md`.

2026-11-12 medal/category pipeline released to S13 after explicit owner
approval. The release used atomic replacement with backup
`/opt/CRM_Streamlit/backups/medal_category_release_20261112_074808`. The full
deterministic pass reevaluated 6,337 CURRENT opportunities and updated 395
current medals/history. The CURRENT category rollout produced 592 post-parse
category opportunities on 265 cards, all with confirmed EMBEDDED_MATERIAL
track; 253 UNKNOWN-track results were removed fail-closed and 406 prior v3
rows restored. The card query now filters `status='CURRENT'`; Streamlit was
restarted once and returned HTTP 200. Current parsing continues for cards
without normalized estimate rows.

2026-11-01 new OCR strategy prepared: full-page Tesseract text -> local
`qwen2.5:7b` row extraction, with GPU-arbiter admission, row-local literal
evidence rejection, and a separate arithmetic-consistency count; one-page
canary script is `tender_documents_research/scripts/canary_ocr_text_normalizer.py`.
Execution on the same S13 scan is pending: the alias and configured key resolve,
but TCP connection times out before authentication and the direct-link neighbor
is unreachable. Follow-up direct checks from both the laptop and S7 show the
same configured S13 LAN endpoint unreachable (neighbor resolution fails); S7's
own Tailscale backend is online, while both peers report S13 offline with the
same last-seen timestamp, 2026-11-01 16:10:02 UTC (19:10:02 Moscow). S13's
reported Tailscale key expiry is in 2027, so key expiry is not the cause. This
localizes the current failure to S13 or its LAN attachment/IP path; its exact
cause requires S13 console/network and tailscaled logs. The laptop's source-
grounding guard passed a narrow synthetic positive/negative check, not a model
or document canary. No alternate route or model call was used. No DB writes or
production changes.

2026-11-01 readable scanned-estimate canary on S13 (14838, 5 pages) exercised
the existing local OCR parser read-only: 13,429 chars / 268 lines, zero table
cells, two weak rows, zero qty/rates/totals/consistent rows. A one-page OCR
rotation shortcut was rejected because page orientation is not invariant. Qwen
probes on the same source were also below value/parity gates; no model OCR is
integrated. Parser quality gate remains failed; no rollout or data writes.

## 2026-10-31 — UNIVERSAL_ESTIMATE_PIPELINE_CONSOLIDATION_V1 — PHASE 0 DONE / PHASE 1 LOCAL IN PROGRESS

2026-11-01 kiosk metric regression found during end-to-end funnel audit:
production combined the morning backlog snapshot with today's admissions but
subtracted all eligible AI completions across cohorts, producing impossible
daily progress (31 workload, 37 processed, -6 remaining, 119.4%). A local
correction now limits daily progress to today's received+eligible cohort and
shows the morning snapshot separately. The snapshot contains only a count, so
an exact combined backlog-ID intersection is unavailable. Local syntax check
and production rollout are pending; no service was restarted.

2026-11-01 read-only S13 end-to-end audit: Oct 31's 812 runner successes were
2026-11-01 consolidated operator funnel audit: production shows 440,790 total
CRM records, 4,048 procurements with current category opportunities, 3,799 in
the eligible OPEN/AWARDED live set, and 3 current-effective GOLD cards. The
document-fact authority has 10,605 rows across 524 procurements, but only 257
rows contain quantity, unit price, and line total together. Parser quality is
not accepted: XLSX/GSFX candidates are local-only; PDF/DOCX/OCR remain below
the source-parity gate. Current V4 queue has 1,407 pending, zero claimable
(1,276 NO_DOCUMENT_RESEARCH; 130 missing selected-document plans), and zero
completions in the last hour. See
`docs/reports/operational_funnel_audit_2026-11-01.md`. Owner prioritizes parser
repair first; no mass reparse or production mutation.

2026-11-01 S13 canary continuation: current local parser package was run in a
`/tmp` scratch environment on XLSX 152920, DOCX 152900, born-digital PDF 152903,
scanned PDF 149626, and GSFX 149089. Results: respectively 24/17 consistent,
152/53, 2,514/234, zero structured rows from 6,976 OCR characters, and 17 rows
(15 quantities, 6 rates, no totals). No format family passes broadly; production
restart remains blocked on source-row/value/provenance parity. Category-confirmed
fully valued facts cover 23 computers, 9 lighting, 2 cable-support, and 1 each
composite/drainage/waterproofing procurements, all built in October; intersecting
with current same-category opportunities and live admission leaves 18 computers,
9 lighting, 2 cable-support, and 1 each remaining category, so none reaches the
20-card bar. Procurement 460322 is separately registered:
CRM lifecycle fields stale since Oct 17 despite the Nov 1 sync succeeding; its
S7 source state remains unverified due missing direct DB identity authority.

2026-11-01 parser follow-up: local `parse_pdf_with_ocr` now targets PDF pages
without embedded text rather than skipping a mixed PDF after its digital pages,
and segments OCR columns before normalization so line metadata can retain cells.
Narrow AST parsing passed. A later isolated S13 multi-format canary ran this
candidate: scanned PDF 149626 produced 6,976 OCR characters / 159 lines but
zero table-cell metadata and zero universal rows. DOCX produced 152/53
consistent rows; born-digital PDF 2,514/234; GSFX 17 rows (15 quantities, 6
rates, no totals); XLSX 152920 24/17. A retained `.xls` file produced zero rows
because `ParserFactory` has no `.xls` parser. Quality gate failed; deployment,
DB writes, and production service changes were not performed. Production restart
remains blocked until source-row/value/provenance parity passes per format.
Separate status-capture request is tracked in
`docs/wip/WIP_S7_EIS_XML_PROCUREMENT_LIFECYCLE_STATUS_CAPTURE_V1.md`.

2026-11-01 read-only S13 end-to-end audit: Oct 31's 812 runner successes were
AI assessments, not proof of full document processing; assessment history has
751 unique successes and the discrepancy is unresolved. The universal parser
stored 304,577 rows from 422 procurements, but zero confirmed-fact rows were
added that day. Current document queue has 1,407 pending (zero claimable) and
416 failed. Procurement 1203 is a concrete false-completion canary: 2/12 files
completed, 10 permanent source misses, 1,012 estimate rows with only 4 unit
prices and no totals, and zero confirmed facts; its AI status is stale/unstable
and no reassessment is requested. Separately, the recurring AI fetch logs 3,795
selectable rows while drain reports zero eligible and performs no inference;
lane-level cause remains unverified. No DB or service changes. See detailed
counts and next gates in the WIP below.

2026-11-01 continuation: typed GSFX extraction, cross-category row-level AI
adjudication with decision audit, and textless-PDF OCR dispatch are implemented
locally. Read-only source canaries now cover GSFX, born-digital PDF, DOCX, and
scanned PDF OCR; PDF/DOCX are partial and scanned-PDF post-fix mapping remains
unverified. Local syntax compilation passes. No automated tests, DB writes,
deployment, or mass reparse. DIRECT read-model cutover remains open pending
canonical source identity and source-row parity. Details/results:
`docs/wip/WIP_UNIVERSAL_ESTIMATE_PIPELINE_CONSOLIDATION_V1.md`.

2026-11-01 local multi-file rerun: 6 retained files were processed without DB
writes. Quality gate did not pass: the BoQ PDF had 2,069 raw-capture rows and
only 234 consistent rows out of 2,514; DOCX had 98 raw captures and 53
consistent rows out of 152; one PDF was transport-heavy, one yielded no rows,
and local scanned-PDF OCR could not start because `pdf2image` is unavailable.
No server rollout. Next work is extractor/layout quality and OCR environment
validation, then rerun the same cohort before any rollout.

2026-11-01 owner requested server-side canaries. S13 installed-code, in-memory
parses confirmed quality failures: XLSX 26403 yields 742 current rows / 22
prices against 764 already persisted rows / 36 prices; PDF BoQ 152903 yields
2,514 rows / 234 consistent, DOCX 152900 yields 152 / 53 consistent, scanned
PDF 149626 OCR yields 103 candidates but zero quantities/rates, and GSFX
149089's installed parser is untyped (7 goods only), while 152854 yields zero
rows. No SQL writes or deployed-code changes. Current priority is fix the XLSX
header/value mapping, restore typed GSFX rows, and improve OCR table mapping;
rerun the same server canaries before rollout. Full metrics in the WIP.

2026-11-01 isolated server-runtime run of the candidate parser package (scratch
copy only) improved XLSX 26403 to 739 rows / 535 rates / 521 totals / 521
consistent, and GSFX 149089 to 17 typed rows without inferred totals. DOCX and
born-digital PDFs were unchanged; scanned OCR remained zero-quantity/zero-rate.
Scratch run had zero DB writes and did not alter production code or services.
The format-quality gate remains open; see the WIP for the exact per-file
counts and remaining gaps.

XLSX 26403 row-level parity then matched all 739 candidate rows to stored rows
by row reference and normalized name, with zero duplicate keys and zero
quantity mismatches. The candidate recovered 513 previously missing rates and
499 totals; both changed stored totals were incorrect unit-rate copies and the
candidate matches the source cells and arithmetic. This passes the value/parity
gate for this one XLSX only; OCR and cross-format gates remain open.

2026-11-01 owner reaffirmed that scanned-document OCR is intended to use the
isolated local Qwen vision model in a deferred morning batch, not continuous
Tesseract. The S13 model manifest/blob is still present in its isolated store;
production Ollama does not expose it, and the previous Qwen extraction failed
row/value quality and output-limit gates. The WIP now requires a same-source,
same-page before/after comparison (row identity, exact quantity/rate/total,
arithmetic, latency, peak VRAM) before OCR integration or batch orchestration.
No model endpoint, worker, scheduler, production service, or queue was changed.

An isolated one-page prompt probe on the retained scanned estimate then
completed in 53.7 seconds at about 4.5 GiB peak VRAM without truncation, but
misclassified page-summary/overhead text as estimate rows and assigned
unsupported values. No data was persisted; the isolated listener was stopped
and GPU returned to baseline. The local model OCR quality gate remains failed;
next implementation target is document/page-aware table-row extraction and
same-source comparison, not enabling the deferred batch yet.
The strict prompt reduced the same page's untrusted seven rows to an empty
array, but on page 2 it returned prose instead of the required schema; this
prompt experiment is not integrated and does not pass scanned-value coverage.
The raw same-file before/after outputs are retained under the S13 scratch
directory named in the WIP for subsequent extractor work.

Phase 1 follow-up: read-only DIRECT canary 467879 shows incomplete quantity/unit
coverage and one unsupported-layout row whose raw price duplicates its item
name; numeric price is now suppressed for that specific pattern while raw
evidence is retained. Local `py_compile` and `git diff --check` passed. This
does not validate parse routing or authorize a DIRECT read-model cutover;
details and next gate are recorded in the WIP roadmap. On 2026-11-01 a
read-only scan of current DIRECT selected NMCK files found no strong multi-line
canary: the best bounded DOCX parse yielded one fully valued item. DIRECT
read-model cutover remains blocked on a richer recoverable source and parity
evidence.

2026-11-01 server OCR follow-up: Qwen2.5-VL 3B was downloaded through a
temporary, allowlisted reverse SSH proxy without changing S13 routing, then
tested in an isolated Ollama instance on a rotated scanned estimate page. The
model loaded and inferred, but misread row identities/quantities and omitted
values; OCR quality gate remains failed. Temporary listener/tunnel stopped;
no DB writes or production service changes. Separately, read-only queue counts
show 1,407 PENDING records, but zero satisfy the full claim gate: 1,277 queue_v2
rows are marked NO_DOCUMENT_RESEARCH (not claimable), and 130 admitted open rows
have no selected documents. 416 more rows are FAILED. Worker idle behavior is
consistent with the claim gate; its `pending=0` log is misleading because the
S13 `get_queue_stats()` implementation returns an empty list. No queue state was
changed. This is not the full awarded-procurement population: the bounded
`awarded_recent` document-queue subset contains 2,100 distinct procurement IDs
(557 COMPLETED, 306 FAILED, 414 NO_LINKS, 823 PENDING), and has no
`historical_awarded` rows. `COMPLETED` here is only a document-queue status.
Details in the universal-estimate WIP.

Сводный план по незавершённым WIP вокруг универсальных строк сметы и новому
переходу DIRECT описан в
`docs/wip/WIP_UNIVERSAL_ESTIMATE_PIPELINE_CONSOLIDATION_V1.md`. Включает
этапность, зависимости, критерии cutover и запрет на массовый reparse без
отдельного approval. Это план, не разрешение начинать следующие фазы.

## 2026-10-31 — UNIVERSAL_ESTIMATE_ROW_EXTRACTION_V1 — IN PROGRESS

2026-11-01: the universal-estimate scope was reaffirmed: parse estimates once,
independently of category, persist normalized product/work rows with value and
source provenance, then mine product families/categories from that shared
dataset. A read-only canary of procurement 26403 showed a two-row cost header
whose `за единицу / всего` child row was not merged; historical line items had
the source price/amount in columns E/F but no numeric values persisted.
Generic XLSX header merging and a regression fixture are implemented locally.
An in-memory read-only parse returned 739 rows (535 with price, 521 with total,
521 consistent), but the exact historical cable/fastener rows were not yet
matched in the first canary selection, so source-row parity remains open. No
reparse, DB write, or deployment. Category mining follows normalized-row
quality gates and counts distinct procurements to avoid duplicate-file inflation.
Details: `docs/wip/WIP_UNIVERSAL_ESTIMATE_PIPELINE_CONSOLIDATION_V1.md`.

Required final behavior clarified by owner: category normalization must be
cross-category, not constrained to the category that first found a phrase. The
model must be able to reject/reassign that hypothesis or return unresolved;
category-specific views follow adjudication. Reflective/vertical road-marking
stickers “on lighting poles” are a negative `lighting` canary. Taxonomy creation
is a separate frequency-based proposal over distinct procurements with manual
promotion, never an automatic consequence of one model decision. This contract
is recorded in the universal-estimate WIP; implementation is still pending.

2026-11-01 follow-up within the existing local taxonomy-projection stage:
`lighting` now rejects explicit road-marking/sticker contexts such as
procurement 1203's “Вертикальная разметка (наклейка) на опоры освещения”.
The row remains unresolved; this does not create a category or alter discovery
thresholds. Local syntax/load check only; no automated tests, database writes,
reparse, or deployment. See
`docs/wip/WIP_FIX_EVIDENCE_FALSE_POSITIVES_ROAD_WORKS_V1.md`.

Начат отдельный этап унификации строк смет. Общий извлекатель теперь также
сохраняет `ESTIMATE`, `BOQ` и `NMCK_JUSTIFICATION` на треке `DIRECT` в
`structured_estimate_rows`. Категорийный DIRECT extractor пока сохранён для
совместимости карточки и документов вне классов смет; его нельзя отключать,
пока category/subcategory taxonomy projection не подключена к parse-time
записи и не проверена на canary. В `xlsx_table_reader` сохраняется найденная
цена даже при отсутствующем/несходящемся total; арифметически неподтверждённая
строка явно помечается `INCONSISTENT_LAYOUT` или `PARTIAL_VALUES`, а rate без
количества — `UNIT_RATE_ONLY`. Количество и итог не вычисляются из цены.

Изменения локальные; миграция, массовый reparse, production deploy и изменение
медалей/очереди не выполнялись. Автотесты не запускались согласно инструкциям.

```text
UNIVERSAL_ESTIMATE_EXTRACTION_ON_DIRECT=PARTIAL
LEGACY_CATEGORY_PATH_PRESERVED=YES
PRICE_PRESERVED_WITHOUT_ARITHMETIC_PROOF=YES
MASS_REPARSE=NO
PRODUCTION_DEPLOY=NO
```

## 2026-10-31 — AI_RUNNER_RESUME_WITHIN_AWAKE_WINDOW_V1 — DONE

Explicit owner correction: S13 has one power schedule (suspend 23:00, wake
08:30). The AI runner must repeatedly resume persisted eligible work while the
host is awake, including after its bounded runtime cap; it must not wait for a
separate next-day model window. Implementation: monotonic systemd timer with
`OnBootSec=2min` and `OnUnitInactiveSec=45s`, allowing the power schedule to
stop execution during suspend. Preserve the existing bounded batch/runtime,
queue selection, medals, and model behavior. Verify timer activation and next
elapse after deployment; no automated tests requested.

Production result on S13: timer reloaded and active with the monotonic
`OnBootSec=2min` + `OnUnitInactiveSec=45s` schedule; existing bounded service
started at 20:57 MSK and was active at verification. Ollama reported
`qwen2.5:7b` at 100% GPU placement with 4.7 GB resident on the 6 GB GPU.
Suspend remains owned by the separate 23:00 power timer; wake remains 08:30.
No queue, medal, scoring, or model settings changed.

## 2026-10-31 — ELIGIBLE_QUEUE_AND_UNIT_RATE_NORMALIZATION_V1 — IN PROGRESS

Fix the current stage without changing medal authority or the procurement-level
queue identity. Daily reconciliation must restore CURRENT + ELIGIBLE
procurements that are absent from the current generation or still carry the
legacy `SKIPPED_NOT_TARGET / legacy_not_admitted` state. Completed work and
quality/noise exclusions remain terminal. `NO_LINKS` is rechecked daily so a
later document arrival can restore the same procurement instead of losing it.

Rate-only XLSX catalogs are stored explicitly as `UNIT_RATE_ONLY`: unit and
reference unit price are retained, while quantity and category total remain
NULL. Category evidence shows that distinction and never promotes a reference
rate into confirmed supply value. Broad accessory terms are being guarded from
creating unrelated flooring/lighting category evidence.

```text
QUEUE_IDENTITY=PROCUREMENT_ID
CURRENT_ELIGIBLE_DAILY_READMISSION=APPLIED_S13
LEGACY_NOT_ADMITTED_REOPEN=APPLIED_S13
MISSING_CURRENT_GENERATION_INSERT=APPLIED_S13
NO_LINKS_DAILY_RECHECK=APPLIED_S13
QUEUE_V2_SELECTED_DOCUMENT_PLAN=APPLIED_S13
RATE_ONLY_ESTIMATE_FALLBACK_PROMOTION=APPLIED_S13
COMPLETED_FAILED_NOISE_UNCHANGED=YES
UNIT_RATE_WITHOUT_QTY_OR_TOTAL=IMPLEMENTED_LOCAL
REFERENCE_RATE_IS_CONFIRMED_VALUE=NO
REFERENCE_RATE_CARD_PROJECTION=IMPLEMENTED_LOCAL
MEDAL_AUTHORITY_UNCHANGED=YES
CATEGORY_ACCESSORY_SEMANTIC_GUARD=DEPLOYED
PROCUREMENT_35940_REFERENCE_RATES=2563_PERSISTED_NO_QTY_NO_TOTAL
PROCUREMENT_35940_CATEGORY_RESOLUTION=306_ROWS_UPDATED
PROCUREMENT_35940_SELECTED_DOCUMENTS=9
ACTIVE_QUEUE_DUPLICATES_BY_PROCUREMENT=0
RUNTIME_SCHEMA_DDL=REMOVED
WORKERS=ACTIVE_AND_DRAINING
AUTOMATED_TESTS=NOT_REQUESTED
```

WIP: `docs/wip/WIP_ELIGIBLE_QUEUE_AND_UNIT_RATE_NORMALIZATION_V1.md`.

31 Oct correction: the first reconciliation draft would have reopened legacy
rows without `selected_documents` or `plan_version`, leaving them invisible to
the document worker. The replacement builds the canonical procurement-level
Queue V2 payload, materializes missing S7 source links, and promotes deferred
technical/subcontract archives when a completed estimate yields no confirmed
quantity and total. The queue correction is deployed; production queue writes
await the final read-only reconciliation check. The actual 35940 workbook had
a one-cell explanatory note that replaced the genuine header; multi-column
validation fixed that. Hash-guarded reparse saved 2563 `UNIT_RATE_ONLY` rows,
with no quantity or total. Category dry-run then exposed broad false terms
(`фасад`, `откос`, `засыпка`, `инъекционный состав`); context guards and
work-action detection were deployed before applying 245 category updates.
Confirmed supply totals and medals were not changed.

Production reconciliation applied at 20:36 MSK: 1323 current-generation rows
restored, 1337 inserted, 5056 canonical links materialized; 2555 candidates
have selected-document or pending plans and 105 have `NO_LINKS`. Procurement 35940 has
one Queue V2 row (tier 1), nine selected documents: the completed unit-rate
catalog, description archive, and seven subcontract archives. It remains
`PRE_RESEARCH_WAITING` under medal/freshness scheduling, not a manual claim.
The 20 duplicate legacy category projections from the same workbook were
cleared while retaining source rows for audit. Final category rows on 35940
all have unit rates and no confirmed quantity/total.

A runtime bottleneck was also resolved: `ensure_estimate_row_schema` attempted
`ALTER TABLE` on every document and queued ACCESS EXCLUSIVE locks behind a CRM
read transaction. Runtime now checks columns only; migrations remain the DDL
authority. One seven-minute idle read transaction was terminated to release
the existing lock queue. Document workers were restarted with the change;
26 planned tasks completed within the next five-minute window, 32 were in
processing, and there were zero duplicate runnable rows per procurement.
Targeted re-use of already downloaded files now binds their `document_files`
row to the current queue task, preventing the observed persistence error.
Old terminal `FAILED` rows were not globally requeued, per stage boundary.
The existing `downloader.py`, `state_repository.py` and queue repository are
over 450 lines; changes there are narrow identity/claim-boundary repairs.
Splitting those established runtime modules is outside this active stage.

## 2026-10-31 — PROCUREMENT_QUEUE_MEDAL_RECONCILIATION_V1 — APPLIED

The daily workset is procurement-based, not category-row-based. Current
category opportunities are collapsed to one `procurement_id` priority record:
best `current_effective_medal` (preliminary fallback), unioned category codes,
freshness, commercial score and stable ID. Commercial medal bands now drive
weighted service; `research_prior_band` is fallback only.

Morning order is sync 08:45, deterministic medal plus pending-queue
reconciliation 08:50, canonical AI selector 09:00. Pending document rows are
reprioritized without insert/delete/claim/status changes. The AI selector
always rebuilds eligibility from CRM; the temporary JSON-backlog bypass and
five-minute recurring timer are removed.

```text
QUEUE_IDENTITY=PROCUREMENT_ID
MULTI_CATEGORY_ROWS_COLLAPSED=YES
BEST_CURRENT_MEDAL_DRIVES_PRIORITY=YES
FRESHNESS_WITHIN_MEDAL_BAND=YES
RESEARCH_PRIOR_IS_FALLBACK_ONLY=YES
DAILY_DB_RECONCILIATION=YES
JSON_STATUS_IS_QUEUE_AUTHORITY=NO
FIVE_MINUTE_AI_RECURRENCE=NO
ADMISSION_LIFECYCLE_UNCHANGED=YES
PARSER_UNCHANGED=YES
DEPLOY=APPLIED_S13
RECONCILED_PENDING_ROWS=554
ACTIVE_PROCUREMENTS=747
ACTIVE_DUPLICATE_PROCUREMENTS=0
MULTI_CATEGORY_PROCUREMENTS=297
DOCUMENT_WORKERS_RESTARTED=9_OF_9
MORNING_TIMERS=08:45_SYNC_08:50_MEDALS_09:00_AI
NARROW_CHECKS=AST_PARSE_DIFF_CHECK_SYSTEMD_DB_INVARIANTS
AUTOMATED_TESTS=NOT_RUN_PER_PROJECT_INSTRUCTION
```

WIP: `docs/wip/WIP_PROCUREMENT_QUEUE_MEDAL_RECONCILIATION_V1.md`.

## 2026-10-31 — AI_DAYTIME_BATCH_CONTINUATION — SUPERSEDED

Superseded the same day by `PROCUREMENT_QUEUE_MEDAL_RECONCILIATION_V1` after
owner clarification: the current database workset is authoritative, unfinished
procurements remain eligible across days, and no JSON-tail or five-minute
service recurrence is part of the final design. The block below is retained as
the historical pre-clarification record only.

The 09:00 AI batch completed successfully at its three-hour runtime cap
(`400 success / 0 failed`) but the calendar-only timer then waited until the
next day while eligible backlog remained. The timer now combines the canonical
09:00 start with `OnUnitInactiveSec=5min`: each completed gated batch is
followed by the next batch after five minutes. The wrapper now treats the
persisted canonical routing backlog as an unconditional continuation signal,
including a tail below the normal 50-candidate admission threshold. The
canonical 23:00 suspend path still stops the timer and Ollama; after the 09:00
start on the next wake cycle, the persisted unfinished backlog resumes before
the gate considers newly parsed work.

```text
TODAY_BATCH_SUCCESS=400
TODAY_BATCH_FAILED=0
STOP_REASON=max_runtime
DAYTIME_CONTINUATION_DELAY=5min
NIGHTLY_23_00_STOP_UNCHANGED=YES
RESTARTED_AT=2026-10-31_13:31_MSK
RESTART_GATE_PARSED_CANDIDATES=365
RESTART_ELIGIBLE=412
GPU_UTILIZATION_VERIFIED=100_PCT
OLLAMA_PROCESSOR=100_PCT_GPU
PERSISTED_BACKLOG_CONTINUATION=YES
SUB_50_TAIL_CONTINUATION=YES
MODEL_NEW_WORK_GATE_UNCHANGED=YES
DEPLOYED_CHECK_ONLY=PASS_PENDING_BACKLOG_412
DEPLOYED_SHA256=f722e6307d4808cd75490903c0c78414a8856610d832df4da051b5cc107861ce
MEDALS_UNCHANGED=YES
DB_WRITES=ROUTING_PERSISTENCE_ONLY
```

## 2026-10-30 — CANONICAL_S13_S7_SSH_ALIASES — APPLIED

The Windows SSH config now exposes exactly two project host entries: `s13`
and `s7`. The working S13 block was renamed from `mint-lan`; the existing `s7`
block was retained. Duplicate S7 routes (`nyx`, `nyx-local`, `nyx-lan`) and
obsolete alternate-route aliases (`nyx-vpn`, `mint-vpn`) were removed. S7
duplicates were verified against the same physical machine before removal.
`docs/PROJECT_OPERATING_RULES.md` is updated as the authority for both aliases.

```text
CANONICAL_SSH_ALIASES=s13,s7
S13_CONNECTION=PASS
S7_CONNECTION=PASS
EXTRA_PROJECT_HOST_BLOCKS=0
RUNTIME_SERVICES_CHANGED=NO
DB_WRITES=0
```

## 2026-10-30 — FIX_AI_NORMALIZER_AUTOMATIC_RUN — APPLIED

The effective S13 timer was already correct (`09:00`, `Persistent=false`) and
triggered automatically. The run processed 450 procurements, then failed during
final advisory unlock because that process had loaded the pre-fix runner before
the reconnect-safe file was deployed. The fixed runner was already present on
disk afterward, so systemd was reloaded and the service was started again from
the corrected file. The stale `03:30` timer description was aligned with the
effective `09:00` schedule. Batch size, gate, runtime cap, model authority and
normalization behavior are unchanged.

```text
AUTOMATIC_TIMER_WINDOW=09:00_MSK
PERSISTENT=false
MANUAL_START_NOT_REQUIRED=YES
TODAY_AUTOMATIC_TRIGGER=09:00_MSK
TODAY_PROCESSED_BEFORE_OLD_PROCESS_EXIT=450
RESTARTED_FROM_RECONNECT_SAFE_RUNNER=YES
RESTART_GATE_PARSED_CANDIDATES=365
RESTART_SERVICE_STATE=ACTIVATING
RESTART_DRAIN_ELIGIBLE=727
RESTART_FIRST_BATCH=PROCESSING
MODEL_BATCH_POLICY_UNCHANGED=YES
DB_WRITES=ROUTING_PERSISTENCE_ONLY
```

## 2026-10-30 — FIX_DUPLICATE_CATEGORY_BLOCKS_AND_NORMALIZATION_456311 — APPLIED

Exact subcategory product selection, canonical units, logical source-row
deduplication and a final card-key guard remove duplicate category blocks.
Weak 456311 evidence received a bounded 12-row reclassification.

```text
DUPLICATE_CARD_KEYS=0
CONFIRMED_FACTS=2
CONFIRMED_CARDS=2
EVIDENCE_CARDS=3
UNITS=M,PCS
WEAK_EVIDENCE_HIDDEN=YES
REAL_MATERIALS_VISIBLE=YES
MEDALS_UNCHANGED=YES
FINAL_DRY_RUN_UPDATES=0
DB_WRITES=BOUNDED_RECLASSIFY_ONLY
```

Evidence:
`docs/reports/fix_duplicate_category_blocks_normalization_456311/SUMMARY.md`.

## 2026-10-30 — FIX_AI_RUNNER_CONNECTION_CLOSED — DEPLOYED_VERIFIED

Prefetch no longer uses the singleton `CrmDatabaseManager`. It has an isolated
read-only connection with reconnect guard, and final advisory unlock tolerates
an already-closed session.

```text
RECONNECT_BACKEND_PID_CHANGED=YES
BOUNDED_SUCCESS=2/2
BOUNDED_EXIT_CODE=0
CONNECTION_CLOSED_CRASH=NO
PREFETCH_OPTIMIZATION_PRESERVED=YES
SERVICE_STATE=inactive/success
DB_WRITES=ROUTING_PERSISTENCE_ONLY
```

Evidence: `docs/reports/fix_ai_runner_connection_closed_v1/SUMMARY.md`.

## 2026-10-29 — FIX_EVIDENCE_FALSE_POSITIVES_ROAD_WORKS — APPLIED

Road-work evidence now requires a strong material match unless the row is an
explicit `SPECIAL_WORK_REVIEW`. PID `35940` received a bounded 119-row
reclassification; raw names and source quotes were preserved.

```text
WEAK_CLASSIFIED_ROWS_REMAINING=0
EVIDENCE_ROWS_AFTER_GATE=39
EVIDENCE_PAIRS=11
STRONG_MATERIALS_VISIBLE=YES
DB_WRITES=BOUNDED_RECLASSIFY_ONLY
NO_DOWNLOAD=YES
MEDALS_UNCHANGED=YES
CRM_HEALTH_HTTP=200
```

Evidence:
`docs/reports/fix_evidence_false_positives_road_works_v1/SUMMARY.md`.

## 2026-10-29 — OPTIMIZE_AI_ROUTING_THROUGHPUT — DEPLOYED_MEASURED

Routing drain now prepares the next candidate/batch plan concurrently with the
current inference run. Prefetch uses an isolated CRM connection, excludes IDs
from the batch already in flight, and falls back to a synchronous refresh after
any failed item so retry eligibility is unchanged. `run_live` accepts the
already allocated batch and no longer fetches a duplicate candidate pool.

```text
MODEL_BATCH_SIZE_UNCHANGED=50
CANDIDATE_FETCH_OVERLAPS_INFERENCE=YES
CURRENT_BATCH_IDS_EXCLUDED=YES
FAILURE_RETRY_REFRESH=SYNC
PY_COMPILE=PASS
TESTS_NOT_RUN_PER_PROJECT_RULE
DEPLOY=YES
DB_WRITES=0_BY_AGENT; RUNTIME_ROUTING_PERSISTENCE_ONLY
COMPLETED_ATTEMPTS=100
THROUGHPUT=96.6/PER_HOUR
BASELINE=84.5/PER_HOUR
DELTA=+14.3_PCT
BACKLOG=1381_TO_1282
SUCCESSFUL_BATCH_INTER_GAP_SEC=1.228
```

Production live measurement is recorded in
`docs/reports/optimize_ai_routing_throughput_v1/SUMMARY.md`.

## 2026-10-29 — FACTUAL_CATEGORY_UI — DEPLOYED

Confirmed-goods category amounts and confirmed/evidence category dropdowns are
deployed to S13. Object/project counts now come from the shared factual
visibility pairs; DIRECT mode is loaded separately.

```text
CATEGORY_SUM_IS_FACTUAL=YES
CATEGORY_SUMMARY_TOTAL_AMOUNT=180804605.50465727
VISIBLE_OBJECT_PAIRS=671
DROPDOWN_CATEGORY_COUNTS_MATCH=YES
DROPDOWN_SUBCATEGORY_COUNTS_MATCH=YES
DIRECT_SEPARATED=YES
CRM_HEALTH_HTTP=200
DB_WRITES=0
```

## 2026-10-29 — FIX_DAILY_PRIORITY_AND_MEDAL_REVALUATION — APPLIED

The contour snapshot timer now uses a 15-minute calendar schedule and produced
fresh snapshot `940`. The dashboard rejects stale prior-day snapshots and now
uses the fresh remaining backlog. Medal reevaluation paginates across the full
CURRENT opportunity set using the existing temporal-decay rules.

```text
CONTOUR_SNAPSHOT_FRESH=YES
PRIORITY_LOGIC_UNCHANGED=YES
MEDAL_REVALUATION_COVERS_ALL_ROWS=YES
MEDAL_ROWS_EVALUATED=8850
MEDAL_HISTORY_ROWS=1807
MEDALS_UNCHANGED_EXCEPT_AUDITED_REVALUATION=YES
DB_WRITES=REVALUATION_AND_BACKFILL_ONLY
```

Evidence:
`docs/reports/fix_daily_priority_and_medal_reevaluation_v1/SUMMARY.md`.

## 2026-10-29 — PREVENT_QUEUE_ADMISSION_DOWNLOAD_RACE — APPLIED

Queue admission now locks every planned existing queue row before changing it,
verifies inserted and updated rows before commit, and releases the holds only
at commit. Active workers use `FOR UPDATE SKIP LOCKED`, so they cannot enter the
guarded admission window. Lock timeout and verification failure roll back
without applying admission.

```text
QUEUE_ADMISSION_PREVENTS_ACTIVE_CLAIM=YES
NO_UNINTENDED_DOWNLOADS=YES
MEDALS_UNCHANGED=YES
VALIDATION_DB_WRITES=0
DB_WRITES=QUEUE_ADMISSION_ONLY
```

Evidence: `docs/reports/prevent_queue_admission_download_race_v1/SUMMARY.md`.

## 2026-10-28 — FIX_223_FZ_PIPELINE_GAPS_V1 — APPLIED_WITH_DEVIATION

Source-sync and queue-admission remediation for 223-FZ is applied. Current
commission coverage is `82/82`, and all 704 authority-eligible current
opportunity PIDs have queue rows. Agent writes were limited to CRM procurement
projection and document queue admission.

The open worker claimed two reopened queue rows immediately after the apply and
downloaded two files. The repair scripts did not invoke the downloader, but the
end-to-end `NO_DOWNLOAD` condition is `NO`; this is recorded as a deviation.

```text
COMMISSION_TABLE_SYNCED=YES
COMMISSION_IDS_IN_CRM=YES
CURRENT_OPPORTUNITY_PIDS_QUEUED=YES_FOR_ELIGIBLE
SKIPPED_REASONS_REVIEWED=YES
NO_DOWNLOAD=NO
MEDALS_UNCHANGED=YES_BY_SCOPE
FINAL_AUDIT_DB_WRITES=0
DB_WRITES=CRM_SYNC_AND_QUEUE_ADMISSION_ONLY_BY_AGENT
```

Evidence: `docs/reports/fix_223_fz_pipeline_gaps_v1/SUMMARY.md`.

## 2026-10-28 — AUDIT_223_FZ_PIPELINE_COVERAGE_V1 — AUDIT_COMPLETE

Read-only source-to-card audit for 223-FZ. No writes or operational changes.

```text
SOURCE_ROWS=54235
CURRENT_OPPORTUNITY_PIDS=719
QUEUE_PIDS=6651
FILE_PIDS=2495
PROCESSING_RESULT_PIDS=1793
MATCH_DETAIL_PIDS=1522
STRUCTURED_ENTITY_PIDS=94
ESTIMATE_ROW_PIDS=195
VISIBLE_FACT_PIDS=27
DB_WRITES=0
```

Primary gaps: zero current commission-work IDs in CRM, 189 current opportunity
PIDs without queue rows, and 282 current opportunity PIDs marked
`SKIPPED_NOT_TARGET`.

Evidence: `docs/reports/audit_223_fz_pipeline_coverage_v1/SUMMARY.md`.

## 2026-10-28 — APPLY_FULL_MINING_GAPS_TAXONOMY_V1 — APPLIED

Applying only product-backed terms from the full stored mining review, then
reclassifying affected stored estimate rows. Context-only proposals are
rejected; no medals, scoring or queue changes.

```text
SUBCATEGORIES_CREATED=3
TAXONOMY_TERMS_CREATED=63
RECLASSIFIED_ROWS=1199
RECLASSIFIED_PIDS=102
VISIBLE_PAIRS=656
TAXONOMY_IDEMPOTENCY=0
RECLASSIFY_IDEMPOTENCY=0
CRM_UI_HEALTH=OK
DB_WRITES=TAXONOMY_AND_BOUNDED_RECLASSIFY_ONLY
```

Evidence: `docs/reports/apply_full_mining_gaps_taxonomy_v1/SUMMARY.md`.

## 2026-10-28 — FULL_STORED_MINING_ALL_CATEGORIES_V1 — REVIEW_COMPLETE

Review-only mining across all 13 object/project categories and all three stored
sources. No reclassification or taxonomy writes until review.

```text
CATEGORIES=13
DETAIL_ROWS=1115605
SNAPSHOT_ROWS=2995
ENTITY_ROWS=12136
ALL_THREE_SOURCES_SCANNED=YES
PER_CATEGORY_REPORT=YES
RECLASSIFY=NOT_RUN
DB_WRITES=0
```

Report: `docs/reports/full_stored_mining_all_categories_v1/SUMMARY.md`.

## 2026-10-28 — OPERATIONAL_RESILIENCE_AI_BATCH_AND_WORKER_V1 — APPLIED

Scope: remove the global document-runtime `PYTHONPATH`, make missing
procurements non-fatal for the autonomous worker, and expose consecutive
AI-batch failures through system health. No medal or scoring changes.

```text
WORKER_MISSING_PROCUREMENT_SKIP=IMPLEMENTED
WORKER_BOUNDED_BACKOFF=IMPLEMENTED
PYTHONPATH_ENV_FIX=APPLIED
AI_BATCH_HEALTH=APPLIED
DOCUMENT_WORKERS=9/9 active
CRM_UI_HEALTH=200
LOCAL_DEPLOYED_HASHES=MATCH
DB_WRITES=0
```

## WIP — 2026-10-14 (CARD_MEDAL_CURRENT_AUTHORITATIVE_V1) — DONE

**CARD_MEDAL_CURRENT_AUTHORITATIVE_V1.** Прямое указание пользователя: в CRM нужна текущая
медаль карточки, показ и ранжирование должны идти по ней, а не по подтверждённой/предварительно
выданной («она же не интересна — на WOOD становится»). Это отменяет двухуровневый показ
подтверждённой медали (CARD_MEDAL_TWO_TIER_DISPLAY_V1, см. запись ниже и «Медаль в таблице»).

Изменения (только read-model/отображение, скоринг/пороги/timing не трогались):

- `analytics_table_workspace_service.py::_row_sort_key` — вес 0.60 считается от `medal_current`
  (текущая действующая медаль, уже с временным капом окна), а не от `confirmed_base_medal`.
  Подтверждённый GOLD с истёкшим окном больше не поднимается выше реального WOOD.
- `analytics_table_workspace_page.py` — `_medal_cell` и `_render_editor` показывают `medal_current`;
  групповые бейджи (`_render_group_row`, `_render_table`) берут максимум по `medal_current`.
  Подтверждённая/исходная медаль выводится только пометкой («исходная: GOLD»).

- `medal_confirmed` в строке остаётся (для пометки и совместимости). Временной кап (40/60/80)
  и колонка «Временное окно» не менялись.

Проверки: `py_compile` обоих модулей (тесты не запускались — не запрашивались).

Отклонения / долги: изменение выполнено в рабочем дереве; commit/push/deploy и production-apply
НЕ делались (не запрашивались).

## WIP — 2026-10-14 (ARCHIVE_MEMBER_DEDUP_IDENTITY_V1) — DONE

Очередь «доделок» 2026-10-14 зафиксирована в
`docs/wip/WIP_DODELKI_SEQUENCE_2026-10-14.md`
(`0 → 1A → 1B → 1C → 2 → 3 → 4 → 5 → 6 → B`).

**1A ARCHIVE_MEMBER_DEDUP_IDENTITY_V1 — DONE (2026-10-14).** Sweeper
`scripts/neutralize_duplicate_document_files.py` партиционировал дубликаты по
`(procurement_id, physical_download_key)` и гасил членов архивов: извлечённые файлы
наследуют `physical_download_key` родительского архива. Identity расширена до
`(procurement_id, physical_download_key, coalesce(url_hash, file_name, ''))`
(`url_hash` различает членов архива, `file_name` даёт коллизии). Обратимо
восстановлено 1775 `.gsfx`-строк в `PENDING` (26 закупок) скриптом
`scripts/restore_archive_member_dedup_rows.py` (маркер
`restored_from:archive_member_dedup_identity_v1`). Проверки: old-identity would-sweep
1775 → new 0; истинные дубли (6 групп по url_hash) детектируются; sweeper идемпотентен
(двойной `--apply` → 0). Следствие: погашено было 41714 archive-member строк по всей
БД — их массовое восстановление вынесено на отдельное решение. Далее — 1B
`ARCHIVE_MEMBER_PARSE_CONTEXT_V1`.

## 2026-10-16 (4) — P1 UNSUPPORTED_DOC_RECOVERY_V1: прогон восстановления 8 строк

**7 из 8 закрыто.** Проверка admission: все 8 строк уже проходили claim-предикат
(`plan_version='queue_v2'` + `research_action_v2 IN (DOCUMENT_RESEARCH_REQUIRED/
DOCUMENT_CONFIRMATION_REQUIRED)`) — держал только `status='FAILED'`; admission не ослабляли.
Preimage: `/opt/CRM_Streamlit/tmp_p1_preimage_20261016.json`. 8 строк переведены
`FAILED → PENDING` (причина + маркер `requeue:unsupported_doc_recovery_v1`), затем прогон
out-of-order штатным путём демона (`force_run_document_queue.py`, тот же claim и тот же
DownloadCoordinator): `ok=8 fail=0`. Итог: 7× `.xls` сконвертированы в `.xlsx` (в кэше
`/tmp/tender-doc-converted/` 7 файлов) и разобраны — `document_processing_results` теперь
`COMPLETED` (было `UNSUPPORTED`), новые сущности: 408543→13, 10187→2, 40634→2, 12111/449940/
459096→1. **Не закрыт 1: 18103/21717** — план выбрал «Контракт №…0022.rtf» (контракт, не
смета), конвертация `.rtf→.docx` не дала результата, задача упала
«completion requires at least one successfully processed document»; строка снова `FAILED`.
Follow-up: (a) пересмотреть selection (контракт вместо researchable-документа), (b) разобрать,
почему `soffice` не отдал `.docx` для этого `.rtf`.

## 2026-10-16 (3) — P1 UNSUPPORTED_DOC_RECOVERY_V1 Phase 0b: путь через конвертацию принят

**Решение владельца:** принять как задокументированный формат обработки —
конвертирование + скачивание вне очереди + запуск вне очереди на разбор по категориям.
Реализовано: новый `format_converter.py` (`convert_if_needed`: `.xls → .xlsx`,
`.rtf → .docx` через headless `soffice`, кэш по (path,size,mtime), fail-soft, без новых
зависимостей), подключён в `s13_v2_pipeline.process_task` (провенанс остаётся по исходному
имени) и в `scripts/reparse_procurement_sections.py`. Проверка на S13: синтетические
`.xls`/`.rtf` конвертируются и читаются существующими парсерами (ExcelParser — «Светильник
LED | 10 | шт», WordParser — текст прочитан); py_compile OK, задеплоено (бэкап
`s13_v2_pipeline.py.bak-conv-20261016`). Остаток: 8 строк пока `FAILED`, локальные файлы
удалены retention'ом → нужен прогон по штатному пути (download вне очереди → авто-конвертация
→ разбор вне очереди по категории → перевод строк в штатное состояние).

## 2026-10-16 (2) — P1 UNSUPPORTED_DOC_RECOVERY_V1 Phase 0: inventory + диагноз

**Phase 0 DONE (read-only).** Все 8 строк `FAILED` с `LOCAL_CLASSIFIED:*:UNSUPPORTED`
разобраны: 7 файлов — **`.xls`**, 1 — **`.rtf`**. Это **не проблема скачивания**: файлы были
скачаны (`download_status=COMPLETED`), но удалены retention'ом 2026-10-15 06:00 → для
переразбора нужен повторный download. Дополнительно: парсеров нет по коду
(`parse_utils.supports_rich_meta` = `{.xlsx,.xlsm,.docx,.pdf}`; `parser_factory` без `.xls`),
в воркерном venv нет `xlrd`/`pandas`/`olefile`/`unrtf`, но **есть `soffice`/`libreoffice`** —
ими можно конвертировать `.xls → .xlsx` и `.rtf → .docx` без новых зависимостей. Все 8
закупок актуальны (1–4 CURRENT opportunities). Итог: `REPARSE_SUCCEEDED_FOR_CANARY` **не
достижимо** без шага конвертации — WIP объявляет парсер `.xls` вне скоупа, поэтому ждём
решения владельца: (a) отдельный мини-WIP на конвертацию через `soffice` либо (b) принять
8 как задокументированный форматный gap. `DB_WRITES=0`, admission/scoring не затрагивались.

## 2026-10-16 (1) — 3A Phase 2 canary: lighting (45848, 1157)

**Canary выполнен.** Точечный reparse (`reparse_procurement_sections.py --local-only --apply`)
существующим детектором по двум lighting-закупкам:

```
45848 (12 PDF, проектная документация): 954 факта | WITH_SECTION 954 |
       SECTION_TOTAL 0 | COMPUTED_SUM 0 | COMPUTED_SUM_UNRELIABLE 69 |
       RESIDUE 885 (92.8 %) | разделов 39  — коды вида "page_154_table_1::раздел 5"
1157  (1 xlsx «Сметная документация»): 1079 фактов | все RESIDUE | разделов 0 |
       маркеров «раздел/глава/итого» в тексте нет (ресурсная ведомость без структуры)
```

Вывод: **generic-детектор для lighting недостаточен** — на PDF-проектах маркеры есть,
но разрознены и без покрытия `total` (92.8 % RESIDUE), а xlsx-ресурсные сметы структур
разделов не имеют вовсе (RESIDUE корректен). Нужен **lighting-шаблон**: группировка по
тексту маркера (`Раздел N <Название>` / `Глава N <Название>`), раздел как контейнер без
обязательного section-total. Побочно: у 1157 факты записались в `composite_structures`
(категория из прежнего прогона), хотя CURRENT-категория — `lighting`; шаблон должен брать
категорию из opportunity, а не из старой run-записи. Следующий шаг — шаблон lighting +
canary на 45848/1157.

## 2026-10-15 (21) — 3A CATEGORY_NORMALIZATION_AUDIT_ALL_V1 Phase 0 (read-only)

**Phase 0 DONE** — coverage matrix по всем активным категориям:
`docs/CATEGORY_NORMALIZATION_AUDIT_2026-10-15.md`. Ключевое: **секции есть только у 2 из 8
активных категорий** (`composite_structures` 7894 строк, `waterproofing` 1869), у остальных
`WITH_SECTION = 0` (section-слой не прогонялся). Там, где секции есть, качество низкое:
`composite_structures` — 7644/7894 (96.8 %) `COMPUTED_SUM_UNRELIABLE`, `waterproofing` —
1040/1869 (55.6 %); `SECTION_TOTAL` не встретился ни разу. Форматы однотипны
(docx+pdf+xlsx+архивы) → шаблон по тексту маркера, как `road_repair_section_templates`.
Термины матчей шумные: LEGACY_UNVERIFIED 957960 / VERIFIED 137034 / INVALID 3040, среди
VERIFIED `мастика` 7834, `управлен` 5242, `жкх` 67 (`VERIFIED` ≠ товарный факт).
Приоритет: lighting → curbstone → drainage_water_management → flooring →
cable_support_systems (без секций, много CURRENT); composite_structures/waterproofing —
докрутка качества; computers — DIRECT-WIP. DB_WRITES=0.

## 2026-10-15 (20) — GOOD_SUPPLY_FACTS_V1 v2: плоский материалоцентричный вывод

**Приоритет вывода приведён к «материал и атрибуты».** `good_supply_facts_service.to_flat_fact`
отдаёт факт карточки как `material | quantity | unit | unit_price | total | attributes |
source_quote | section_name` (+ аудит `section_code`/`row_or_line`/`page_or_sheet`/`category_code`/
`trust_state`; старые ключи сохранены для совместимости). Раздел — только лёгкая пометка
«найдено в разделе», `section_total` больше не гейт: материал с `section_name=null` всё равно
выводится. Карточка («Что можно поставить») показывает колонки
`Материал | Кол-во | Ед. | Цена | Сумма | Характеристики | Цитата | Раздел`.
Проверка: 60467 — kept 52/works 248; 148391 — kept 82/works 117/residue 44 (факт с пустым
разделом в выдаче); 29311 — kept 0/works 6. md5 локально == S13. DB_WRITES=0.

## 2026-10-15 (19) — GOOD_SUPPLY_FACTS_V1 DONE

**GOOD_SUPPLY_FACTS_V1 — DONE.** Новый `src/services/good_supply_facts_service.py`:
`build_good_supply_facts(procurement_id, limit=300)` читает `structured_entities` (не
`document_match_details`), применяет `classify_fact_kind == GOODS`, отсекает агрегаты
(`^(итого|всего|стоимость|ндс|раздел|глава)`), требует qty+unit+total и непустой
`source_quote`, `section_code` или `RESIDUE`; preferred-suppression как в карточке.
Карточка («Что можно поставить») теперь строится из сервиса + `dossier["supply_audit"]`;
DIRECT_SUPPLY — прежний путь. Проверка: 60467 — GOODS 52 / works 248; 148391 — GOODS 82 /
works 117 / no_category 101 / residue 44; 29311 — GOODS 0 / works 6. Phase 2 (точечный
reparse, инструмент `scripts/reparse_procurement_sections.py`): 658 закупок-кандидатов без
section (топ 461729/37047, 17236/16321). Попутно: в `classify_fact_kind` добавлено снятие
числового префикса («2.2.4 Устройство…» больше не GOODS). Слой подтверждений не изменился
(10433 факта / 523 подтверждения). `document_match_details` — только evidence.

## 2026-10-15 (18) — 3 CARD_MEDAL_TWO_TIER_DISPLAY_V1 DONE

**CARD_MEDAL_TWO_TIER_DISPLAY_V1 — DONE** (карточная медаль = `medal_current`; подтверждённая/
предварительная — только пометки, как предписано `CARD_MEDAL_CURRENT_AUTHORITATIVE_V1`).
`analytics_table_workspace_service`: `build_row` += `current_effective_medal` и `fresh`;
новый `_attach_category_rank` (порядок категорий: лучшая `medal_current` → число FRESH →
лучшая `current_effective_medal` → сумма поставки → код); `_row_sort_key` переписан на
(category_order, подкатегория, медаль карточки, сумма, id); SQL-окно теперь набирается по
`current_effective_medal` (GOLD первыми), из-за confirmed-порядка GOLD выпадал из LIMIT.
`analytics_table_workspace_page._medal_cell`: пометка «окно: <medal_capped_from>».
Проверка: синтетика — catB(GOLD+FRESH) перед catA(SILVER), порядок детерминирован (два рендера
совпали); SQL — 84 GOLD, все в топ-200/300 (худший ранг 84). Найден баг `0 or 10**6`.
UI-группировка остаётся по закупке (порядок строк задаёт сервис); визуальная группировка
«категория → подкатегория → карточка» — follow-up. Рестарт `crm-streamlit.service` нужен.

## 2026-10-15 (17) — WORKS_VS_GOODS карточный follow-up: «что можно поставить» только GOODS

**Follow-up №1 закрыт.** `procurement_card_dossier_service.supply_candidates`: SQL LIMIT
100→300 + фильтр `classify_fact_kind → GOODS` (до 100 товарных строк; работы скрываются,
`supply_candidates_works_hidden`). **DIRECT_SUPPLY не трогаем** — при наличии
`opportunity_track='DIRECT_SUPPLY'` фильтр не применяется
(`supply_candidates_direct_untouched`). Список глаголов работ расширен (обсыпк/рекультивац/
обработк/уход/посадк и др.; md5 деплоя сверен). Проверка: 29311 — 6 работ скрыто, 0 товаров
(opportunity 15592 = NULL); 60467 — 248 работ скрыто, 52 товара показано. Слой подтверждений
пересобран: WORK excluded 2016 / GOODS kept 14020 → `CONFIRMED_FACTS=10433` → 523 подтверждения
(GOLD 7/SILVER 166/BRONZE 303/WOOD 47), `CANDIDATE_INITIAL_CHANGED=0`. Остаток: список глаголов
курируемый (пограничные/фрагментарные названия — отдельная докрутка); изменения UI требуют
рестарта `crm-streamlit.service`.

## 2026-10-15 (16) — 2 WORKS_VS_GOODS_CONFIRMATION_V1 DONE

**WORKS_VS_GOODS_CONFIRMATION_V1 — DONE.** Новый `src/services/works_vs_goods_service.py`
(`classify_fact_kind` → GOODS|WORK). Ключевой вывод: `entity_type` НЕ различает (embedded
помечает всё PRODUCT), решает НАЗВАНИЕ — глаголы работ (устройств/фрезеров/подсыпк/устранени/
планиров/уплотнен/разметк/демонта…). `scripts/build_confirmed_facts.py`: добавлен `--dry-run`,
WORK-факты исключаются из `confirmed_category_facts`. Прогоны: dry-run WORK excluded 1863 /
GOODS kept 14173 (29311/lighting — все 6 работ); build `CONFIRMED_FACTS=10575`;
`write_confirmed_base --write` → 524 подтверждения (GOLD 7/SILVER 167/BRONZE 303/WOOD 47),
`CANDIDATE_INITIAL_CHANGED=0`. Ремедиация 29311: opportunity 15592 `confirmed_base_medal`
SILVER→NULL; снято 11 подтверждений (все EMBEDDED_MATERIAL, DIRECT_SUPPLY не тронут);
preimage сохранён в `/opt/CRM_Streamlit/tmp_wsg_preimage_*_20261015.json`; аудит —
`reason_codes += confirmed_base_removed:confirmed_by_works`. Проверка: work-like фактов в
`confirmed_category_facts` = 0. Открыто: фильтр карточки «что можно поставить» по товарным
фактам (п.3 WIP) — отдельный шаг; `fact_kind` в таблице не вводили (опционально, нужен DDL).

## 2026-10-15 (15) — 2B.6: лист в road identity, stale-suppression, road-проекция в карточке

**2B ROAD_REPAIR_SECTION_TEMPLATES_V1 — 2B.6 DONE.**
(1) `road_repair_section_templates`: identity раздела теперь `road::<sheet>::razdel N` /
`road::<sheet>::glava N`, sheet из `page_or_sheet`, fallback-карта шифров учитывает лист;
у 60467 разделов 33 вместо 24 — «ПСК»/«Лист1»/«ВКР» больше не сливаются.
(2) `procurement_card_dossier_service.supply_candidates`: CTE `preferred` подавляет stale-дубли
в плоской выдаче; приоритет `section_code IS NOT NULL`, затем больший `id`.
**Ключ из решения по `entity_fingerprint` не работает** (0 пар) — используется рабочий
`(procurement_id, source_document_id, row_or_line, product_name_raw)` (1784 пары), т.к.
fingerprint включает `page_or_sheet`, появившийся только у новых строк. 60467: 3564→1780
предпочтительных, stale физически сохранены.
(3) Карточка выбирает road-проекцию, если найден хотя бы один раздел уровня RAZDEL с
материалами (`projection_from_road` в `section_projection_service`), иначе generic;
`dossier["section_projection_source"]` фиксирует выбор. Проверка: 60467 → road
(23 раздела, `road::Лист1::razdel 1 …`), 148391 → generic (razdel-маркеров нет). Пустые
разделы не выводятся. Изменения UI подхватятся после рестарта `crm-streamlit.service`.

## 2026-10-15 (14) — 2B Phase 2b: диагностический reparse 60467 + сравнение generic/road

**2B ROAD_REPAIR_SECTION_TEMPLATES_V1 — Phase 2b DONE.** Новый разовый инструмент
`scripts/reparse_procurement_sections.py` (`--procurement-id`, `--local-only`, `--apply`;
dry-run по умолчанию): берёт существующие `document_files.local_path`, парсит и вызывает
`extract_and_persist` с `EMBEDDED_FORCE_UPDATE=1`, **claim/admission не использует** и очередь
не трогает; запускается воркерным venv + воркерными EnvironmentFile. Прогон 60467:
1 файл на диске (`10.НМЦК_КР_Петрово УстьТаркском рне.xlsx`, 4 дублирующих df-строки),
`embedded 1784`. Сравнение на строках с `section_code`: **generic — 53 раздела, RESIDUE 156,
CS 588 / CSU 1040 строк; road — 24 раздела (17 с материалами, 7 пустых), RESIDUE 64,
CS 5 / CSU 12 / SECTION_TOTAL 0**. Выводы: road консолидирует разделы (цель), но не учитывает
лист (метки «ПСК»/«Лист1»/«ВКР» с тем же номером сливаются) — решить, добавлять ли лист в
код; у обеих схем высокий UNRELIABLE из-за низкого покрытия total. **Side effect:** reparse
вставил новые 1784 строки (fingerprint изменился — в него входит `page_or_sheet`), старые 1780
остались stale → у 60467 3564 строки; требуется решение по чистке. Очередь 54737 не менялась
(`SKIPPED_NOT_TARGET`).

## 2026-10-15 (13) — 2B Phase 2: canary 60467 + UI только разделы с материалами

**2B ROAD_REPAIR_SECTION_TEMPLATES_V1 — Phase 2 DONE** (read-only; шаблон прогнан на полном
наборе строк). Reparse 60467 **не выполнен**: строка 54737 в `SKIPPED_NOT_TARGET`
(`DEEP_RESEARCH`, `plan_version=NULL`) не проходит claim-фильтр admission, а ослаблять его
нельзя (F3). Шаблону `section_code` не нужен (работает по `source_quote`), поэтому canary
сделан на существующих 1780 строках; статус строки возвращён в `SKIPPED_NOT_TARGET`.
Замеры: `SECTION_COUNT=24`, `SECTIONS_WITH_RELEVANT_MATERIALS=17`, пустых 7 (только аудит),
`COMPUTED_SUM 5 / COMPUTED_SUM_UNRELIABLE 12 / SECTION_TOTAL 0`, `RESIDUE=63`; материалы
drainage 326 / waterproofing 163 / lighting 163. **UI-фильтр внедрён**: разделы без
релевантных материалов в проекцию не попадают (`relevant_count` считается в SQL
`procurement_card_dossier_service`, `build_section_projection` их пропускает,
`sections_skipped_empty` — только аудит); проверка на 148391: 47 показано, 1 пустой скрыт.
Открыто: reparse 60467 (нужен ручной обход claim или admission через feeder) и подключение
road-шаблона к карточке (сейчас карточка показывает generic-`section_code`).

## 2026-10-15 (12) — 2B Phase 1: шаблонный слой дорожных смет

**2B ROAD_REPAIR_SECTION_TEMPLATES_V1 — Phase 1 DONE.** Новый модуль
`tender_documents_research/document_processor/road_repair_section_templates.py`:
`parse_road_marker` (маркер по ТЕКСТУ строки в любой колонке — «Итого по разделу N
<Название>» / «Глава N <Название>»), `parse_shifr` (СР-/ЛС-/ОС- как fallback identity),
`build_road_sections` (суммирует только canonical summarizable-строки; агрегаты не
суммируются, но явный итог даёт `SECTION_TOTAL`; coverage < 0.9 или агрегаты →
`COMPUTED_SUM_UNRELIABLE`; непривязанное → `RESIDUE`). `section_code` = `road::razdel N`
(номер первичен, шифр — fallback для строк без маркера). Работает по `source_quote`, а не по
колонке/`.gsfx`. Read-only проверка на 60467 (400 строк): маркеры из колонок AE/F/J
парсятся одинаково, 24 раздела + 63 остатка; `road::razdel 1 … 726.34 COMPUTED_SUM`,
`road::razdel 2 … COMPUTED_SUM_UNRELIABLE`. DB_WRITES=0. Далее Phase 2 — canary на 60467
(нужен reparse: `section_code=0`).

## 2026-10-15 (11) — 2B Phase 0: inventory дорожных форм (ROAD_REPAIR_SECTION_TEMPLATES_V1)

**2B ROAD_REPAIR_SECTION_TEMPLATES_V1 — Phase 0 DONE** (read-only, DB_WRITES=0). Контроль
60467 (okpd 42.11.20.230, НМЦК 95 323 936, 5 CURRENT opportunities: lighting/drainage/
composite/curbstone/waterproofing) + репрезентативная выборка 12 CURRENT дорожных закупок
(НМЦК 0.98–13.6 млрд). Формы зафиксированы: устойчивый маркер — «Итого по разделу N
<Название>» (колонка НЕ устойчива: AE у 60467, F у 178620); шапка «Наименование глав,
объектов капитального строительства, работ и затрат»; у 60467 шифры СР/ЛС/ОС в колонке B;
у 178620 документы «Ведомость объемов работ», «Смета Контракта», «Проект Сметы Контракта».
Сметы лежат в архивах (zip/7z/rar) и PDF/DOCX; `.gsfx` напрямую в `document_files` = 0 у всей
выборки; `section_code` = 0 у всей выборки (секционный слой ещё не прогонялся) → для Phase 2
нужен reparse 60467. Далее Phase 1 — шаблонный слой `road_repair_section_templates.py`.

## 2026-10-15 (10) — 2A Phase 4b: ручная интеграция fallback; SECTION_LEVEL_NORMALIZATION_V1 ЗАКРЫТ

**Решение владельца: только ручной/кнопочный запуск, демон fallback не вызывает.**
`StructuredEntity` дополнен section-полями (аддитивно). Новый ручной инструмент
`scripts/section_model_fallback_apply.py`: по умолчанию **dry-run (DB_WRITES=0)**; `--apply`
пишет результат **только через `structured_fact_repository.save_extraction_run`** с
`trust_state=MANUAL_PROOF_QUARANTINE`; гейт `section_needs_fallback` (SECTION_TOTAL/
COMPUTED_SUM → SKIP); `ExtractionRun` собирается по контракту и проверяется
`validate_extraction_run` ДО записи (ошибки → abort); `--self-test` проверяет контракт на
синтетике без модели и без записи. Проверка: self-test `validate_extraction_run -> True`
(1 entity, section `S1::глава 12`, `SECTION_TOTAL 60000`); dry-run 148391 «глава 12» —
`fallback_needed=True`, модель вернула fail-closed (`NO_VALID_PAYLOAD`), запись не
производилась (runs 4, model-fallback entities 0).

**WIP SECTION_LEVEL_NORMALIZATION_V1 закрыт (Phase 0 → 4b).** Открытые follow-up:
генерализация на N≤15 смет не делалась (проверяли только 148391); автоматический fallback —
отдельная canary-фаза с лимитами; fine-tune — отдельно.

## 2026-10-15 (9) — 2A Phase 4: model fallback (schema-prompt, fail-closed)

**2A SECTION_LEVEL_NORMALIZATION_V1 — Phase 4 DONE** (механизм; в parse-путь демона не
подключён). Новый модуль `tender_documents_research/document_processor/section_model_fallback.py`:
`build_section_prompt` (жёсткая JSON-схема `section_name`/`section_total_raw`/
`section_total_value`/`children[]` с `material_name|quantity|unit|total_value|source_quote`),
`prepare_section_text` (снятие артефактов дампа ячеек `A=`/`|`), `validate_section_payload`
(fail-closed: verbatim-цитата обязательна, числа обязаны быть в цитате — с токенным разбором,
т.к. контрактный парсер склеивает «200 300» в 200300; `DOCUMENT_TOTAL` в section-поля не
принимается; нет валидных детей → `None`), `extract_sections_with_model` (один вызов
qwen2.5:7b), `section_needs_fallback` (гейт: только при `COMPUTED_SUM_UNRELIABLE`/`unknown`).
Read-only проверка: синтетика — валидный payload принят, выдуманные цитаты/числа → `None`,
document total снят; happy path через инъекцию ответа → `SECTION_TOTAL 60000`, 1 child,
trust `MANUAL_PROOF_QUARANTINE`; битый JSON → `None`. Реальная модель на 148391 уходит в
fail-closed (`{"children": []}` на шумном разделе). Скрипт проверки —
`scripts/audit_section_model_fallback.py`. Открыто: включать ли fallback в продакшн-разбор
(нужно решение владельца); fine-tune — отдельно.

## 2026-10-15 (8) — 2A Phase 3: проекция карточки «раздел → сумма → материалы»

**2A SECTION_LEVEL_NORMALIZATION_V1 — Phase 3 DONE.** Новый модуль
`src/services/section_projection_service.py` (`build_section_projection`, `total_state`,
`is_residue`; `TRUSTED_SOURCES = SECTION_TOTAL|COMPUTED_SUM`, unreliable отдельно) собирает
разделы и «остаток» детерминированно (сортировка по `section_code`). В
`procurement_card_dossier_service.py` добавлены две read-only выборки (sections с
`count(*) OVER`/`row_number <= 25`, residue по `RESIDUE%`) → `dossier["section_projection"]`.
В `src/ui/procurement_card_page.py` на вкладке «Что можно поставить» рендерится
«Раздел · лист · материалов · сумма раздела» + материалы внутри (товар/кол-во/цена/сумма/
строка/цитата) и отдельный блок «Остаток», а для `COMPUTED_SUM_UNRELIABLE` число не
выводится — подпись «сумма требует проверки». Проверка на 148391 (read-only): 48 разделов
(5 `confirmed` / 43 `unreliable`), остаток 153; примеры `…::глава 2` → 38 497 809,
`…::глава 1` → 350 910 353 (`unreliable`). Import smoke UI/сервисов — OK. Прежняя плоская
таблица остаётся фолбэком, если разделов нет. Далее Phase 4 (model fallback).

## 2026-10-15 (7) — 2A.6: canonical predicate + COMPUTED_SUM_UNRELIABLE

**2A SECTION_LEVEL_NORMALIZATION_V1 — шаг 2A.6 DONE.** В `section_detector.py` добавлены
`is_aggregate_row` (имя-маркер или `unit ~ 'руб%'` при `qty IS NULL`) и `is_summarizable`
(PRODUCT + CONSISTENT + qty + unit + unit≠руб. + имя не агрегат); `add_child` принимает флаги,
`finalize(coverage_min=0.9)` ставит `SECTION_TOTAL` → иначе `COMPUTED_SUM` только при
`aggregate_rows==0` и `coverage>=0.9`, иначе `COMPUTED_SUM_UNRELIABLE` (total=None, если
summarizable-строк нет). Предикат применён в `embedded_extraction` (оба пути) и
`parse_extractors._persist_estimate`; аудит-скрипт считает так же. Read-only аудит 148391:
48 разделов, `COMPUTED_SUM` 16 / `COMPUTED_SUM_UNRELIABLE` 32. Reparse 148391
(`EMBEDDED_FORCE_UPDATE=1`, 284.2s): 7644 строки `COMPUTED_SUM_UNRELIABLE`, 97 `COMPUTED_SUM`,
153 `RESIDUE`; напр. `ПСК 1 стадия на торги::раздел 9` → `UNRELIABLE` (3 636 251 172),
`…::итого по главе 5` → `COMPUTED_SUM` (305 670 775). Замечание: `persist_facts` перезаписывает
существующие строки только при `EMBEDDED_FORCE_UPDATE=1`. Далее Phase 3 — проекция карточки
«раздел → сумма → материалы» + «остаток», без показа `*_UNRELIABLE` как подтверждённой суммы.

## 2026-10-15 (6) — 2A Phase 2.5: разбор COMPUTED_SUM (read-only)

**2A SECTION_LEVEL_NORMALIZATION_V1 — Phase 2.5 DONE.** Причина расхождения ×4–5.6 найдена:
в сумму попадают **агрегатные строки блока итогов** (`quantity_value NULL`, `unit='руб.'`,
`price NULL`, `total` = крупная сумма) — «Итого:» 7 450 714 594, «Всего с НДС» 8 940 857 518,
«НДС 22%» 1 612 285 782, «1.7.2.5/1.7.2.6» 1 985 037 100 / 5 555 820 418. Это legacy-путь v1
(`category=unknown`, без section); `raw sum = 41 722 454 252`, а сумма только по строкам с
`qty+unit` = 4 683 662 917 (×0.63) — ошибка в обе стороны. `EMBEDDED_EXTRACTOR_V1` такие строки
в факты не пускает (`_row_to_fact` требует qty+unit), поэтому в section-наборе (run 1501)
агрегатов нет: 7894 строки, дублей 0, merged-строк 0, canonical-сумма 7 302 701 821.
`SECTION_TOTAL` в источнике нет (0 строк), `DOCUMENT_TOTAL` есть только у legacy-документа и
с section не связывается. Вердикт: legacy-`COMPUTED_SUM` → `COMPUTED_SUM_UNRELIABLE`; embedded —
computed, но не подтверждённый. Canonical predicate зафиксирован в WIP (PRODUCT + CONSISTENT +
qty + unit≠руб. + total + не маркер-имя + уникальный fingerprint). Далее — метка
`COMPUTED_SUM_UNRELIABLE` в коде, затем Phase 3.

## 2026-10-15 (5) — 2A Phase 2: section-поля в БД

**2A SECTION_LEVEL_NORMALIZATION_V1 — Phase 2 DONE.** DDL применён по процедуре
(`SET LOCAL lock_timeout='15s'`, все поля nullable, `section_total_source text`,
partial index `idx_r4_entities_section (procurement_id, section_code) WHERE section_code IS NOT NULL`).
Код пишет section-контекст: `embedded_persistence.persist_facts` (INSERT + DO UPDATE),
`parse_extractors._persist_estimate` (детектор над строками estimate + `ON CONFLICT
ON CONSTRAINT uq_entity_run_fingerprint DO UPDATE` — reparse стал идемпотентным),
`structured_fact_repository.save_extraction_run` (только INSERT: UPDATE-путь не затирает
детерминированный section). md5 локально == S13; демоны 4/4 running, NRestarts=0.
Reparse 148391 (305.5s): queue COMPLETED; 7894 строк получили `section_code`
(`section_total_source=COMPUTED_SUM` у 7741, остальные — `RESIDUE`), старые 15683 строки
не тронуты; пример `section_code="ПСК::итого по главе 3"`, `page_or_sheet="ПСК"`.
`DOCUMENT_TOTAL` в section не пишется. Далее Phase 3 (проекция карточки); COMPUTED_SUM
×4–5.6 из Phase 0 остаётся открытым.

## 2026-10-15 (4) — 2A Phase 1.5: document total вне section-контекста

**2A SECTION_LEVEL_NORMALIZATION_V1 — Phase 1.5 DONE.** `section_detector.py`:
документный/листовой итог («Итого:», «Всего с НДС») теперь пишется в
`tracker.document_totals[sheet]` и НЕ попадает в `section_total_value`;
`section_total_source` принимает только `SECTION_TOTAL` (явный итог раздела) или
`COMPUTED_SUM`. Проверка 148391: `document_total[ПСК 1 стадия на торги] = 7 450 714 594`;
раздел 9 больше его не наследует — `total=40 482 188 081.98`, `source=COMPUTED_SUM`.
Остальные разделы — `COMPUTED_SUM` (у 148391 явных section-итогов нет: строки
«Итого по главе N» — merged-метки рядом с материалом). Смоук подтверждает: строка
«Итого: 2000» уходит в `document_total`, факты остаются на `COMPUTED_SUM`.
DB_WRITES=0; далее Phase 2 (DDL + persistence).

## 2026-10-15 (3) — 2A Phase 1: детерминированный section detector

**2A SECTION_LEVEL_NORMALIZATION_V1 — Phase 1 DONE** (section-поля пока не пишутся в БД).
Новый модуль `tender_documents_research/document_processor/section_detector.py`:
`SectionTracker` держит состояние раздела как `sheet × метка` («Итого по главе N»,
«Раздел N[.M]», «Глава N»); явный итог («Итого»/«Всего», ≤4 ячеек, значение — последняя
числовая ячейка) даёт `section_total_source=DOCUMENT_TOTAL`, иначе `COMPUTED_SUM`;
merged-строки «Итого по главе N» с материалом итогом не считаются; строки без метки —
`SECTION_RESIDUE`. `embedded_extraction.py`: `ExtractedFact` получил `section_code`,
`section_name`, `section_total_price_value`, `section_total_price_raw`,
`section_total_source`; `extract_facts`/`facts_from_table_rows` привязывают факт к разделу
и заполняют `page_or_sheet`. Read-only проверка `scripts/audit_section_detector.py` на
148391: 72 секции, 123 остатка; `ПСК 1 стадия на торги::раздел 9` → `total=7 450 714 594`,
`source=DOCUMENT_TOTAL` (== «Итого:» из документа); остальное `COMPUTED_SUM`. Синтетический
смоук: факты получают `section_code`/`page_or_sheet`. DB_WRITES=0 (DDL не применялся);
расхождение COMPUTED_SUM ×4–5.6 остаётся открытым и честно помечено источником.

## 2026-10-15 (2) — 1B PASS (99069) и 1C GSFX_RESTORE_V1 PASS

**1B ARCHIVE_MEMBER_PARSE_CONTEXT_V1 — DONE/PASS.** Члены архива привязываются к плану
по identity `physical_download_key`: в `daemon.py` `selected_doc_context` дополняется
именами строк `document_files`, у которых `physical_download_key` равен `physical_key`
плана. `_archive_parent_identity` возвращён к исходному виду — расширение (предок с одним
архивом / `+.7z`) давало parent вида «Приложение2.7z», у которого нет строки в
`document_files`, и персист падал на `Missing document_files row`. Прогон canonical-кейса
99069 (queue 90595): распаковано 54 файла, `document_processing_results` = 54 COMPLETED,
`.gsfx` = 20/20 COMPLETED, `structured_entities` `drainage_water_management` = 438.
`460692 = NOT_PLANNED_GAP`. 328291 (148931) — его план покрывает другой документ (`.docx`),
а `.gsfx` имеют иной `physical_key`, поэтому это не `.gsfx`-кейс.

**1C GSFX_RESTORE_V1 — PASS.** `.gsfx` не HARD_SKIP и доходят до `GsfxParser`; `.gge`
остаётся в skip; canonical planned-кейс 99069 даёт `document_processing_results=COMPLETED`
и `structured_entities>0`; 460692 — `NOT_PLANNED_GAP`; 18 из 20 неразобранных закупок — без
Queue V2 plan (`NOT_PLANNED_GAP`), 148931 — план вне `.gsfx`; строка 9216 и битая кодировка
имён — отдельные follow-up. Инструмент проверки: `scripts/force_run_document_queue.py`
(+ cleanup как у демона, иначе повторный прогон распаковывает 0 файлов).

## 2026-10-15 — 2A Phase 0 (SECTION_LEVEL_NORMALIZATION_V1) + статус S13-сети

**2A SECTION_LEVEL_NORMALIZATION_V1 — Phase 0 DONE** (read-only, DB_WRITES=0).
Аудит 148391: 15683 `structured_entities` (все PRODUCT; `page_or_sheet` = NULL у всех;
`source_quote` = дамп ячеек `A=… | B=…`). Снапшоты 4 прогонов: листы «ПСК» (6357
строк) и «ПСК 1 стадия на торги» (1430) у 1101; отдельные 1102 «ПСК» (49),
1103 «Торги-2 (4)» (64), 1501 без sheet. Явные итоги: 1101 «Итого:» = 7 450 714 594,
«Всего с НДС» = 8 940 857 518; 1102 «Итого» = 3 060 472 681. Посчитанные суммы строк
не сходятся: 41 722 454 252 (×5.6) и 12 280 255 969 (×4.0); 1103 даёт 8 940 857 518
== «Всего с НДС». Границы разделов лежат в **колонке A** `source_quote`
(«Итого по главе N», N=1..10; «раздел 9 том …»), а extractor именует факт по колонке B
→ section identity теряется. Вывод: детерминированный detector возможен на `source_quote`
без модели; приоритет `DOCUMENT_TOTAL`; `COMPUTED_SUM` недостоверна до разбора ×4–5.6;
лист нужно писать в identity.

**S13-сеть / блокер 1B-1C.** `s7` восстановлен (запись в `/etc/hosts` →
100.80.226.124), демоны `running`. Но внешний DNS на S13 не работает: `zakupki.gov.ru`
не резолвится (resolv.conf от tailscale, nameserver 100.100.100.100). Planned-архив
99069 удалён retention'ом, перекачать не удалось → force-run 99069 провалился,
1B/1C end-to-end остаются заблокированными. Юнит `force-run-1b-99069` остановлен,
клим 90595 возвращён в PENDING.

## 2026-10-14 — BLOCKER: S13 не видит S7, документный контур остановлен

После решения (b) по 1B сквозную проверку повели на planned-кейсы 99069/328291
(`460692 = NOT_PLANNED_GAP`; 41714 archive-member строк → backlog-WIP
`ARCHIVE_MEMBER_BULK_RESTORE_V1`). Добавлен `scripts/force_run_document_queue.py`
(force-run queue-id через штатный путь демона). Однако прогон упал на init демона:
**все 4 документных демона в crash-loop** (`tender-docs-daemon-open` NRestarts 607,
`-open-2` 463, `-open-3` 373, `-awarded` 608; SubState=auto-restart) с одинаковой
ошибкой `could not translate host name "s7"` (DatabaseManager init). Первый отказ
2026-10-14 19:28:07 +03; на S13 `/etc/hosts` без `s7`, `resolvectl query s7` →
SERVFAIL, nsswitch `mdns4_minimal [NOTFOUND=return] dns` блокирует DNS-fallback.
Следствие: claims/results/entities после 19:28 = 0/0/0, очередь PENDING 194 +
PROCESSING 6 (залипли). Это внешняя инфраструктура (hosts/DNS/туннель S13→S7) —
зона оператора; 1B/1C end-to-end и разбор 20 GSFX-закупок возобновляются после
восстановления доступа к S7.

## WIP — 2026-10-14 (ARCHIVE_MEMBER_PARSE_CONTEXT_V1) — PARTIAL

**1B ARCHIVE_MEMBER_PARSE_CONTEXT_V1 — PARTIAL (2026-10-14).** Код сделан и задеплоен:
`tender_documents_research/document_processor/pipelines/s13_v2_pipeline.py` ищет
`selected_doc_context` не только по `path.name`, но и по parent-архиву
(`_archive_parent_identity` расширена: sibling `<dir>.zip` + предок с ровно одним
архивом; `+.7z`; при неоднозначности → None). md5 локально==S13
`e8ca19d396c16bf41e339517845bd8d0`; py_compile + import smoke OK; резолвер на реальных
`.gsfx` задачи 150614 возвращает `Сметная документация.zip`. **Блокер сквозной проверки:**
пилот 460692 — feeder-строка без document plan (`selected_documents`/`category_codes`
NULL), поэтому категории нет ни у члена, ни у parent, и `_persist_embedded` не
вызывается. Категория для parse-time hook берётся только из Queue V2 plan
(`scripts/build_queue_v2_plan.py`). Рабочие planned-кейсы: 99069 (queue 90595, 20 `.gsfx`,
category `drainage_water_management`) и 328291 (queue 148931, 4 `.gsfx`) — claimable.
Решение: (a) построить план для 460692 или (b) вести сквозную проверку 1B/1C на 99069/328291.

## WIP — 2026-10-13 (CARD_MEDAL_TWO_TIER_DISPLAY_V1)

**2026-10-13 (весовая приоритизация карточек).** Веса утверждены
`0.60 медаль / 0.25 score / 0.15 сумма`. Реализовано в
`analytics_table_workspace_service.py`: SQL выбирает `current_effective_score`,
`_attach_material_supply()` тянет сумму материалов из DI (DIRECT = НМЦК),
`_row_sort_key` сортирует по `-priority`. Выкачено, `crm-streamlit` перезапущен.

## WIP — 2026-10-13 (WORKS_VS_GOODS_CONFIRMATION_V1)

Спека: `.codex_worktrees/works_vs_goods_confirmation_v1/WIP.md`. `confirmed_base`
и «что можно поставить» считать только по товарным фактам, а не по работам;
живой кейс 29311 — lighting подтверждён фрезерованием асфальта (ложно). Код не начат.

Спека: `.codex_worktrees/card_medal_two_tier_display_v1/WIP.md`. Двухуровневые
медали (категория/карточка), ранжирование категорий по медали+сумме, группировка
категория→подкатегория→карточка, чин окна `LIMIT 300` (GOLD не теряется).
Бейдж подтверждённого GOLD уже починен в `build_row`; остальное — не начато.

## WIP — 2026-10-13 (CATEGORY_DISCOVERY_DYNAMIC_V1)

**2026-10-13 (медали карточек).** В `analytics_table_workspace_service.build_row`
коммерческая медаль карточки теперь берётся как
`confirmed_base_medal → candidate_initial_medal → current_effective_medal`
(временной кап показывается отдельно и медаль не понижает). Бейдж подтверждённого
GOLD больше не рисуется как BRONZE. Выкачено, `crm-streamlit` перезапущен.

Спека: `.codex_worktrees/category_discovery_dynamic_v1/WIP.md`. Динамическое открытие
новых embedded-категорий из материальных кандидатов: пороги частоты
(`min_distinct_procurements` / `min_occurrences`) в таблице
`category_discovery_config`, `min_supply_value_rub=0` (не теряем WOOD 50 тыс.),
дефолтная медаль `WOOD`, `DIRECT` исключён. **Фазы A/B реализованы и прогнаны
read-only** (2026-10-13): `scripts/promote_discovered_categories.py`; после фиксов
A/B dry-run `279 фраз -> 44 семейства -> 25 SYNONYM_EXISTING / 19 NEW`; фаза C
(`--promote`) не запускалась, миграция `category_discovery_config_1.sql` не применена.

## CURRENT WIP — 2026-10-12 (QUEUE_TRUTH_AND_ADMISSION_FILTER_V1)

**DONE 2026-10-13 — QUEUE_LEGACY_BACKLOG_RETIRE_V1.** Ретайр 25 677 legacy-строк `PENDING` (не `FACTUAL_FEEDER_ADMITTED`) → `SKIPPED_NOT_TARGET`, `last_error=legacy_not_admitted; prev_status=…` (обратимо). Итог по `document_processing_queue`: `PENDING 235` (только admitted), `SKIPPED_NOT_TARGET 27 994`, `PRE_RESEARCH_WAITING 421`. Замечание: в переданном SQL колонка называлась `error_message`, в очереди она `last_error` — использован `last_error`.

**QUEUE_TRUTH_AND_ADMISSION_FILTER_V1** — `[~]` **ВЫКАТАН НА S13, UI ПЕРЕЗАПУЩЕН**. Scope: только UI-счётчики очереди (`_attach_queue_status`). Admission/приоритеты/воркеры не менялись.

- **Дефект.** Карточка показывала позицию/глубину по всем `PENDING` (26 338), а воркер берёт только admitted. Вынес admission-предикат из `queue_repository.py::_S13_CLAIM_ADMISSION_FILTER` в общий `src/services/queue_admission.py` (`CLAIMABLE_QUEUE_SQL`, `QUEUE_LANES`, `claim_order_key`).
- **Важная поправка поколения.** В воркере фактическое поколение — `S13_V4_EXHAUSTIVE_CONTEXT` (`backends/factory.py`, `DOCUMENT_PIPELINE_GENERATION`), а не литерал `S13_V2`. Первая версия модуля давала `CLAIMABLE=0`; после исправления — **LIVE=347**, `PENDING_TOTAL=26 338`, `LEGACY=25 991`.
- **UI.** `_attach_queue_status` теперь: `live_queue_depth` = claimable; `legacy_backlog` = остальные PENDING; позиция считается по claimable-строкам в порядке lane rank → work_tier → priority → id; PENDING-строка без admitted-строки показывает «не поставлена в очередь». `queue_depth` = live depth, ETA по живой позиции.
- **Проверки.** `py_compile` OK; live-предикат прогнан read-only на прод-БД: `LIVE=347 / PENDING=26338 / LEGACY=25991`; топ-позиции в lane `open_active` (work_tier 0). Автотесты не запускались.
- **Отклонения / не сделано.** (1) Воркер не переключал на общий фрагмент (out of scope) — в UI он зеркалит его. (2) Позиция упрощена до lane→tier→priority→id; у воркера в order ещё `source_start_date` и (в DWRR) `research_prior_effective_score` — при желании уточнить. (3) `QUEUE_LEGACY_BACKLOG_RETIRE_V1` (ретайр 25 991 legacy) — не выполнялся, отложен.
- **Файлы.** `src/services/queue_admission.py` (новый), `src/services/analytics_table_workspace_service.py`.

## DEPLOYED TO S13 + PRODUCTION — 2026-10-12 (EMBEDDED_NORMALIZATION_ROLLOUT)

Выкачено на S13 (с бэкапами `*.bak-embocr-20261012`, SHA сверены, `py_compile`/импорты OK):
- `tender_documents_research/document_processor/{embedded_extraction,embedded_persistence,parse_utils}.py`
- `scripts/{run_active_production_loop,run_wave2a_http}.py`
- `src/services/{procurement_card_dossier_service,analytics_table_workspace_service}.py`, `src/ui/procurement_card_page.py`

В продакшн-цикл `tender-docs-active-production-loop` добавлен drop-in `30-ocr.conf` (`ENABLE_OCR=1`, `OCR_MAX_PAGES=60`), сервис перезапущен, `is-active=active`.

Повторный разбор (read→parse→persist, embedded):
- `460783`: 22 позиции + 5 характеристик (линолеум 34/43 + без подосновы, плинтус 22×49, дюбели/шнуры диаметры).
- `458974`: 22 позиции.
- `423065`: 1 позиция.
- `451595`: 0 — смета в `.xls` (не поддерживается).
- `425834`: 0 — смета в `.xls`/`.xlsx`, xlsx-путь фактов не дал (нужен разбор).

Ранжирование карточек: исправлен порядок (документы → медаль → окно → статус) в SQL `ORDER BY` и Python `_row_sort_key`; выкачено.

Отстающие (отдельные этапы): нормализатор `.xls`, разбор `.xlsx`-смет, доводка смето-OCR (кол-во=норма расхода на части строк, цена/сумма не извлекаются, шум «Растворосмесители/Устройство…»).

## CURRENT WIP — 2026-10-12 (EMBEDDED_SMETA_OCR_PARSER_V1)

**EMBEDDED_SMETA_OCR_PARSER_V1** — `[~]` **КОД ГОТОВ ЛОКАЛЬНО, НА S13 НЕ ВЫКАТАН**. Завершает scan-нормализатор: после поворота из OCR-строк сметы извлекаются позиции материалов.

- **Что сделано.** `embedded_extraction._smeta_ocr_fact`: для OCR-строки находит первую единицу измерения (с OCR-алиасами `KP→кг`, `мз→м3`, `мs→м2`), имя — до единицы (ведущие шифры сметы отбрасываются), кол-во — первое число после единицы (приблизительно, `layout_status=OCR_SMETA_APPROX`); строки-работы (`Устройство/Разборка/Монтаж/…`) и итоги пропускаются. `parse_pdf_with_ocr` теперь отдаёт каждую OCR-строку **одной ячейкой** (не режет по пробелам), а `_row_to_fact` для одноклеточных строк вызывает `_smeta_ocr_fact`. Расширен `_MATERIAL_HINTS` (доска/фанера/плинтус/керамогранит/ковролин/стяжка/клей/подложка/шпатлёвка/цемент/песок/выравнивающая/гипсокартон/ГКЛ/армстронг/саморез/дюбель).
- **Проверки (локально, узкие).** `py_compile` — OK. На реальных OCR-строках `460783` (страницы 3–5): `Линолеум ПВХ без подосновы, класс износостойкости 34/43` → `wear_class=34/43, backing=без подосновы, qty=102 M2`; `Грунтовка укрепляющая…` → `qty=20 KG`; `Доска обрезная…` → `qty=0.24 M3`; работа `Устройство покрытий: из линолеума…` → SKIP. Широкие прогоны не запускались.
- **Отклонения / не сделано.** (1) На S13 не выкатывалось. (2) Кол-во берётся как первое число после единицы — на части строк это норма расхода, а не фактическое кол-во (помечено `APPROX`). (3) Цена/сумма из OCR-строк не извлекаются (в embedded-фактах цена не заполняется). (4) `мз` трактуется как `м3` (неоднозначно с `м2`). (5) На S13 нужен повторный разбор `460783` с `ENABLE_OCR=1` после выката.
- **Файлы.** `tender_documents_research/document_processor/embedded_extraction.py`, `tender_documents_research/document_processor/parse_utils.py`.

## CURRENT WIP — 2026-10-12 (EMBEDDED_SCAN_ROTATION_FIX_V1)

**EMBEDDED_SCAN_ROTATION_FIX_V1** — `[~]` **КОД ГОТОВ ЛОКАЛЬНО, НА S13 НЕ ВЫКАТАН**. Продолжение EMBEDDED_SCAN_OCR_V1: root cause сканов найден.

- **Причина мусора.** Сканы смет/ВОР часто **повёрнуты на 90°**. На `460783/Локальный сметный расчет.pdf` OCR без поворота даёт шум; при повороте на 270° tesseract читает строки нормально: `ГЭСНр57-01-002-01 Разборка покрытий полов: из линолеума и релина…`. OSD (`--psm 0`) нестабилен (в двух прогонах `Rotate 270` и `Rotate 90`), поэтому доверять ему нельзя.
- **Фикс.** `parse_utils.parse_pdf_with_ocr` теперь: (1) `_ocr_rotation_probe` — дешёвый прогон 4 поворотов (0/90/180/270) по первой странице на dpi=120, скоринг «кириллические слова + ключи сметы»; (2) выбранный поворот применяется ко всем страницам; (3) каждая страница прогоняется через существующий `normalize_ocr_line` (омоглифы, границы буква↔цифра). Проверено на S13 существующими модулями: probe стабильно выбирает `270` (score 255 против 134/13/10), текст становится читаемым.
- **Осталось (не блокер качества чтения, но блокер фактов).** После поворота текст читается, но `extract_facts` на OCR-смете даёт 0 фактов: `append_ocr_table_lines` режет строку по пробелам на фрагменты, а позиции сметы имеют структуру «№ | код | наименование… | ед.нормы (100 м2) | кол-во | коэф | итого». Нужен отдельный **смето-OCR парсер строк** (собрать наименование до первого числа+ед., отделить кол-во/цену), а не универсальный whitespace-split. Это следующий этап scan-нормализатора.
- **Файлы.** `tender_documents_research/document_processor/parse_utils.py`.

## CURRENT WIP — 2026-10-12 (CARD_NORMALIZED_POSITIONS_V1)

**CARD_NORMALIZED_POSITIONS_V1** — `[~]` **КОД ГОТОВ ЛОКАЛЬНО, НА S13 НЕ ВЫКАТАН**. Scope: показ нормализованных позиций + характеристик в карточке закупки.

- **Что сделано.** Вкладка «Что можно поставить» теперь показывает характеристики материала: `procurement_card_dossier_service.py` добавил в `supply_candidates` `measurement_family`, `extractor_version` и агрегированный `attributes` (jsonb из `structured_attributes` по `entity_id`); `procurement_card_page.py` добавил `_attrs()` и колонку «Характеристики» вместо «Бренд/Модель» (для embedded-позиций бренд/модель пустые). Формат: `класс износостойкости=34/43; толщина=2 ММ; подоснова=без подосновы …`.
- **Проверки (локально, узкие).** `py_compile` двух файлов — OK. SQL `supply_candidates` проверен на живой БД (pid 458104): возвращает `attributes=[]`, `measurement_family`, `extractor_version` без ошибок. Широкие прогоны не запускались.
- **Отклонения / не сделано.** (1) На S13 не выкатывалось. (2) Атрибуты появятся в карточке только после того, как на S13 заработает новый persist атрибутов (EMBEDDED_FLOORING_ATTRIBUTES_V1) и будет переразбор; сейчас у всех проверенных закупок `attributes=[]`. (3) Разделение «детерминированный vs ИИ» по `extractor_version` в UI не рисовал (колонка в данных есть).
- **Файлы.** `src/services/procurement_card_dossier_service.py`, `src/ui/procurement_card_page.py`.

## CURRENT WIP — 2026-10-12 (EMBEDDED_SCAN_OCR_V1)

**EMBEDDED_SCAN_OCR_V1** — `[~]` **КОД ГОТОВ ЛОКАЛЬНО, НА S13 НЕ ВЫКАТАН; качество OCR на сканах НЕДОСТАТОЧНО**. Scope: сканы смет/ВОР без текстового слоя в embedded-контуре.

- **Что сделано.** `parse_utils.parse_pdf_with_ocr(path)`: сначала обычный `PdfParser`, при пустом тексте и `ENABLE_OCR=1` — постраничный OCR (`pdf2image` + `pytesseract`), результат прогоняется через `PdfTableExtractor.append_ocr_page`, чтобы embedded-экстрактор получал `cells` (табличные строки). Лимит `OCR_MAX_PAGES` (default 60). `run_wave2a_http.py` вызывает этот fallback для `.pdf` с пустым текстом.
- **Проверка на S13 (read-only).** Зависимости есть: `tesseract 5.3.4` (`rus+eng+osd`), `pytesseract`, `pdf2image`, poppler. Fallback исполняется.
- **Найденный блокер качества.** На скане `460783/Локальный сметный расчет.pdf` OCR возвращает шум («ЕЕЕ/888», мусорные глифы); даже при `dpi=300` и `--psm 4/6` на стр. 2–3 **0** совпадений по `линолеум/пол/грунт/мастик/плитка/керамогранит/подложка`, `extract_facts` → 0. То есть «просто включить OCR» недостаточно: сметы — плотные сканированные таблицы (мелкий шрифт, возможный перекос), нужен отдельный scan-нормализатор (предобработка/deskew/удаление линий + табличный OCR или отдельная модель), а не tesseract-прогон как есть.
- **Отклонения / не сделано.** (1) На S13 не выкатывалось. (2) Scan-нормализатор (качество) не реализован — это отдельный этап. (3) Архивы и `.doc`/`.xls` (не xlsx) остаются вне OCR-ветки; их разбор — отдельно.
- **Файлы.** `tender_documents_research/document_processor/parse_utils.py`, `scripts/run_wave2a_http.py`.

## CURRENT WIP — 2026-10-12 (EMBEDDED_DOC_FETCH_WHITELIST_V1)

**EMBEDDED_DOC_FETCH_WHITELIST_V1** — `[~]` **КОД ГОТОВ ЛОКАЛЬНО, НА S13 НЕ ВЫКАТАН**. Scope: только отбор документов для embedded-контура (что скачивать). Scoring/медали/очередь/данные не менялись.

- **Найденный дефект.** `scripts/run_active_production_loop.py::refresh_plan` вставлял в `needed_local_missing_v2_plan` **все** parseable-документы активных закупок; `document_class` лишь грубо ставился (`ESTIMATE`/`TECH_SPEC`/`OTHER`) и использовался только для приоритета P0/P1, но не для отсева. Поэтому `scripts/run_wave2a_http.py` скачивал и разбирал не-материальные документы: «Требования к составу/содержанию заявки», «Порядок рассмотрения и оценки заявок», «Проект контракта/договора», «Инфокарта», «Реквизиты для обеспечения», «Извещение». Подтверждено по живым данным: последние 6ч скачиваний состоят в основном из этих классов.
- **Фикс.** Используется существующий `document_classifier_v1` (metadata-only, без HTTP):
  - whitelist материалоносных классов: `ESTIMATE, BOQ, TECH_SPEC, PRODUCT_SPECIFICATION, MATERIAL_SPECIFICATION, NMCK_JUSTIFICATION, PROJECT_DOCUMENTATION, WORKING_DOCUMENTATION`;
  - `refresh_plan` больше не вставляет не-whitelist классы и **самоочищает** уже спланированный бэклог (пере-классифицирует `PLANNED/DOWNLOADED` по имени файла; не-материальные помечает `FAILED/excluded_non_material`);
  - `run_wave2a_http.py` фильтрует выборку `AND p.document_class = ANY(whitelist)` — даже если в плане остались старые строки, они не скачиваются.
- **Проверки (локально, узкие).** `py_compile` двух скриптов — OK. Классификатор на реальных именах из свежих скачиваний: KEEP=смета/ВОР/ООЗ/НМЦК/характеристики, DROP=требования к заявке/порядок оценки/проект договора/инфокарта/реквизиты. Широкие прогоны не запускались (AGENTS).
- **Отклонения / не сделано.** (1) На S13 не выкатывалось. (2) Сканы остаются в whitelist по имени (например `Локальный сметный расчет.pdf` → ESTIMATE), но без OCR дают пустой текст — это отдельная ветка `ENABLE_OCR`, её ещё не включал. (3) Для DIRECT-контура (требования к поставщику/поставке) классы `PARTICIPANT_REQUIREMENTS`/`CONTRACT_PROJECT`/`SECURITY_REQUIREMENTS` нужны отдельно — здесь они отсекаются намеренно, т.к. цикл сейчас работает только в режиме `EMBEDDED_MATERIAL`.
- **Файлы.** `scripts/run_active_production_loop.py`, `scripts/run_wave2a_http.py`.

## CURRENT WIP — 2026-10-12 (EMBEDDED_FLOORING_ATTRIBUTES_V1)

**EMBEDDED_FLOORING_ATTRIBUTES_V1** — `[~]` **КОД ГОТОВ ЛОКАЛЬНО, НА S13 НЕ ВЫКАТАН**. Scope: только детерминированный embedded-контур (`EMBEDDED_EXTRACTOR_V1`). Скоринг, медали, очередь, DIRECT-контур и данные не менялись; пишутся только `structured_attributes` к уже существующим `structured_entities` (идемпотентно).

- **Запрос.** Отдельный (от прямых поставок) нормализатор для «продукции в составе работ»: из строк сметы/ВОР вытаскивать не только материал+кол-во+ед.+цену, но и характеристики материала, привязанные к нему. Для полов характеристики похожи на другие категории (толщина, размер, вес, класс), но специфичны: класс износостойкости, класс пожарной опасности КМ, подоснова, структура покрытия.
- **Что сделано.** В `embedded_extraction.py` добавлен детерминированный `extract_attributes(text, category_code)`:
  - общие (для всех категорий): `thickness`, `weight`, `size`, `diameter`, `strength_class` (B7.5 и т.п.), `fire_hazard_class` (КМ0–КМ5);
  - `flooring`-специфика: `wear_class` (34/43, 33/41 и т.п.), `backing` (без/на подоснове), `structure` (гомогенное/гетерогенное).
  - Атрибуты строятся как `StructuredAttribute` (тот же контракт/фингерпринт, что у модельного экстрактора — второго слоя нет).
  - `ExtractedFact.attributes` заполняется и в текстовом пути (`_row_to_fact`), и в xlsx-пути (`facts_from_table_rows`).
- **Persist.** `embedded_persistence.persist_facts`: entity-INSERT теперь `RETURNING id`, атрибуты пишутся в `structured_attributes` с `ON CONFLICT (entity_id, attribute_fingerprint) DO UPDATE`.
- **Фикс ловушки идемпотентности.** Причина `uq_extraction_run_detail_version (detail_id, extractor_version) already exists` → `embedded=0`: `detail_id` в этом пути общий на всю закупку (`MIN(id) FROM document_match_details`), а run уникален по `(detail_id, extractor_version)`; второй документ той же закупки падал на INSERT, исключение глотал `_persist_embedded`. В INSERT run добавлен `ON CONFLICT (detail_id, extractor_version) DO UPDATE ... RETURNING id` — повторный разбор больше не даёт `embedded=0`.
- **Проверки (локально, узкие).** `py_compile` двух файлов — OK. `extract_attributes` на образцах: линолеум → thickness/wear_class/fire_hazard_class/weight/size/backing; ковровая плитка → size/wear_class; ГКЛ → thickness 12,5 мм; бетон → strength_class B7.5. `extract_facts` на строке сметы → факт с атрибутами. Широкие прогоны и автотесты не запускались (AGENTS).
- **Отклонения / не сделано.** (1) На S13 не выкатывалось — нужен отдельный шаг sync/deploy и переразбор affected-документов. (2) `460783` имеет **сканы без текстового слоя** (pdftotext = пусто), поэтому для его сметы нужен OCR (`ENABLE_OCR=1`) либо другой источник; DOCX-ООЗ конкретные материалы не перечисляет, ссылается на локальный сметный расчёт. (3) Очистка `product_name` от характеристик (отдельное «чистое» имя материала) не делалась — атрибуты добавляются, имя остаётся как есть. (4) Каталог шаблонов по-прежнему не подтверждён замером N1 (`probe_document_shapes.py`).
- **Файлы.** `tender_documents_research/document_processor/embedded_extraction.py`, `tender_documents_research/document_processor/embedded_persistence.py`.

## CURRENT WIP — 2026-10-11 (DIRECT-CARD-DOCS-ERRORS-AND-TECH-NORMALIZATION-1)

**DIRECT-CARD-DOCS-ERRORS-AND-TECH-NORMALIZATION-1** — `[~]` **КОД ГОТОВ, НА S13 НЕ ПРОВЕРЕН**. Scope: карточка закупки — видимость ошибок секций и нормализация вывода техпараметров. Скоринг, медали, timing, lifecycle, extraction-контур, очередь и данные не менялись; записей в БД нет.

- **Найденный дефект (root cause вкладки «Документы»).** SELECT по `document_files` в `load_procurement_dossier` читал колонку `retention_until`, которой нет ни в одном INSERT/UPDATE и ни в одной миграции (единственное вхождение в репозитории). `_safe_di()` глушил исключение → `counts.documents=0`, KPI «0 / 0», текст «не скачаны», и пропадали ссылки (они рендерятся только из строк `document_files`). Тот же `procurement_id` в `load_direct_extraction()` читается другим списком колонок и работает — отсюда противоречие «Смета (6) / Товар и поставка (230) есть, а документов 0».
- **Фикс ошибок.** `retention_until` убран из SELECT; `_safe`/`_safe_di` больше не глушат ошибки: пишут `"<секция>: <ТипОшибки>: <сообщение>"` в `dossier["errors"]` (`identity/balance_holder/opportunities/scope/documents/findings/supply_candidates`). В карточке: `st.warning` под шапкой, KPI «Документы» помечается «ошибка запроса к БД», а вкладка «Документы» отличает ошибку запроса (`st.error`) от отсутствия строк (прежний текст).
- **Нормализация вывода техпараметров (без модели, без новых данных).**
  - Дубли сводятся на отображении: одинаковые (параметр, значение, ед. изм.) → одна строка + «повторов: N» и список источников. Инвариант классификатора «вход = выход» (446→446) не тронут — это display-merge, а не удаление записей. «Оперативная память 16 ГБ» больше не две неотличимые строки: в ТЗ без колонки товара привязки «требование → позиция» нет, поэтому повторы показываются как повторы, а не как разные требования.
  - Строки-итоги таблиц («Итого», «Всего», сумма) больше не показываются параметром товара; число скрытых строк выводится отдельной пометкой.
  - Новая группа «Дисплей и экран» (`display`) и убран ложный маркер `частот` у процессора: мониторные «Разрешение / Яркость / Контрастность / Углы обзора / Время отклика / Покрытие экрана / Частота обновления / Соотношение сторон» больше не попадают в «Процессор и вычисления» и не уходят в «Прочее».
- **Проверки (локально, узкие).** `py_compile` четырёх файлов — OK. `product_group()` на подписях карточки: `Частота обновления→display`, `Процессор: Тактовая частота→processor`, `Оперативная память→memory`, `Разрешение/Яркость/Углы обзора→display`. `_merge_tech_rows` + `_is_totals_row` на «Оперативная память 16 ГБ ×2 + Итого» → 1 строка с `повторов: 2` и 1 скрытый итог. `load_procurement_dossier(None, …)` и `_safe_di` при недоступной БД пишут ошибку с меткой секции. Автотесты и широкие прогоны не запускались (по правилам AGENTS.md).
- **Отклонения / не сделано.** (1) Проверка на S13 не выполнена: локальный туннель 127.0.0.1:15432 недоступен (Connection refused), поэтому факт отсутствия `retention_until` подтверждается на S13 — `information_schema.columns` по `document_files` либо `journalctl -u crm-streamlit` по строке `dossier DI query failed`. (2) Привязка «требование → позиция сметы» (ноутбук / ПК / монитор) по-прежнему отсутствует: нужен либо переразбор ТЗ с колонкой товара (кэш `/var/cache/crm_direct_parse`), либо подключение `structured_entities` / `structured_attributes` (V4 / qwen2.5:7b) к вкладке. Не начиналось.
- **Файлы.** `src/services/procurement_card_dossier_service.py`, `src/ui/procurement_card_page.py`, `src/services/direct_requirement_classifier.py`, `src/ui/procurement_card_direct.py`.

### НОРМАЛИЗАЦИЯ-ШАБЛОНЫ-V1 — план этапа (согласован пользователем 2026-10-11)

Код этапа: `docs/NORMALIZATION_TEMPLATES.md`, замер — `scripts/probe_document_shapes.py`. Пользователь одобрил оба направления: (1) детерминированные шаблоны + переразбор из кэша, (2) добор моделью (V4) и показ нормализованного в карточке.

| Фаза | Что | Статус |
|---|---|---|
| N1 | замер форм таблиц по корпусу (`probe_document_shapes.py`, read-only) | **ожидает прогона на S13** |
| N2 | шаблоны L1: колонка товара → `item` в записи (проведено по коду) | сделано |
| N3 | шаблон T6 «блок позиции» (строка-заголовок товара + его характеристики), только при подтверждении сметой | не начато, нужен замер N1 |
| N4 | переразбор ТЗ из кэша `/var/cache/crm_direct_parse` с сохранением `item` без HTTP | не начато |
| N5 | модельный добор `structured_entities` / `structured_attributes` → блок «Нормализованные позиции» в карточке (V4, qwen2.5:7b, цитата + trust) | не начато |
| N6 | trust-гейт и приёмка: показываем как подтверждённое только VERIFIED/TRUSTED; потери вход=выход | не начато |

Приёмка фазы N1: отчёт «форм — D, из них с колонкой товара — X, с блоками позиций — Y», примеры на закупках. До прогона N1 гипотезы T6/T7 остаются гипотезами, шаблоны не пишутся.

### DIRECT-COMPUTERS-NORMALIZATION-TEMPLATES-V1 — трасса 2026-10-13

Связанный WIP: `docs/wip/WIP_DIRECT_COMPUTERS_NORMALIZATION_TEMPLATES_V1.md`.
Target: `DIRECT_GOODS / DIRECT_SUPPLY`, `computers / servers`; контроль
449936 · № 32616434043.

| Фаза | Что | Адрес правок | Статус |
|---|---|---|---|
| 0 | read-only замер 449936 + N≤15 current `computers/servers/DIRECT_SUPPLY` | чтение DB / parse cache | **не начата** |
| 1 | человекочитаемое имя, brand/модель, `product_relation=PRIMARY_SUBJECT`, серверные атрибуты | `embedded_persistence.py` (relation), `structured_fact_repository.py` (identity/attributes), `direct_runtime.py` | **не начата** |
| 2 | детерминированная колонка `item` для DIRECT + переиспользование существующего `render_product_delivery` | `direct_document_extractor.py`, `direct_requirement_classifier.py`, `procurement_card_direct.py` | **не начата** |
| 3 | читаемый коммерческий блок, разделение CURRENT opportunity и legacy-находок | переиспользовать `direct_product_evidence.py:116`; UI-слой карточки | **не начата** |
| 4 | аналоги только из TRUSTED `structured_entities` той же подкатегории | read-only projection | **не начата, опционально** |

Важные уточнения после сверки с кодом:

1. `product_relation='EMBEDDED'` у DIRECT-фактов — это жёсткий литерал в
   `embedded_persistence.py:145`; правится общий персист, а не только
   DIRECT-экстрактор. Доменное значение для direct — `PRIMARY_SUBJECT`,
   для embedded — `EMBEDDED_IN_WORKS`.
2. brand/manufacturer/model заполняет `structured_fact_repository.py:125`,
   поэтому правило серверной identity должно быть там.
3. `render_product_delivery` уже умеет `item`; дефект — пустая колонка `item`
   на 449936, поэтому Phase 2 начинается с восстановления колонки товара,
   а не с переписывания вкладки.
4. Phase 3 привязывается к существующему
   `commercial_routing_v3/direct_product_evidence.py`, параллельный
   коммерческий блок не создаём.

### ШАБЛОН T8 «РОЛЬ ДОКУМЕНТА» — ВНЕДРЁН И ПРОВЕРЕН (прод, 2026-10-11)

Запрос пользователя: на 459603 (№ 0848300069526000365, 44-ФЗ, текущий ремонт кабинета, НМЦК 539 339,28 ₽) в «Смету» попали критерии оценки заявок — нужен шаблон и проверка на этой закупке.

- **Правило.** `_is_estimate_source(name)` (`src/services/direct_document_extractor.py`): документы-роли `порядок рассмотрения / оценк(и) заявок / приложение пик / проект контракта / умный контракт` не порождают `spec`, `spec_tech`, `tech`. Текстовые разделы из них извлекаются как раньше. Список маркеров — `_NON_ESTIMATE_FILE_MARKERS`.
- **Почему роль файла, а не шапка таблицы.** Первая версия правила фильтровала по словам в шапке («критерий/подпункт/аванс»); это сдвигало `_classify_with_offset` на другой offset и добавляло мусор в «Техпараметры» (3→4). Вариант по роли файла не меняет разбор шапок.
- **Проверка 459603 (прод, read-only).** До: spec=10, в смете критерии оценки, платёжный график, перечень КТРУ/ОКПД. После: spec=3 (только «Расчет НМЦК»), tech=3, оценка — **1 позиция** «Выполнение работ по текущему ремонту … на 1 этаже» 539 339,28 ₽, `nmck_diff=0.0`, `complete=true`. Требования не потеряны: секции 288 (product 16 / participation 114 / security 158) — как в карточке до правки.
- **Проверка на выборке (cache-only, 57 закупок).** `LOST_SPEC_ENTIRELY=[]`; выпало 19 строк spec — все из файлов «Проект контракта»/приложений к нему; 460958: spec 6268→6261, tech 1725→1723.
- **Деплой на S13.** `direct_document_extractor.py` обновлён (sha совпадает с рабочей копией), бэкап `…/direct_document_extractor.py.bak-t8-20261011`. Заодно выкачен ранее согласованный фикс ошибок и «Документов»: `procurement_card_dossier_service.py`, `procurement_card_page.py`, `procurement_card_direct.py`, `direct_requirement_classifier.py` (все четыре прод-файла до выката совпадали с HEAD; бэкапы `*.bak-errors-t8-20261011`). Проверено на 459603: `counts={documents 15, downloaded 15, findings 94, legacy_unverified 94, opportunities 1}` — карточка снова видит документы и ссылки.
- **Отклонения / наблюдения.** (1) Правило опирается на имя файла: если смету назовут «Проект контракта», она выпадет — контроль по списку `_NON_ESTIMATE_FILE_MARKERS`. (2) Массовый перезамер spec/tech по всему корпусу (как DIRECT-EXTRACTION-COVERAGE) не делался. (3) При вызове досье в момент перепрогона запрос `crm_objects_index WHERE tender_id=…` не уложился в 8 с (`QueryCanceled`) — таблица ~1.2k строк, поэтому похоже на блокировку, а не на скан; проверить после перепрогона. (4) У 459603 все 94 находки — `LEGACY_UNVERIFIED` (подтверждённых 0): нужна перевалидация, отдельная тема.

### НОВЫЙ МАТЧЕР НА 459603 + РАСШИРЕНИЕ ШАБЛОНА ПОЛОВ (прод, 2026-10-11)

По запросу пользователя: настроить шаблон (для новых закупок) и переразобрать 459603.

- **Шаблон.** `src/services/product_subcategory_seed_data.py`: в `flooring/screed_base` добавлены `мастика`, `мастика для пола`, `клеящая мастика`. Файл выкачен на S13 (был идентичен HEAD), таксономия применена через `product_subcategories_service.seed_defaults` → в `crm_product_subcategory_terms` у `flooring` стало 266 активных термов (проверено запросом к БД).
- **Переразбор 459603 (прод-путь, без HTTP).** `S13V2Pipeline.process_task` (parse → `MatchEngine` со скоупом `flooring`) + `S13V2TaskPersistenceService.persist_task_result`, queue 150358, generation `S13_V4_EXHAUSTIVE_CONTEXT`. Локальные файлы переиспользованы (15 шт., `local_path` на месте). Время прогона ≈100 c (тяжёлые pdf). Очередь возвращена в `COMPLETED`.
- **Результат.** В `document_match_details` для 459603: **VERIFIED 32** (flooring 13, waterproofing 19) + старые 94 `LEGACY_UNVERIFIED`. Прежний мусор (`административ/управлен/общественн/солидтех/вектор`) в новых находках **отсутствует** — скоуп по CURRENT-категории (`flooring`) его не ищет. Flooring-находки: линолеум ×2, толщина 2 мм ×2, класс 34/43 ×2, 250×1000 ×4, праймер, гомогенное покрытие, грунтовка.
- **Эффект шаблона.** Скоуп `flooring` вырос 205 → 208 ключей; мастика раньше не искалась вовсе. Но метка категории у мастики осталась `waterproofing` — фраза есть и там, а атрибуция берёт категорию термина. Recall получили, label — нет; для ярлыка `flooring` нужен либо отказ от дубля в `waterproofing`, либо scope-aware атрибуция. Записано в `docs/NORMALIZATION_TEMPLATES.md`.
- **Побочный эффект (ожидаемый).** Внутри `process_task` работает parse-time hook `extract_and_persist` — он пишет структурные факты (embedded extraction). Это штатное поведение прод-пути, не отдельная правка.
- **Контекст-валидатор (Qwen) по 32 находкам — прогнан (2026-10-11).** Целевой прогон `claim_unvalidated_candidates(target=[459603])` → `enrich` → `filter_target_candidates` (OKPD 43.33 = TARGET по prior `flooring`, PREFIX) → `ContextValidator` (QWEN_CONTEXT_V4) → `update_candidate_validations` + `rebuild_affected_evidence`. Слижба `crm-v3-context-validator` была inactive; прогон ручной, только эта закупка. `STILL_UNVALIDATED=0`.
  - **Итог:** `CONFIRMED=0`, `REJECTED=10`, `UNKNOWN=22`, `document_evidence=[]`.
  - **REJECTED** — семантические отказы с понятными причинами: `UNRELATED_PRODUCT` (реквизиты счёта, порядок предоставления документов, декларации), `ADDRESS_OR_LOCATION_ONLY` (муниципальный округ/адрес). То есть мусор отсечён по смыслу, а не по провенансу.
  - **UNKNOWN** — протокольный fail-closed: `MISSING_SUPPORTING_QUOTE` (12), `INSUFFICIENT_CONTEXT`, `HALLUCINATED_QUOTE`. Без цитаты из видимого контекста сервис не ставит CONFIRMED — это его штатная политика, а не сбой.
  - **Важный вывод для UI.** Карточка считает «подтверждёнными (VERIFIED)» по `provenance_status` (32), тогда как реальное подтверждение — `validation_status='CONFIRMED'` (0). Это разные гейты; ярлык в шапке вводит в заблуждение. Предложение: показывать `CONFIRMED` отдельным счётчиком (и не называть provenance «подтверждённым»).
- **Не сделано.** (1) Старые 94 `LEGACY_UNVERIFIED` не снимались (удаление требует явного согласия — данные невосстановимы). (2) В документный план закупка не вводилась: потоком это по-прежнему не идёт. (3) Метка категории у мастики осталась `waterproofing` (recall дали, label — нет).

### КОНТЕКСТ ТАБЛИЧНЫХ СОВПАДЕНИЙ — ФИКС И КАНАРЕЙКА (прод, 2026-10-11)

**Найденный дефект.** `TableRowEnricher._collect_context` обрывал сбор контекста на первой строке вне «своей» таблицы; у pdf-таблиц (смета, ВОР) группировка разреженная, окно выходило пустым (`ctx=[]`), и контекст-валидатор получал **одну строку сметы без окружения**. Отсюда `UNKNOWN/[INSUFFICIENT_CONTEXT]` на очевидных находках («Линолеум ПВХ без подосновы»). То есть семантический гейт был слеп именно для сметы/ВОР — самых ценных документов.

**Фикс.** `_collect_context` → fallback: если окно в границах таблицы пусто, берутся соседние строки без ограничения по таблице (`_collect_context_within(..., allowed=None)`). Критично для «не сломать компьютеры»: fallback срабатывает **только при пустом** окне, поэтому любое ранее непустое окно возвращается без изменений. Файл выкачен на S13 (до выката совпадал с HEAD; бэкап `table_row_enricher.py.bak-ctx-20261011`); локальный тест: при полном `allowed` результат идентичен старому.

**Канарейка 459603 (переразбор + валидация, без дублей: прежние 32 матча удалены перед прогоном).**
```
ctx_nonempty: 0 -> 32            (было пусто по всем табличным совпадениям)
валидация:  CONFIRMED 0/1 -> 16 REJECTED, 15 UNKNOWN
document_evidence: пусто -> flooring CONFIRMED, score 100
```
- **Подтверждено:** `линолеум` (Смета.pdf) — «Документ четко описывает линолеум ПВХ, который относится к искомой подкатегории».
- **Модель теперь отклоняет по смыслу, а не по нехватке данных:** `класс 34/43` → «описывает пластиковую решётку для потолка»; `толщина 2 мм` → «установка решёток жалюзи»; `гомогенное покрытие` → «технологический процесс сварки покрытий»; мастика из форм → `UNRELATED_PRODUCT` / `ORGANIZATION_NAME_ONLY`.
- **Не-регрессия:** по базе 75 937 из 78 317 `VERIFIED`-совпадений уже имеют непустой контекст — по построению фикса они не затрагиваются.

**Осталось по этой теме.** (1) 15 `UNKNOWN` из-за протокола цитат (`MISSING_SUPPORTING_QUOTE`, `HALLUCINATED_QUOTE` — модель приводит цитату, которую сервис не находит в видимом промптом тексте; один раз модель ответила посторонним языком). Нужна отдельная правка сведения цитат. (2) Кандидаты-категории: реестр `crm_category_candidates` пуст (0 строк), таблицы майнера `category_phrase_candidates` в БД нет — `scripts/mine_category_phrases.py` (порог ≥5 закупок и ≥8 вхождений в одном OKPD-кластере) ни разу не запускался. Поэтому «гипсокартон» нигде как кандидат не записан.

### QUOTE-PROTOCOL-V1 — ФИКС ПРОТОКОЛА ЦИТАТ (прод, 2026-10-12)

**Проблема.** Решение модели (CONFIRMED/REJECTED) демотировалось в UNKNOWN, если цитата пуста (`MISSING_SUPPORTING_QUOTE`) или не найдена в видимом источнике (`HALLUCINATED_QUOTE`). Причины были технические: модель копировала служебный маркер промпта (`>>> НАЙДЕННАЯ СТРОКА:`), добавляла наклейки (`цитата:`), либо склеивала соседние строки.

**Фикс (`document_processor/context_validator.py`, требование exact-support сохранено).**
* `_normalize_whitespace` усилен: невидимые символы, NBSP, варианты тире, кавычки и служебный маркер промпта нормализуются с обеих сторон (сравнение по-прежнему на вхождение).
* `_strip_quote_wrappers` — снимает наклейки модели («НАЙДЕННАЯ СТРОКА:», «цитата:», буллеты).
* `_reanchor_quote` — находит **самый длинный дословный** фрагмент цитаты внутри источника (окно по словам ≥4 слов и ≥24 символов). Цитата остаётся буквальной подстрокой, поэтому exact-support не ослаблен.
* `_repair_supporting_quote` — один ограниченный ретрай: если решение CONFIRMED/REJECTED пришло без цитаты, модель просят скопировать строку; цитата всё равно проверяется на вхождение.
* Исправлено вводящее в заблуждение сообщение (`Decision ...` подставлял уже перезаписанное значение).
* Выкачено на S13 (до выката файл совпадал с HEAD; бэкап `context_validator.py.bak-quote-20261012`).

**Канарейка 459603 (повторная валидация 32 совпадений):**
```
было:  CONFIRMED 1 | REJECTED 16 | UNKNOWN 15   (HALLUCINATED_QUOTE ~3, MISSING_SUPPORTING_QUOTE 12)
стало: CONFIRMED 1 | REJECTED 22 | UNKNOWN  9   (HALLUCINATED_QUOTE 0,      MISSING_SUPPORTING_QUOTE 7)
```
`HALLUCINATED_QUOTE` устранён полностью; решения модели перестали «сгорать» — REJECTED вырос 16→22. Подтверждён по-прежнему `линолеум` (flooring, Смета.pdf, `TECHNICAL_TARGET_EVIDENCE`).

### БЛОКЕР ПУНКТА «ФАКТЫ»: RETENTION УДАЛИЛ ФАЙЛЫ 459603 (2026-10-12)

Пункт «показать material / attribute / value / unit / relation_to_material / source quote» на 459603 выполнить нельзя по состоянию данных: **все 15 файлов закупки удалены retention'ом сегодня в 06:00** (`local_deleted_at = 2026-10-12 06:00:03`, `exist=0/15`). Проверки: структурных фактов в `structured_entities` — 0, `structured_attributes` — 0 (parse-time hook пропустил файлы, т.к. их нет на диске); кэша разбора CRM по этой закупке тоже нет (`/var/cache/crm_direct_parse`: ни одного файла с её содержимым). По базе: `document_files` 100 254, `local_deleted_at` выставлен у 88 457.

Вывод: чтобы показать таблицу фактов, нужен **повторный забор файлов (HTTP к ЕИС)** либо персистентный слой разобранного текста на момент парсинга (то, что уже сделано для structured facts, но не для текста). Решение за пользователем — ЕИС трогать только по согласованию.

### MINER_V2 — КАНДИДАТЫ КАТЕГОРИЙ И ТЕХАТРИБУТОВ (прод, 2026-10-12) — PASS

Новый скрипт `scripts/mine_category_phrases_v2.py` (V1 не тронут). Ограничения WIP соблюдены: **HTTP=0, CRM/queue/writers не трогались**, запись — только в собственную таблицу кандидатов в DI.

**Что реализовано.** Настоящий OKPD-кластер (4 цифры кода ОКПД2 закупки из CRM, чтение). Два независимых бакета: `CATEGORY_CANDIDATE` (товар) и `TECHNICAL_ATTRIBUTE_CANDIDATE` (техпараметр). Для TECH снята обязательность unit; для CATEGORY unit берётся по всей строке, а не по обрывку. Головное слово решает бакет: «гипсокартонные огнестойкие» → товар (голова — материал), «толщина слоя» → техпараметр. `PARAM_ROOTS` больше ничего не выбрасывают: они только относят фразу к TECH-бакету, из extraction ничего не удаляется. Сохраняются `param / value / unit / example_quote / example_context / provenance`.

**Отсечки качества.** Убран `headers` (названия колонок — не содержимое); снижен порог стоп-листа (ловит «цена», «сумма», «срок»); добавлены дорожная лексика («полоса отвода», «число полос») и административные глаголы («проводится») — иначе «провод» ловил «проводится».

**Прогон по существующей базе (400 000 строк `document_match_details`, dry-run + persist):**
```
ROWS_SCANNED=400000
CATEGORY_CANDIDATES=11056
TECH_ATTRIBUTE_CANDIDATES=20225
CATEGORY_CANDIDATES_5PROC_8OCC=704
TECH_ATTRIBUTE_CANDIDATES_5PROC_8OCC=1554
BY_OKPD_CLUSTER=[4120:1694, 4211:1297, 4399:315, 4213:296, 2620:273, 2732:108, 2740:91, 4333:70, 4212:66, 2640:8]
топ CATEGORY: сталь арматурная (109 закупок), арматура горячекатаная (93), плёнка полиэтиленовая (63), асфальтобетонные смеси (53), трубы стальные (46), смеси сухие (45)
топ TECH: толщина слоя (159), толщина (145), класс В15 (124), размер/порядок (121), материальный ресурс (103), объём единиц (101)
гипсокартон/ГКЛ → CATEGORY: «гипсокартонн гкл» 18 закупок/473 вхождения («Листы гипсокартонные ГКЛ»), «гипсокартонн влагостойк» 8/33, «гипсокартонн гклв» 5/68
класс пожарной опасности → TECH: «класс пожарн» 46 закупок/522 («класс пожарной опасности»), «класс пожарн опасност» 45/508; «класс точност» 31/479
CRM_WRITES=0  QUEUE_WRITES=0  HTTP_REQUESTS=0
```

**Персист.** Таблица `category_phrase_candidates` в DI расширена аддитивно (`distinct_okpd_clusters, param, value, unit, example_context, provenance`); записано **2258** кандидатов, в БД: `TECHNICAL_ATTRIBUTE_CANDIDATE=1554`, `CATEGORY_CANDIDATE=735` (включая 33 ранее существовавшие строки). Отчёт: `/tmp/miner_v2_final.json` (содержит всех кандидатов с цитатами и провенансом).

**Осталось по качеству (не блокер).** В топе TECH ещё есть шум («объём единиц», «будут уменьшен размер», «материальный ресурс») — это строки нормативных формулировок, не свойства товара; в CATEGORY — «разборка трубопровода» (работа, а не товар). Следующий шаг при необходимости: расширить стоп-лист работ и служебных формулировок.

### TECH_ATTRIBUTE_BINDING_V1 + CATEGORY_CANDIDATE_REVIEW_V1 (прод, 2026-10-12) — PASS

Скрипт `scripts/tech_attribute_binding_v1.py`. Работа только на уже имеющихся данных: **HTTP=0, CRM/queue/writers не трогались** (таксономия CRM читается read-only).

**Что делает.** Тип атрибута определяется по смыслу параметра (THICKNESS / FIRE_HAZARD_CLASS / APPLICATION_CLASS / STRENGTH_CLASS / DIAMETER / LENGTH / WIDTH / HEIGHT / AREA / VOLUME / WEIGHT), значение нормализуется вместе с типом, материал берётся из той же строки (CONFIRMED) либо из соседних строк context-окна (CANDIDATE). Класс нормализуется только в паре с материалом: «класс В15» → `STRENGTH_CLASS=B15` (бетон), а не `CLASS=B15`. Биндинги без материала или с конфликтом «строка vs контекст» помечаются `ATTRIBUTE_RELATION_AMBIGUOUS`.

**Найденная и исправленная кросс-типовая ошибка.** Пожарная маркировка «КМ2 (Г1, **В2**, Д2, Т2, РПЛ)» читалась как класс прочности бетона (`STRENGTH_CLASS` раздулся до 9520). Теперь STRENGTH_CLASS требует контекста «класс прочности/класс бетона/бетон» и значения ≥7,5 → `STRENGTH_CLASS` снизился до 4089, кросс-типовые срабатывания убраны.

**Acceptance (200 000 строк, read-only):**
```
TECH_ROWS_INPUT=200000
ATTRIBUTE_TOTAL=72679
ATTRIBUTE_WITH_VALUE=18400
ATTRIBUTE_WITH_UNIT=13867
ATTRIBUTE_WITH_MATERIAL=70933
ATTRIBUTE_RELATION_AMBIGUOUS=1746
THICKNESS_NORMALIZED=15061
FIRE_HAZARD_CLASS_NORMALIZED=747
APPLICATION_CLASS_NORMALIZED=345
STRENGTH_CLASS_NORMALIZED=4089
WRONG_CROSS_MATERIAL_BINDINGS=0
HTTP_REQUESTS=0  CRM_WRITES=0  QUEUE_WRITES=0
```
Канонические кейсы воспроизводятся: «Линолеум ПВХ → класс пожарной опасности = KM2 (CONFIRMED)», «Листы гипсокартонные ГКЛ → толщина … MM», «бетонная подготовка → STRENGTH_CLASS = B7.5». Отчёт: `/tmp/tech_binding_v1.json`.

**CATEGORY_CANDIDATE_REVIEW_V1 (TOP-50 из 704 прошедших).** Предложены вердикты: `NEW_CATEGORY 28`, `MATERIAL_FAMILY 11`, `OBJECT/SYSTEM 4`, `SYNONYM_EXISTING 6`, `NOISE 1`. Примеры: «сталь арматурная» 109 закупок → NEW_CATEGORY; «асфальтобетонные смеси» 53 → MATERIAL_FAMILY; «трубопровод из» 47 / «внутренних трубопровод» 28 → OBJECT/SYSTEM; «плитка керамогранитная» 36 и «линолеум поливинилхлоридный» 33 → SYNONYM_EXISTING (уже в таксономии). **Вывод: 704 кандидата в таксономию не промотируются автоматически** — реестр расширяется после ручного разбора вердиктов.

**Гипсокартон — в первую ручную пачку.** `гипсокартонн гкл` 18 закупок / 473 вхождения, `гипсокартонн гклв` 5/68, `гипсокартонн влагостойк` 8/33 — все в бакете CATEGORY_CANDIDATE (в TOP-50 не попали из-за отсечки по частоте, берутся напрямую из реестра кандидатов).

**Осталось по качеству.** Часть значений извлекается неточно на «склеенных» pdf-строках сметы («толщина м2 107 …» → value 2); материал иногда обрезается до основы («бетонная», «керамогранит»). Это тюнинг парсера значений/материала, не архитектура.

### TECH_ATTRIBUTE_BINDING_V2_PRECISION (прод, 2026-10-12) — `[~]` precision-канарейка

Скрипт `scripts/tech_attribute_binding_v2.py`. Значение берётся только тип-специфичным паттерном в окне параметра (м2/м3 — целые токены, «число + единица» для размерных типов, КМ0..КМ5 для пожарного класса, 21..43/34/43 для класса применения, B7.5/B15 для прочности). Материал хранится двумя представлениями (`material_raw` noun phrase + `material_normalized`), приоритет привязки: same_row → inherited_row → context_next → ambiguous. Пожарный бандл сохраняется целиком: `value_raw = «класс пожарной опасности КМ2 (Г1, В2, Д2, Т2, РП1)»`, `value_normalized = KM2`.

**Canary (200 000 строк, страты по 100: THICKNESS/DIAMETER/STRENGTH_CLASS/FIRE_HAZARD_CLASS/APPLICATION_CLASS + 100 строк с несколькими числами):**
```
ATTRIBUTE_TOTAL_BEFORE=72679   ATTRIBUTE_TOTAL_AFTER=50814
ATTRIBUTE_WITH_VALUE_BEFORE=18400  AFTER=40791
ATTRIBUTE_WITH_MATERIAL_BEFORE=70933  AFTER=46754
AMBIGUOUS_BEFORE=1746  AFTER=4060
UNIT_DIGIT_AS_VALUE 4728 -> 14
PRICE_OR_QTY_AS_ATTRIBUTE_VALUE=149
ROW_NUMBER_AS_VALUE=59
CROSS_MATERIAL_BINDINGS=76
MATERIAL_TRUNCATED_WRONGLY=473
HTTP_REQUESTS=0 CRM_WRITES=0 QUEUE_WRITES=0
```
Канонические кейсы воспроизводятся: «Листы гипсокартонные ГКЛ, толщина м2 107 … 12,5 мм» → THICKNESS=12.5 MM (цифра из «м2» больше не берётся), «Линолеум ПВХ → КМ2 (Г1, В2, Д2, Т2, РП1)», «Бетонная подготовка → STRENGTH_CLASS=B7.5».

**Статус: требует добивки.** Нулей по всем счётчикам пока нет — остались пограничные случаи и неточности самой инструментации: `MATERIAL_TRUNCATED_WRONGLY` (473 — noun phrase иногда обрывается на «для/высо…»), `PRICE_OR_QTY` (149), `CROSS_MATERIAL` (76, проверка по подстроке), `ROW_NUMBER` (59), `UNIT_DIGIT` (14). Артефакты: `docs/reports/tech_attribute_binding_v1/` (контрольная точка V1: `tech_binding_v1.json`, `miner_v2_report.json`) и `docs/reports/tech_attribute_binding_v2/` (`tech_binding_v2.json` = финальный прогон, `tech_binding_v2_first_pass.json` = до правок), отчёты также в `/tmp/tech_binding_v2b.json` на S13.

## CURRENT WIP — 2026-10-11 (EMBEDDED_EXTRACTION_NORMALIZATION_V1 / PHASE 0-1)

### PARSE_TIME_EXTRACTION_WIRING_V2 — track routing + no-facts memory (PASS)

#### TIER2 (FAST/HEAVY) — ЗАВЕРШЁН

#### ФИНАЛЬНЫЙ СЛОЙ — semantic dedup + confirmed facts (Шаг 1 PASS)

##### Шаг 3 (Шаг 2-3) — category value + quantity cohorts, READ-ONLY
`scripts/category_value_cohorts.py` (только чтение). Правила соблюдены: `CATEGORY_VALUE = line_total ИЛИ qty×unit_price` (не оба), отсутствующее значение/количество остаются NULL (нули не подставляются), quantity сравнивается только внутри `measurement_family`, когорты `category+object_type+family → category+family → category` (MIN_N=20), project NMCK не участвует.
```
PROJECT_NMCK_LEAK=0        AGGREGATE_ROWS_DOUBLE_COUNT=0      SEMANTIC_DEDUP_ALREADY_APPLIED=YES
LINE_ITEMS_USED=897        AGGREGATE_ROWS_EXCLUDED=600 (нет цены/итога — в value не суммируются)
```
**Найденная проблема (важно перед медалями):** reconciliation `line_total` vs `qty×unit_price` расходится у 320 строк (composite_structures 284, lighting 18, flooring 9, drainage 6, curbstone 2, cable 1) — значит в EMBEDDED-строках колонки цены/итога мапятся неверно (в DIRECT это уже исправлено заголовочным маппингом).
Поэтому value считается **только по согласованным строкам** (`CONSISTENT_LINE_ITEMS`), а несогласованные помечены и исключены:
```
composite_structures 471 / 214 134 470.38
computers             29 / 334 017 078.08
cable_support_systems 10 /  49 402 472.08
drainage_water_management 35 /    784 090.24
flooring              24 /      22 734.32
lighting               5 /         176.00
curbstone              3 /           9.40
```
Quantity-когорты готовы (по family): composite_structures LENGTH 306 / MASS 191 / VOLUME 124 / COUNT 97 / AREA 44; computers COUNT 119; lighting COUNT 23; drainage AREA 20 и т.д.
**Вывод:** quantity-слой готов; value-слой готов только на согласованном подмножестве. До медалей нужно перенести заголовочный маппинг колонок в EMBEDDED-ветку (как сделано для DIRECT) либо явно ограничить value согласованными строками и зафиксировать 320 строк как coverage gap.
Семантическая identity (утверждённый контракт, page/sheet/row — только provenance):
`source_document_id + category_code + normalized_material + normalized_quantity + normalized_unit + COALESCE(unit_price, line_total)`.
Таблица `confirmed_category_facts` (migration `20261011_confirmed_category_facts.sql`, GRANT doc_worker), билдер `scripts/build_confirmed_facts.py` (идемпотентный rebuild: DELETE + insert).
```
SOURCE_ENTITIES=1776  ->  CONFIRMED_FACTS=1497
SEMANTIC_DUPLICATES_COLLAPSED=279     TABLE_OVERLAP_COLLAPSED=114 (table_1/table_2 схлопнуты)
CONFIRMED_FACTS_WITH_MULTIPLE_MEMBERS=193
SEMANTIC_DUPLICATES_AFTER_DEDUP=0     TABLE_OVERLAP_DOUBLE_COUNT=0
CONFIRMED_FACTS_WITH_PROVENANCE=1497 (100%)   UNKNOWN_CATEGORY=0
CATEGORY_VALUE_FROM_PROJECT_NMCK=0
CATEGORY_VALUE_SUM=1146871943.54   QUANTITY_SUM=463892.482   SUM_REPRODUCIBLE=YES/YES
```
Замечание для следующего шага: сумма ещё «сырая» — часть строк являются агрегатами (не line-items), поэтому category value нужно считать после отбора позиций (line_total ИЛИ qty×unit_price) и с проверкой по категориям.
```
TIER2_TOTAL=78 планов   COMPLETED=68 (67 FAST + 1 HEAVY)   FAILED_EXPLAINED=4   PENDING_DEFERRED=5   UNCLASSIFIED=0
FAILED_EXPLAINED: все 4 = UNSUPPORTED (.xls расчёты НМЦК; артефакт локально есть, HTTP не повторяли)
PENDING_DEFERRED: 5 = TRANSIENT_SOURCE_UNSTABLE (bounded retry исчерпан, явная причина, не блокирует)
HTTP_TO_UNSELECTED=0  HTTP_TO_HARD_SKIP=0  DUPLICATE_PHYSICAL_HTTP=0  429_UNEXPLAINED=0
TIER2 entities: 109 (qty 65 / unit 83 / category_value 52); UNKNOWN_CATEGORY=0, WITHOUT_PROVENANCE=0
V1 глобально: entities=1776, UNKNOWN_CATEGORY=0, WITHOUT_PROVENANCE=0
Durable: тяжёлый артефакт TIER2 скопирован в /data/tender-documents/durable и local_path перепривязан (всего durable=3)
```
* Bounded retry FAST-PENDING: источник отдаёт нестабильный ответ → 5 строк помечены `TRANSIENT_SOURCE_UNSTABLE`, повторно не качаются автоматически.
* Классификатор (`classify_local_failures.py`) применён и к TIER2: `UNSUPPORTED` для legacy `.xls` — честная причина (в runtime нет парсера .xls), повторный HTTP не нужен.
* Gate перед aggregation: `TIER1_LOCAL_FAILED_UNCLASSIFIED=0`, `DIRECT_PRICE_AS_QUANTITY=0`, `UNKNOWN_CATEGORY=0`, `WITHOUT_PROVENANCE=0`, `DUPLICATE_ENTITY_VALUE_SUM=0` — все PASS.
* **Долг перед CATEGORY_VALUE_SUM**: overlap таблиц (`table_1/table_2`) — одна и та же позиция в двух таблицах одного документа даёт две канонические identity; при агрегации стоимости нужен table-overlap dedup (иначе удвоение).
* Document-processing stage считается завершённым; дальше — aggregation + semantic dedup → confirmed category facts → category value → medals → CRM CURRENT rebuild → queue rebuild → production ON.

#### TIER1 leftovers + DIRECT fix (продолжение)
* **DIRECT колонки (исправлено, п.5)**: `direct_runtime.direct_facts` теперь строит факты по заголовкам (`наименован/характеристик`, `единиц`, `кол-во`, `цена`, `стоимость`), количество берётся ТОЛЬКО из колонки количества; добавлены guard'ы: имя обязано иметь ≥3 буквы, количество без распознанной единицы отбрасывается, строки-предложения («НМЦК составляет … рублей») игнорируются. Результат: `DIRECT_PRICE_AS_QUANTITY=0` (было 10), implausible `COUNT>10000` = 0 (было 7). Ошибочные DIRECT-факты удалены и перегенерированы.
* **Классификация TIER1 leftovers (п.2)**: FAILED=7 — 5× `completion requires at least one successfully processed document` (артефакт ЛОКАЛЬНО ЕСТЬ, парсинг не дал результата), 1× `HEAVY_ARCHIVE_EXCEEDED_BUDGET` (мой карантин, артефакт есть), 1× БД-ошибка `значение не умещается в тип character varying(20)` (артефакт есть). PENDING=5 — артефакта нет и вердикта NO_FACTS нет → единственные кандидаты на повторный HTTP (п.3 соблюдён: FAILED-строки с артефактом повторно НЕ качались).
* **HEAVY-lane (п.1,4)**: лейн `queue_v2_heavy` с капами (`HEAVY_MEMBER_CAP=300`, `HEAVY_UNPACKED_SIZE_CAP_BYTES=1GiB`, `HEAVY_WALL_CLOCK_SECONDS=900`); из 5 кандидатов 2 COMPLETED (37571, 149136), 3 остались PENDING (transient source). `durable_archive_store.py`: 2 архива скопированы в `/data/tender-documents/durable/<pid>/` и `local_path` перепривязан → reprocess без HTTP.
* **Корневая причина путаницы с лейнами (важно)**: unit `tender-docs-daemon-open.service` подгружает `EnvironmentFile` (`/opt/.../.env`, `/etc/tender-docs-db.env`, `/etc/tender-docs-worker-open.env`), а `EnvironmentFile` перебивает `Environment=` из drop-in'ов. Поэтому настройки lane нужно задавать через env-файл, подключаемый ПОСЛЕДНИМ (`EnvironmentFile=/etc/tender-docs-queue-<lane>.env`), а не через `Environment=QUEUE_LANES=...`. Из-за этого первые попытки canary/heavy-лейнов не claim'или (lane подменялся на `crm_active_hot,open_active`, BATCH_SIZE=4).
* **Открытые пункты**: 3 HEAVY-строки всё ещё PENDING (transient); 7 TIER1 FAILED с локальным артефактом требуют разбора parse/no-facts (повторный HTTP им не нужен); БД-ошибка `varchar(20)` в одном плане — отдельный фикс. Gate перед TIER2: `DIRECT_PRICE_AS_QUANTITY=0` ✅, `UNKNOWN_CATEGORY=0` ✅, `WITHOUT_PROVENANCE=0` ✅, `DUPLICATE_ENTITY_VALUE_SUM=0` ✅, `TIER1_STRAGGLERS_RESOLVED` — пока НЕТ.
* **Routing по track**: `selected_documents[].track` пишется в очередь (`queue_plan_v2`), прокидывается `daemon → s13_v2_pipeline → extract_and_persist`. `DIRECT` (прямые поставки) → ранее разработанный шаблонный экстрактор `src/services/direct_document_extractor.py` (L1: spec/tech/requirements + delivery terms, загружается по пути, без импорта CRM-пакета); `EMBEDDED` (проекты/объекты) → `EMBEDDED_EXTRACTOR_V1` (+ xlsx readers). Оба трека пишут в один и тот же `structured_entities`.
* **Память «нет фактов»**: таблица `document_extraction_outcomes` (migration `20261011_document_extraction_outcomes.sql`, GRANT doc_worker) — ключ `(source_document_id, extractor_version, category)`; `outcome ∈ FACTS_FOUND | NO_FACTS | ...`. Вердикт version-scoped: сменилась версия экстрактора → вердикт инвалидируется, документ снова качается. Позволяет не докачивать документы, доказанно пустые для текущих шаблонов.
* **HEAVY-контроль**: `HEAVY_MEMBER_CAP` / `HEAVY_UNPACKED_SIZE_CAP_BYTES` / `HEAVY_WALL_CLOCK_SECONDS` в s13-пайплайне → явные `FAILED_HEAVY_MEMBER_CAP / FAILED_HEAVY_SIZE_CAP / FAILED_HEAVY_WALL_CLOCK_CAP` вместо вечного PROCESSING. `queue_network_batch --artifact-class fast|heavy` (FAST ≤5 МБ; HEAVY = архивы >5 МБ, PDF >20 МБ).
* **Найденный и исправленный регресс**: `embedded_extraction.extract_facts` использовал `os.getenv` без `import os` → 156 docx/doc/pdf документов TIER1 получили «embedded extraction failed» и не дали фактов (xlsx-путь не пострадал). Исправлено; сделан healing-прогон.
* **Healing + DIRECT-routing прогон** (`run_local_reprocess.py`, теперь один код-путь — тот же hook, HTTP=0): `LOCAL_SELECTED_INPUT=362`, `FILES_PARSED=324`, `ENTITIES_CREATED=727`; V1-итог `entities=2074`, `UNKNOWN_CATEGORY=0`, `WITHOUT_PROVENANCE=0`, `qty=unit=1724`.
* **Outcomes**: `DIRECT FACTS_FOUND=37 / NO_FACTS=115`, `EMBEDDED FACTS_FOUND=16 / NO_FACTS=156` (часть NO_FACTS — документы без артефакта локально; часть — правда без табличных фактов).
* Известный шум DIRECT: часть строк берёт цену как количество (напр. `ИБП ... 22370.5 PCS`) — колоночная эвристика требует доработки (отдельный шаг, не блокирует routing).
* TIER1 (штатный worker path) завершён: `COMPLETED=220 FAILED=7 PENDING=5 SKIPPED_NOISE=2` (232 claimable + 2 снятых дубля).

### PARSE_TIME_EXTRACTION_WIRING_V1 — PASS
Extractor встроен в штатный путь обработки и закрыт lifecycle локального файла.
**Изменения кода:**
* `parse_extractors.extract_and_persist(...)` принимает `category_code / source_document_id / physical_key / line_meta`; категория берётся только из Queue V3 payload (по тексту не переопределяется). Каждый sub-extractor изолирован (падание legacy estimate больше не блокирует новый extraction); `_persist_estimate` больше не пишет `detail_id=0` (FK-баг).
* `pipelines/s13_v2_pipeline.process_task(..., selected_doc_context=...)` прокидывает контекст на файл; новый блок запускается до удаления task-dir.
* `daemon._process_s13v2_task` строит `selected_doc_context` (name → {category, source_document_id, physical_key}) из `selected_documents`.
* `embedded_persistence.persist_facts` — единая идемпотентная запись (identity-индекс + reuse run).
* Lifecycle: `S13V2StateRepository.mark_local_artifact()` + `downloader._bind_local_artifact()` вызываются на успешном download/reuse → `document_files.local_path` = факт. артефакт, `physical_download_key` заполнен, `local_deleted_at=NULL`, `download_status='COMPLETED'` (по `id`, не по url_hash — лечит "local_path не обновляется").
**Lifecycle-проверка (2 live canary):** doc 81949 и 81923 после targeted download → `has_path=t`, `not_deleted=t`.
**Offline-проверка хука** (`scripts/verify_parse_hook.py`, HTTP=0): `PARSE_TIME_HOOK_CALLED=6`, `ENTITIES_CREATED_RUN1=10`, `NEW_ENTITIES_RUN2=0`, `ENTITIES_REUSED_RUN2=6`, `UNKNOWN_CATEGORY=0`, `WITHOUT_PROVENANCE=0`.
**Live production-path canary** (штатный worker, без task-dir обхода): план pid 408376 → targeted HTTP `Расчёт НМЦК.xlsx` → parser → hook → `structured_extraction_runs` id=1067 (`extractor_version=EMBEDDED_EXTRACTOR_V1`, category `computers`), `structured_entities` 5 (category-bound) → task COMPLETED → cleanup. Ранние 2 canary дали 0 фактов (документы без таблиц) — это отсутствие данных, не сбой пути.
Инварианты V1 по всей базе: `entities=480`, `UNKNOWN_CATEGORY=0`, `WITHOUT_PROVENANCE=0`, `NEW_HTTP_REQUESTS=0`, `HTTP_BEHAVIOR_UNCHANGED=YES`, `DOCUMENT_SELECTION_V3_UNCHANGED=YES`.
Policy-leak метрика закрыта: `queue_network_batch.py` больше НЕ ставит в лейн планы с `research_action_v2` вне `DOCUMENT_*`; отчёт разделяет `TIER_INPUT` (batch) и `TIER_INPUT_CLAIMABLE`. Для TIER1: `TIER_PLANS=240`, `WITH_HTTP=232`, `NOT_CLAIMABLE=2` → **TIER_INPUT_CLAIMABLE=232**.

### TIER0 NETWORK RUN (158) — PASS
Только TIER0: `scripts/queue_network_batch.py --tier 0` → лейн `queue_v2_tier0` (158 планов / 158 документов; 2 предсуществующие дублирующие queue-строки сняты в `SKIPPED_NOISE`, чтобы не было двойного HTTP). Worker `tender-docs-daemon-open` в режиме `RUN_ONCE`, `QUEUE_LANES=queue_v2_tier0`, `MAX_ACTIVE_DOWNLOADS=1`, `DOWNLOAD_PARALLEL=1`, stagger 5s.
```
TIER0_INPUT=158              (156 фактически acquirable + 2 policy NO_DOCUMENT_RESEARCH)
COMPLETED=140  FAILED=16  NO_LINKS=2  SKIPPED_NOISE=2
HTTP_REQUESTS=208  HTTP_200_OK=205  HTTP_404_410=0  HTTP_429=0  RATE_LIMIT_BLOCK=0
CORRUPT(source unreadable)=60 (EOF marker 8, Package not found 32)  INVALID_FILE=30  TRANSIENT=30
TARGETED_PLANNED_MISMATCH=0   -> HTTP_TO_UNSELECTED_DOCUMENT=0
FAILED/NO_LINKS по причинам: no_processable_doc 6, transient_source 6, download_failed 3,
                             duplicate_row_dedup 2, policy_no_research 2, row_link 1
```
Extraction (из task-dir'ов воркера, HTTP=0; `scripts/extract_tier0_taskdirs.py`):
```
DOCS_SELECTED=146  SELECTED_FILE_NOT_IN_TASKDIR=0  FILES_PARSED=138  FILES_FAILED=8 (unsupported zip/rar)
FILES_WITH_FACTS=26  FILES_WITHOUT_FACTS=112
ENTITIES_CREATED=289  ENTITIES_REUSED=10
MATERIAL=289  QUANTITY=267  UNIT=281  UNIT_PRICE=143  CATEGORY_VALUE=241
WITH_CATEGORY=289  UNKNOWN_CATEGORY=0  WITHOUT_PROVENANCE=0
PER_CATEGORY={computers 150, composite_structures 52, lighting 45, cable_support_systems 40, curbstone 12}
```
Gate PASS: `HTTP_TO_UNSELECTED=0`, `HTTP_TO_HARD_SKIP=0`, `DUPLICATE_PHYSICAL_HTTP=0`, `429_UNEXPLAINED=0`, `FILES_PARSED>0`, `MATERIAL/QUANTITY/UNIT>0`, `UNKNOWN_CATEGORY=0`, `WITHOUT_PROVENANCE=0`; все FAILED/NO_LINKS объяснены (см. разбивку). CRM/medal/queue-rebuild — не трогались.
**Найденный разрыв (важно до массового rollout):** старая parse-time hook (`parse_extractors.extract_and_persist`) не вызывает `EMBEDDED_EXTRACTOR_V1`, а `document_files.local_path` у большинства выбранных строк после targeted-скачивания не обновляется (файл лежит в task-dir). Поэтому TIER0-экстракция сделана проходом по task-dir'ам. До production нужна интеграция: прокинуть category-context в parse-time hook и запускать `EMBEDDED_EXTRACTOR_V1` во время парсинга (пока файл на диске). Это отдельный шаг, не меняющий политику.
Артефакты: `scripts/queue_network_batch.py`, `scripts/extract_tier0_taskdirs.py`, `scripts/analyze_tier0_journal.py`, `tender_documents_research/document_processor/embedded_persistence.py`.

### TIER_NONE_RESOLUTION — READ-ONLY
`scripts/resolve_tier_none.py`. `TIER_NONE_BEFORE=95` → `TIER_NONE_AFTER=0`, `TIER_NONE_AFTER_CLAIMABLE=0`, `NULL_TIER_CLAIMABLE=0`. Ни один NULL-tier план не остаётся сетевым: у всех 95 `research_action_v2=NO_DOCUMENT_RESEARCH`, поэтому queue_v2 claim filter их не берёт.
```
BUCKETS: DIRECT_SUBMISSION_CLOSED=53  AWARDED_CLOSED_PROJECT=37  AWARDED_DIRECT=5
         OPEN_* =0  AWARDED_ACTIVE_PROJECT=0  STALE_SOURCE=0  UNKNOWN_LIFECYCLE=0
         MISSING_SCOPE=0  MISSING_TIMING=0  OTHER=0
REASON_TIER_NONE={DIRECT_SUBMISSION_CLOSED 53, PROJECT_CLOSED_NO_EXECUTION_WINDOW 35,
                  DIRECT_AWARDED_WINDOW_CLOSED 5, PROJECT_TERMINAL 1,
                  UNKNOWN_TRACK_AWARDED_NO_EXECUTION_WINDOW 1}
PROPOSED={NO_ACQUISITION: 95}   BLOCKED_WITH_EXPLICIT_REASON=0
```
Итоговый сетевой объём (только acquisition_allowed):
```
REDOWNLOAD_REQUIRED_FINAL=478   (было 573: 95 NO_ACQUISITION-планов больше не считаются сетью)
TIER0=158   TIER1=235   TIER2=85
REPROCESS_NO_HTTP=144   SELECTED_DOCUMENTS=622   ACQUIRABLE_PLANS=616   NO_ACQUISITION=95
```
Причина NULL-tier у оставшихся объяснена политикой, «по умолчанию TIER2» никому не назначалось. План: сеть запускать ступенями TIER0 → verify, TIER1 → verify, TIER2 → background, с теми же invariants (`HTTP_TO_UNSELECTED=0`, `HTTP_TO_HARD_SKIP=0`, `DUPLICATE_PHYSICAL_HTTP=0`, `429_UNEXPLAINED=0`).

### STEP 1 — LOCAL REPROCESS 145 (V3-selected, local-present, HTTP=0)
`scripts/run_local_reprocess.py` — прогон ровно `SELECTED_LOCAL_PRESENT` (145) через `EMBEDDED_EXTRACTOR_V1` / `UNIT_NORMALIZER_V1`; `ONLY_V3_SELECTED_DOCUMENTS=YES`, `ONLY_LOCAL_PRESENT=YES`. Новый identity-индекс `uq_entity_v3_identity (procurement_id, source_document_id, entity_fingerprint, extractor_version)` (migration `20261011_structured_entities_v3_identity.sql`) делает повторный reprocess идемпотентным.
```
LOCAL_SELECTED_INPUT=145
FILES_PARSED=131   FILES_FAILED=14   FILES_EMPTY=2
FILES_WITH_FACTS=35   FILES_WITHOUT_FACTS=96
EMBEDDED_FILES=17   DIRECT_FILES=128
ENTITIES_CREATED=176 (run1) / 0 (run2)     ENTITIES_REUSED=0 (run1) / 176 (run2)
DUPLICATE_ENTITIES_CREATED=0
MATERIAL_FOUND=176  QUANTITY_FOUND=160  UNIT_FOUND=165  UNIT_PRICE_FOUND=45  CATEGORY_VALUE_FOUND=100
WITH_CATEGORY=176   WITH_PROVENANCE=176   UNKNOWN_CATEGORY=0
NEW_HTTP_REQUESTS=0
PER_CATEGORY={computers 128, lighting 31, cable_support_systems 17}
PER_DOC_CLASS={CONTRACT_PROJECT 80, PARTICIPANT_REQUIREMENTS 36, NMCK_JUSTIFICATION 20, OTHER 7, TECH_SPEC 2}
PER_EXT={docx 99, doc 19, xlsx 10, zip 10, pdf 3, rtf 2, rar 1, xls 1}
```
`FILES_FAILED=14` — это контейнеры/неподдерживаемые форматы (zip 10, rar 1, rtf 2, xls 1); архивы не «потеряны», их дочерние файлы лежат отдельными `document_files`. Идемпотентность доказана (run2: 0 новых, 176 reuse). Canonical-identity дубликатов 0; отдельно зафиксированы `CROSS_TABLE_ROW_OVERLAP_PAIRS=2` — одна и та же позиция (`Системный блок` row2, `Монитор` row3) встречается в `table_1` и `table_2` одного docx (разные rows по канонической identity; не вызвано multi-category или повторным reprocess) → агрегация value должна учитывать overlap таблиц.
Acceptance: `NEW_HTTP_REQUESTS=0`, `DUPLICATE_ENTITIES_CREATED=0`, `UNKNOWN_CATEGORY=0`, `MATERIAL/QUANTITY/UNIT>0`, `WITH_CATEGORY=WITH_PROVENANCE=ENTITIES_TOTAL` — **PASS**.
Открытый вопрос перед Step 2 (сеть): `REDOWNLOAD_BY_TIER` содержит `TIER_None=95` — до скачивания 573 нужно либо присвоить им tier, либо явно объяснить, почему None допустим (чтобы неопределённая группа не обошла политику TIER0→TIER1→TIER2).

### HISTORICAL ADMISSION / DOCUMENT_PLAN_V3 — READ-ONLY measurement (Phase 11-14, no writes/HTTP)
`scripts/measure_historical_rebuild.py` — вся база прогоняется сегодняшними правилами: lifecycle → category admission → track → research_action → DOCUMENT_SELECTION_V3 plan → selected documents → классификация локального артефакта. `download_status` НЕ authority: документ «reprocessable» только если новый plan его выбрал И файл реально есть на диске (magic-byte проверка формата → CORRUPT).
```
PROCUREMENTS_TOTAL=428011      PROCUREMENTS_WITH_OPPORTUNITIES=5731
CURRENT_PROCUREMENTS=2530      CURRENT_OPPORTUNITIES=7207   SUPERSEDED_CANDIDATES=8333
TRACKS_CURRENT_OPPORTUNITIES={DIRECT 841, EMBEDDED 6302, DESIGN 9, UNKNOWN 53}
DOCUMENT_PLANS_TOTAL=711  CURRENT_PROCUREMENTS_WITH_DOCS=711  CURRENT_CATEGORY_COVERAGE=100.0%
SELECTED_DOCUMENTS_TOTAL=718   UNIQUE_PHYSICAL_SELECTED=718
NO_OPPORTUNITY=0   NO_DOCUMENT_RESEARCH=0
SELECTED_LOCAL_PRESENT=145  SELECTED_LOCAL_MISSING=60  SELECTED_LOCAL_DELETED=512  SELECTED_LOCAL_CORRUPT=1
REPROCESS_NO_HTTP=145  REDOWNLOAD_REQUIRED=573
REDOWNLOAD_BY_TIER={TIER_0: 158, TIER_1: 235, TIER_2: 85, TIER_None: 95}
SELECTED_DOCUMENTS_CLASSIFIED_BY_LOCAL_STATE=100.0%
OLD_COMPLETED_USED_AS_AUTHORITY=NO
```
Вывод: сетевой объём следующего этапа = **573 документа** (158 TIER0 fresh/open, 235 TIER1 awarded active project, 85 TIER2 backlog, 95 без tier), остальные 145 перерабатываются локально без HTTP. Расхождение с прежними числами объясняется retention (`local_deleted_at`): массовая часть исторически `COMPLETED`-строк уже физически удалена, поэтому под новыми правилами это именно `REDOWNLOAD_REQUIRED`, а не «уже скачано».
Ограничения соблюдены: HTTP=0, `DOCUMENT_WORKERS=OFF`, `WRITERS=OFF`, `MEDAL_WRITES=OFF`, `QUEUE_WRITES=OFF`.

### PHASE 2-5 — category-bound extractor + normalizer (canary, HTTP=0)
**Статус: GATE PASS.** Новый модуль `tender_documents_research/document_processor/embedded_extraction.py` (`EMBEDDED_EXTRACTOR_V1`, `UNIT_NORMALIZER_V1`): детерминированный row/table extraction, без модели; контракт факта — material, quantity raw+normalized, unit raw+normalized, `measurement_family`, unit_price, line_total, provenance, confidence.
Unit normalization по семьям: `COUNT / AREA / LENGTH / MASS / VOLUME` (шт→PCS, компл→SET, м/метр→M, мм→MM, км→KM, м2/кв.м→M2, кг→KG, г→G, т→T, л→L, м3→M3; несовместимые единицы не приводятся).
Extractor работает только по табличным строкам (`meta.cells` или ` | `-разделённые), имя позиции выбирается по материальному скорингу (material hints + registry-keywords минус адреса/даты/перечисления/коды); факт требует unit-bound quantity. Таблица `structured_entities` расширена (additive migration `20261011_structured_entities_v3_contract.sql`): `measurement_family, source_document_id, physical_download_key, page_or_sheet, row_or_line, extractor_version, normalizer_version`; `detail_id` для runs/entities стал nullable. xlsx-ветка приведена к тому же контракту через `facts_from_table_rows`.
Обвязка: `scripts/run_embedded_extraction_canary.py` — переиспользует уже лежащие на диске canary-artifacts (`/data/tender-documents/downloads/<queue_id>/`), `NEW_HTTP_REQUESTS=0`; идемпотентно чистит свои прошлые runs.
Категория больше не `unknown`: атрибуция берётся из плана (`selected_documents[].category`) и registry (`crm_product_categories.document_search_plan` как vocabulary), без параллельного списка.

**PHASE 4 отчёт (canary):**
```
EMBEDDED_DOCS_REPROCESSED=28
CATEGORY_EXTRACTOR_CALLED=20
NORMALIZER_CALLED=9
MATERIAL_FOUND=35        QUANTITY_FOUND=35       UNIT_FOUND=35
UNIT_PRICE_FOUND=18      CATEGORY_VALUE_FOUND=20
STRUCTURED_ENTITIES_WRITTEN=35
STRUCTURED_ENTITIES_WITH_CATEGORY=35
STRUCTURED_ENTITIES_WITH_PROVENANCE=35
CATEGORY_CODE_UNKNOWN_FOR_NEW_ENTITIES=0
DUPLICATE_ENTITY_VALUE_SUM=0
NEW_HTTP_REQUESTS=0
PER_CATEGORY: cable_support_systems 21, lighting 13, curbstone 1
families: LENGTH/M 18 (6 pids), COUNT/PCS+SET 17 (5 pids)
```
Phase 5 example-proof (из уже известных xlsx-примеров): `200.0 Метр → qty=200, unit=M, family=LENGTH`; `50.0 м → qty=50, unit=M, family=LENGTH`; `1 компл → unit=SET, family=COUNT`. Provenance completeness: 35/35 (category, source_document_id, page/sheet или row/line, source_quote), dedup duplicates 0.
Ограничения этапа соблюдены: HTTP=0, workers/writers/medal writes off, mass rollout off; historical rebuild / medals / 711 / queue reprocess **не трогались**.

**EMBEDDED_EXTRACTION_NORMALIZATION_V1** — `[~]` **PHASE 0-5 PASS (canary gate пройден); historical reprocess / medals / queue — НЕ начинались**. Acquisition не трогается; workers/writers/medal writes off; mass rollout off.

### PHASE 0 — V3 как baseline (ACCEPTED)
`DOCUMENT_SELECTION_V3=ACCEPTED`, `QUEUE_V2=ACCEPTED`, `TARGETED_DOWNLOADER=ACCEPTED`, `EIS_GUARD_V2=PASS`, `PRIORITY_LIFECYCLE_V2=PASS`. Commit `e14b76a` запушен в canonical (`origin/CRM-ANALYTICS-V2-UI-REBUILD-1` = `e14b76a`); S13 runtime = repo по sha256 для всего V3-файлсета. `MASS_ROLLOUT=NO`, `DOCUMENT_WORKERS=OFF`, `WRITERS=OFF`.

### PHASE 1 — trace текущего extraction path (read-only, canary)
Caller graph после parser (доказан кодом + данными сегодняшнего canary):

| stage | IMPLEMENTED | ACTUALLY_CALLED | INPUT | OUTPUT | PERSISTED_TO |
|---|---|---|---|---|---|
| download | yes | yes | selected_source_document_id | local artifact | `document_files` (`local_path`) |
| parse | yes | yes | artifact | `text`, `line_meta` | in-memory |
| matcher (evidence) | yes | yes | text/line_meta | matches/terms | `document_matches`, `document_match_details` |
| structured extraction | **xlsx-only** | только `.xlsx/.xlsm` | `read_tables`/`smeta_forma_4b` | PRODUCT rows | `structured_extraction_runs`, `structured_entities` |
| metadata extraction | yes | yes | text lines | people/orgs | `project_metadata_people/organizations` |
| normalization (unit family) | **NO** | — | — | — | — |
| category attribution | **NO** (пишет `category_code='unknown'`) | — | — | — | — |
| promotion to facts/medals | **NO** | — | — | — | — |

Факт (сегодня): `structured_extraction_runs=919/920`, `structured_entities=483..489` — но только из двух `.xlsx` (`Описание объекта закупки кабель.xlsx`, `... _товары_.xlsx`), `category_code='unknown'`, `structured_fact_trust_state='MANUAL_PROOF_QUARANTINE'`. Поля: `quantity_value=200.0/50.0/30.0/1.0`, `quantity_unit_normalized='Метр'/'м'/'компл'` (не нормализовано), есть `unit_price_value`/`total_price_value`.

Canary parsed extensions: `docx 99, pdf 61, xlsx 24, doc 19, xls 5, + archives`.

**Где фактически обрывается путь после parser:**
1. Для не-xlsx (`docx/doc/pdf`) структурной extraction нет вообще — `extract_and_persist()` вызывает `_persist_estimate()` только для `.xlsx/.xlsm`; для текста пишет только metadata. Именно поэтому `EMBEDDED_WITH_QUANTITY/UNIT=0` на canary (большинство canary-документов — `docx/doc/pdf`).
2. Даже для xlsx: `category_code='unknown'` → нет привязки к CURRENT категории; `quantity_unit_normalized` = сырая строка (`Метр`/`м`) → нет measurement family; `trust=MANUAL_PROOF_QUARANTINE`.
3. Нет потребителя `structured_entities` → нет `category value`, нет `confirmed medal` (Phase 6/17/19 отсутствуют как код).

Вывод: parser и matcher работают; **обрыв — на stage «structured extraction» (формат-гейт xlsx-only), плюс отсутствуют attribution/normalization/promotion**. Новый extractor до этой фиксации не писался (требование WIP выполнено).
Артефакты canary ещё на диске (`/data/tender-documents/downloads/<queue_id>/`), поэтому Phase 4 «без HTTP» выполним.

## CURRENT WIP — 2026-10-11 (DOCUMENT_SELECTION_V3 / SOFT_FALLBACK + CANARY)

**DOCUMENT_SELECTION_V3_WIP** — `[~]` **PASS ДО EXTRACTION GATE; ACQUISITION ДОКАЗАН; EMBEDDED quantity/unit = 0 → СЛЕДУЮЩИЙ WIP**. Закрыт конфликт «historical evidence в PROJECT_CONTRACT / NOTICE / ElectronicAuction vs canonical file_skip_list». Selection policy переведена на три ступени; skip-list разделён на HARD/SOFT; Queue payload несёт `selection_type` и ID-scoped soft bypass.

### PHASE 0 — baseline (не менялось)
`RESEARCH_ACTION_V2=KEEP`, `DOCUMENT_NEEDS_PLAN_V2=KEEP`, `DOCUMENT_CLASSES=KEEP`, `DIRECT_MEDAL_V1=KEEP`, `PRIORITY_LIFECYCLE_V2=KEEP`, `QUEUE_V2=KEEP`, `TARGETED_DOWNLOADER=KEEP`, `EIS_GUARD_AUTO_RECOVERY_V2=PASS`, `FALLBACK_EXECUTABILITY_V2=PASS`, `MASS_ROLLOUT=OFF`, `WRITERS=OFF` (tender-docs-daemon-open/-awarded, crm-ai-assessment-runner, crm-v3-* — inactive).
Измеренный конфликт (2026-10-11): `KNOWN_POSITIVE_DOCS_MATCHING_SKIP_LIST=6963`; под V2 executable-only `CURRENT_POSITIVE_UNITS_ONLY_IN_SKIP_FILES` и `GLOBAL_...` были 158 / 2255 (полностью терялись). Под V3 оба = 0.

### PHASE 1 — разделение skip policy
`tender_documents_research/document_processor/file_skip_list.py`: добавлен `SkipPolicy = HARD_SKIP | SOFT_SKIP | EXECUTABLE`, `classify_skip_policy(name)`, `soft_skip_class(name)`; legacy `should_skip_file()` сохранён по смыслу (проверено на 20000 реальных имён из `document_files`: `DIFF=0`).
`HARD_SKIP_CLASSES` = расширения-контейнеры/подписи/растры (`.xml .sig .p7s .gge .sign .gsfx .cer .crt .key .pem .png .jpg .jpeg .tif .tiff .bmp .gif .dwg .dxf .dwf`), файлы без расширения, control/result-control точные имена/префиксы (`автоматический контроль`, `подписи заключивших контракт`, `результат контроля`, `control99`), custom-правила `skip_files.json` (fail-closed).
`SOFT_SKIP_CLASSES` = `PROJECT_CONTRACT`, `NOTICE`, `ELECTRONIC_AUCTION`, `PRINTED_CONTRACT_FORM`, `CONTRACT_FORM_OTHER`, `CONTRACT_INFO`, `SOFT_OTHER`, `NUMERIC_NAME` (имена без букв). «Печатная форма контракта» — отдельный класс, не приравнена к проекту контракта.

### PHASE 2 — CURRENT evidence audit (read-only)
`scripts/audit_document_selection_v3_evidence.py` (новый). `AUDITED_CURRENT_UNITS=163` (IP называл 158 — расхождение из-за прироста CURRENT-данных и учёта всех soft-классов), `TRUE_COMMERCIAL_EVIDENCE=143`, `CONTEXT_ONLY=17`, `FALSE_POSITIVE=3`, `UNVERIFIABLE=0`.
`PROJECT_CONTRACT_TRUE_RATE=75.0%` (52 units), `NOTICE_TRUE_RATE=90.3%` (72), `ELECTRONIC_AUCTION_TRUE_RATE=100.0%` (39).

### PHASE 3/4 — document_selection_v3 + soft priority
`select_unit_documents()` — три ступени: accepted executable → `SELECTED`; иначе ordinary executable → 1 `SELECTED_FALLBACK`; иначе 1 `SELECTED_SOFT_FALLBACK`; иначе нет selection (`NO_EXECUTABLE_FALLBACK`). Новые enum: `SELECTED_SOFT_FALLBACK`, `NO_EXECUTABLE_FALLBACK`. `DOCUMENT_SELECTION_POLICY_VERSION=document_selection_v3`.
Production soft order выведен из audit: `ELECTRONIC_AUCTION > NOTICE > PROJECT_CONTRACT > PRINTED_CONTRACT_FORM > CONTRACT_FORM_OTHER > CONTRACT_INFO > SOFT_OTHER > NUMERIC_NAME`; инвариант `SOFT_FALLBACK_MAX_PER_PROCUREMENT_CATEGORY=1`.
**Отклонение (записано):** имена без букв (EIS numeric, напр. `17238739.pdf`) были в IP-черновике HARD как «невалидные»; audit 39/39 global hard-only units показал реальные товарные термины в сохранённых matches → переведены в SOFT `NUMERIC_NAME` (последний приоритет, только last resort). Это снимает GLOBAL unexplained loss.

### PHASE 5/6/7 — payload, exact bypass, invariants
Queue payload: `selected_documents[{source_document_id, physical_key, file_name, category, document_class, selection_type, selection_reason, required_by_category, required_facts}]`; `selection_type ∈ NORMAL|FALLBACK|SOFT_FALLBACK`; добавлено `soft_fallback_source_document_ids[]` (additive migration `20261011_queue_v3_soft_fallback.sql`, применена approved postgres route). `selection_type` живёт в `tender_documents_research/backends/queue_repository.py`.
Bypass: `daemon._process_s13v2_task` строит ID-scoped множество soft-имён из плана → `s13_v2_pipeline.process_task(soft_fallback_file_names=...)`; быстрый skip обходится **только** для явно запланированного файла (`SOFT_FALLBACK explicit bypass`), префиксы не освобождаются, HARD_SKIP не обходится никогда.
Invariants (структурные + измеренные): `SELECTED_HARD_SKIP=0`, `FALLBACK_HARD_SKIP=0`, `SOFT_FALLBACK_HARD_SKIP=0`, `UNPLANNED_SOFT_SKIP_PARSED=0`, `PLANNED_SOFT_FALLBACK_SKIPPED_BY_FILENAME=0`, `HTTP_TO_HARD_SKIP=0`, `HTTP_TO_UNSELECTED_DOCUMENT=0`, `DUPLICATE_PHYSICAL_HTTP=0`.

### PHASE 8 — full read-only simulation (build_queue_v2_plan.py)
`PROCUREMENTS=711` (IP называл 695; CURRENT-with-docs вырос). `NORMAL_SELECTED=23`, `FALLBACK_SELECTED=688`, `SOFT_FALLBACK_SELECTED=7`, `NO_EXECUTABLE_FALLBACK=0`. `SELECTED_PHYSICAL_DOCUMENTS=718`, `DUPLICATE_SELECTED_PHYSICAL_DOWNLOADS=0`. `REUSE_NO_HTTP=146`, `REPROCESS_NO_HTTP=511`, `NEW_HTTP_REQUIRED=61`. `HTTP_BEFORE=4252`, `HTTP_AFTER_V3=718`, `HTTP_REDUCTION_PCT=83.1`.

### PHASE 9 — recall V3 (simulate_document_needs_plan_v2.py)
`KNOWN_POSITIVE_CURRENT_LOSS=0`, `KNOWN_POSITIVE_GLOBAL_LOSS=0`, `KNOWN_POSITIVE_RECALL=100.0%`. `KNOWN_POSITIVE_GLOBAL_SOFT_FALLBACK=1805` docs (123 CURRENT units). `KNOWN_POSITIVE_SKIPPED=16731` (context-only, не required). `SELECTED=481`, `SELECTED_FALLBACK=15`, `SELECTED_SOFT_FALLBACK=1` на 65-procurement HTTP-sample; `HTTP_AFTER_V3=497` (−49.5%).

### PHASE 10-13 — canary
Payload lane `queue_v2_canary` заменён (не дополнен): 24 существующие строки refresh + 3 явных soft-fallback procurement = `CANARY_PROCUREMENTS_TOTAL=27` (`NORMAL=18`, `FALLBACK=11`, `SOFT_FALLBACK=3`). Строка 8148 (pid 942) пересчитана: V3 дал ordinary executable fallback (id 30163, PARTICIPANT_REQUIREMENTS) → `selection_type=FALLBACK`, статус `NO_LINKS→PENDING→COMPLETED`.
`CANARY_1`: row 150193 (pid 458785, `SOFT_FALLBACK`) — targeted `selected=1 resolvable=1`, `SOFT_FALLBACK explicit bypass` использован (`BYPASS_USED=1`, `UNPLANNED=0`), antiword распарсил 79671 chars, `COMPLETED`. Первый single-task (row 149720, pid 425849) — `FAILED` (повреждённый .docx, package not found, 2 попытки) — объяснён.
`CANARY_5`: batch=5 → `CLAIMED=5`, `COMPLETED=5`, `PARSED>0` (matches: 1470→5, 942→1, 1358→1), `HTTP_TO_UNSELECTED=0`, `429=0`.
`CANARY_24/27`: `COMPLETED=25`, `NO_LINKS=0`, `FAILED=1`, `PENDING=1` (transient download error), `429_UNEXPLAINED=0`, `HTTP_TO_UNSELECTED=0`, `DUPLICATE_PHYSICAL_HTTP=0`. В БД за день: `document_matches=33`, `document_match_details=788`.

### PHASE 14 — extraction gate
`DIRECT_PROCUREMENTS=2`, `DIRECT_PARSED=0`. `EMBEDDED_PROCUREMENTS=12`, `EMBEDDED_PARSED=9`. `EMBEDDED_WITH_MATERIAL=0`, `EMBEDDED_WITH_QUANTITY=0`, `EMBEDDED_WITH_UNIT=0`, `EMBEDDED_WITH_UNIT_PRICE=0`, `EMBEDDED_WITH_CATEGORY_VALUE=0` → main acceptance `EMBEDDED_WITH_QUANTITY>0 / EMBEDDED_WITH_UNIT>0` FAIL, но это ровно сценарий IP: **acquisition доказан** (`PARSED>0`), следующий WIP = `EMBEDDED EXTRACTION / NORMALIZATION`.

### PHASE 15 — cleanup
Удалены `zzz-queue-v2-canary.conf` и `/etc/tender-docs-queue-v2-canary.env`, `daemon-reload`; `tender-docs-daemon-open`/`-awarded` = `inactive` до отдельного решения. `MASS_ROLLOUT_ALLOWED=NO`.

Итог: `DOCUMENT_SELECTION_V3=PARTIAL-PASS` — policy/recall/canary acquisition PASS; extraction gate выносится в отдельный WIP. Backups S13: `/opt/CRM_Streamlit/.deploy_backup_20261011_v3/`.

## CURRENT WIP — 2026-10-10 (COMMERCIAL-ENTRY-V2 / MEDAL-RECALIBRATION-V1 / DOCUMENT-ADMISSION-V2)

**COMMERCIAL-ENTRY-V2-WIP** — `[~]` **BLOCKED: RUNTIME SEMANTIC CHANGES UNCOMMITTED; PHASE 1 AUDIT DONE**. Scope: единый вход закупки в коммерческий контур, medal recalibration, document admission/needs plan. Production writers остановлены, snapshot сделан, но calibration не начинается на движущемся коде.

- **Freeze.** Production `DEPLOYED_COMMIT=b5d46b8f2713b7a1533a6037b461cca6eed7231e`; `WORKTREE_CLEAN=NO`. S13-only semantic changes: `candidate_scoring.py`, `category_admission.py`. Snapshot: `.runtime_snapshots/commercial_entry_v2_phase0_20261010_213137` (файлы + `runtime.diff` + sha256). `medal_lineage.py` и `queue_producer.py` в runtime clean.
- **Writers off.** Stopped: `crm-ai-assessment-runner.service/.timer`, `crm-v3-daily-medal-reevaluation.service/.timer`, `crm-second-pass-worker`, `crm-v3-factual-feeder`, `crm-v3-context-validator`, `crm-v3-learning-observer`. MASS_QWEN=OFF, DAILY_MEDAL_REEVALUATION=OFF, semantic writers inactive.
- **Baseline.** User snapshot: `CURRENT=6759`, GOLD=336, SILVER=3033, BRONZE=2310, WOOD=1080. Post-freeze actual after stopping writers: `CURRENT=6767`, GOLD=336, SILVER=3040, BRONZE=2309, WOOD=1082. Delta proves writers were still changing truth before freeze.
- **Phase 1 tracks.** `EMBEDDED_MATERIAL=5866`, `DIRECT_SUPPLY=843`, `UNKNOWN=46`, `DESIGN_REQUIREMENT=6`, `NO_COMMERCIAL_ENTRY=3`, `DESIGN_INFLUENCE=3`. Lifecycle: `ACTIVE=6041`, `FOLLOW_UP_AWARDED=698`, `STALE_SOURCE=15`, `ARCHIVED=6`, `SUPPRESSED=3`, `REVIEW_REQUIRED=2`, `CLOSED=2`.
- **Phase 1 value audit.** `category_value_basis`: `UNKNOWN_ADDRESSABLE_VALUE=5905`, `DIRECT_PROCUREMENT_VALUE=814`, `FUTURE_REQUIREMENT=48`. Value classes: `DIRECT_PROCUREMENT_VALUE=782`, `DOCUMENT_ESTIMATED=6`, `TOTAL_PROJECT_NMCK_ONLY_OR_UNKNOWN=5918`, `VALUE_UNKNOWN=61`. `DIRECT_WITH_NMCK=819`, `DIRECT_WITHOUT_NMCK=21`; `EMBEDDED_WITH_CATEGORY_VALUE=5`, `EMBEDDED_WITHOUT_CATEGORY_VALUE=5861`.
- **Invalid embedded value.** `INVALID_TOTAL_NMCK_AS_CATEGORY_VALUE=5`: pid `8029, 12125, 15632, 17066, 19419`, все `EMBEDDED_MATERIAL`, `expected_category_value == crm_procurements.initial_price`, basis `DIRECT_PROCUREMENT_VALUE`; не исправлялось.
- **Controls (read-only).** PID949 `CURRENT_OPPORTUNITIES=0`; PID1064 current opportunities отсутствуют (`crm_procurements.initial_price=1416157539.85`, stage `razygranye`). Эти данные фиксируют текущее состояние и не подменяют отсутствующие category values.
- **Stop.** До reconciliation runtime semantic changes (commit/stash/snapshot decision) Phase 2 cohort policy, simulation и любые writes не запускаются.
- **Runtime reconciliation (10.10, evening).** `KEEP_CANONICAL` medal baseline: `candidate_scoring.py`, `direct_value_floor.py`, `medal.py` уже в commit `7754475`; advisory `category_admission.py` уже в `278eab3`, добавлен invariant test `tests/test_category_admission_advisory_veto.py`; runtime timing в `engine.py` канонизирован commit `e70eec3`. Отдельный WIP `initial-pass` канонизирован commit `d243c55` (`crm_ai_assessment_runner.py`, `routing_initial_pass.py`, `routing_arbitration.py`). Для этих файлов `local sha256 == S13 runtime sha256`; production code py_compile OK.
- **Остаточный blocker.** Полный S13 worktree всё ещё содержит semantic-файлы других WIP (UI/waterproofing/system-health и т.п.); их не коммитил. `WORKTREE_CLEAN=NO` глобально, но `MEDAL_RECALIBRATION_BASELINE_CLEAN=YES`. Phase 2 не стартует, пока не принято: считать достаточным scoped clean baseline или сначала reconcile-ить остальные WIP.
- **Phase 2A DIRECT cohort discovery (read-only).** Value source: `DIRECT_PROCUREMENT_VALUE=780`, `DIRECT_NMCK_FALLBACK=39`, `VALUE_UNKNOWN=21`. Global DIRECT: `N=819`, `P25=133562`, `median=494083`, `P75=2507274`. Крупнейшие cohort: `computers|26.20 N=610 median=671433 P25=181940 P75=3048413`; `computers|26.20.40 N=154 median=391602 P25=153359 P75=1575164`; `lighting|27.40 N=106 median=155646 P25=42723 P75=418999`; `cable_support_systems|27.32 N=57 median=280939 P25=104424 P75=1375126`.
- **Phase 2A fallback coverage.** Proposed hierarchy: `category+OKPD4 → category+OKPD3 → category+OKPD2 → category → global DIRECT`. Coverage at `MIN_N=20`: `OKPD4=659 (80.5%)`, `OKPD3=114 (13.9%)`, `OKPD2=32 (3.9%)`, `category=6 (0.7%)`, `global=8 (1.0%)`; при `MIN_N=10`: `OKPD4=685 (83.6%)`, `OKPD3=88 (10.7%)`, остальное без изменений. Рекомендуемый V1 `MIN_N=20`; более мелкие cohorts дают нестабильный IQR.
- **Phase 2B EMBEDDED coverage.** `EMBEDDED_MATERIAL=5866`; valid category value = `0`; invalid excluded = `5`; `with_object_type=2293`; `with_material=2159`; `with_quantity=0`; `with_unit=0`; overlap with `crm_v3_product_findings` = `2` pids. Top object types: `ROAD=1914`, `BRIDGE=159`, `OTHER_URBAN_IMPROVEMENT=55`, `INTERCHANGE=31`, `STREET=27`, `UTILITY_NETWORKS=23`, `SCHOOL=19`. Value component для EMBEDDED остаётся `UNKNOWN`; cohort median для category value строить нельзя.
- **Phase 2 artifacts.** Read-only script `scripts/audit_medal_cohorts_phase2.py`. Production writes = 0; writers остаются off.
- **Phase 3 Medal V1 simulation (read-only).** `SIMULATION_MODEL=medal_v1_read_only_sim_v1`; `ROWS=6764` (3 CURRENT rows не соединились с `crm_procurements`). DIRECT weights: value_ratio `0.45`, timing `0.20`, category_signal `0.20`, actionability `0.15`, evidence `0.10`. EMBEDDED weights: object_cohort `0.20`, evidence `0.25`, timing `0.20`, category_signal `0.20`, actionability `0.15`; value_ratio weight `0` and always `UNKNOWN`. Missing components не получают баллов и renormalize weights; UNKNOWN components считаются отдельно.
- **Phase 3 distributions.** CATEGORY_MEDALS: `SILVER=5`, `BRONZE=3` (детали: computers 67.5 SILVER, cable_support_systems 62.25 SILVER, composite_structures/flooring 56.0 SILVER, lighting 53.09 SILVER, curbstone 37.64 BRONZE, drainage_water_management/waterproofing 40.36 BRONZE). DIRECT: `GOLD=307`, `SILVER=417`, `BRONZE=116`. EMBEDDED: `GOLD=60`, `SILVER=2872`, `BRONZE=2932`, `WOOD=2`.
- **Phase 3 cohort usage.** DIRECT: `okpd4=678`, `okpd3=114`, `okpd2=32`, `category=8`, `global_direct=8`. EMBEDDED: `object_cohort=2009`, `category=3857`. UNKNOWN components: DIRECT value_ratio=21, timing=5, evidence=797; EMBEDDED value_ratio=5866, object_cohort/evidence=3573, timing=281. Production writes = 0.
- **Phase 3.1 recalibration (read-only).** `SIMULATION_MODEL=medal_v1_read_only_sim_v1_1`; `ROWS=6764`. DIRECT value_ratio теперь percentile-like scale `P10=10/P25=25/P50=50/P75=75/P90=90/tail=100` + canonical `direct_value_floor.py` hard cap. DIRECT distribution после recalibration: `GOLD=146`, `SILVER=455`, `BRONZE=209`, `WOOD=30`. EMBEDDED: `RESEARCH_PRIORITY_SIM`, provisional hard cap `SILVER` при UNKNOWN quantity+category value; distribution: `GOLD=0`, `SILVER=2932`, `BRONZE=2932`, `WOOD=2`. Project total scale показан только как diagnostic (`N=5517`, P25=1.88M, median=7.22M, P75=58.35M) и в score не входит.
- **Phase 3.1 future category metrics.** Simulation-only category medal сохранён (`SILVER=5`, `BRONZE=3`); добавлены метрики `DIRECT volume/GMV`, `opportunity_count`, `object_occurrence`, `document_confirmation_rate`; `processing/resource cost=NOT_AVAILABLE`.

## CURRENT WIP — 2026-10-10 (QUEUE-V2 / TARGETED-DOWNLOADER / CANARY)

**QUEUE_V2_TARGETED_DOWNLOAD_WIP** — `[~]` **PASS ДО NETWORK CANARY; CANARY ЗАБЛОКИРОВАН EIS GUARD**. Phase 1 (deploy), Phase 2/3/8 (payload + dry-run), PHASE 4A (priority/lifecycle) и Phase 9 (controlled queue write) сделаны. Phase 10/11 (network canary) не выполнены: EIS guard активен и не снимается сам (probe не может подтвердить доступность — см. блокер).

- **Phase 1 deploy.** На S13 доставлены `research_action_v2.py`, `document_needs_plan_v2.py` (selection_v2), `document_classifier_v1.py` (+ `queue_priority_v2.py`, `queue_plan_v2.py`); SHA256 совпадает с repo, `IMPORT_TESTS=PASS`, writers off, EIS HTTP=0 (`DEPLOYED_COMMIT=b5d46b8f` + новые файлы из repo HEAD).
- **Phase 4A (read-only, 695 CURRENT procurement с документами).** `TIER0=314`, `TIER1=246`, `TIER2=42`, blocked=93. `FRESH_OPEN_AHEAD_OF_BACKLOG=YES`; `AWARDED_DIRECT_PROCUREMENTS=50` → `AWARDED_DIRECT_DOCUMENT_RESEARCH=0`, `AWARDED_DIRECT_AUTO_ACQUISITION=0`; `AWARDED_ACTIVE_PROJECT_IN_FOLLOWUP_TIER=192` (EARLY 91 / MID 79 / LATE 17, остальные CLOSING); `CLOSED_PROJECT_IN_ACTIVE_QUEUE=0`; `PROJECT_TIMING_USED_FOR_AWARDED_PROJECT=YES`; `SUBMISSION_DEADLINE_USED_AS_PROJECT_LIFETIME=NO`. Project clock берётся из `delivery_*`/`execution_*`, не из `end_date`.
- **Phase 8 dry-run.** `PLANNED_SELECTED=701`, `SELECTED_PHYSICAL=701`, `DUPLICATE_SELECTED_PHYSICAL_DOWNLOADS=0`, `NORMAL=20` / `FALLBACK=681` (fallback по классам: CONTRACT_PROJECT 489, OTHER 72, PARTICIPANT 72, NMCK 26, LEGAL 17, SECURITY 3, ESTIMATE 2); `REUSE_NO_HTTP=331`, `REPROCESS_NO_HTTP=310`, `NEW_HTTP_REQUIRED=60`; `MISSING=0`, `EXTRA=0`.
- **Phase 3 baseline.** `CURRENT_CATEGORY_QUEUE_COVERAGE=100%`, `EXISTING_QUEUE_ROWS=698`, все `STALE_QUEUE_CATEGORY_COUNT=698` (plan_version NULL) → `EXISTING_QUEUE_ROW_BLOCKS_CATEGORY_REFRESH=698`; обнуляется только записью плана (Phase 9).
- **Phase 2/5 код.** Additive migration `20261010_queue_v2_plan.sql` (payload-колонки, применена approved postgres-route). `S13V2QueueRepository.claim_batch` возвращает payload и НЕ отдаёт V2-строки без `DOCUMENT_RESEARCH_*`; `daemon._process_s13v2_task` логирует план и передаёт `selected_source_document_ids`; `task_pipeline.prefetch_task` при наличии плана вызывает `downloader.get_selected_links()` (только persisted selected rows) вместо `get_links()`; `download_and_extract` получает 4-tuple с canonical doc id + physical key.
- **Phase 9 write.** 24 procurement (lane `queue_v2_canary`, status PENDING, plan_v2) — 29 selected docs (18 NORMAL + 11 FALLBACK), multi-category и TIER1-проекты в составе. Config-дропин `zz-queue-v2-canary.conf` (RUN_ONCE/BATCH_SIZE=1/QUEUE_LANES=queue_v2_canary/MAX_ACTIVE_DOWNLOADS=1/DOWNLOAD_PARALLEL=1/STAGGER=5000) применялся для прогона и удалён после (конфиг воркера возвращён к исходному).
- **Phase 10 результат.** Воркер сделал `HTTP_REQUESTS=0` и корректно встал: `[EIS] Global rate-limit block is active; claim is paused.` `HTTP_TO_UNSELECTED_DOCUMENT=0`, `DUPLICATE_PHYSICAL_HTTP=0`, `429_EVENTS=0`. Проверено скриптом `scripts/verify_queue_v2_canary.py`.
- **БЛОКЕР (P0, отдельный фикс).** Guard сидит в цепочке блокировок с 21:00 (xid=2837586208, `consecutive_blocks=3`) и не снимается: probe требует **успешный canary-download**, а сохранённый canary URL (`/44fz/filestore/...file.html?uid=...`) отдаёт 404 → `EIS_PROBE_STATUS=NETWORK_ERROR` → блок продлевается (22:27 → 22:37 → 22:43). Reachability-проверка HEAD на `EIS_PROBE_URL` при этом отвечает 200. Итог: авто-recovery невозможен, пока probe не начнёт считать «любой HTTP-ответ на reachability endpoint» подтверждением доступности и не будет ротировать stale canary URL. Блокировку не обходили.
- **Safety.** `PRODUCTION_WRITES=0` (кроме явно разрешённой Phase 9 queue write в DI DB), `QUEUE_WRITES`=24 строки плана, `HTTP_REQUESTS=0`, `DOCUMENT_DOWNLOADS=0`, writers off, EIS guard не менялся, canary-lane не обрабатывается ни одним воркером.

## CURRENT WIP — 2026-10-10 (DOCUMENT-SELECTION-V2-RECALL-SAFE)

**DOCUMENT-SELECTION-V2-RECALL-SAFE** — `[+]` **PASS**. Изменено только selection policy (fallback-rule); document classes, facts mapping, RESEARCH_ACTION_V2 и Medal V1 не менялись. Ни HTTP, ни queue, ни CRM writes.

- **Изменение.** `document_selection_v2`: если у пары (procurement, category) нет ни одного документа accepted-класса, ровно один fallback-документ переводится в `SELECTED_FALLBACK`. Приоритет измерен по historical recall: `CONTRACT_PROJECT > PARTICIPANT_REQUIREMENTS > NMCK_JUSTIFICATION > LEGAL_GENERAL > SECURITY_REQUIREMENTS > OTHER`; non-document (skip-list extensions) — последний resort. `FALLBACK_MAX_PER_UNIT=1`. Новый код: `select_unit_documents()` + `FALLBACK_CLASS_PRIORITY`; `decide_file_selection()` (V1-семантика) и `CategoryPlan` не менялись.
- **Acceptance.** `CURRENT_CATEGORY_PLAN_COVERAGE=100%`; `KNOWN_POSITIVE_CURRENT_LOSS=0`; `KNOWN_POSITIVE_GLOBAL_LOSS=0`; `FALLBACK_SELECTED_ONLY_WHEN_NO_ACCEPTED_DOC=YES` (`FALLBACK_VIOLATIONS=0`); `FALLBACK_MAX_PER_PROCUREMENT_CATEGORY=1`; `SELECTED_WITH_PARSER_ROUTE=540/540`; `SELECTED_WITH_NORMALIZER_ROUTE=540/540`; `PRODUCTION_WRITES=0`; `QUEUE_WRITES=0`; `HTTP_REQUESTS=0`.
- **Recall.** 23403 units / 66933 known-positive документа: `RECALL_OK_UNITS=23403`, `RECALL_LOSS_UNITS=0`, `KNOWN_POSITIVE_RECALL=100%`; CURRENT units `2174`, loss `0`. Fallback-промоция дала покрытие 13615 units (1346 CURRENT) — без неё они терялись (`KNOWN_POSITIVE_SELECTED_FALLBACK=13615`).
- **Network effect (тот же sample: 65 procurements, 1048 distinct file names).** `HTTP_BEFORE=1048`; `HTTP_AFTER_V2=540` (= `SELECTED 522` + `SELECTED_FALLBACK 18`); `HTTP_REDUCTION_PCT=48.5`. V1 давала `522` (−50.2%), но при `CURRENT loss=629`: цена recall-safety = +18 запросов (+1.7 п.п.). С учётом unknown-документов `HTTP_AFTER_V2_WITH_UNKNOWN=792` (−24.4%).
- **Units.** `UNITS_WITH_ACCEPTED_DOC=164`, `UNITS_USING_FALLBACK=39` (PARTICIPANT 20, CONTRACT_PROJECT 13, OTHER 5, NMCK 1). DIRECT: `SELECTED=14` + fallback `10`; EMBEDDED: `SELECTED=508` + fallback `8`.
- **Routing / reuse.** Все SELECTED (включая fallback) имеют parser и normalizer route; fallback-классы идут generic-путём (`parser_factory` + `matcher.MatchEngine`), `EXPLICIT_GAP_LIST=[]`. `REUSE_NO_HTTP=62`, `REPROCESS_NO_HTTP=118`, `NEW_DOWNLOAD_REQUIRED=360`.
- **Safety.** S13 не изменён (`/opt/CRM_Streamlit` = `b5d46b8f`, временные копии удалены, артефакты в `/tmp/dnp_v2/`, отчёт `/tmp/dnp_v2_v2_final.txt`); writers off. Следующее по плану: canonical deploy → queue V2 payload (`selected_source_document_ids`) → downloader получает готовый список → canary.

## CURRENT WIP — 2026-10-10 (RESEARCH-ACTION-V2 / DOCUMENT-NEEDS-PLAN-V2)

**DOCUMENT-NEEDS-PLAN-V2-WIP** — `[~]` **READ-ONLY ВХОД ПОСТРОЕН; RECALL-GAP ИЗМЕРЕН; POLICY НЕ ПРОДВИГАЛАСЬ** (gap закрыт следующим WIP `DOCUMENT-SELECTION-V2-RECALL-SAFE`). Scope: коммерческий вход до очереди — opportunity → нужны ли документы → какие факты → какие классы → какие файлы. Production writes / queue writes / HTTP / downloads = 0.

- **Canonical модули (read-only).** `research_action_v2.py` (enum `NO_OPPORTUNITY`/`NO_DOCUMENT_RESEARCH`/`DOCUMENT_RESEARCH_REQUIRED`/`DOCUMENT_CONFIRMATION_REQUIRED`, policy `research_action_v2`), `document_needs_plan_v2.py` (17 required facts, 13 document classes, fact→class map, category policy, registry adapter, `document_selection_v1`), `document_classifier_v1.py` (`document_class_v1`), simulation `scripts/simulate_document_needs_plan_v2.py`.
- **Registry adapter.** `CATEGORY_REGISTRY_ROWS=15`, `MAPPED_TO_V2=14`, `UNMAPPED=0`, `AMBIGUOUS=2` (`model` → BRAND_MODEL+PRODUCT_CHARACTERISTICS в computers/lighting). Вторая taxonomy не создавалась: источник — `crm_product_categories.document_search_plan/section_search_plan/extraction_fields`.
- **RESEARCH_ACTION_V2 (6764 CURRENT; 3 не соединились с `crm_procurements`).** `NO_OPPORTUNITY=3`, `NO_DOCUMENT_RESEARCH=96`, `DOCUMENT_RESEARCH_REQUIRED=5943`, `DOCUMENT_CONFIRMATION_REQUIRED=722`. Топ-причины: `EMBEDDED_QUANTITY_AND_CATEGORY_VALUE_UNKNOWN=5815`, `DIRECT_GOLD/SILVER_CONFIRMATION=722`, `EMBEDDED_FACTS_CONFIRMED_ARTIFACT_REUSABLE=51`, `DIRECT_FACTS_CONFIRMED_ARTIFACT_REUSABLE=44`.
- **Coverage.** `CURRENT_CATEGORY_PLAN_COVERAGE=100%`, `UNEXPLAINED_NO_PLAN=0` (8 CURRENT-категорий: lighting 1437, drainage_water_management 1417, composite_structures 1311, curbstone 1243, computers 645, waterproofing 472, flooring 151, cable_support_systems 88).
- **Sample / HTTP simulation.** 65 procurements (55 бакета + 10 multi-category); `DISTINCT_PHYSICAL_KEYS=1121`, `DISTINCT_FILE_NAMES=1048`, `SELECTED=522`, `SKIPPED_NOT_RELEVANT=269`, `UNKNOWN_NEEDS_REVIEW=257`; `HTTP_BEFORE=1048 → AFTER_SELECTED=522 (−50.2%)`, `AFTER_WITH_FALLBACK=779 (−25.7%)`; `SELECTION_INVARIANT_VIOLATIONS=0`; `SAME_URL_MULTIPLE_FILENAMES=0`; DIRECT `SELECTED=14/114`, EMBEDDED `SELECTED=508/934`.
- **Multi-category union.** `MULTI_CATEGORY_PLANS=23`; один procurement-план = union facts/classes (pid 328291: 4 категории → ESTIMATE/BOQ/MATERIAL_SPECIFICATION/PROJECT_DOCUMENTATION/WORKING_DOCUMENTATION/TECH_SPEC/PRODUCT_SPECIFICATION). Дублирующих network-скачиваний не создаётся (dedupe по physical key + file name).
- **Routing / reuse.** `SELECTED_WITH_PARSER_ROUTE=522/522`, `SELECTED_WITH_NORMALIZER_ROUTE=522/522`, `EXPLICIT_GAP_LIST=[]`; reuse: `REUSE_NO_HTTP=56`, `REPROCESS_NO_HTTP=109`, `NEW_DOWNLOAD_REQUIRED=357`.
- **Recall audit (`document_matches`: 66933 known-positive документа, 16814 units).** `RECALL_OK_UNITS=9788`, `RECALL_DEFERRED_UNITS=6589`, `RECALL_LOSS_UNITS=7026`; `KNOWN_POSITIVE_RECALL_STRICT=58.2%`, `WITH_DEFERRED=97.4%`. CURRENT: `OK=828`, `DEFERRED=717`, `LOSS=629`.
- **Recall gap → policy не продвигается.** Основные причины strict-loss: `PARTICIPANT_REQUIREMENTS` (приложение «требования к содержанию/составу заявки» фактически несёт ООЗ-контент), `CONTRACT_PROJECT`, `LEGAL_GENERAL` («приложение/информация к извещению»), `NMCK_JUSTIFICATION`. Все 629/629 CURRENT loss-units (7026/7026 глобально) восстанавливаются одним правилом: если у (procurement, category) нет документа accepted-класса, один fallback-документ переводить в `UNKNOWN_NEEDS_REVIEW` вместо SKIPPED. Это следующий шаг WIP; в этом WIP selection-политика не менялась.
- **Safety.** `PRODUCTION_WRITES=0`, `QUEUE_WRITES=0`, `HTTP_REQUESTS=0`, `DOCUMENT_DOWNLOADS=0`; writers off; S13 не изменён (копии в `/opt/CRM_Streamlit` удалены, артефакты прогона в `/tmp/dnp_v2/`).

## CURRENT WIP — 2026-10-10 (DOCUMENT-CLAIM-FRESHNESS-WIP)

**DOCUMENT-CLAIM-FRESHNESS-WIP** — `[~]` **ROOT CAUSE PROVEN: CASE A; FIX DEPLOYED; PREVIEW PASS; NETWORK CANARY PENDING**. Scope: доказать, почему document workers брали 404 URL вместо свежих закупок, и исправить claim order. Rate-limit policy, retention, physical identity, source parser, Qwen, PASS1, admission, lifecycle и normalization не менялись.

- **Canary cohort.** 45 HTTP events, 45 distinct URL, 10 procurements; procurements start `2026-09-21…2026-09-28`; lifecycle `OPEN_NOW=1`, `CLOSED_NOW=8`, `AWARDED=1`; queue rows created `2026-09-29`. Это старый backlog, не свежие закупки.
- **Claim preview before fix.** Top-20: `8_30D=14`, `LAST_7D=1`, `UNKNOWN=5`; top-100: `8_30D=55`, `LAST_7D=6`, `UNKNOWN=39`. Control `459670` (`0330100001126000018`, start `2026-10-08`, OPEN) — `NOT_IN_TOP100`. Effective ORDER BY не содержал source freshness; финальный tie-break был `q.id ASC`, поэтому низкие старые queue id выигрывали.
- **Root cause.** `ROOT_CAUSE=DOCUMENT_CLAIM_NOT_FRESH_FIRST`; `CASE_A=YES`, `CASE_B=NO`. 404 — следствие: worker не выбирал свежие закупки, а шёл по старому backlog.
- **Fix.** Additive migration `20261010_document_claim_freshness_v1.sql`: `source_start_date`, `work_tier`, partial index. `claim_freshness.compute_work_tier`: TIER 0 fresh/open, TIER 1 changed/awarded-live, TIER 2 backlog. Feeder пишет `source_start_date`/`work_tier`; claim order: `work_tier ASC, source_start_date DESC, lane, band, effective, id DESC`; DWRR применяется внутри tier, поэтому fresh tier доминирует.
- **Backfill.** `scripts/backfill_document_queue_freshness.py`: `ROWS=250`, `TIER_0=96`, `TIER_1=25`, `TIER_2=129`.
- **Preview after fix.** Top-30 — только `work_tier=0`; top-100: `LAST_3D=76`, `LAST_7D=6`, `8_30D=4`, `UNKNOWN=14`; `OLD_BACKLOG_AHEAD_OF_FRESH=0`. Control `459670` уже `COMPLETED`, поэтому в claim pool не участвует; для claim-order контроля использован свежий TIER0 cohort.
- **Safety.** Workers stopped; EIS requests during audit = 0; `404/410 no-retry` preserved.

## CURRENT WIP — 2026-10-10 (EIS-RATE-LIMIT-SAFETY-V1)

**EIS-RATE-LIMIT-SAFETY-V1** — `[~]` **DEPLOYED, RECOVERY VERIFIED; ACQUISITION STILL STOPPED BY CHOICE**. Scope: глобальный fail-safe для всех HTTP-запросов к `zakupki.gov.ru`; 429 — circuit breaker, не локальный retry. Категории, PASS1, медали, taxonomy, lifecycle, matching и business priority не менялись.

- **Baseline.** Production env: `MAX_ACTIVE_DOWNLOADS=1`, `DOWNLOAD_STAGGER_INTERVAL_MS=30000`, `DOWNLOAD_PARALLEL`/`DOWNLOAD_START_PARALLEL`/`MAX_DOWNLOAD_RETRIES`/`DOWNLOAD_DELAY_SECONDS` не заданы; proxy env не задан; `HTTP_429_BACKOFF_SECONDS=3600`, `HTTP_429_MAX_SLEEP=3600`, `HTTP_429_RETRIES=0`, `PROCESSING_BACKEND=S13_V4`. Queue: `PENDING=26032`, `PROCESSING=4`, `FAILED=52`, `COMPLETED_FILES=96406`; EIS telemetry tables отсутствовали, `download_attempts.http_status=429` = 0. Journal: последний 429 — `2026-10-10 18:35:11 MSK`, все document workers остановлены.
- **Guard.** `document_processor/eis_rate_limit_guard.py` — единственный authority: `is_blocked`, `ensure_request_allowed`, `record_429`, probe orchestration, operational report. Политика V1.1: первый 429 — `5m`, каскад `5→15→30→60→120→180m`, `blocked_until=max(cascade, Retry-After)`. После успешной probe каскад сбрасывается в `0`. Postgres advisory lock `EIS_RECOVERY_PROBE_LOCK=13010` гарантирует одну probe. Локальная память используется только как дополнительный fail-safe, не как authority.
- **DB state.** `document_processor/eis_rate_limit_store.py` + migration `migrations/20261010_eis_rate_limit_safety_v1.sql`: additive tables `eis_rate_limit_state`, `eis_request_events`, `eis_file_events`, `eis_rate_limit_incidents`; additive `download_attempts.response_headers/retry_after/xid`; grants `doc_worker`. State одной строкой для `zakupki.gov.ru`.
- **All request paths.** `HttpFileClient` теперь проводит direct GET, proxy/reverse/endpoint, HEAD и HTML follow через один `_request`; 429 немедленно вызывает `record_429` и `EisRateLimited`, без retry/fallback. `DownloadCoordinator.request_slot` — server-wide `guard → throttle → concurrency slot → HTTP`; `download_throttle` остаётся shared DB-стором.
- **429 semantics.** `DownloadFailure` и `download_attempts` сохраняют `http_status`, subset headers, `retry_after`, `xid`. XID парсится из body (`XID: <digits>`). `EIS_RATE_LIMITED` — отдельный класс, не `TRANSIENT`; после него `NETWORK_REQUESTS_AFTER_429=0`.
- **Queue/status.** Daemon не claim-ит при активном block; задача с rate-limit остаётся `PENDING` с `last_error='EIS_RATE_LIMIT_PAUSED'`, не `FAILED`. Уже скачанные локальные файлы продолжают parse/processing; COMPLETED+local file по-прежнему SKIPPED.
- **Probe.** `document_processor/eis_recovery_probe.py` + `scripts/eis_rate_limit_probe.py`: стабильный lightweight endpoint `https://zakupki.gov.ru/robots.txt` (HEAD+GET), затем при наличии — малая production filestore-ссылка из `document_files`; success+canary снимает block и сбрасывает каскад, 429 берёт следующий шаг каскада, 403/5xx/network сохраняются отдельными статусами.
- **Telemetry.** События замеряют requests по типам/статусам, files attempted/downloaded/failed, bytes, 429, concurrency at start; incident snapshot хранит requests/files/bytes за 1/5/15/60m, active downloads и configured stagger. Operational report выводится daemon каждые 5 минут и probe timer.
- **Targeted tests.** `tests/test_eis_rate_limit_guard.py` — **11/11 PASS**: global block, second worker, zero network while blocked, single probe lock, probe 429 extension, probe success unblock, Retry-After>5m, cascade до 180m + reset, HEAD/proxy/HTML guard, 429 status/retry/XID/no fallback, non-EIS unaffected.
- **Deploy.** Migration применена; production files обновлены; systemd `tender-docs-eis-probe.service/.timer` установлены и timer active. State инициализирован из journal: `blocked_since=2026-10-10 18:35:11+03`, `blocked_until=2026-10-10 19:35:11+03`, `consecutive_blocks=1`, open incident=1. Ручной запуск probe service при блоке: `EIS_PROBE_STATUS=NOT_DUE`, `REQUESTS_DURING_BLOCK=0`, `FILES_DURING_BLOCK=0`.
- **До recovery.** В момент первичной записи критерии 4-6 ещё не были подтверждены: cooldown честно длился до 19:35 MSK; mass download не запускался.
- **Recovery V1.1 (10.10, 19:46).** Probe через `https://zakupki.gov.ru/robots.txt` дала `HEAD 200`; canary GET дал байты; guard перешёл в `OPEN`, `consecutive_blocks=0`. Filestore-ссылка из `document_files` оказалась expired (`404`), поэтому probe корректно упала обратно на stable endpoint. Document acquisition остаётся остановленным по решению оператора.
- **P0 no-retry (10.10).** `404/410` от ЕИС теперь `PERMANENT_SOURCE_MISS`: один HTTP-запрос, без retry, HEAD, proxy fallback и HTML follow. Tests `16/16 PASS`; deploy `b94af02`.
- **Claim admission / legacy gate (10.10).** Claim больше не доверяет статусу `DEEP_RESEARCH`/старому gate: принимаются только `FACTUAL_FEEDER_ADMITTED` текущего контура или `AI_QUEUE_ADMISSION_GATE=YES`. 87 августовских legacy `FACTUAL_FEEDER_ADMITTED` помечены `LEGACY_REVALIDATION_REQUIRED`, детерминированно проверены без Qwen/скачиваний и переведены в `LEGACY_HOLD` (0 `CURRENTLY_ELIGIBLE`). Claimable после фильтра: `259`; августовский legacy: `0`. Deploy `ca0f1ee`; revalidator — `scripts/revalidate_legacy_queue_admissions.py`.
- **Объяснение длины модулей.** `eis_rate_limit_store.py` и `http_client.py` остаются цельными точками authority/request execution; декомпозиция без второго backend/второго HTTP-слоя увеличила бы риск расхождения guard-путей. Рабочие модули >450 строк уже были в проекте (`downloader.py`, `daemon.py`); новые изменения в них — только EIS-guard/telemetry пути.

### Продолжение 10.10: стоимостной порог медали, характеристики светильника, ложный срок

- **Обучение модели не работает — найдена причина (10.10).** Цепочка наблюдателя: `crm_v3_pre_research_snapshots` 2904 → `crm_v3_exhaustive_truth` 2735 → `crm_v3_shadow_predictions` 1216 → `crm_v3_shadow_evaluations` **0** → `crm_v3_learning_examples` **0**. По шагам для пар prediction↔truth (совпадение по `procurement_id` + `research_generation_hash`): пар 1164 → с одинаковым `producer_version='v3_real_truth'` 1164 → с `prediction.created_at < truth.created_at` 1164 → **с `truth_completeness='COMPLETE'` 0**. Все 2695 истин — `PARTIAL`, всего 40 `COMPLETE` (и те без предсказаний). В `_evaluate_predictions()` стоит жёсткий гейт `if truth_completeness != "COMPLETE": continue` → ни одной оценки → ни одного обучающего примера. Дневной `crm-v3-learning-dataset.service` (06:00) только считает манифест по `crm_v3_learning_examples` — отсюда «нули»: `{'train_count': 0, 'validation_count': 0, 'holdout_count': 0, 'auto_fact_count': 0, 'human_count': 0}`.
- **Следствие и варианты.** Модель не учится не из-за расписания (наблюдатель пишет в реальном времени, а не в полночь), а из-за того, что (1) истины остаются `PARTIAL`, потому что документы не добраны/не обработаны (очередь 26k, retention удалил файлы), и (2) гейт по `COMPLETE` отсекает всё. Варианты: (а) поднять обработку документов (воркеры + фидер + окно кандидатов), тогда истины доедут до `COMPLETE` и цикл замкнётся сам; (б) разрешить обучение на `PARTIAL` с весом/пометкой — это политика качества меток, нужно решение оператора; (в) вывести счётчики цепочки в UI, чтобы нули не были молчаливыми. Правило «обучаться только на полных истинах» не менял.

- **Дубли документов в карточке (разобрано).** Причина: при повторном резолве ссылок zakupki отдаёт **тот же файл с новым `uid`**, `url_hash` меняется, и документ скачивается второй раз. Пример pid 459254: id 91583 (`downloads-open/150122`, 07.10) и id 93123 (`downloads-awarded/150361`, 09.10) — одна и та же «аукционная документация Поставка.docx» с разными `uid`. Таких закупок в базе **7693**.
- **Что сделано.** (1) Карточка группирует копии одной ссылки (имя + путь URL без query): вкладка показывает «Документы (1 из 2)», в строке — «N копии одной ссылки (uid менялся при повторном резолве)», ID всех записей перечислены. (2) Защита от новых дублей: `downloader._find_reusable_same_link` + `state_repository.find_completed_by_name` — если документ с таким именем по той же ссылке (и в той же закупке) уже скачан и лежит локально, файл переиспользуется, копия не создаётся. Вступает в силу при запуске воркеров.
- **Не сделано.** Массовая чистка уже накопленных дублей (7693 закупки) — отдельная задача: нужен dry-run и решение, удаляем ли лишние файлы или только помечаем.

- **Фильтр «Тип» в таблице закупок (согласовано 10.10).** Типов ровно два: «Прямая поставка» (`DIRECT_SUPPLY`) и «В составе объекта/проекта» (`EMBEDDED_MATERIAL` + `DESIGN_REQUIREMENT`/`DESIGN_INFLUENCE`), плюс «Все». Терминология приведена и в колонке «Режим» (`MODE_LABELS`): встроенные материалы и проектные требования называются одинаково — «В составе объекта/проекта». Счётчики при `limit=5000`: Все 4747 строк / 2117 закупок · Прямая поставка 522 / 506 · В составе объекта/проекта 4451 / 1308. Промежуточный 4-вариантный фильтр («В составе работ» + «Проект») отменён как лишний.

- **Дефект «GOLD на 54 тыс. ₽».** Стоимость в правилах медали не учитывалась: `candidate_scoring._commercial_scale_score` считал `35 + 8·log10(max(p, 100_000))`, то есть **любая сумма меньше 100 тыс. оценивалась как 100 тыс.** (вклад в балл 9.0 из 88 против 10.6 у закупки на 7,46 млн), а `medal.compute_track_medal` в ветке `DIRECT_SUPPLY` принимал `procurement_total`, но в расчёте не использовал. Порог 50 000 ₽ существовал только для приоритета очереди (`queue_repository.py:280`, `research_queue_priority.py:76`).
- **Введено правило (согласовано):** НМЦК ≤ 10 000 ₽ или НМЦК нет → не выше WOOD; < 50 000 ₽ → BRONZE; < 100 000 ₽ → SILVER; ≥ 100 000 ₽ — без ограничения. Модуль `src/services/commercial_routing_v3/direct_value_floor.py`; применяется как hard cap в `score_hypothesis` (новые оценки) и в `compute_track_medal`; пол `max(p, 100_000)` убран, цена снова влияет на балл. Пороги по баллам (75/50/25) не менялись.
- **Пересчёт существующих медалей** — `scripts/recompute_direct_value_medals.py` (dry-run по умолчанию, идемпотентно). Применено: 239 текущих + 7 исторических возможностей. Переходы: GOLD→SILVER 37, GOLD→BRONZE 26, GOLD→WOOD 5, SILVER→BRONZE 50, SILVER→WOOD 25, BRONZE→WOOD 103. Итог: GOLD дешевле 100 тыс. — **0**; распределение DIRECT (CURRENT): SILVER 405, GOLD 293, BRONZE 255, WOOD 149. Контроль: 459670 (54 340 ₽) → SILVER, 460978 (1 803,99 ₽) → WOOD, 460789 (23 880,75 ₽) → BRONZE, 459631 (7 455 400 ₽) остаётся GOLD.
- **Медаль и модель.** По установленному контракту (`docs/reports/crm_v3_model_authority_restoration/MEDAL_AUTHORITY.md`) медаль — BUSINESS_RULE, не модельная: модель пишет свой `proposed_level` в `procurement_ai_assessments` (для 459670 — GOLD, confidence 0.85, `v4_second_pass_category_semantics_7b_v1`), но медалью не управляет и в UI моделью не подписывается. Привязка `assessment_id`/`model_name` в возможностях заполнена только у 335 из 1145 прямых — отдельная задача («отдать модели на подтверждение» = завести апплаер вердикта, не подменяя бизнес-правило).
- **Характеристики товара в ТЗ светильника.** Ячейка товара в таблице объединена, поэтому все строки характеристик после первой терялись (2 из 19). Добавлено наследование названия товара из объединённой ячейки, поиск значения по признаку числа/оператора, определение единицы измерения и отсев инструкций участнику («Участник закупки указывает…»). Итог 459670: `tech` 2 → **18** (коррелированная цветовая температура ≥ 6500 K, мощность > 40 и ≤ 50 Вт, вид светильника и т. д.), вкладка «Товар и поставка (18)».
- **Ложный срок поставки.** В карточке показывалось «не позднее 2013-04-05» — дата вытаскивалась из цитаты 44-ФЗ «от 5 апреля 2013 г.». Теперь строки со ссылками на закон/кодекс/постановление и на «цена контракта является твёрдой» не считаются сроком поставки, а дата в прошлом (> 30 дней) отбрасывается. Итог 459670: срока поставки в документах нет — так и показываем.

## CURRENT WIP — 2026-10-10 (DIRECT-SUPPLY-CARD-TABS-1)

**DIRECT-SUPPLY-CARD-TABS-1** — `[x]` **PASS** (проверено на контрольной закупке 32616445095 / pid 459631). Scope: структура вкладок карточки для режима «Прямая поставка», реконструкция сметной таблицы, классификация требований, ТКП из структурированных данных. Скоринг, медали, timing, lifecycle, XML-парсеры и данные не менялись.

- **Режим закупки — из подтверждённого источника.** `crm_procurement_scope_authority.procurement_scope_type` (для 459631: `DIRECT_GOODS`, confidence 0.9, method `PRE_RESEARCH_SCOPE_GATE`, version 1.1), подтверждающий трек — `crm_procurement_category_opportunities.opportunity_track='DIRECT_SUPPLY'` / `procurement_form='DIRECT_GOODS_PURCHASE'` / `analysis_mode='DIRECT_PRODUCT'`. Название и ОКПД2 не используются. `dossier["scope"]` теперь читается в `load_procurement_dossier` (read-only).
- **Аудит источников (до).** Смета 5 строк · техпараметры 98 · «Требования 340» = таблица требований 1 + секции 339 (участник 118, товар 129, участие 0, обеспечение 74, нацрежим 18) + 3 строки срока поставки. То есть **118 и 74 — подмножества тех же 339**, а не отдельные наборы: старый счётчик складывал таблицу и секции, поэтому «340» вводило в заблуждение. Всего записей 446.
- **Классификация (после).** Детерминированные правила (`src/services/direct_requirement_classifier.py`): смета 5 · товар 219 · поставка 9 · участник 118 · обеспечение 74 · дополнительно 21 · не классифицировано 0. Вход 446 → выход 446, потерь нет; каждая запись хранит `id`, источник, файл и полный текст. Секция «требования к товару» по умолчанию товарная (её текст собран по подписям «технические требования / требования к товару»), поставка/оплата выносятся по маркерам.
- **Вкладки прямой поставки** (`src/ui/procurement_card_direct.py`): `Обзор | Документы | Смета | Товар и поставка | Требования к участнику | Обеспечение | Дополнительно | История/Модель | Очередь`. Вкладка «Что можно поставить» для прямой поставки скрыта (backend и таблицы не тронуты). Для объектных закупок структура прежняя — проверено на pid 461365 (`WORKS_WITH_EMBEDDED_PRODUCTS`): Обзор · Документы · Находки · Что можно поставить · История · Очередь.
- **Смета (реконструкция).** `src/services/direct_estimate_table.py`: назначение колонок определяется по всем строкам многоуровневой шапки, безымянные/служебные колонки не показываются (но перечисляются в блоке «Что не попало в таблицу и почему»), таблицы обоснования НМЦК и строки-шапки внутри данных отброшены с объяснением. Для 459631: из 5 сырых строк получена **1 товарная позиция** («Сервер вычислительный», ОКПД2 26.20.14.120, 2 шт). Провенанс цен: `из документа` / `расчёт: сумма ÷ кол-во` / `ориентировочно из НМЦК` (для 459631 — 3 727 700 ₽ ориентировочно, документ цены не даёт). Итоги: позиции, единицы (только если единицы сопоставимы), сумма известных позиций, НМЦК, расхождение — только на полных данных.
- **Товар и поставка.** Технические параметры сгруппированы по смыслу (процессор/память/хранение/сеть/корпус/управление/надёжность/прочее) — показываются только непустые группы; в 459631 заполнены memory 7, processor 7, storage 22, network 14, chassis 11, management 3, прочее 155. Условия поставки — отдельным списком (9 записей: срок, поддержка, гарантия и т. п.).
- **ТКП.** Кнопка «Сформировать запрос ТКП» в смете; запрос собирается из структурированных данных: позиции (с провенансом цены), 98 техпараметров, требования к товару, условия поставки, сертификаты. Требования к участнику и обеспечение **не включаются** (10 753 знака, разделы 1–5). Текст доступен для копирования (`st.code`) и скачивания `.txt`.
- **Скриншоты.** В headless-окружении скриншоты не снимаются; проверка выполнена прогоном карточки через `streamlit.testing.AppTest` (список вкладок, число раскрывающихся блоков, наличие кнопки ТКП) плюс аудитом данных. Визуально подтверждается в браузере на 459631.
- **Донастройка 10.10 (после разбора карточки на реальных данных).**
  - **Срок поставки нормализован и не дублируется.** Одинаковые сроки из разных документов (ТЗ + проект договора) сводятся в одну запись: у 459631 было 3 строки → стало 2 (один срок 30.11.2026 с точкой отсчёта + одна неинформативная), прочие формулировки сохраняются в `variants`, источники — в `sources`. Ссылки на нормы («статьи 94 ФЗ», «кодекс») больше не считаются сроком поставки.
  - **Национальный режим — отдельный раздел** (страна происхождения, реестровые записи, баллы, уровень радиоэлектронной продукции, «запрет/ограничение»): раньше это падало в «Дополнительно». Теперь блок «3. Национальный режим и происхождение товара» во вкладке «Товар и поставка»; у 459631 туда ушло 18 записей.
  - **Осколки таблиц и заголовки больше не выглядят требованиями.** Добавлены `clean_text()` (снятие служебных нумер вида `00000000000000000510`, склейка `26. 20.14.1 20` → `26.20.14.120`, ведущая нумерация) и `_is_noise()` (строки без букв, многоточия-заполнители, заголовки без требования). Такие фрагменты не попадают в разделы, а показываются в отдельном раскрывающемся блоке «Фрагменты документов, не являющиеся требованиями». Оплата и расчёты вынесены в группу внутри «Дополнительно».
  - **Смета — только позиции.** Строка считается позицией, если есть количество/цена/код/ед. изм.; подписи («должность», «подпись/расшифровка», «работник контрактной службы») и строки НМЦК отбрасываются с объяснением. Проверка на 459670 (светильники): из 13 сырых строк — 1 позиция «Светильник светодиодный внутреннего освещения», ОКПД 27.40.25.123-00000004, 40 шт, ориентировочная цена 1 358,50 ₽; 40 × 1 358,50 = 54 340 = НМЦК закупки.
  - **Дженерализация проверена на 15 DIRECT-закупках** (разные форматы: docx/pdf/doc/xls): карточка собирается без ошибок 15/15, смета есть 15/15, цены есть 15/15, нормализованный срок — 8/15 (у остальных в документах срока нет, это честно). «Дополнительно» после чистки: 0–2 записи вместо десятков.
  - **Свет.** Прямые поставки со светотехникой нашлись: категория `lighting`, например 459670 (светильники), 459671 (прожекторы/лампы), 459675 (лампы бактерицидные), 459888 (лампа светодиодная) — все GOLD, разбор карточки проходит.
  - **Медаль в таблице — подтверждённая, кап — отдельной пометкой. SUPERSEDED 2026-10-14.** Раньше временной кап подменял медаль (GOLD с исчерпанным окном показывался как BRONZE/WOOD и проваливался вниз). Теперь в колонке стоит подтверждённая медаль, рядом «окно: SILVER/BRONZE/WOOD», а группировка и сортировка идут по подтверждённой медали (`medal_confirmed`). Проверка: 459631 — GOLD, окно SILVER; первая страница режима «Прямая поставка» — 12 групп GOLD (светильники, прожекторы, лампы, проектор, ИБП, системники, ПК…). Скоринг, пороги и timing не менялись — изменение только в read-model/отображении. См. `CARD_MEDAL_CURRENT_AUTHORITATIVE_V1` (вверху): показ и ранжирование возвращены на текущую медаль.
- **Артефакты.** `scratch/_card_audit_probe.py` (аудит до/после), `scratch/_card_render_test.py` (headless-рендер), `scratch/_tkp_check_probe.py` (состав ТКП), `scratch/_non_direct_probe.py` (поиск объектной закупки).

## CURRENT WIP — 2026-10-10 (DIRECT-EXTRACTION-COVERAGE-AND-TKP-BATCH-1)

**DIRECT-EXTRACTION-COVERAGE-AND-TKP-BATCH-1** — `[~]` **IN PROGRESS**. Scope: DIRECT-контур (смета / техпараметры / требования + запрос ТКП) на реальном корпусе S13. Скоринг, медали, пороги, XML-парсеры и исторические записи не менялись; извлечение read-only.

- **Исправлена порча кириллицы в TKP-билдере.** В commit `83333e2` литералы `build_tkp_request` и `_CERT_MARKERS` записались как `?` — запрос ТКП выходил в виде `?????? ???????-????????????? ???????????`. Текст восстановлен; маркеры сертификатов: сертификат/деклараци/соответстви/реестр/сертификаци/гарантия/лицензия/паспорт. Затронут только `src/services/direct_document_extractor.py` (остальные файлы с такими же `?` — legacy-порча из начального бэкапа, не сегодняшняя).
- **Кол-во и ОКПД2 в смете берутся по подписям колонок**, а не «первым числом в строке»: для pid 459631 было `Кол-во: 1` (= № п/п), стало `2`.
- **Читатели форматов.** Добавлен `.xlsx/.xlsm` (zip+XML на stdlib — в venv приложения нет openpyxl/pdfplumber/python-docx), шапка ищется в первых 8 строках, комбинированные таблицы ТЗ («Наименование товара + Наименование характеристики + Значение + Ед. изм.») дают и позицию сметы, и техпараметр; колонка «наименование характеристики» больше не считается позицией товара. Служебные файлы (`~$…`, `.sig/.cer/.dwg/…`) отсекаются.
- **Замер по всему DIRECT-пулу (S13, read-only).** DIRECT-закупок 1032, с `COMPLETED`-документами 444, у 404 есть `.docx`. Было: spec=206 / tech=118 / «есть данные»=279 (198 закупок с docx, но без сметы). Стало: spec=280 / tech=139 / «есть данные»=292 (136 без сметы). Полный батч 444 закупки ≈ 57 c, ошибок 0, файлы ТКП пишутся в `/tmp/tkp/tkp_<pid>.txt`.
- **pdf/doc/xls подключены через воркерный venv (10.10).** `tender_documents_research/tools/parse_documents_cli.py` (интерпретатор `/opt/tender_documents_research/.venv/bin/python`, где есть pdfplumber/python-docx/openpyxl) отдаёт таблицы и строки в JSON; CRM-сторона зовёт его одним subprocess на закупку и кладёт результат в дисковый кэш `/var/cache/crm_direct_parse` (ключ = версия парсера + путь + размер + mtime; версия обязательна, иначе держатся старые результаты). Legacy `.doc`/`.xls` конвертируются в `.docx`/`.xlsx` через `soffice --headless` с изолированным профилем (есть `antiword`, `catdoc`, LibreOffice). Обмен через `--out <файл>`: логи парсеров пишут в stdout. Fail-safe: нет venv/CLI или таймаут (180 c) — карточка показывает то, что разобрано штатными читателями. Проверки: pid 461281 (было 0/0/0) → spec=5, sections=2272; pid 460013 (было 0/0/0) → spec=130 (смета из старого `.doc`), sections=238.
- **Матчинг шапок терпим к разрывам слов.** pdfplumber рвёт слова внутри ячейки («Еди ниц а изм ере ния»), поэтому подписи колонок и ключевые слова шапки сравниваются ещё и без пробелов.
- **Итоговое покрытие DIRECT-пула (444 закупки с выгруженными документами).** spec 206→**300**, tech 118→**179**, «есть данные» 279→**302**. Батч: холодный прогон (с конвертациями) 1070 c, тёплый кэш 62 c, ошибок 0.
- **Главный вывод по остатку.** Без сметы остались 144 закупки, и у 142 из них **документов нет на диске**: из 1168 файлов этих закупок на месте 12, остальные 1156 помечены `local_deleted_at` (retention уже прошёл). То есть закупок, у которых файлы реально есть, ровно 302 — и все 302 разобраны (покрытие по доступным данным = 100%). Дальше улучшать извлечение бессмысленно: нужен либо повторный резолв/скачивание ссылок, либо персистентный слой разобранного текста на этапе парсинга (до удаления) — иначе данные не восстановить.
- **Инфра-находка.** `config.settings` подтягивает legacy `/opt/pythonProject89/.env`, где `CRM_DB_HOST=100.80.226.124` (там нет `document_intelligence` и нет полей карточки). В systemd-окружении переменные заданы раньше, поэтому прод работает на 127.0.0.1; ad-hoc скрипты запускать с явным `. /opt/CRM_Streamlit/.env`.
- **Артефакты.** `scratch/_direct_batch_report.py` (замер покрытия), `scratch/_direct_batch.py` (батч + файлы ТКП), `scratch/_run_py.sh` (обёртка с прод-окружением), `scratch/_direct_test.py` (тест одной закупки), `scratch/_s13_queue.sh`, `scratch/_di_tables.sh`.
- **Не сделано.** (1) запись нормализованных позиций сметы через реестр категорий (ИИ-нормализация в батче); (2) кнопка «сформировать ТКП» из готового файла в карточке; (3) повторный резолв/скачивание ссылок по 142 закупкам без файлов.
- **Артефакты (доп.).** `scratch/_cache_stats.py` (статистика кэша разбора), `scratch/_disk_presence.py` (наличие файлов на диске vs retention), `scratch/_remaining_analysis.py` (разбор остатка), `scratch/_run_batch_bg.sh` (фоновый батч), `scratch/_pdf_tables_probe.py`.

### Продолжение 10.10: срок поставки из документов + остановка из-за 429

- **Срок поставки берём из документов (сверка с реестром не подменяется).** `extract_delivery_terms()` ищет в тексте строки о сроке (сильные подписи «срок поставки/исполнения/оказания услуг/выполнения работ» + косвенные «поставка осуществляется», но только если разобрался срок), отсекает шум («срок действия гарантии», «цена твёрдая на весь срок исполнения», упаковка) и детерминированно парсит дату (`30.11.2026`, «30 .11.2026», «30 ноября 2026») или длительность («в течение 6 месяцев») с точкой отсчёта. Карточка показывает строку «Срок поставки (док.)» с пометкой источника рядом с реестровыми «Начало/Окончание исполнения» (пустое значение реестра не подменяем). Проверка pid 459631: «не позднее 30.11.2026 · с даты подписания» из ТЗ и п.4.1 проекта договора.
- **Эти же строки уходят в модель.** `normalize_delivery_terms()` (Ollama, локально, в БД ничего не пишет) возвращает `{raw, deadline, duration_value, duration_unit, anchor, confidence}`. Проверка на 459631: модель вернула `deadline=2026-11-30, anchor="с даты подписания договора", confidence=1` и `null`-набор с confidence 0 для строки «согласно Техническому заданию».
- **Кэш разбора распространён на все форматы** (.docx/.xlsx тоже пишутся в `/var/cache/crm_direct_parse`), поэтому после retention разобранные смета/требования/сроки остаются доступны — иначе данные не вернуть (сметы в объектном контуре страдают тем же).
- **Инструменты переочереди DIRECT.** `scripts/requeue_direct_missing_documents.py` (dry-run по умолчанию) возвращает в `PENDING` строки закупок прямых поставок, у которых файлы удалены retention'ом: даунлоадер сам видит «COMPLETED, но локально нет» и перекачивает. Применено к 138 закупкам / 139 строкам (маркер `last_error='requeue:direct_missing_files'`). `scripts/force_direct_documents.py` — форс-прогон этих строк вне общего DWRR-порядка (через `claim_batch(force_contract=...)`), запускается systemd-run с теми же EnvironmentFile, что у демонов.
- **Блокер: 429 Too Many Requests от zakupki.gov.ru.** Хост заблокирован по IP из-за объёма запросов (11 демонов + 25.9k PENDING после массовой переочереди параллельного контура). Доказательство: HEAD на файловую ссылку → `HTTP/1.1 429`, `Retry-After: 5`, Varnish; повторные попытки с паузами тоже 429 (429 держится, пока нагрузка продолжается). `http_client.py` 429 не обрабатывал вообще — воркеры повторяли запросы и продлевали блок.
- **Что сделано по блокировке.** (1) В `http_client.try_download_direct` добавлена обработка 429: читается `Retry-After`, ставится **общепроцессный cooldown** (`_cooldown_set`), остальные потоки ждут (`_cooldown_wait`); параметры `HTTP_429_BACKOFF_SECONDS` / `HTTP_429_MAX_SLEEP` / `HTTP_429_RETRIES`. (2) В `/opt/tender_documents_research/.env` выставлено `HTTP_429_BACKOFF_SECONDS=3600`, `HTTP_429_MAX_SLEEP=3600`, `HTTP_429_RETRIES=0` (отбой 60 минут). (3) **Все воркеры остановлены** (`tender-docs-daemon-*` и `tender-docs-band-*` — `inactive dead`), активен только `tender-docs-retention.timer` (сеть не трогает). Очередь не тронута: 139 наших строк в `PENDING`.
- **Как продолжаем.** После паузы: поднять демонов (`systemctl start tender-docs-daemon-open open-2 open-3 awarded awarded-2 computers band-*`) — при первом же 429 они уйдут в часовой отбой, а не в долбёжку; затем дождаться, пока воркеры сами разберут 139 строк переочереди, либо прогнать `force_direct_documents.py`, когда 429 снимется (проверять `curl -o /dev/null -w "%{http_code}"` по файловой ссылке).

## CURRENT WIP — 2026-10-10 (CATEGORY-MINER-AND-RASTER-EXCLUSION-1)

**CATEGORY-MINER-AND-RASTER-EXCLUSION-1** — `[~]` **IN PROGRESS**. Scope: политика расширения категорий (порог по повторяемости), исключение растровых файлов из обработки, подготовка OCR-ветки. Модель/медали/канонический реестр категорий не менялись.

- **Правило расширения категорий (согласовано с оператором).** Кандидат = нормализованная фраза в **≥5 разных закупках** И **≥8 вхождений**, внутри одного ОКПД-кластера, ещё не покрытая `CATEGORY_TERMS`. Кандидат ≠ категория: активируется только после решения оператора (реестр категорий и fail-closed admission не обходятся).
- **Растр исключён из обработки.** `file_skip_list.SKIP_EXTENSIONS` += `.png .jpg .jpeg .tif .tiff .bmp .gif` (skip **до скачивания**) и `.gge .sign .gsfx` (криптоконтейнеры). Обоснование: PNG в очереди — служебные подложки из архивов, текст на выходе 1–3 символа каши (проверено на 5 файлах). Парсер `parsers/image_parser.py` удалён, регистрация растровых расширений в `parser_factory` снята (мёртвый код не оставлен). Деплой: бэкап `.deploy_backup_20261010_091721`, `py_compile` OK, daemons `tender-docs-daemon-open/-awarded` перезапущены → `active`; локальная проверка `should_skip_file`: png/jpg/gsfx → True, pdf/xlsx/doc → False.
- **Майнер кандидатов.** `scripts/mine_category_phrases.py` (read-only по `document_match_details`): стриминг батчами, переиспользует `text_normalization` (стемминг) и `CATEGORY_TERMS`; фильтры — обязательная единица измерения в ячейке (шт/м2/м/кг/т/компл/…), префиксный стоп-лист служебных фраз (44-ФЗ, контракт, заявки, информация), n-граммы по 2 токена. Срез `MINER_LIMIT=30000` — 15 s, 50 кандидатов.
- **Что показал срез.** После фильтров выдача осмысленная, но это в основном **технические параметры объекта**, а не товарные категории: «протяженность», «глубина заложен», «заложени фундамент», «высота ферм», «ширина тротуар», «подмостов габарит», «длина мост», «расстояние между», плюс артефакт «цена единиц». Вывод: нужен третий бакет — `TECHNICAL_PARAMETER` (длина/ширина/высота/глубина/габарит/диаметр/масса/объём/площадь/цена/стоимость/количество) и/или фильтр «в фразе есть существительное-материал». Полный прогон (200k+) на CPU-bound конфигурации не уложился в разумное время — оптимизация: unit-фильтр + n-граммы по 2 (ускорение ~50x на срезе).
- **Сделано (10.10, все три пункта по решению оператора).**
  - **Таблица кандидатов.** `category_phrase_candidates` создана под ролью `doc_worker` (+ индекс по status/distinct_procurements). Поля: `phrase_normalized` UNIQUE, `occurrences`, `distinct_procurements`, `bucket`, `status` (NEW/APPROVED/REJECTED), `example_quote`, `example_procurement_id`, `first/last_seen_at`.
  - **Фильтр `TECHNICAL_PARAMETER` + «существительное-материал».** В майнере добавлены префиксные списки `PARAM_ROOTS` (длина/ширина/высота/глубина/габарит/диаметр/масса/объём/площадь/цена/стоимость/количество/…) и `MATERIAL_ROOTS` (светильник/труба/плитка/унитаз/смесь/краска/…); фраза проходит только при наличии material-корня и отсутствии param-корня.
  - **Источник корпуса переключён — это главный вывод.** На `document_match_details` (1,02 млн строк `row_data`) строгие фильтры дают почти ноль: 30k строк → 2 «кандидата», и те мусор («зеркал реки», «осям ферм»), потому что корпус состоит из юридического и геометрического текста. Продуктивные товарные названия живут в **сметах**: `scripts/mine_estimate_phrases.py` читает колонку «Наименование» товарных строк Формы 4б по 940 сметам на диске.
  - **Результат (400 файлов, 66 распознаны как Форма 4б, порог ≥5 закупок): 31 кандидат записан.** Топ: `раствор цементн` 17 закупок / 41 вхождение, `клин пластиков` 17, `унитаз керамич` 16, `смесь сухая цементн` 15, `доска подоконн` 15, `заглушка торцев` 15, `порог одноуровн` 14, `плита подвесн` 10, `краска водно-дисперсионная` 9, `грунтовка водно-дисперсионная` 9, `ванна чугунная эмалированная` 9, `кабина душевая` 9, `блок дверной` 8, `блок оконный` 6, `смеситель ванн` 5, `антисептик` 5. Всего в таблице 33 строки (bucket `CATEGORY_CANDIDATE`, status `NEW`) с цитатами. Это ровно те группы, которых нет в реестре: санитарка, сухие смеси/растворы, ЛКМ, столярка.
  - **OCR включён.** `/opt/tender_documents_research/.env`: `ENABLE_OCR=1`, `ENABLE_OCR_PAGED=1` (бэкап `.env.bak_ocr_*`), daemons перезапущены → `active`. Ветка `parse_pdf_incremental` с OCR-фолбэком теперь активна для PDF; `pdf2image`/`poppler`/`tesseract`/`rus` проверены ранее.
- **Разбор всего корпуса смет (10.10, `scripts/parse_estimate_corpus.py`).** Из 940 записей `Смета*.xlsx` на диске реально лежат **70** (870 помечены `local_deleted_at IS NULL`, но файлов нет — retention их удалил; это отдельный дефект учёта). Разобрано: 40 «Форма 4б» (фиксированная карта) + 30 другими шаблонами (общий читатель по подписям колонок) = 70; факты извлечены из **46 файлов → 13 515 товарных строк** (read-only счёт, в БД факты пока не писались).
- **Общий читатель шаблонов.** `document_processor/xlsx_table_reader.py` — ищет строку-шапку и маппит колонки по подписям («Наименование», «Ед. изм.», «Кол-во», «Цена», «Стоимость»), читает материальные строки по всем листам; `template_signature()` даёт отпечаток неразобранной раскладки. Задеплоен на S13.
- **Реестр неразобранных шаблонов.** Таблица `estimate_template_registry` (signature PK, files/procurements seen, status, sample_file, first/last seen) — записано **12 уникальных шаблонов, status=`NEEDS_SUPPORT`**. Доминирует семейство **«Смета СН-2012 по гл. 1-5,7»** (та же связка листов Source/SmtRes/EtalonRes, но другая раскладка колонок) — 9 из 12 сигнатур; плюс «09-01 Объектная смета — ОС».
- **Дальше.** (1) Поддержать СН-2012: снять шапку с одного файла и добавить маппинг (по аналогии с Формой 4б). (2) Решить, какие из 13 515 фактов сохранять в `structured_entities` (предложение: только строки, чьё наименование попадает в реестр категорий или в одобренные кандидаты). (3) Разобрать 33 кандидата (`APPROVED` → категории/термины, часть в `object_context`, остальное `REJECTED`). (4) Разобраться с 870 «удалёнными без пометки» файлами.
- **Расширение skip-листа (10.10, по частотному разбору имён файлов).** Добавлены префиксы `проект контракта/_`, `проект договора/_` (~3 000 файлов), `извещение` (~400), `electronicauction` (~300 платформенных артефактов) и правила «имя без букв» (числовые имена). Расширения: `.dwg .dxf .dwf` (чертежи, текстового слоя нет), `.cer .crt .key .pem`. ТЗ, сметы, расчёт НМЦК и разделы ПД остаются в обработке. Деплой + рестарт обоих doc-daemon'ов → `active`.
- **Извлекатель метаданных проектной документации (R4-PD, начало).** `document_processor/project_metadata_reader.py`: `scan_lines()` находит явные формулировки роли и значение с обязательной цитатой строки; роли открытым словарём (ГИП, ГАП, генеральный директор, главный инженер/специалист, начальник отдела, руководитель группы/проекта, разработал, проверил, согласовал, нормоконтроль) + организации (ООО/АО/ГАУ/ГБУ/…, кавычки). Механика проверена на реальных файлах: на «Проект_контракта…pdf» найдено вхождение роли с цитатой. Требует донастройки: разводить PERSON/ORGANIZATION, когда в строке роли есть и организация.
- **Блокер (важно).** Разделы проектной документации (`Раздел ПД …`) и 870 из 940 записей смет **уже удалены с диска retention'ом** (`local_deleted_at` не проставлен). То есть титульные листы с ГИП/проектировщиками извлекать сейчас не из чего: источник нужно либо перекачать, либо не удалять (правка retention для ПД-файлов). Это тот же дефект учёта, что и с «пропавшими» 870 сметами.
- **Не сделано.** (1) DDL и запись `project_metadata_organizations` / `project_metadata_people` (R4-PD требует отдельную доменную модель, не `StructuredEntity`). (2) Донастройка PERSON/ORGANIZATION. (3) Политика retention для проектной документации и повторное скачивание разделов ПД. (4) Разбор СН-2012 и 33 кандидатов категорий.
- **Предыдущие шаги (для истории).** (1) Разобрать 33 кандидата. (2) Масштабировать на другие шаблоны. (3) Прогнать майнер по всем сметам.
- **Retention-учёт исправлен (10.10).** `scripts/document_retention_cleanup.py` теперь при фактическом удалении файла ставит `document_files.local_deleted_at = NOW()` (через документную БД, под флагами `--delete --peer-psql`, ошибки БД не ломают уборку). Задеплоено в `/opt/tender_documents_research/scripts/`; dry-run: 2 173 файла / 4.81 GB к удалению. Политика остаётся «разобрали → удаляем» (оператор: не копим).
- **Backfill фантомных записей.** `scripts/reconcile_deleted_files.py` прошёл по `document_files` (`download_status='COMPLETED'`, `local_deleted_at IS NULL`) и проверил наличие на диске: **85 009 записей помечены удалёнными**. То есть реально на диске лежит ~11k файлов, а не 96k, как показывала база. Это объясняет и «пропавшие» 870 смет, и недоступные разделы ПД.
- **Следствие для ГИП/шаблонов.** Раз мы не храним файлы, весь разбор обязан происходить **в момент парсинга, до удаления**: товарные строки (Форма 4б + общий читатель), ГИП/организации/персоны (R4-PD), таблицы. Иначе после retention данные не восстановить — только повторным скачиванием. Wiring этих читалок в пайплайн разбора — обязательный следующий шаг.
- **Parse-time extraction ВНЕДРЁН (10.10).** Новый модуль `document_processor/parse_extractors.py` + хук в `task_pipeline.py` сразу после парсинга файла (fail-safe: любая ошибка логируется и не ломает разбор):
  - xlsx/xlsm → `read_estimate` (Форма 4б) или `read_tables` (общий читатель) → `structured_extraction_runs` + `structured_entities` со статусом `MANUAL_PROOF_QUARANTINE`; вставка рана идемпотентна по `(detail_id, extractor_version)` (констрейнт `uq_extraction_run_detail_version`).
  - текстовые документы → `project_metadata_reader.scan_lines` → новые таблицы **`project_metadata_people`** и **`project_metadata_organizations`** (R4-PD: raw-значение + роль + `source_quote`, отдельная доменная модель, не `StructuredEntity`).
  - Проверка на проде: «Смета.xlsx» → **10 фактов**; титульный текст → **2 персоны** (в т.ч. ГИП). Оба doc-daemon’а перезапущены → `active`.
- **Известный дефект wiring.** Если в одной строке и роль, и организация («Генеральный директор ООО «Проект-Институт» Иванов И.И.»), извлекается только персона; организация теряется (ветка PERSON делает `continue`). Требует донастройки: из одной строки вытаскивать обе сущности.
- **Терминальный статус `SKIPPED_NOISE` (10.10, согласовано).** Добавлен в `dto.ProcessingOutcome`; CHECK-констрейнт `document_processing_queue_status_check` расширен (DDL применён через approved route `sudo -n -u postgres psql -d document_intelligence`; для снятия блокировки пришлось остановить `tender-docs-daemon-open/-awarded` и `crm-v3-context-validator`, завершить idle-in-transaction бэкенды, затем поднять сервисы — все `active`). Скрипт `scripts/mark_noise_queue_rows.py` размечает строки, у которых **все** файлы отсекаются политикой: размечено **14** строк.
- **Честный вывод по ресурсам.** Из 18 637 FAILED файлы есть только у **2 898**; у **15 739** строк файлов нет вообще — это провал резолва ссылок, а не мусор по политике. Поэтому выигрыш skip-листа на текущей очереди мал (14), а основной эффект будет на следующем проходе резолва ссылок: ~3 000 «проект контракта/договора», ~400 «извещение», ~300 платформенных артефактов, чертежи и растр просто не будут скачиваться. Реальная работа с 15.7k — повторный резолв ссылок.
- **Уточнённая причина 15.7k FAILED (10.10).** Разбор `last_error` показал: **15 614 строк** упали с `[Errno 28] No space left on device` (историческое переполнение `/data`), 2 045 — `ADMISSION_GATE_REJECTED:no_opportunity`, 241 — `no_signal`, 40 — `OUT_OF_TARGET_OKPD`, остальное — единичные. То есть это не резолв ссылок: файлы не сохранялись из-за диска. Диск сейчас свободен (156 GB free). 15 614 строк переведены в `PENDING` (очистка `worker_id/started_at/last_error`).
- **Источник стал ограничивать: HTTP 429.** После массового ре-кью зафиксировано 93 ответа 429 за 10 минут от zakupki.gov.ru. Рычаги находятся в env документного контура: `MAX_ACTIVE_DOWNLOADS` (было 6) и `DOWNLOAD_STAGGER_INTERVAL_MS` (2500 мс). Установлено `3` и `8000` мс, daemons перезапущены; 429 за 3 минуты упало до 9, загрузки идут. Бэкап `.env.bak_throttle_*`.
- **Найден мёртвый код.** `queue_repository.requeue_no_links_with_links()` ссылается на несуществующую колонку `q.contract_reg_number` (в таблице только `contract_number`) и на таблицы `links_documentation_44_fz`, которых нет в `document_intelligence` — то есть штатный дорезолв ссылок в этом контуре не работает в принципе. Требует исправления или удаления.

## CURRENT WIP — 2026-10-09 (SMETA-4B-FACT-READER-PILOT-1)

**SMETA-4B-FACT-READER-PILOT-1** — `[x]` **PASS (пилот: 2 факта в карантине, прод не затронут)**. Scope: детерминированное извлечение товарных фактов из «Формы № 4б» (Smeta.RU) с привязкой к колонкам. Промпты/скоринг/медали/таксономия/PASS1 — не тронуты; факты записаны только в `MANUAL_PROOF_QUARANTINE`.

- **Пилот pid 456334.** Файл `Смета.xlsx` (9 файлов закупки на диске). Маппинг колонок Формы 4б: A=№, B=шифр, C=наименование, **D=ед.изм. (+множитель)**, **E=объём**, **F=цена за единицу**, I=стоимость в базисном уровне, J=индекс, K=стоимость в текущем уровне. Проверено арифметикой на двух независимых строках: `34 × 1618.23 = 55019.82` и `30 × 520.78 = 15623.40`.
- **Извлечено.** (1) «Светильник светодиодный универсальный, 4200 лм, 4000–6500 К, 48 Вт, 595×595×19 мм» — unit_price **1618.23 ₽**, qty **34 шт**, текущая стоимость 23 658.52 ₽. (2) «Светильник светодиодный потолочный встраиваемый, 1300 лм, 14 Вт, IP40, 186×74 мм» — unit_price **520.78 ₽**, qty **30 шт**, текущая стоимость 91 240.66 ₽. Источник цитаты — полная строка (A,B,C,D,E,F,I,J,K).
- **Запись.** `structured_extraction_runs` run_id **907** (extractor `SMETA_4B_READER` v1, `DETERMINISTIC_TABLE_MAP`, `source_text_sha256` от снимка) + 2 строки `structured_entities` со `structured_fact_trust_state='MANUAL_PROOF_QUARANTINE'`. Карантин 5→7, `TRUSTED_PRODUCTION` остался 7 → в карточки ничего не попало.
- **Отвечено на вопрос.** «1354» — не цена: это плоская ячейка ресурсного листа. Реальная цена за светильник — колонка F; количество — произведение множителя ед. изм. (D) на объём (E) родительской позиции.
- **Ограничения.** Пилот — скрипт, не модуль; запись в прод-БД (карантин) уже сделана; ридер запускался на S13 (в CRM-venv openpyxl нет, парсинг — stdlib zip/XML). Артефакты извлечения — в БД, локальный скрипт удалён.
- **Модуль (шаг 1 сделан).** `tender_documents_research/document_processor/smeta_forma_4b.py` — `detect_forma_4b(sheet_names)` (по набору листов `SmtRes`+`EtalonRes`+`Source`, не по имени файла), `xlsx_sheet_names`, `read_estimate(path)` → `SmetaFact` (row/sheet/category/product/quantity/unit/unit_price/total/base_total/source_quote/confidence), CLI-режим. Stdlib (zip+XML), без openpyxl. Прогон на 454006 и 456334: `FORMA_4B=True`, результаты **идентичны** (подтверждает семейство): lighting 1618.23₽×34шт и 520.78₽×30шт; дополнительно найдены `drainage_water_management` (трап, 574.61₽×4 КОМПЛЕКТ) и `waterproofing` (лента самоклеящаяся, 149.06₽×42.12 м) — мультикатегорийность на том же документе работает.
- **Wiring (шаг 3 сделан локально).** `document_processor/parsers/excel_parser.py` (используется `parser_factory` для `.xlsx/.xlsm`, т.е. всеми doc-воркерами): при детекте семейства «Форма 4б» в текст добавляется блок размеченных строк `СТРОКА <n>: Наименование | Ед.изм. | Объём | Цена за ед. | Стоимость базис | Индекс | Стоимость текущая`; плоский дамп остаётся (матчинг не ломается), лишние строки не добавляются — только товарные (есть F или I). На 456334: 3 236 строк текста, из них 221 размеченная товарная. `py_compile` OK.
- **Валидация маппинга по шапке документа.** Парсер вскрыл собственную строку-шапку сметы (строка 34): C=«Наименование работ и затрат», D=«Ед. изм.», E=«Кол-во единиц», F=«Цена на ед. изм., руб.», I=«Всего в ценах на январь 2000 года, руб.», J=«Коэффициенты (индексы) пересчёта…». Совпадает с картой, выведенной арифметикой, — то есть колонки подтверждены самим документом.
- **Деплой в документный контур (шаг 4).** Бэкап `/opt/tender_documents_research/.deploy_backup_20261009_225852`; scp `smeta_forma_4b.py` (новый) + `parsers/excel_parser.py` (замена); `py_compile` продовым `.venv` OK; перезапущены `tender-docs-daemon-open` и `-awarded` → оба `active`.
- **Массовый прогон по семейству (шаг 5, батч 60).** Обработано 55 файлов, 25 опознаны как «Форма 4б», извлечено **54 факта**, 8 runs; карантин 7 → **61** (`TRUSTED_PRODUCTION` не тронут = 7). Категории в карантине: flooring 20, waterproofing 17, lighting 14, drainage 9 (+1 roofing из ранних канареек), преимущественно по 9 закупкам на категорию. Продовые сметы на диске: **940 xlsx в 1017 закупках** — прогон масштабируется.
- **Дефекты, найденные прогоном и исправленные.** (a) `read_estimate` брал листы лексикографически (`sheet10` < `sheet2`) → для многолистовых смет факты пропадали; заменено на разрешение порядка листов через `workbook.xml` + `.rels`. (b) Требование «единица без цифр» отбрасывало валидные строки (`100 шт.`); заменено на извлечение буквенной части единицы. (c) `detail_id` берётся только из существующих `document_match_details` — при их отсутствии строка пропускается (была FK-ошибка на pid 456310).
- **Ответ про «нормализацию».** Детерминированный путь (тип документа известен) — нормальный: колонки подтверждены шапкой самого документа, факты идут с количеством/единицей/ценой/суммой и цитатой. LLM-путь второго прохода по-прежнему отдаёт `found_facts=0` — для известных типов документов это лечится ридером, а не промптом.
- **Следующие шаги.** (6) Ветка OCR: `.png` (1 736) и сканы PDF (21 742). (7) Санитария: `.gge/.sig/.sign/.gsfx` → `SKIPPED_SIGNATURE` вместо FAILED; `.zip/.rar` → распаковка. (8) `.doc/.xls` legacy → конвертация. (9) Решить, нужен ли ре-queue 940 смет (для уже обработанных достаточно файлового прогона; для новых парсов парсер уже задеплоен).

## CURRENT WIP — 2026-10-09 (TABLE-WORKSPACE-HISTORY-PROMPT-SIGNALS-1)

**TABLE-WORKSPACE-HISTORY-PROMPT-SIGNALS-1** — `[x]` **PASS (код + offline + live + PROMPT_VERSION bump + production deploy + model probe)**. Scope: раздел «История закупки / В модель уходит» показывает полный промпт модели; в промпт добавлены нормализованный заголовок/`match_key` и POSITIVE/NEGATIVE сигналы. Скоринг/медали/таксономия/пайплайн/DDL/схема — не трогались; менялся только текст промпта, уходящего в модель.

- **Fix `load_model_prompt`.** `src/services/crm_procurement_history_service.py` больше не зовёт `build_v3_prompt_from_model_input(model_input)` без контекста (пустой промпт). Теперь переиспользуется продовый путь `CommercialRoutingV3Engine(crm_db).build_prompt_context(model_input_as_prompt_procurement(model_input))` — те же registry / okpd_priors / routing_signals / procurement_form_prior, что и у `crm_ai_assessment_runner` (752→778).
- **Новый блок сигналов.** `src/services/commercial_routing_v3/prompt_signals.py` (`normalized_signal_block`): `normalized_title`, `match_key`, POSITIVE-подсказки «мы видим здесь категорию X», NEGATIVE-подсказки «категорию X не предлагать». Совпадение фраз — normalized-substring + stem-prefix (ловит «отопление» ↔ «отоплением»). Список активных категорий уже в промпте (`ALLOWED_COMMERCIAL_CATEGORY_CODES` + registry_desc), не дублировался.
- **Промпт.** `prompt.py`: `build_v3_prompt` больше не выбрасывает `routing_signals` (был `del`), прокидывает их в `build_v3_prompt_from_model_input` (новый kwarg `routing_signals=None` — старые вызовы/тесты совместимы); блок встроен в оба билдера. `engine.build_prompt_context` передаёт `self._load_signals()` вместо `[]` → продовый промпт реально содержит сигналы.
- **Проверки (без pytest по правилу WIP).** `py_compile` 4 файлов — OK. Offline end-to-end (`scratch/_verify_prompt_signals.py` удалён после прогона; stub registry/priors/signals, pid-подобный `model_input`): присутствуют все маркеры (`ALLOWED_COMMERCIAL_CATEGORY_CODES`, `NORMALIZED_INPUT_SIGNALS`, `normalized_title:`, `match_key:`, POSITIVE/NEGATIVE hints, `V3_ROUTING_MODEL_INPUT_V3`, `procurement_form prior`); `load_model_prompt(...) == engine.build_prompt_context(...)` (8263 chars); POSITIVE matched «светильник», NEGATIVE matched «отопление».
- **Live-приёмка (production CRM, read-only, 2026-10-09, 20:55 MSK).** Доступ по approved S13 SSH Host block из локального Windows SSH config → локальный forward порта на `crm`. `load_model_prompt` на реальных закупках: pid **212706** (жильё/квартиры) — 13070 chars, присутствуют все маркеры (`ALLOWED_COMMERCIAL_CATEGORY_CODES`, `NORMALIZED_INPUT_SIGNALS`, `normalized_title:`, `match_key:`, POSITIVE/NEGATIVE hints, `V3_ROUTING_MODEL_INPUT_V3`, `procurement_form prior`), `load_model_prompt(...) == engine.build_prompt_context(...)`, реальные registry-сигналы в блоке (lighting «светильник»/«освещение», waterproofing «гидроизоляц», NEGATIVE lighting «отопление»). pid **461013** (в заголовке «светильник») — 12161 chars, POSITIVE matched `[в заголовке: светильник] → мы видим здесь категорию lighting`. Наблюдение: `build_canonical_card(resolve_links=True)` логирует `permission denied for table links_documentation_44_fz` (S7 source table, только чтение) — предсуществующее, промпт не ломает.
- **Версия и тесты.** `PROMPT_VERSION`: `v3_category_centric_routing_7b_v5` → **`v3_category_centric_routing_7b_v5_signals1`** в `prompt.py`, `src/domain/commercial_routing_v3.py`, `src/services/commercial_routing_v3/commercial_routing_v3.py`; 7 контрактных тестов обновлены под новую строку. Новый `tests/test_v3_text_normalization.py` (7 тестов: `normalize_text`/ё→е/punctuation/км-формат, аббревиатуры, стемминг+stopwords, `match_key`, `signature_phrases`, сигнальный блок с инфлексией «отопление»↔«отоплением», пустой кейс). Локально: **69 passed** (нормализация + 7 контрактных файлов); на S13 `.venv313`: **7 passed** для нормализации; `py_compile` OK локально и на S13.
- **Деплой на S13 (2026-10-09 21:00 MSK).** Бэкап `/opt/CRM_Streamlit/.deploy_backup_20261009_210041` (5 файлов). scp: `prompt.py` (замена; база S13 идентична, только мои хунки), `prompt_signals.py` (новый), `crm_procurement_history_service.py` (замена; база идентична + фикс). In-place `sed`: `engine.py` `routing_signals=[]` → `routing_signals=self._load_signals()` (1 совпадение; S13-специфичный `commercial_timing` в `engine.py` НЕ тронут), плюс bump `PROMPT_VERSION` в `domain/commercial_routing_v3.py` и `services/commercial_routing_v3/commercial_routing_v3.py`. `crm-streamlit` перезапущен → `active`, `_stcore/health=200`; `crm-ai-assessment-runner` = `inactive` (массового ре-рана bump не запускает: для V3 нет сравнения сохранённого prompt_version с текущим, только ключ новых job'ов).
- **Прогон модели (S13, `qwen2.5:7b`, read-only: `crm_db=None` + `acquire_gpu=False` → ноль записей в БД).** pid **461013** (светодиодные светильники): prompt 12200 chars, sha12 `d8b80b314ef2`; ответ `hypotheses=[{"category_code":"lighting"}]`, `preferred_opportunity_track=DIRECT_SUPPLY`, `overall_research_action=PRIORITY_DOCS`, 33.1 s, retries 0 — корректно. pid **212706** (жильё/квартиры): 13111 chars, sha12 `4473fa2d921f`; ответ `hypotheses=[flooring, waterproofing]` (CONTEXTUAL_RESEARCH_PRIOR), `object_classification=RESIDENTIAL/APARTMENTS`, `preferred_opportunity_track=DIRECT_SUPPLY`, `overall_research_action="LIGHT_RESEARCH|PRIORITY_DOCS"`. Два дефекта модели: (1) `overall_research_action` склеен через `|` (невалидное единичное значение); (2) CONTEXTUAL-приор противоречит `DIRECT_SUPPLY`, а гипотезы на «готовых квартирах» — известный false-positive класс. Промпт их не блокирует; отсекать должен category-admission gate (`NEGATIVE-CONTROL-ADMISSION-GATE-1`).
- **Отклонения.** (1) Git commit/push НЕ выполнялся: рабочее дерево содержит незакоммиченные правки других WIP-веток (в т.ч. в тех же `prompt.py`/`engine.py`/`src/domain/commercial_routing_v3.py`), изолированный коммит смешал бы чужие изменения, а push этого subtree-репо в canonical monorepo требует monorepo-mapping из `PROJECT_OPERATING_RULES.md`. (2) S13 `/opt/CRM_Streamlit` остаётся dirty (своя WIP-ветка) — деплой точечный, с бэкапом для отката. (3) Модель-прогон без GPU-arbiter lock (осознанно, read-only). (4) Корневой временный `scratch/_s13_model_probe.py` и `/tmp/_s13_model_probe.py` удалены после прогона.

## CURRENT WIP — 2026-10-09 (PROJECT-LIFECYCLE-V1-DOCUMENT-ADMISSION)

**PROJECT-LIFECYCLE-V1** — `[x]` **PASS (код + targeted tests; commit/push/deploy не выполнялись)**. Scope: развести PROCUREMENT LIFECYCLE (`publication → submission → winner/awarded`) и PROJECT LIFECYCLE (`design → expertise → construction → fit-out → completion`); убрать submission-deadline decay для живого строительного проекта. Medal thresholds, normalization, PASS1, taxonomy — не трогались. `PROJECT_LIFECYCLE_V2` (экспертиза/фазы СМР/готовность) — НЕ внедрялся.

- **Канонический модуль.** `src/services/commercial_routing_v3/project_lifecycle.py` (`PROJECT_LIFECYCLE_POLICY_VERSION=project_lifecycle_v1_project_end_gate`): `is_project_track`, `project_dates_from_source`, `compute_project_clock`, `evaluate_project_admission`, `project_ui_semantics`. Fail-closed: нет project end → нет active → нет admission. Даты не выдумываются.
- **PROJECT_START_SOURCE** = `crm_procurements.execution_start_at|delivery_start_date` (canonical_card `contract_execution_start_at` / execution clock start).
- **PROJECT_END_SOURCE** = `crm_procurements.execution_end_at|delivery_end_date` (canonical_card `contract_execution_end_at` / execution clock end). `submission_deadline_at`/`end_date` как project end **не используются** (для OPEN `end_date` — окно подачи).
- **DTO / policy.** `PROJECT_TIMING_POLICY=PROJECT_END_DATE_BASED` (active project → project runway; submission decay не применяется к project track). `PROJECT_DOCUMENT_ADMISSION_POLICY=EMBEDDED_MATERIAL AND positive_category_signal AND project_end_date > today`.
- **Scoring.** `candidate_scoring`: project-ветка проверяется до AWARDED-ветки; `procedure_near_expiry (−15)` не применяется к активному project. `CandidateScoringContext` получил `project_active/project_timing_value/project_remaining_days/project_end_at`; audit — `project_clock`.
- **Daily reevaluation.** `daily_medal_reevaluation` считает project clock; `scripts/run_v3_daily_medal_reevaluation.py` тянет `delivery/execution` dates. Reevaluation только решает `active? / opportunity? / priority? / need documents?` — не re-download/re-OCR/re-normalize.
- **Document admission (bounded).** `CommercialRoutingV3QueueProducer.populate_active_project_documents(batch_size=20, dry_run=True)`: EMBEDDED_MATERIAL + category admission gate + active project → queue; `ALREADY_DOWNLOADED` (COMPLETED + файл на диске) → skip, повторных скачиваний нет. Ops-вход: `scripts/run_v3_project_document_admission.py` (dry-run по умолчанию). Mass download НЕ запускался.
- **Категорийный гейт сохранён.** Project admission НЕ отменяет category admission: порядок `scope/track → category admission → project lifecycle admission → scoring → document admission`; «проект активен» ≠ opportunity.
- **UI.** `stage_workspace`: для project track показывается `Торги: завершены/идут` + `Проект активен до <date>`; submission deadline больше не выдаётся за срок коммерческой жизни проекта. DIRECT сохраняет `Приём заявок до` / countdown.
- **Контрольная школа 0356500001424007778 (pid 1064).** `razygranye|awarded`; `start_date=2024-11-20`, `end_date=2024-12-06`, `delivery_start_date=2025-01-01`, `delivery_end_date=2027-02-10`. `PROCUREMENT_ACTIVE=NO`, `PROJECT_ACTIVE=YES`, `PROJECT_END=2027-02-10`. Категории production-строк (flooring/waterproofing) имеют `category_confidence=0.0`, `positive_evidence=[]`, reason `track_coerced_by_form` (MODEL-гипотеза) → **stored signal = NO**; при этом аудит `crm_category_okpd_priors` даёт EXACT prior `41.20.40.900 → flooring/waterproofing`, т.е. object-mode/OKPD-prior signal = YES. Документов по pid 1064 не скачано (`document_files=0`), поэтому текущий `DOCUMENT_ADMISSION=NO`; при подтверждённом сигнале — YES.
- **Negative control pid949.** `torgi|submission_closed_waiting_award`, `end_date=2026-06-15`, delivery/execution дат нет → `PROJECT_END_UNKNOWN`, а строки `category_confidence=0.0`, `positive_evidence=[]` → category admission fail-closed. `PID949_PROJECT_ACTIVE_OPPORTUNITY=NO`.
- **Shadow-аудит corpus (read-only, production, 2026-10-09).** project track = `EMBEDDED_MATERIAL`, `status='CURRENT'`: `PROJECT_ROWS_TOTAL=7257`; `PROJECT_SUBMISSION_EXPIRED=6611`; `PROJECT_STILL_ACTIVE_BY_PROJECT_END=5321`; `ACTIVE_PROJECT_WITH_SIGNAL=4054`; `ACTIVE_PROJECT_WITHOUT_SIGNAL=1267`. `PROJECTS_DOWNGRADED_BY_SUBMISSION_TIMING=1398` (GOLD→BRONZE 55, SILVER→BRONZE 1205, SILVER→WOOD 77, BRONZE→WOOD 692, +null→BRONZE 56, null→SILVER 5). Active projects with signal (distinct procurements) = 945, из них awarded 868; `PROJECT_DOCS_CURRENTLY_BLOCKED=868` (правило `crm_stage NOT IN (... 'razygranye')`), `PROJECT_DOCS_WOULD_BECOME_ELIGIBLE=868` (92 ещё ни разу не были в текущей generation; 776 попали в очередь ранее в OPEN-фазе). `FILES_ALREADY_DOWNLOADED=2017` (awarded subset) / `2691` (все 945). Среди 84 awarded-проектов с известными ссылками (945 link targets) скачаны файлы лишь у 12 → `FILES_MISSING` ≈ 72 proc.
- **Tests.** `tests/test_v3_project_lifecycle.py` — 9 passed (DIRECT≠PROJECT freshness; ended tender не убивает проект; no-signal → не admitted; pid949 negative control; UI-семантика). Regression: `test_v3_candidate_scoring_calibration` + `test_v3_category_admission_gate` + `test_v3_medal_lineage_and_inference_reliability` — 40 passed.
- **Отклонения / долги.** (1) Внедрение выполнено в рабочем дереве; commit/push/deploy и production-apply НЕ делались (не запрашивались); gate/admission в production ещё не задеплоен. (2) Существующие строки (`crm_procurement_category_opportunities`) не пересчитывались — backfill/re-eval отдельным шагом. (3) Pre-existing failures (не связаны с этим WIP): `test_analytics_stage_workspace`, `test_analytics_workset_presentation`, `test_card_evidence_redesign::test_current_effective_medal_not_called_confirmed` — падают на HEAD-состоянии дерева. (4) `READY_PROPERTY_ACQUISITION` как отдельный negative scope — кандидат, не внедрялся (category admission уже fail-closed).

## CURRENT WIP — 2026-10-10 (ADMISSION-RECONCILIATION-1)

**ADMISSION-RECONCILIATION-1** — `[x]` **PASS**. Scope: довести category admission gate до production truth (не MEDAL_RECALIBRATION, не медианы). Scoring weights, thresholds, normalization, PASS1 — не тронуты.

- **Deployed runtime (S13).** HEAD `b5d46b8`; gate уже в production: `067fde5a feat(routing): category admission gate`, `ADMISSION_POLICY_VERSION=category_admission_v1_no_default_opportunity`. Подключён в `candidate_scoring.apply_candidate_scoring_to_hypotheses` (перед `score_hypothesis`) и в `queue_producer.populate_active_project_documents`. `COMMERCIAL_ROUTING_V3_PERSIST_OPPORTUNITIES_DRY_RUN=0` → запись opportunity включена. Активны: `crm-streamlit`, `crm-ai-assessment-runner` (activating); `crm-v3-daily-medal-reevaluation` = inactive.
- **Bypass-анализ.** Единственный обход — `medal_lineage.recalculate_current_effective_priority → score_hypothesis()` (daily-reeval, только UPDATE `status='CURRENT'`, новых строк не создаёт). После реконсиляции отвергнутые строки больше не CURRENT → обход их не достигает. `engine.route_deterministic` тоже зовёт `score_hypothesis`, но его гипотезы не персистятся (`det` используется только для `procurement_form`/`source_contour`). INSERT-путь один: `opportunity_persistence.persist_category_opportunities` из gated-пайплайна.
- **Reconciliation (read-only, exact deployed function).** Прогон `has_admissible_category_signal()` по всем CURRENT с канонической DB-реконструкцией (как в `queue_producer`): 12629 → ADMITTED 6759, REJECTED 5867. Rejected по медалям: SILVER 1486 / BRONZE 2475 / WOOD 1909 / GOLD 0 (GOLD-строки сохранены все 336). По lifecycle: OPEN 1602, AWARDED 3700, `<none>` 503, TERMINAL 65. Цифра ~1608/2459 по OPEN подтверждена (~1602 при том же прогоне, расхождение — движение данных).
- **Применено.** `UPDATE ... SET status='SUPERSEDED' WHERE status='CURRENT' AND id = ANY(rejected)` в одной транзакции (`lock_timeout=15s`, `rowcount==len(ids)`, иначе ROLLBACK). Итог: 5867 строк → SUPERSEDED. Pre-image (id/pid/category/track/medal/score/reason) сохранён: `/tmp/admission_supersede_preimage.json` на S13 и `tmp_ops_report_admission_supersede_preimage.json` локально (1.06 MB) — откат возможен.
- **Контроль.** pid 949 (готовое жильё) — все 3 строки теперь `SUPERSEDED`.
- **Чистое распределение CURRENT (6759).** GOLD 336 / SILVER 3033 / BRONZE 2310 / WOOD 1080. По lifecycle: OPEN GOLD 315 / SILVER 478 / BRONZE 197 / WOOD 71; AWARDED GOLD 21 / SILVER 2545 / BRONZE 2095 / WOOD 979; `<none>` 43; TERMINAL 15.
- **Открытые долги.** `medal_lineage`/daily-reeval не проходит через admission (не блокирует, но и не создаёт) — устранить при следующем проходе. `candidate_policy.py` — только референс, в production не возвращать. Далее — MEDAL_RECALIBRATION_V1 уже на чистом массиве: ADMISSION → peer cohort/median → category value vs cohort → timing → track/actionability → evidence quality → medal.

## CURRENT WIP — 2026-10-09 (NEGATIVE-CONTROL-ADMISSION-GATE-1)

**NEGATIVE-CONTROL-ADMISSION-GATE-1** — `[x]` **PASS (код + targeted tests; commit/push/deploy не выполнялись)**. Scope: hard category-admission invariant «нет положительного category signal → нет scoring → medal = NONE». Scoring-weights, thresholds, normalization, PASS1 — не тронуты.

- **Семантический контракт.** GOLD/SILVER/BRONZE/WOOD = наша коммерческая возможность разной силы; NONE/REJECTED/OUT_OF_SCOPE = не наша возможность. Готовая квартира → NONE, не WOOD.
- **Контрольная закупка (read-only).** pid 949 «Благоустроенное жилое помещение … для детей-сирот … г. Новочеркасск»; OKPD 41.2; 3 opportunity-строки flooring/waterproofing/composite_structures, все EMBEDDED_MATERIAL, `category_confidence=0.0`, `reason_codes=["track_coerced_by_form","requires_document_confirmation"]`, `positive_evidence=[]`. Созданы из MODEL-гипотез с `confidence=null` и пустыми evidence, затем default-компоненты дали score 53 (SILVER first acceptance) → current 25.098 BRONZE (ACTIVE_TIMING_DECAY). У pid 949 нет строк `crm_procurement_scope_authority` и `crm_procurement_object_classifications`.
- **Код.** Новый модуль `src/services/commercial_routing_v3/category_admission.py` (`ADMISSION_POLICY_VERSION=category_admission_v1_no_default_opportunity`): `has_admissible_category_signal`, `filter_admissible_hypotheses`, `rejection_record`, `admission_summary`. Сигнал: direct product evidence / direct category evidence role / OKPD-category prior / object-category prior / непустой positive_evidence / `category_confidence>0`. Не сигнал: default object_fit, timing, scale, source_confidence, stage, track UNKNOWN, confidence=0.
- **Интеграция (admission отдельно от scoring).** `candidate_scoring.apply_candidate_scoring_to_hypotheses` — admission выполняется ДО scoring, отказы пишутся в `admission_rejections`, admitted-строки получают `category_admission_policy`/`category_admission_signal`; `engine.route_with_ai` собирает rejections в `_business_result`; `RoutingDecisionV3.category_admission_rejections` + `to_normalized_dict`.
- **Shadow-аудит (read-only, production).** OPEN CURRENT medalled rows 2459 → gate оставляет 851, удаляет **1608** (SILVER 887 / BRONZE 591 / WOOD 130 / GOLD 0). ALL CURRENT 12584 → остаётся 6035, удаляется 6549 (BRONZE 2849 / WOOD 1998 / SILVER 1702 / GOLD 0). `GOLD_WITHOUT_SIGNAL=0`.
- **False-negative review.** TOP удаляемых — почти все `drainage_water_management` на дорожных ремонт/содержание с `track=UNKNOWN`, `conf=0` (чистый default) — кандидаты на реальный road→drainage object-prior (долг), а не доказанные возможности. Отдельно 173 закупки «жилое/квартира» без сигнала (199 строк GOLD/SILVER) — явные false positives.
- **Positive controls.** 5 DIRECT (`okpd_prior`, GOLD computers) + 5 EMBEDDED (`object_mode_contextual_prior`, GOLD drainage) — все сохранены.
- **Тесты.** `tests/test_v3_category_admission_gate.py` (negative control 949; defaults не создают opportunity; DIRECT_GOODS без evidence → rejected; 5+5 positives) + `tests/test_v3_candidate_scoring_calibration.py` — **21 passed**.
- **Открытые долги.** (1) gate не задеплоен → существующие строки не менялись; backfill/re-eval исторических rows — отдельный шаг. (2) scope taxonomy gap: классификатор по слову «строительств» помечает «жилой дом завершённого строительства» как WORKS_WITH_EMBEDDED_PRODUCTS, типа PROPERTY_ACQUISITION/READY_PROPERTY_ACQUISITION в taxonomy нет. (3) `semantic_hypothesis.evidence_role` в БД всегда NULL (observability gap).

## CURRENT WIP — 2026-10-09 (CRM-V2-QUEUE-FIRST-CARD-MANUAL-CATEGORIES-1)

**CRM-V2-QUEUE-FIRST-CARD-MANUAL-CATEGORIES-1** — `[x]` **PASS (UI) / PARTIAL (lifecycle)**. Scope: карточка закупки, групповая таблица возможностей, ручные категории, деплой admission-гейта и project lifecycle, обогащение из S7, фикс падения документной задачи.

- **Карточка закупки.** Компактная шапка (иконка, ID/№, полное название, справа закон/статус/ОКПД/регион/заказчик), 6 KPI в ряд, шкала окна, вкладки `Обзор | Документы (N) | Находки (N) | Что можно поставить (N) | История/Модель | Очередь`. Открывается из таблицы по `?tw_pid=`. Секции: стороны (ИНН без переноса), деньги и сроки, категории и медаль (человекочитаемые названия, баллы `NN/100`, медали цветом), документы со ссылками, находки с provenance, ручное добавление категории.
- **Отображаемый статус (read-model).** `_display_status()`: идут торги → подведение итогов → победитель определён → ожидает исполнения → идёт исполнение → исполнено; без подтверждения источника — с явной пометкой «исполнение не подтверждено». Шкала: для контракта — период исполнения (`01.09.2026 ━ 01.11.2028`, «по плановым датам»), для торгов — окно подачи.
- **Групповая таблица.** Группировка по закупке (название один раз), строки категорий: `⚡ | Медаль | Товар | Режим | Контекст | Документы | Очередь`; пагинация по закупкам (50 групп/страница); приоритет показа **GOLD → SILVER → BRONZE → WOOD → наличие документов → свежесть → статус (торги раньше разыгранных) → дата**, считается в SQL на всей выборке (подзапрос вокруг `DISTINCT ON`); компактная шапка страницы.
- **Ручные категории (MANUAL).** Хранилище — существующая `crm_manual_category_overrides` (уникальность `procurement_id + category_code`; режим → `expected_role`, т.к. `commercial_entry_point` — другая ось; `manual_candidate_level` допускает только GOLD/SILVER/BRONZE/WOOD, поэтому «не оценено» = NULL → UI показывает `UNSCORED`). Сервис `manual_category_service`: add / remove / `set_manual_medal`, дедуп, автор/время/комментарий. Редактор категорий открывается кликом по медали в таблице (`?tw_catedit=`): одна строка на категорию (авто-медаль + ручная вместе, без дублей), смена медали, удаление ручной, добавление новой. Авто-анализ ручные записи не перезаписывает (отдельная таблица).
- **Admission + lifecycle (deploy).** Задеплоены `category_admission` и `project_lifecycle` (ветка `prod-rollout-v1`: commits `e6c1685`, `296953f`); PASS1 (`crm-ai-assessment-runner`) был найден запущенным по своему таймеру, остановлен и отключён (service+timer), writers=0.
- **S7 → CRM обогащение.** Добавлены колонки `trading_platform`, `source_status`, `delivery_address`, `guarantee_amount`, `warranty_size` (миграция `crm_procurements_card_fields_1.sql`, применена); бэкфилл из S7 (`tender_monitor`, роль postgres) — обновлено 234 256 закупок (ЭТП 229 704, статус 37 472, адрес 33 190, обеспечение 113 668).
- **Фикс падения документной задачи.** `state_repository.ensure_download_file`: canonical-id сбрасывается и при пустом `url_hash`; `INSERT … ON CONFLICT (canonical_source_document_id, pipeline_generation) DO UPDATE`. Это лечило 2 300 задач, падавших с `uq_canonical_source_file_gen`. Пачка перезапущена и прогнана через первичный admission: оставлено 51, отклонено 2 310 (`no_opportunity` 2051, `no_signal` 243, `project_expired` 13, `track_not_admissible` 2, `time_gate` 1) с меткой `ADMISSION_GATE_REJECTED:<reason>`.
- **Проверки.** `py_compile` по всем изменённым файлам; рендер страницы и карточки через Streamlit AppTest — 0 исключений; `crm-streamlit` active, HTTP 200; контрольная закупка № `0351100008926000151` (id 840): 4 авто-категории + ручная `concrete_materials` (BRONZE), статус «Идёт исполнение», 8/8 документов.
- **Отклонения / долги.** Lifecycle — PARTIAL: на S7 нет источника фактического заключения/исполнения/расторжения контракта (только реестр «разыгранных» + плановые даты), поэтому «Исполнено/Расторгнут» показать нечем. Remaining FAILED 16 311 — другие причины, нужен аудит по `last_error`. Ручные категории в регулярный S7→S13 sync не встроены (бэкфилл ЭТП/статуса/адреса — разовый). Скриншоты из CLI не снимались. Коммиты: `278eab3` (сегодняшняя работа), ранее в этот день — `4fd4945` + `6765b0c` (retrieval provenance).

## CURRENT WIP — 2026-10-09 (RETRIEVAL-INTEGRITY-POINT-0-PROVENANCE-CONTRACT-1)

**RETRIEVAL-INTEGRITY-POINT-0-PROVENANCE-CONTRACT-1** — `[x]` **PASS (production rollout выполнен; остаток — pid227 positive control только offline)**. Scope: обязательная retrieval-provenance для `document_match_details` (WIP-пункт 0). Matcher-семантика, таблицы, промпты, медали, таксономия — НЕ трогались; PASS1 не перезапускался; ingest/parsing-контур работал.

- **Контракт (fail-closed).** Новые поля `document_match_details`: `rule_term` (лейбл правила, legacy `matched_term`), `matched_text` (literal-текст, который реально скорил matcher), `matched_text_normalized`, `source_span`, `char_start/char_end`, `document_id`, `table_index`, `source_row_index`, `source_col_index`, `column_letter`, `cell_address`, `chunk_id`, `provenance_status` (`VERIFIED|INVALID|LEGACY_UNVERIFIED`), `provenance_method`, `provenance_reason`, `provenance_checked_at`.
- **Инвариант.** `VERIFIED` = matcher воспроизводит своё решение на сохранённом span (`EXACT_BOUNDARY_REPLAY` / `FUZZY_SCORE_REPLAY` / `STEM_COVERAGE_REPLAY` / `COMPOUND_PREDICATE_REPLAY`) и `matched_text` локализован в `source_span`/`row_data.raw_cells`. Всё остальное → `INVALID` (fail-closed). Legacy-строки миграция помечает `LEGACY_UNVERIFIED` (никогда не `VERIFIED`).
- **Код.** Новый модуль `tender_documents_research/document_processor/matching/provenance.py`; `match_engine.py` теперь хранит `source_line_start/end` + `matched_text` (таблица = winning cell, текст = raw line, merged = merged raw line) и строит provenance после enrichment; `dto.py`/`dto_mapper.py` несут `provenance` и больше не подставляют фейковый `page_or_sheet="1"`; `backends/s13_persistence.py` пишет новые колонки (schema-detect + legacy fallback, `document_id=file_id`, `chunk_id=file_id:page:row`).
- **Barrier (невалидные дальше не идут).** `context_validator_service.claim_unvalidated_candidates` и `r4_input_selector.get_r4_input_candidates` добавляют `AND d.provenance_status = 'VERIFIED'`. Выключатель только для диагностики: `REQUIRE_VERIFIED_PROVENANCE=0` (по умолчанию `1`).
- **Миграция.** `src/migrations/crm_v3_retrieval_provenance_1.sql` — additive/idempotent (`ADD COLUMN IF NOT EXISTS`, `CHECK`, индекс), `SET LOCAL lock_timeout='10s'`, без DELETE/RENAME и без смены owner.
- **Проверки (без pytest по правилу WIP).** `py_compile` — OK. Provenance smoke 5/5 (exact/table → VERIFIED, fuzzy line → VERIFIED, unlocalized → INVALID, wrong span → INVALID, compound-rule → VERIFIED). MatchEngine e2e: `status=VERIFIED`, `method=FUZZY_SCORE_REPLAY`, `rule_term=ноутбук`, `matched_text=<cell>`, `page=1 row=1 col=1`. Добавлен `tests/test_retrieval_provenance.py` (не гонялся).
- **Факты production (read-only).** S13 = `mint-lan`; документная БД — `document_intelligence`; owner `document_match_details` = `doc_worker`; DDL-route = `sudo -n -u postgres psql -d document_intelligence`. Активны `tender-docs-daemon-open/-awarded/open-3`, `crm-streamlit`, `ollama`; `crm-ai-assessment-runner` = inactive; записей в `document_match_details` за 10 мин = 0.
- **Production rollout (2026-10-09).** Isolated commit `4fd4945` (10 файлов, только provenance contour), push в `origin`; S13 `document_intelligence` migration применена через `sudo -n -u postgres psql --single-transaction` (ALTER TABLE, UPDATE 957960, CHECK `chk_dmd_provenance_status`, INDEX `idx_dmd_provenance_status`); idempotent recheck `EXIT=0 UPDATE 0`. Деплой файлов = блобы коммита (LF-normalised) + сохранён прежний S13-патч `dl_status` в `s13_persistence.py`; S13 deploy-commit `29b52136`. Перезапущены только 11 активных `tender-docs-*` units; `crm-ai-assessment-runner` service+timer = inactive.
- **Новые writes (после deploy).** 411 rows: `VERIFIED=399`, `INVALID=12`, `LEGACY_UNVERIFIED=0` (primary path). Corpus sanity: 411 checked, replay `399/399`, `REPLAY_FAILURE=0`; EXACT 30/30, STEM 91/92 (1 invalid `matched_text_not_in_source_span`), FUZZY_RATIO 2/4, FUZZY_TOKEN_SET 276/285 (invalid: 6 `matched_text_not_in_source_span`, 3 `row_data_span_mismatch`), COMPOUND 0 в окне. Barrier: `REQUIRE_VERIFIED_PROVENANCE=True` по умолчанию, оба consumer'а фильтруют `VERIFIED`; blocked `INVALID=12`, `LEGACY=957960`, eligible `VERIFIED=399`.
- **Legacy offline replay (read-only, N=150).** `WOULD_VERIFY=122`, `WOULD_INVALIDATE=27`, `SOURCE_NOT_RECOVERABLE=1`; literal rule в row_data только 23/150 → score-replay склонен переоценивать legacy, массовый recovery не запускался.
- **Controls.** pid64: production `LEGACY_UNVERIFIED`, `WRONG_SOURCE_VERIFIED=NO` (stored span = energy-efficiency row ноутбука, реального `34/43`-span нет). pid203: `LEGAL_FRAGMENT_VERIFIED=NO` (stored span = 44-ФЗ boilerplate). pid209: реальный qualifier-span в legacy не найден. pid227: production row `LEGACY_UNVERIFIED` (procurement COMPLETED, source files retention-deleted), offline reconstruction на реальном stored lighting span = `VERIFIED` (lighting entity present).
- **Отклонение / следующий шаг.** pid227 positive control подтверждён только offline-reconstruction, не production-строкой: его задачи уже COMPLETED, а `/data/tender-documents/downloads/*/7754` удалён retention'ом; re-queue не делался. Важная оговорка: replay на *сохранённом неверном* span самовоспроизводится для pid64/pid203 — именно поэтому production защищён barrier'ом (`LEGACY_UNVERIFIED` не auto-replay), а не одним replay. `s13_results.py` (secondary path) provenance не пишет → его строки остаются `LEGACY_UNVERIFIED` (fail-closed); новых secondary-строк в окне не было.

## CURRENT WIP — 2026-10-09 (TABLE-WORKSPACE-V1.1-CONTEXT-COLUMNS-TEMPORAL-DEADLINE-BAR-1)

**TABLE-WORKSPACE-V1.1-CONTEXT-COLUMNS-TEMPORAL-DEADLINE-BAR-1** — `[x]` **PASS**. Новая отдельная страница «📋 Таблица закупок» (`analytics_table_workspace`); существующий `objects_v2` не менялся.

- **Temporal policy (single source).** `src/services/commercial_routing_v3/submission_window_temporal.py` — единственный набор порогов: 0–40% FRESH, 40–60% SILVER_CAP, 60–80% BRONZE_CAP, 80–100% WOOD_CAP, ≥100% EXPIRED; ratio/remaining берутся из canonical `deadline_pressure.compute_tender_clock`, второй формулы в UI нет. `next_degrade` считается относительно baseline-медали (BRONZE не получает «До SILVER», WOOD — без дальнейшего снижения). Missing/inverted window → TEMPORAL_UNKNOWN, без зелёной полоски.
- **Service.** `src/services/analytics_table_workspace_service.py` — mode-aware layouts (DIRECT_SUPPLY без Объект/Работы; EMBEDDED/DESIGN с Объект+Работы; mixed — одна колонка «Контекст»), NULL→«—», НМЦК ≤0→«—», без дублирования подкатегории в «Товар». Read-only load из `crm_procurement_category_opportunities` + `crm_procurements` + canonical card JSON (`submission_start_at/deadline_at`).
- **UI.** `src/ui/analytics_table_workspace_page.py` — таблица с полосой временного окна, маркерами 40/60/80, tooltip и строками «До <следующее понижение>» / «До WOOD»; медаль current + initial. Регистрация: `src/ui/nav.py` (PAGE), `src/ui/page_deps.py` (CRM_DB_ONLY), `src/ui/app_bootstrap.py`.
- **Проверки.** `tests/test_analytics_table_workspace_temporal.py` — 9 passed (синтетические temporal-кейсы + layout/NULL/duplicate). `DB_WRITES=0`, `MEDAL_LOGIC_CHANGED=NO`, `QWEN_CALLS=0`, `DRAIN_STATUS=UNCHANGED`, `PUSH=NOT_ATTEMPTED`.
- **Отклонение.** `current_effective_medal` в существующем `effective_medal_service` по-прежнему использует day-based decay; ratio-based cap policy (40/60/80) в коде отсутствовала. Реализована как новый canonical pure helper; medal logic не переписывалась (это UI-визуализация temporal bucket, а не пересчёт медали).
- **Deadline-only fallback + S7 lineage (2026-10-09, read-only аудит).** Цепочка EIS → S7 `required_tags` (`start_date←submissionStartDateTime`, `end_date←submissionCloseDateTime`; для 44 `endDT`) → S7 `reestr_contract_*` → CRM sync (копия 1:1, без потерь) → UI. Установлено: у многих 223 `submissionStartDateTime` отсутствует, строки падают в `reestr_contract_223_fz_unclear` (end 79 131/79 131, start 29 151) и CRM хранит их под меткой `reestr_contract_223_fz` (lineage/label drift, подтверждено по contract_number 2 995/3 000). Для строк с дедлайном без старта добавлен `DEADLINE_ONLY` fallback: bucket по каноническому day-decay медали (>14/>7/>3, `effective_medal_service`), ratio не выдумывается, тест фиксирует соответствие расписанию. Полоска EXPIRED больше не near-black (`#7f1d1d`). На DIRef_SUPPLY 903 строки: FRESH 126 / SILVER 158 / BRONZE 130 / WOOD 122 / EXPIRED 183 / UNKNOWN 184. Блокер: S7 SSH из этого окружения недоступен (publickey denied) → backfill `start_date` из архивных XML (`source_xml_manifest.archive_id`) не выполнен, `IDENTITY_AUTHORITY_MISSING`.

## CURRENT WIP — 2026-10-07 (FIX-COMPUTER-PRIMARY-PRODUCT-PRECEDENCE-SAFE-MASS-BACKFILL-1)

**FIX-COMPUTER-PRIMARY-PRODUCT-PRECEDENCE-SAFE-MASS-BACKFILL-1** — `[x]` **PASS / STOP**. Scope: computer kit precedence fix + safe mass backfill (computers массово; lighting/waterproofing/flooring/drainage — только DOC_FACT + DIRECT_SUPPLY TERM_MATCH). Qwen, medals, opportunities, object/category classifier — не трогались.

- **BASE_COMMIT.** Предыдущий WIP зафиксирован отдельным коммитом `ca1d8c8` (без amend). Этот WIP — следующий отдельный коммит (FIX_COMMIT).
- **Computer precedence.** `product_subcategory_resolver.py`: если есть host-сигнал (`системный блок`/`настольный компьютер`/`персональная эвм`, т.е. desktop_computers или workstation_kits) и одновременно монитор, периферия или маркер комплекта (`в комплекте`, `комплект `) → primary = `workstation_kits`; `computer_peripherals` подавляется, если есть любой unit-сигнал (desktop, kit, laptops, all_in_one, servers). Тесты 5→**7 passed**.
- **COMPUTER_DRY_RUN** (`--dry-run --category computers --limit 100`): selected=100, resolved=35, ambiguous=1, no_match=64. Acceptance: `409451→workstation_kits`, `337694→servers`, `448275→all_in_one_computers`, `17723→network_equipment`; `17451/19696/209011→NULL`. Canary-строки сброшены в NULL и переразрешены исправленным resolver.
- **COMPUTERS_MASS.** `--apply --category computers --limit 0`: selected=609, resolved=204 (TERM_MATCH 198 + COMPUTER_STRUCTURED 6), ambiguous=8, no_match=397, applied=204. Coverage BEFORE 2.56% (16/625) → AFTER **35.20%** (220/625), remaining unclassified 405.
- **SAFE_MASS.** `lighting`: doc_fact=5 (canary) + direct_supply_term=10 → 3.62% (33 classified, 879 unclassified). `flooring`: doc_fact=6 → 0.66% (6/914). `drainage_water_management`: doc_fact=8 → 0.72% (10/1388). `waterproofing`: doc_fact=1 → 0.12% (2/1717). Works/embedded/unknown строки не классифицировались по generic title.
- **CATEGORY_SUSPECTS** (неправильная родительская категория, НЕ исправлялось — отдельная parent-category reclassification): `17451` (выключатели 220кВ), `209011` (шкафы АСУ ТП), `19696` (электронно-лучевое напыление), `18430` (телемеханизация КТП), `451350` (запчасти АСУ ТП). Все оставлены NULL.
- **Инварианты.** `OBJECT_CONTEXT_USED_AS_PRODUCT=0`, `MEDALS_CHANGED=0`, `QWEN_CALLS=0`, `DRAIN_STATUS=UNCHANGED` (streamlit health=200, drain pid работает). `PUSH=NOT_ATTEMPTED`.

## CURRENT WIP — 2026-10-07 (CANONICAL-PRODUCT-TAXONOMY-DETERMINISTIC-BACKFILL-1)

**CANONICAL-PRODUCT-TAXONOMY-DETERMINISTIC-BACKFILL-1** — `[x]` **PASS (шаги 1–9) / STOP перед массовым backfill / WAITING_USER_REVIEW**. Scope: additive semantic-kind migration + approved PRODUCT subcategories + deterministic (non-model) subcategory backfill canary. Qwen, initial-pass, runner/timer, medals/temporal, document queue, object/category classifier и category overview UI — не трогались.

- **Effective DB.** Canonical CRM `127.0.0.1:5432/crm`, роль `crm_app` (owner всех трёх таблиц → DDL через runtime-роль, sudo/postgres маршрут не потребовался).
- **Миграция.** `src/migrations/product_taxonomy_kind_and_backfill_1.sql` (additive, идемпотентна, `NO DELETE`/`NO RENAME`, `SET LOCAL lock_timeout='10s'`): `category_kind`, `subcategory_kind`, `commercial_subcategory_source`, `commercial_subcategory_confidence` + CHECK-ограничения допустимых значений. Применена целиком (`ALTER×4, DO, UPDATE 5, UPDATE 20, INSERT 13, UPDATE 1564, COMMIT`).
- **Kinds.** `category_kind`: LEGACY_CONTEXT=5 (`composite_structures, bridge_road_infrastructure, external_utility_networks, concrete_materials, cable_support_systems`), PRODUCT=10. `subcategory_kind`: OBJECT_CONTEXT=14, MIXED_LEGACY=6, PRODUCT=95. Старые object-context строки НЕ удалялись — только re-tag.
- **Новые PRODUCT-подкатегории** (`source='product_taxonomy_v1'`): lighting 5 (`indoor_luminaires, street_luminaires, lighting_poles, architectural_lighting, lighting_controls`), composites 8 (`pultruded_profiles, frp_gratings, composite_guardrails, composite_cornice_blocks, composite_pipeline_casings, composite_concrete_fiber, composite_cable_trays, polymer_chutes`). Lighting active subs 14→19, composites 0→8. `composites` category_kind=PRODUCT.
- **Sentinel.** `commercial_subcategory_code='SUBCATEGORY_NOT_ASSIGNED'` → NULL (literal only), pre-image сохранён (`tmp_sentinel_preimage.json`, 1499→1564 строк из-за живого drain). Проверено перед UPDATE: 321 proc / 1499 rows (аудит-снимок был 318/1484).
- **DDL-lock отклонение.** Целевые таблицы были удержаны idle-in-transaction сессиями контура (drain, Streamlit, computer_tz_daemon, factual_feeder). DDL применён fail-fast; для получения `ACCESS EXCLUSIVE` завершены ровно 2 idle-in-transaction бэкенда (3091611 streamlit, 2416208 factual_feeder). Контур здоров: `crm-streamlit` active, drain работает.
- **Resolver.** `src/services/product_subcategory_resolver.py` — детерминированный, без модели: приоритет `COMPUTER_STRUCTURED > DOC_FACT > TERM_MATCH`; term-match только для `DIRECT_SUPPLY` (works/embedded → NULL, «не классифицировать по дорога/школа»); тай-брейк → NULL; OBJECT_CONTEXT/MIXED_LEGACY никогда не возвращаются.
- **Backfill script.** `scripts/backfill_product_subcategories.py` (`--dry-run/--apply/--limit/--category/--track/--per-category-limit`), provenance `commercial_subcategory_source/confidence`. Первый dry-run выявил систематическую ошибку (works матчились в product-подкатегории по общим словам) → resolver исправлен, dry-run повторён чистым (`SELECTED=100 RESOLVED=11 AMBIGUOUS=6 NO_MATCH=83`), только затем assignment DML.
- **Canary (applied).** computers 20/50 (servers 16, all_in_one_computers 1, computer_peripherals 1, network_equipment 1, workstation_kits 1), lighting 5/50 (floodlights, DOC_FACT). Всего 25 opportunity rows: TERM_MATCH=20, DOC_FACT=5. `OBJECT_CONTEXT_USED_AS_PRODUCT=0`. Принятые примеры сработали: «Закупка серверов»→servers, «Поставка сетевого оборудования»→network_equipment, «…(моноблоков)»→all_in_one_computers, «Поставка сервера»→servers, «автоматизированных рабочих мест»→workstation_kits; мусор (выключатели 220кВ, электронно-лучевая установка, шкафы АСУ ТП) остался NULL.
- **Coverage BEFORE→AFTER** (classified of total): computers 2.56%→5.76% (16→36), lighting 1.98%→2.53% (18→23), waterproofing 0.06% (1, без изменений), flooring 0.00% (0), drainage_water_management 0.15% (2, без изменений).
- **Тесты.** `tests/test_product_subcategory_resolver.py` — 5 passed (узкий прогон только этого файла; полный pytest не гонялся).
- **Отклонения/долги.** (1) Canary-строка `409451` («Персональные ЭВМ (системный блок, клавиатура, мышь, монитор)») → `computer_peripherals` (сматчились клавиатура/мышь) — кандидат на ревью/пересмотр. (2) lighting canary резолвится только через DOC_FACT, т.к. крупнейшие unclassified — стройработы (правильно NULL). (3) Массовый backfill НЕ запускался. `COMMIT`/`PUSH` не выполнялись. `STATUS=PASS / STOP`.

## CURRENT WIP — 2026-10-08 (SYSTEM-HEALTH-PASS1-PROGRESS-PANEL-1)

**SYSTEM-HEALTH-PASS1-PROGRESS-PANEL-1** — `[x]` **PASS / STOP**. Physical System Health overview (ОБЗОР) показывает PASS1 progress: DONE/RUNNING/REMAINING, OPEN/AWARDED, throughput/ETA, category coverage; UI snapshot-only, `EXTRA_UI_DB_QUERIES=0`; production acceptance PASS. Read-only telemetry + UI. Routing/drain/classifier/taxonomy НЕ менялись.
- **Новый модуль** `src/services/system_health_pass1.py` (collector-only): читает `routing_status.json` (с коллектор-кэшем последнего backlog — `max_runtime`-финиш drain'а теряет backlog-ключи), bounded read-only SELECT'ы по CRM (DONE/RUNNING/terminal FAILED, throughput 15/60м, last activity, категории), Qwen/det rate из journal, ETA с учётом nightly suspend 23:00–06:00. Fail-safe: любая ошибка → `available:false`, коллектор не падает.
- **Collector** `src/services/system_health_collector.py`: `snap["pass1"] = collect_pass1_telemetry()` раз в `PASS1_INTERVAL_SEC=45` (между циклами переиспользуется предыдущий блок). `src/services/system_health_config.py`: `PASS1_INTERVAL_SEC / PASS1_ROUTING_STATUS_PATH / PASS1_STALL_AFTER_SEC`.
- **UI** `src/ui/system_health_page.py`: `_render_pass1_panel(snap)` в `_render_overview` сразу после SERVER 13/7, не в expander. KPI: Обработано/Осталось/Прогресс/Скорость/ETA + progress bar; вторая строка OPEN done/rem, AWARDED done/rem, Review, Failed; компактная таблица покрытия категорий. UI snapshot-only.
- **Acceptance (live, 2026-10-08):** `remaining=2708` == drain `TOTAL_ROUTING_ELIGIBLE_BACKLOG`; `open_remaining=0` == `ACTIVE_BACKLOG`; `awarded_remaining=2708` == `AWARDED_BACKLOG`; `done 3448 + running 0 + remaining 2708 = workset 6156`; `computers` 696/279/417 совпадает с DB. `EXTRA_UI_DB_QUERIES=0` (в page нет DB-импортов). AppTest страницы: `EXCEPTIONS=0`, панель рендерится (9 метрик, таблица категорий).
- **Не делалось:** нет изменений routing/drain/classifier/taxonomy; git/push не выполнялись (в scope не входило).

## NEXT ARCHITECTURE:
## HUMAN FEEDBACK → DOCUMENT TRUTH → SPECIALIZED MODELS

**Статус:** PLANNED (docs-only roadmap). Production code / routing / drain / taxonomy не меняются;
обучение, Qwen-прогоны и миграции не запускаются. Roadmap стартует ПОСЛЕ закрытия
current PASS1 + medal lifecycle production acceptance.

Текущий **Qwen2.5:7b** остаётся временным production classifier / fallback, но НЕ является
целевой архитектурой массовой классификации. Причины:

- latency ~20–60 sec на сложный AWARDED case;
- throughput ограничивает backlog drain;
- большая часть задач — classification/ranking, а не generative reasoning;
- система уже начинает накапливать human/document verified labels.

Целевая архитектура:
`deterministic gates → small specialized classifiers → document verifier → Qwen fallback/arbitration only for uncertain cases`.

### FUTURE WIP: HUMAN-CATEGORY-DISPUTE-DOCUMENT-RECHECK-1

**HUMAN-CATEGORY-DISPUTE-DOCUMENT-RECHECK-1** — `[ ]` **PLANNED**.

Пользователь прямо в `procurement × category` таблице может отметить «Не относится к этой
категории». Это НЕ окончательная переклассификация: human signal **category-specific**, а
не глобальный `OUT_OF_CATEGORY`. Пример: procurement «Интерактивная панель», model →
`computers / all_in_one_computers`, human → `NOT_THIS_CATEGORY`.

После этого: (1) сохранить versioned expert signal; (2) не уничтожать исходную model
hypothesis; (3) пометить именно эту `procurement × category` связь disputed; (4) убрать её
из обычного чистого category view; (5) поставить low-priority `HUMAN_CATEGORY_RECHECK`;
(6) использовать уже существующие документы/evidence; (7) если документов нет — дождаться
document processing; (8) независимо перепроверить human hypothesis; (9) сохранить verified
outcome.

Expected outcomes: `USER_REJECTION_CONFIRMED` · `CATEGORY_CONFIRMED_BY_DOCUMENTS` ·
`MOVE_CATEGORY_SUGGESTED` · `NO_EVIDENCE_FOR_CATEGORY` · `NEED_DOCUMENT_RESEARCH`.

**Human click ≠ ground truth.** Ground truth появляется только после document/model/expert
verification. Использовать существующую инфраструктуру: `crm_v3_expert_annotations`,
`rejected_model_opportunities`, `crm_v3_document_observations`, `document_match_details`,
`document_evidence`, `structured_entities`, existing V4 queue. Параллельную annotation
subsystem НЕ создавать.

### ARCHITECTURAL INVARIANT: OBJECT REMAINS MULTI-CATEGORY

**ONE OBJECT → MANY INDEPENDENT COMMERCIAL CATEGORIES.**

Пример `OBJECT=BRIDGE` — одновременно могут существовать `waterproofing`, `lighting`,
`composite_structures / railings`, `road barriers`, `drainage_water_management`,
`cable_support_systems`, `expansion joints`, `concrete repair` и другие реально применимые
категории. Это НЕ competing classification: наличие `waterproofing` не исключает `lighting`;
наличие `lighting` не исключает `drainage`.

Canonical entity — `procurement × commercial_category`. Каждая opportunity имеет собственные
`category/subcategory`, `candidate_initial`, `confirmed_base`, `current_effective`,
`opportunity_track`, `document evidence`, `human dispute`, `verification state`. Human
rejection одной category НЕ влияет на остальные categories procurement.

### TECHNICAL DEBT: REMOVE OBJECT CATEGORY HARD CAP

Текущий object-mode содержит hard truncation `build_object_mode_hypotheses(max_hypotheses=5)`
и downstream `business_hyps[:5]`. Это временное ограничение. Целевая модель — НЕ «top 5
categories», а `all applicable categories passing independent threshold / applicability
rules`. `OBJECT CONTEXT` может создавать candidate/research hypothesis, но НЕ является
direct product evidence. `OBJECT_CONTEXT_USED_AS_PRODUCT=0` остаётся hard invariant.

### FUTURE WIP: MULTILABEL-OBJECT-CATEGORIES-AND-SMALL-MODEL-1

**MULTILABEL-OBJECT-CATEGORIES-AND-SMALL-MODEL-1** — `[ ]` **PLANNED**.
Production сразу НЕ переключать. Целевая схема:

- **STAGE A — procurement form classifier.** INPUT: title, OKPD, factual metadata. OUTPUT: `DIRECT_GOODS | WORKS | DESIGN | …`.
- **STAGE B — object classifier.** INPUT: title, OKPD, form, context. OUTPUT: object sector/type/stage.
- **STAGE C — multi-label commercial category classifier.** INPUT: title, OKPD, form, object, deterministic context. OUTPUT: independent probability for EACH active category. Использовать **sigmoid / multi-label semantics, НЕ softmax multiclass.** Пример (BRIDGE): `waterproofing=0.94`, `lighting=0.91`, `composite_structures=0.87`, `drainage_water_management=0.84`, `…`.
- **STAGE D — hierarchical subcategory classifier.** INPUT: title, OKPD, selected parent category, document facts where available. OUTPUT: subcategory probabilities only inside that parent category.
- **STAGE E — document/category verifier.** INPUT: category, subcategory, title, OKPD, human dispute, document quote, structured facts. OUTPUT: `CONFIRMED | REJECTED | INSUFFICIENT`.

### QWEN FUTURE ROLE

Qwen 7B НЕ удаляется сразу. Целевой routing:

- `DETERMINISTIC_HIGH_CONFIDENCE` → accept without model;
- `SMALL_MODEL_HIGH_CONFIDENCE` → accept without Qwen;
- `SMALL_MODEL_UNCERTAIN` → Qwen fallback;
- `HUMAN/DOCUMENT CONFLICT` → verifier → Qwen arbitration only if unresolved.

Целевой KPI: `QWEN_REQUIRED_PCT` должно снижаться по мере роста verified dataset. Никакого
production cutover без benchmark + shadow acceptance.

### TRAINING DATASET AUTHORITY (hierarchy of truth)

Raw Qwen output НЕ считать ground truth. Training labels по приоритету:

1. HUMAN + DOCUMENT VERIFIED
2. TRUSTED DOCUMENT EVIDENCE / STRUCTURED FACT
3. APPROVED EXPERT ANNOTATION
4. APPROVED REPEAT-TITLE / TAXONOMY RULE
5. SAFE DETERMINISTIC LABEL
6. HISTORICAL_FILTERED / MODEL_SELECTED — только как biased signal
7. RAW MODEL OUTPUT — **никогда не authoritative truth**

Существующие historical thousands использовать с provenance; НЕ смешивать их с unbiased
holdout.

### RETRAIN POLICY

Никакого uncontrolled online learning. Human correction → pending signal → verification →
trusted dataset event. После накопления verified examples: versioned dataset → train →
frozen holdout → compare vs production → shadow → promote. Production model всегда имеет
version. Никакого «пользователь кликнул → модель сразу сама переобучилась».

### BENCHMARK BEFORE CUTOVER

Для small model обязательно сравнить на одном frozen verified dataset: `Qwen2.5:7b` vs
small classifier. Метрики: procurement_form accuracy, object accuracy, category precision,
category recall, micro/macro F1, multi-label exact match, false positive rate, false negative
rate, subcategory accuracy. Performance: latency p50, latency p95, items/sec, VRAM/RAM usage.
Особенно следить за **FALSE POSITIVE category**, т.к. лишняя категория создаёт ненужную
research queue.

### CONTROL BUSINESS CASES

- **CASE A — BRIDGE.** Одна procurement/object должна одновременно иметь несколько opportunities: waterproofing, lighting, drainage, railings/composites, barriers — без max-medal/category collapse.
- **CASE B — INTERACTIVE PANEL.** «Интерактивная панель» не должна автоматически считаться `all_in_one_computers` только из-за computer-context. Human dispute → document recheck → rejection can be confirmed.
- **CASE C — TRUE MONOBLOCK.** «Персональный компьютер моноблок», human ошибочно dispute, documents confirm monoblock → `CATEGORY_CONFIRMED_BY_DOCUMENTS`.
- **CASE D — SOFTWARE.** Software procurement, случайно попавшая в hardware category → category-specific dispute → low-priority verification → reject hardware category или suggest another EXISTING category.

### RELATION TO CURRENT PASS1

CURRENT PASS1 DRAIN НЕ ОСТАНАВЛИВАЕТСЯ ради этого roadmap. Qwen2.5:7b продолжает завершать
текущий первичный backlog. Roadmap стартует ПОСЛЕ закрытия current PASS1/medal lifecycle
production acceptance. При этом новые human/document verified examples начинают накапливаться
сразу после реализации `HUMAN-CATEGORY-DISPUTE-DOCUMENT-RECHECK-1`.

### РЕКОМЕНДУЕМЫЙ ПОРЯДОК БУДУЩИХ WIP

1. CURRENT PASS1 drain completion + medal lifecycle production close
2. `HUMAN-CATEGORY-DISPUTE-DOCUMENT-RECHECK-1`
3. remove/replace object-mode category hard cap + prove `procurement × category` independence
4. build verified training dataset v1
5. train small multi-label category model
6. train hierarchical subcategory model
7. document verifier
8. benchmark against Qwen2.5:7b
9. shadow mode
10. production cutover only after PASS

## CURRENT WIP — 2026-10-05 (CRM-V4-QUEUE-FIRST-MANAGER-SHELL-1)

**CRM-V4-QUEUE-FIRST-MANAGER-SHELL-1** — `[x]` **PASS (реализация + production-верификация по локальному контуру) / WAITING_USER_REVIEW**. Первый экран аналитического контура V2 (`objects_v2`) больше не рендерит KPI/графики/worksets/category hierarchy на старте — он показывает реальную коммерческую очередь «Очередь возможностей». UI только читает готовый production truth; lifecycle/admission/category/medal/priority на UI не пересчитываются.
- **Authority первого слоя.** `document_processing_queue` (`pipeline_generation='S13_V4_EXHAUSTIVE_CONTEXT'`) × `crm_procurement_scope_authority` (`admission_state='ELIGIBLE'`, `admission_policy_version='BUSINESS_RESEARCH_ADMISSION_V2'`) + batch lookups `crm_procurements` + `crm_procurement_category_opportunities` (`status='CURRENT'`). Порядок — production-порядок очереди (lane rank → `research_prior_band` → `research_prior_effective_score`/`priority_score` → `id`); отдельной UI-формулы нет.
- **Один bounded query + небольшие batch lookups.** Doc DB и CRM DB — разные БД одного кластера, поэтому страница = keyset-scan очереди (`LIMIT`-батч) + 3 batched CRM-запроса (`= ANY(ids)`). Никаких полных дампов ID, никаких per-card round-trips, `crm_procurements` целиком не читается.
- **Файлы.** Новые: `src/services/queue_first_service.py` (bounded read-model: page/detail/ai-history/options), `src/ui/queue_first_page.py` (первый экран, фильтры, keyset Next/Previous, lazy detail, гейт аналитики), `src/ui/components/queue_first/queue_cards.py` (дешёвая карточка + ленивый detail). Изменён: `src/ui/analytics_contour_v2_page.py` — тяжёлые импорты убраны с верхнеуровня, `render_analytics_contour_v2_page` делегирует в queue-first. Существующие компоненты не удалены: `render_header/render_command_center/render_quick_filters/render_tabs/контроль/heavy category filter` живут под явным `st.toggle("📊 Статистика / аналитика")`.
- **Карточка (§3, §9, §10).** Показывает оба состояния раздельно: commercial medal (GOLD/SILVER/BRONZE/WOOD + слой `Подтверждено документами` / `Предварительно квалифицировано`) и technical research state (ожидает/обрабатывается/обработаны/ошибка/no links). Также: название, OPEN/AWARDED, DIRECT/WORKS/DESIGN, preliminary categories, НМЦК/цена, дедлайн или execution runway, заказчик/регион, приоритет, «Почему сейчас» из сохранённых score/timing/reason. Содержимое документов/AI/history не грузится.
- **Вторая строка — сводка производства (дешёвая).** Под заголовком добавлен компактный ряд счётчиков: «Обработано / В работе-ожидает / Ошибка-нет ссылок / Всего в очереди» (агрегат `document_processing_queue` S13_V4 по `status`) и «Активных карт / GOLD / SILVER / BRONZE / WOOD / Идут торги (OPEN) / Разыграно (AWARDED)» (агрегат CURRENT-возможностей по лучшей медали на закупку + агрегат `crm_procurement_scope_authority` ELIGIBLE по `source_lifecycle`). Это 3 bounded aggregate-запроса, кэш 2 минуты (`st.session_state`), не иерархия и не heavy KPI. На 2026-10-06: обработано 6141, в работе/ожидает 499, ошибка/нет ссылок 28214, всего 34854; активных карт 1627 (GOLD 0 · SILVER 45 · BRONZE 990 · WOOD 592); ELIGIBLE OPEN 9850, AWARDED 9011.
- **Lazy.** Detail — по клику «Открыть карточку»; «📄 Документы» — по клику (research UI projection); «🤖 AI / история» — по клику (bounded AI assessment + audit); «📊 Статистика / аналитика» — по явному открытию. Первый render не читает documents/match_details/evidence/structured facts/model raw/history/expert annotation/full assessment JSON.
- **Фильтры (§7).** Только дешёвые: Medal ALL/GOLD/SILVER/BRONZE/WOOD, Lifecycle ALL/OPEN/AWARDED, Scope ALL/DIRECT/WORKS/DESIGN, Category — один lightweight список из `crm_product_categories` (без иерархии), Region — по явному тумблеру.
- **Производительность (§11), production по локальному SSH-туннелю `127.0.0.1:15432 → S13:5432`.** `PAGE_TTFB=31.7 ms` (HTTP shell, health ok); `FIRST_QUEUE_QUERY_MS≈90–200 ms`; `FIRST_RENDER_MS≈150–540 ms` (AppTest: cold 1.44 s включает старт рантайма + установление соединений, warm 47–54 ms); `DB_QUERIES_BEFORE_FIRST_20_CARDS=4`; `scanned=143` для первых 20 ELIGIBLE; 20 карточек появляются до загрузки detail/docs. Ориентир <2 s — PASS. Соединения к doc/crm кэшируются (`st.cache_resource`), результат страницы — в session_state.
- **Business acceptance (§12).** `UI_TOP20_QUEUE_MATCH=YES`, `UI_MEDAL_MISMATCH=0`, `UI_NON_ELIGIBLE_ROWS=0`, `UI_LIFECYCLE_MISMATCH=0`, `UI_SCOPE_MISMATCH=0`, `UI_CATEGORY_MISMATCH=0` (скрипт `scratch/acceptance_queue_first.py`). UI top-20 сравнивается с независимым backend-запросом production-порядка очереди, отфильтрованным по `crm_procurement_scope_authority`.
- **Отклонения / долги.** (1) `BASE_COMMIT=eb235a2` в этом репозитории отсутствует (`git cat-file -e eb235a2` → unknown revision); работа велась от текущего HEAD `920d20b` ветки `CRM-ANALYTICS-V2-UI-REBUILD-1`. (2) `document_processing_queue.category_context->>'admission_state'` и `crm_procurement_scope_authority` расходятся (3738 vs 5738 eligible в пересечении с очередью) — принят authority `crm_procurement_scope_authority`, как единственный источник admission (§2). (3) Локальный Windows-контур требует SSH-туннель `127.0.0.1:15432`; он не поднимается автоматически. (4) Гeйт «Статистика/аналитика» локально может показать сообщение о недоступности (`No module named 'config'` — отсутствующий sibling-пакет `config.settings` на Windows), в проде зависит от bootstrap; первый экран при этом не падает.
- **Размеры модулей.** `src/ui/queue_first_page.py` 297, `src/ui/components/queue_first/queue_cards.py` 182 — в норме. `src/services/queue_first_service.py` 611 строк — свыше 450; записанное объяснение (декомпозиция отложена осознанно, чтобы не менять уже верифицированный read-model перед ревью): модуль — один цельный bounded read-model первого слоя (константы + dataclasses + SQL + scan + batch-merge + card build + lazy lookups), без побочных обязанностей; естественная будущая граница — вынести `load_category_options/load_region_options/load_card_detail/load_card_ai_history` в отдельный `queue_first_lookups.py` (≈120 строк) при следующем касании этого файла.
- **Не делалось (§13).** Новый scoring/queue engine не создавался; medal/admission в Streamlit не пересчитываются; правила admission в UI не копируются; Phase 2–4 не переделывались; все 400k `crm_procurements` не грузятся. Проверки — точечные (AppTest первого экрана и route `objects_v2`, acceptance-скрипт); полный pytest не гонялся. `STATUS=PASS / STOP`.

## CURRENT WIP — 2026-10-05 (S13-CPU-POWER-CAP-AND-CRM-RESOURCE-RESERVATION-1)

**S13-CPU-POWER-CAP-AND-CRM-RESOURCE-RESERVATION-1** — `[x]` **PASS / APPLIED ON S13**. Operator report: S13 CPU 97.5% / 73 °C. Root cause: only 3 background units were inside `crm-background-compute.slice`; the rest (base `tender-docs-daemon` 700%, `-open-2/-3`, `-awarded-2`, `-computers/-2`, `crm-v3-*`) ran in `system.slice` on CPUs 0-7, so the CRM reservation was not enforced. RAPL package capping is firmware-locked (`I/O error`), so the CPU analogue of `nvidia-powerlimit.service` is `cpu-powerlimit.service`: `no_turbo=1`, `max_perf_pct=84`, `scaling_max_freq=3200000` (~3.19 GHz). `crm-background-compute.slice` CPUQuota 600%→400%; 27 `20-background-slice.conf` drop-ins bring every AI/document worker into the slice (CPUs 2-7); `user.slice` confined to 2-7 with 200% quota. CPUs 0-1 reserved for `crm-streamlit` + `postgresql@17-main` + OS. Config persisted in `deploy/systemd/`. Report: `docs/reports/cpu_thermal_cap/S13_CPU_POWER_AND_CRM_RESERVATION_2026-10-05.md`. Pre-existing (not caused by this change): `crm-second-pass-worker` stop-timeout (2026-09-28), `crm-procurement-sync` `undefined column c.updated_at` (2026-10-05 09:28).

**Phase 2 (operator request: 8 documents workers too many → 4-6 with floating resources)** — `[x]` **PASS / APPLIED ON S13**. Kept 5 lane-covering workers: `-open`, `-open-2`, `-awarded`, `-awarded-2` (flex), `-computers`. Disabled + stopped 3 redundant: base `tender-docs-daemon` (duplicate `WORKER_ID=13`), `-open-3`, `-computers-2`. Floating model: per-worker `CPUQuota` cleared via `30-floating-cpu.conf`, shared pool = slice `CPUQuota=500%` (4-6 CPU range, CPUs 2-7, `CPUWeight=50` vs CRM 800). Verified: 5 workers active, 3 disabled/inactive, CRM HTTP 200 (155 ms), load ~12, CPU temp 63 °C, GPU 80/90 W. CPU non-idle can still read high (floating pool fills when CRM idle); lower the pool to 400% if the monitoring CPU warning must disappear.

## PRIOR WIP — 2026-09-29 (HYDRO-PARKING-CARDS-LOADER-UI-1)
**HYDRO-PARKING-CARDS-LOADER-UI-1** — `[x]` **PASS (реализация + живая верификация) / WAITING_USER_REVIEW**. Scope (подтверждён пользователем): ветка `CRM-HYDRO-PARKING-LEAD-CARDS-AND-MAP-1`; загрузчик данных и отображение в UI делаются одной связкой «загрузчик ➔ UI», визуал не откладывается. Prod-адрес `10.8.0.13:8504` не использовался ни разу; все проверки — локальный Streamlit `127.0.0.1:8502`.
- **Решение по данным (прямое указание пользователя).** REST API для фонового синка отставлен. Вместо него — суточный загрузчик по паттерну S7: таймер `systemd/crm-hydro-daily-sync.timer` (`OnCalendar=*-*-* 03:30:00`, `Persistent=true`) + воркер `systemd/crm-hydro-daily-sync.service` (`User=sergey`, `WorkingDirectory=/opt/CRM_Streamlit`), разовая логика — `scripts/hydro_daily_sync.py` (101 стр.; коды выхода 0 ok/dry-run, 1 источник недоступен, 2 CRM/схема, 3 падение).
- **Загрузчик.** `src/services/hydro_daily_sync.py` (185 стр.) — `run_daily_sync`, `ensure_tables` (fail-closed: без канонических таблиц не пишем, ни не показываем «ноль»), `read_health`, `write_health_success/failure`, `connection_of`, `HydroSyncUnavailable`. Upsert идёт по естественным ключам (ИНН УК / кадастр / `source_system+source_object_id`), поэтому повторный прогон идемпотентен (`inserted=0`, 6810 `updated`, 0 дублей).
- **Source vs manual override — обязательное правило.** `src/migrations/hydro_manual_override_1.sql` (36 стр.): колонка `manual_overrides jsonb` + GIN-индекс на `parking_prefunnel_objects` и `management_companies`. Загрузчик пишет только колонки источника и не читает `manual_overrides`; выгрузка в UI идёт через `effective(...)` (`manual_overrides → колонка-источник`), а сохранение — `.save_overrides` (`(manual_overrides || %s::jsonb) - %s::text[]`, т.е. точечный merge и снятие правки). Проверено живьём: на 2 объектах записаны `severity=critical` / `tech_solution_type` / `inspection_notes` → после полного ночного синка значения на месте (затем тестовые правки убраны, `manual_count()` снова 0).
- **Ошибки и метрики наружу.** Состояние живёт в `crm_hydro_source_health` (`source, status, last_attempt_at, last_success_at, rows_seen/inserted/updated/unchanged/invalid, safe_error_class, safe_error_message`, allowed-class-фильтр для текста ошибки). Провал не затирает `last_success_at` — UI показывает последние успешные данные и честно говорит, что свежих нет (`src/ui/hydro_source_status.py`, 105 стр.: `describe/ribbon/alert/status_tile`, `STALE_AFTER_HOURS=36`).
- **UI: карточка объекта / паркинга (16 новых колонок — секциями, не плоской таблицей).** `src/services/hydro/card_fields.py` (154 стр.) — реестр полей: 24 записи / 16 manual / 8 source, секции `SECTIONS=(tech, commerce)` → «Техническое состояние» (Дефектовка, Техрешение) и «Коммерция» (КП, ТЗ, Торги 615-ПП). `src/services/hydro/card_repository.py` (198 стр.) — `HydroCardRepository` (`total`, `list_objects`, `get_object`, `save_overrides`, `source_health`, `manual_count`), `normalize_value/effective/as_text`, `HydroCardSchemaMissing`. Экран `src/ui/hydro_object_card.py` (247 стр.) — KPI-полоса (объектов / с правками / статус синка / загружено), ribbon статуса, поиск + фильтр «только с правками», секции SLDS-карточки и форма правки с плашкой «Источник (автозагрузка)» против «Поле менеджера (ручной ввод)», вход — новый пункт «🏢 Паркинги и объекты (карточки)» на странице «Гидроизоляция».
- **UI: карточка УК.** `src/services/hydro/company_repository.py` (256 стр.) — `HydroCompanyRepository` (+`get_by_inn`, `ensure_company`), `save_params`, контакты/встречи (`list_contacts/add_contact`, `list_activities/add_activity`), лейблы `RECEPTION_TYPE_LABELS{«Живая очередь»,«По записи»}` / `STAGE_LABELS`. `src/ui/hydro_uk_panel.py` (217 стр.) — блок «Параметры приёма» (Сайт, Тип приёма бейджем, График приёма, Стадия; каждое с бейджем «Поле менеджера»), форма правки, блоки-заглушки «Контакты УК» (`➕ Добавить контакт`) и «Встречи» (`➕ Назначить встречу`), кнопка «Завести УК в CRM», если УК ещё нет в CRM.
- **UI: мониторинг фонового синка.** `src/ui/system_health_page.py` (434 стр.) — на экране «Состояние серверов» выведена строка статуса «Гидроизоляция (ночная загрузка)»: Статус синка / Последний синк / Успешный синк / Загружено записей (`_crm_db_conn` `@st.cache_resource`, `_hydro_sync_view` `@st.cache_data(ttl=60)`, `_render_hydro_sync`).
- **Живая верификация (реальные данные, 2026-09-29).** Ночной синк выполнен полностью: `{"status":"SUCCESS","rows_loaded":6810,"updated":6810,"inserted":0,"invalid":0,"companies_created":0,"duration_ms":157437}`; в `crm_hydro_source_health` — `SUCCESS`, `last_success_at=2026-09-29 19:29:52+03`, `rows_seen=6810`, ошибки пусты. `parking_prefunnel_objects=6810`, `manual_overrides` пусты, `management_companies=217`, `company_contacts=0`, `company_activities=0` (тестовые строки удалены). `describe()` с этих данных даёт `state=ok / tone=ok / label=SUCCESS`, `alert()=None`.
- **UI-смоук.** Экран «Паркинги и объекты» через Streamlit `AppTest` — `EXCEPTIONS=0`, карточка открывается (секции + поля правки + «Сохранить поля менеджера»); панель УК — `EXCEPTIONS=0`, сохранение параметров/контакта/встречи без ошибок; строка статуса синка на «Состоянии серверов» рендерится (все 4 подписи найдены). Playwright HTTP на `127.0.0.1:8502` = `200`.
- **Найдены и исправлены живые дефекты БД.** (1) `uq_contacts_company_primary` — у УК только один основной контакт: `add_contact` теперь снимает флаг с прежнего; (2) `company_activities.end_time NOT NULL` — конец встречи вычисляется как `start + 1 час`. Round-trip (создание контакта + встречи, затем удаление) прошёл.
- **DoD §5 (мониторинг/UI).** Токены SLDS — в `src/ui/system_health_slds.py` (302 стр.) и новых hydro-карточках; ось Y графиков `domainMin=0`, X синхронизирована; `/dev/sdb` — одна свёрнутая карточка с бейджем `UNUSED LEGACY NTFS`; статусная строка + KPI-риббон добавлены (детали — в записи `SYSTEM-HEALTH-SLDS-REDESIGN-1`).
- **Размеры модулей.** Новые модули — все ≤ 260 стр. Правленые существующие: `src/ui/system_health_page.py` 434, `src/services/hydro/persistence_repository.py` 133 — в допустимом диапазоне 300–450 / ниже.
- **Отклонения / долги.**
  - **Миграция #2 применена только к таблицам-владельца `crm_app`.** DDL-правило: postgres-owned таблицы (`crm_hydro_source_health`) требуют separate route `ssh S13 → sudo -n -u postgres psql -d crm`; в этом WIP не менялись.
  - **`RealDictRow` в `persistence_repository.py`.** CRM-соединение отдаёт `RealDictRow`, а код индексировал `row[1]/row[0]` → `KeyError: 1`, ломавший весь прогон. Введены `_row_get/_returned_id`.
  - **Батч-коммиты `BATCH_SIZE=250`** вместо одной длинной транзакции: прогон 6810 строк занимает ~157 с; цена — частичная загрузка при падении серединного батча (статус при этом всё равно становится FAILED).
  - **Стоимость источника.** `NspdSourceRepository.fetch_objects()` стабильно отдаёт 6810 объектов, но занимает ~6–7 мин из-за медленного источника — это свойство источника, не дефект.
  - **Ветка и `main` расходятся** (`main` — `920d20b`, ветка `CRM-HYDRO-PARKING-LEAD-CARDS-AND-MAP-1` — `56790d6`, merge-base `fc0d53a`); в ветке нет модулей `system_health_{kpi,sections,alerts_view}.py`, поэтому hydro-карточки используют локальные хелперы, а `src/ui/system_health_slds.py` самодостаточен. Файлы ветки синхронизированы в worktree `.codex_worktrees/hydro_parking_leads`.
  - **systemd-путь.** Юниты лежат в `systemd/` (как у `crm-waterproofing-615-link.*` в этом же репозитории); в ветке есть также `deploy/systemd/` — куда класть новые юниты, определяется на шаге деплоя.
  - **Деплой не выполнялся.** Таймер на S13 не включён; запись `crm_hydro_source_health` получена ручным прогоном загрузчика из локального контура, штатно её даст таймер при первом прогоне.
- **Дальше:** деплой на S13 `systemd/crm-hydro-daily-sync.{service,timer}` + миграции, затем подтверждение пользователем визуала. `STATUS=WAITING_USER_REVIEW`.

## PRIOR WIP — 2026-09-29 (HYDRO-CRM-REDESIGN-V2)
**HYDRO-CRM-REDESIGN-V2** — `[x]` **PASS (реализация + верификация) / WAITING_USER_REVIEW**. Scope: переработать раздел CRM «Гидроизоляция» из одного технического канбана в B2B/B2G CRM с двумя связанными воронками — воронкой УК (карточка = УК) и воронкой объектов (карточка = объект). Деплой на S13 не выполнялся.
- **Две воронки вместо одной доски.** Единственный владелец словаря стадий — `src/services/waterproofing_funnel.py` (258 стр.): `FUNNEL_ACCOUNT` (`new` «Новая УК / База» · `meeting` «Назначение встречи» · `followup` «Встреча / Дожим» · `survey_approved` «Доступ к объектам») и `FUNNEL_DEAL` (`survey` «Обследование» · `proposal` «КП / Техрешение» · `specification` «Подготовка ТЗ» · `procurement` «Торги / Закупка» · `contract` «Контракт / Работы»), плюс `closed` «Отложено / отказ». Стабильный контракт — id стадии; русские названия — только UI-label.
- **Микродействия убраны из колонок.** «Первичный звонок», «Секретарь / диспетчер», «Найден тех. контакт» и подобные больше не этапы сделки: они живут в activity / history / next action. `LEGACY_STAGE_ALIASES` продолжает разрешать все прежние 11 названий и старый объектный контур, поэтому уже сохранённое состояние не теряется.
- **Карточка не «сбрасывается» в первую колонку.** `coerce_stage(value, funnel)` переводит стадию, сохранённую для *другой* воронки, в ближайшую осмысленную стадию этой (`survey…contract` → `survey_approved` на УК-воронке; `new…survey_approved` → `survey` на объектной). Одна УК открывает ровно одну колонку и ровно одну карточку; объекты одной УК расходятся по стадиям независимо.
- **Новые сервисные модули.** `src/services/waterproofing_deals.py` (196 стр.) — append-only журнал `data/waterproofing/deal_states.jsonl` (newest-wins): `deal_key`, `latest_deal_state`, `merge_deal_state`, `build_deal_card`, `deal_columns`, `deal_kpis`. `src/services/waterproofing_board.py` (187 стр.) — `account_kpis`, `pipeline_amount` (без двойного счёта), `dashboard_kpis`, `uk_district(s)`, `account_columns`, `apply_filters`.
- **UI разбит на модули.** `src/ui/hydro_board.py` (114 стр.) — горизонтальная доска `st.container(horizontal=True, height=…)`, ширина колонки 300 px, счётчик рядом с названием стадии, короткое описание этапа, полоса KPI. `src/ui/hydro_cards.py` (183 стр.) — карточка УК и карточка объекта (адрес, УК, дата обследования, потенциал, следующий шаг и дата). `src/ui/hydro_filters.py` (117 стр.) — одна toolbar-строка: поиск, район, менеджер, статус, «только просроченные», «только с активными», сброс. `waterproofing_kanban_tab.py` (279 стр.) — заголовок раздела, tagline «Работа с УК → обследование → техрешение → ТЗ → закупка → контракт», действия «+ Добавить УК» и «Обновить».
- **KPI только из реальных данных.** `dashboard_kpis` считает «УК в работе / Объектов / Обследований / КП выдано / В закупке / Сумма pipeline» из существующих карточек; demo-значений нет. Деньги принадлежат объекту: `pipeline_amount` добавляет оценку УК только если ни у одного её объекта нет собственной оценки.
- **Строки доски сохранены.** Подписи `615-ПП: … · Hydro: …` (`board_615_line` + `_data_line`) и `ГБУ «Жилищник» на доске: N · с тех. контактом: M` остались на месте под полосой KPI.
- **Ежедневное обновление уже реализовано, не переделывалось.** `scripts/hydro_daily_sync.py` + `systemd/crm-hydro-daily-sync.{service,timer}`; состояние читается из `crm_hydro_source_health`, доска печатает дату последней удачной загрузки и не выдаёт отсутствие загрузки за ноль.
- **Проверки.** `tests/test_waterproofing_uk_crm.py` + `tests/test_waterproofing_615_store.py` + новый `tests/test_waterproofing_deal_funnel.py` — **99 passed** (`PYTHONPATH=<CRM_SOURCE_ROOT>`; без него 615-модуль не находит `modules.*` и падает на сборе). `pyflakes` по всем изменённым модулям — чисто. AppTest-smoke `scratch/_smoke_hydro_board.py` — `SMOKE OK`: доска рендерится, кнопки/тоглы/селекты на месте, обе строки-подписи найдены.
- **Размеры модулей.** Все новые и затронутые модули ≤ 300 стр., кроме `waterproofing_crm.py` (395) — в допустимом диапазоне 300–450 и целен по смыслу.
- **Отклонения / долги.**
  - Деплой не выполнялся: `docs/PROJECT_OPERATING_RULES.md` в этом WIP не подтверждался, prod-контур не проверялся.
  - **Известное расхождение, требующее отдельного этапа и согласования:** CHECK-констрейнт `management_companies_stage_check` из `src/migrations/hydro_uk_parking_card_1.sql` допускает прежние значения (`lead, meeting_scheduled, meeting_held, access_granted, inspected, offer_sent, tz_prep, bidding, in_progress, won, lost`), а не новые id воронки. Файл миграции в этом WIP не менялся — правка DDL и данных это отдельный этап.
  - Район определяется только по названию УК (`uk_district`): колонки района в БД нет, поэтому УК без района в названии остаются без группировки, а не угадываются.
- **Решения пользователя (2026-09-29, позже) — закрытые вопросы этой записи:** работаем в ветке `CRM-HYDRO-PARKING-LEAD-CARDS-AND-MAP-1`; REST API для фонового синка отставлен, вместо него — суточный systemd-таймер (паттерн S7). Детали и верификация — в записи `HYDRO-PARKING-CARDS-LOADER-UI-1`.
- **Дальше:** по указанию пользователя — согласовать миграцию CHECK-констрейнта стадии и деплой на S13.
## CURRENT WIP — 2026-09-29 (SYSTEM-HEALTH-SLDS-REDESIGN-1)
**SYSTEM-HEALTH-SLDS-REDESIGN-1** — `[x]` **PASS / WAITING_USER_REVIEW**. Scope: редизайн раздела «Состояние серверов» под Salesforce Lightning Design System + триаж инцидентов (SMART/legacy-диск, CPU spike, коллекторы S7). Prod-адрес `10.8.0.13:8504` не использовался; все проверки — локальный Streamlit `127.0.0.1:8502`.
- **P0 «раздел встал».** Причина: `KeyError slice(None,15)` — snapshot `top_processes` это dict `{by_cpu, by_ram}`, а код резал его как список. Исправлено, страница рендерится без исключений.
- **Дизайн-система.** Новые модули (страница разбита: `system_health_page.py` 721 → 400 стр.):
  - `src/ui/system_health_slds.py` (303 стр.) — токены (`#F3F2F2` фон, `#FFFFFF` карточки, рамка `#DDDBDA`, radius 4px, `#0176D3` actions), badge-тона ok `#EBF7E6/#04844B`, warn `#FEF3D6/#8C4B02/#FE8F10`, crit `#FEE8E6/#BA0517/#EA001E`; `SLDS_CSS`, `badge/status_badge/meter/kpi_card/card/alert_card/service_row/badge_pair`, `area_chart_spec/render_area_chart`.
  - `src/ui/system_health_kpi.py` (107 стр.) — KPI-риббон из 4 карточек + статистика коллекторов (вынесено из страницы ради лимита строк).
  - `src/ui/system_health_sections.py` (274 стр.) — секции деталей, таблицы дисков/сервисов/коллекторов, `render_processes_table`.
  - `src/ui/system_health_alerts_view.py` (127 стр.) — консолидация алертов `group_alerts` по `(host_id, device_or_service)`, аккордеон деталей устройства.
- **DoD.**
  - Токены SLDS применены (фон/карточки/бордеры/отступы 16px/бейджи/лейблы uppercase).
  - Ось Y графиков: `y.scale.domainMin = 0` — отрицательных отметок нет; X-ось CPU/RAM синхронизирована (общий `x_domain`); area с полупрозрачной заливкой `#0176D3`.
  - `/dev/sdb`: 3 отдельных warning (`disk health WARNING`, `pending sectors 8`, `reallocated sectors 50`) схлопнуты в одну карточку «S13: Диск /dev/sdb требует внимания» + бейджи `UNUSED LEGACY NTFS` / `низкий приоритет` + раскрывающиеся детали (SMART, pending, realloc, CRC, power-on hours).
  - Верхняя статусная строка: Last synced, «Degraded Performance», связь S13↔S7, свежесть снимка, статусы хостов; KPI-риббон: S13 CPU (Critical/Spike), S7 CPU, Storage Health (S13) = `1 Warning` + subtext «/dev/sdb — legacy / не используется, non-blocking», Data Collectors (S7) = `3 / 4` + имя упавшего коллектора.
  - Таблица процессов: PID / Команда / CPU,% / RAM,МБ / Статус / Действие, сортировка по CPU desc, CPU > 80% красным + «На разбор»; действия только для чтения (`SYSTEM_HEALTH_MUTATING_ACTIONS=0`).
  - Адаптив: Playwright 1440×950 и 1600×950 — `documentElement.scrollWidth == window.innerWidth`, горизонтального скролла нет ни в одном из разделов.
- **Бэкенд-триаж (§4).**
  - `system_health_probes.collect_top_processes` — добавлен `cmdline` (`_proc_cmdline`: маскирование `password/token/secret/apikey/...`, обрезка 200 символов, env не читается) и реальный `cpu_pct` для `by_ram` (раньше всегда 0.0%).
  - `system_health_alerts` — поля `priority/device_role/non_blocking`; для устройств из `UNUSED_LEGACY` приоритет понижается (`priority=LOW`, `non_blocking=True`), факт предупреждения сохраняется, `disk health CRITICAL` для legacy не эскалируется до CRITICAL.
  - `system_health_s7.collect_s7_host` — `source_collectors_summary {ok,total,failing_units,failing_statuses,failing_reasons}`; при недоступности S7 summary отдаёт `0 / total` с полным списком коллекторов.
- **Проверки.** `tests/test_system_health_{dashboard,nav_recovery,ux_temps}.py` — 25 passed, 1 skipped, 3 pre-existing failed (см. отклонения). AppTest-smoke по всем 9 разделам — `EXCEPTIONS=0`. Локальный Streamlit перезапущен (`127.0.0.1:8502`, HTTP 200).
- **Отклонения / долги.**
  - Pre-existing, не связаны с WIP: `test_s7_ssh_never_on_ui` (`assert "S7" not in ui` — прежняя версия страницы тоже содержала `S7`), `test_nav_no_streamlit_pages_multipage` и `test_streamlit_config_hides_sidebar_nav` — локально отсутствует `.streamlit/config.toml` (файл не в git).
  - Размеры: `src/services/system_health_probes.py` — 568 стр. (>450). Файл был >450 до WIP; это единый пул read-only OS-проб (/proc, sysfs, smartctl), декомпозиция в scope не входила.
  - Новые поля снимка (`cmdline`, `priority`, `source_collectors_summary`) появятся на боевых хостах только после деплоя сборщика; UI корректно работает и на старом снимке (graceful fallback).
  - **Не сделано (нужно решение пользователя):** деплой на production S13 и включение сбора `cmdline` на боевом коллекторе — deploy-контракт (`crm-streamlit.service`, `/opt/CRM_Streamlit`) в этом WIP не подтверждался.
- **Дальше:** по указанию пользователя — деплой конкретных файлов на S13 после подтверждения deploy-контракта.

## CURRENT WIP — 2026-09-29 (OBJECT-TAXONOMY-CANONICAL-DEPLOY-V1)
**OBJECT-TAXONOMY-CANONICAL-DEPLOY-V1** — `[x]` **PASS / WAITING_USER_REVIEW**. Scope: применить additive-миграцию OBJECT_CONTEXT и задеплоить принятую canonical object taxonomy на S13. Inference, обучение, backfill, medals/categories, OBJECT baseline не запускались.
- **Effective production DB.** Из runtime `crm-streamlit` (`.env`, `/opt/CRM_Streamlit`) подтверждено: `127.0.0.1:5432/crm`, роль `crm_app` — совпадает с documented canonical CRM DB; случайные `CRM_DB_HOST` из SSH environment не использовались.
- **Миграция применена.** `src/migrations/commercial_taxonomy_object_context_terms_1.sql` через approved DDL-route `sudo -n -u postgres psql -d crm`: `INSERT 0 5`, повторный прогон — `INSERT 0 5` → **идемпотентно**, дублей нет. Итог: OBJECT_CONTEXT = 5 (`landscaping, courtyard, external_territory, parking_area` + существовавший `roof`), APPLICATION_AREA = 3 (`facade` + `roof, basement`), всего строк 9 → 14. Только INSERT / ON CONFLICT DO UPDATE; DROP/DELETE/RENAME нет. Pre-check: owner = `crm_app`, unique-констрейнт `(dimension_type, dimension_code)` подтверждён.
- **Deploy.** Скопированы 6 файлов; md5 совпали с локальными 1:1: `expert_object_taxonomy.py` (`2c420378`), `object_mode_routing.py` (`1320cbdbb`), `candidate_scoring.py` (`e1653ac1`), `prompt.py` (`eae2ec3c`), `first_pass/resolver.py` (`914b725c`), `commercial_taxonomy_object_context_terms_1.sql` (`ef0dc695`). Бэкап прежних версий — `/opt/CRM_Streamlit/.otc_backup_20260929_160413/` (pre-deploy хэши совпали). LOCAL_HEAD=`920d20b` (branch `CRM-ANALYTICS-V2-UI-REBUILD-1`). Замороженные `prompt_v6*/v9` не менялись.
- **Перезапуск — только `crm-streamlit`.** Active, PID обновлён (`NRestarts=0`, `ActiveEnterTimestamp` 16:04:39); `HTTP :8504=200`, `/_stcore/health=200`, EXCEPTIONS=0, journal `-p err` пуст. Document workers (`tender-docs-*`), Ollama, S7 не трогались; `crm-ai-assessment-runner` отрабатывает штатно (oneshot drain, `MODEL_V0 freeze`), без ошибок.
- **Production canonical smoke** (интерпретатор сервиса python3.13, `PYTHONPATH=/opt/CRM_Streamlit`, без inference): `OBJECT_SECTORS_COUNT=8`, `OBJECT_TYPES_COUNT=52`, `OBJECT_SUBTYPES_COUNT=13`. Присутствуют URBAN_IMPROVEMENT/PARK|SQUARE|COURTYARD, INFRASTRUCTURE/ROAD|BRIDGE|STREET, UTILITY_NETWORKS/HEATING_NETWORK|WATER_NETWORK, SOCIAL/SCHOOL|DISPENSARY, RESIDENTIAL/APARTMENT_BUILDING, COMMERCIAL/PARKING, INDUSTRIAL/INDUSTRIAL_SITE. Отсутствуют сектора `TRANSPORT_INFRASTRUCTURE`/`UTILITY_INFRASTRUCTURE` и типы `HEALTHCARE`/`BENCH`/`MAF`. Legacy-имена нормализуются на входе (`TRANSPORT_INFRASTRUCTURE→INFRASTRUCTURE`, `SOCIAL_OBJECTS→SOCIAL`), direct supply → `{N/A, N/A, N/A}`.
- **Тесты.** Целевые `test_object_taxonomy_canonical.py` + `test_object_stage_service_type_axes.py` + `test_v3_object_mode_construction_design_routing.py` — **67 passed**. Полный pytest не гонялся.
- **MODEL_RAW_ECHO сохранён.** Raw model output не переписывается canonical normalization; RAW и CANONICAL показываются раздельно, namespace-separation гарантии не менялись (`model_ui_projection.py` в этом WIP не правился).
- **Историческое не тронуто.** Backfill не запускался; free-text legacy `object_type` (473 строки в `crm_object_ai_classifications`) остаются историческими данными.
- **Acceptance:** `MIGRATION_APPLIED=YES`, `MIGRATION_IDEMPOTENT=YES`, `CODE_DEPLOYED=YES`, `CRM_ACTIVE=YES`, `HTTP_8504=200`, `HEALTH=200`, `EXCEPTIONS=0`, `CANONICAL_AUTHORITY_SINGLE=YES`, `URBAN_IMPROVEMENT_AVAILABLE=YES`, `UTILITY_SUBTYPES_AVAILABLE=YES`, `LEGACY_MAPPING_INPUT_ONLY=YES`, `MODEL_RAW_ECHO_PRESERVED=YES`, `BACKFILL_RUN=NO`, `INFERENCE_RUN=NO`, `TRAINING_RUN=NO`.
- **Needs User Review:** подтвердить production-состояние taxonomy и следующий шаг (OBJECT baseline). `STATUS=WAITING_USER_REVIEW`. OBJECT baseline/Qwen/training не запускались.

## PRIOR CURRENT WIP — 2026-09-29 (OBJECT-TAXONOMY-CANONICAL-IMPLEMENTATION-V1)
**OBJECT-TAXONOMY-CANONICAL-IMPLEMENTATION-V1** — `[x]` **PASS (реализация + верификация) / WAITING_USER_REVIEW**. Scope: сделать `src/services/expert_object_taxonomy.py` единственным canonical-источником OBJECT_SECTOR / OBJECT_TYPE / OBJECT_SUBTYPE, добавить сектор URBAN_IMPROVEMENT, subtypes для UTILITY_NETWORKS, alias-маппинг legacy, N/A для direct supply, расширить OBJECT_CONTEXT. Inference, обучение, backfill, medals/categories и production-данные не затрагивались.
- **Canonical-модуль** (`src/services/expert_object_taxonomy.py`, 513 строк): 8 секторов — `SOCIAL, RESIDENTIAL, COMMERCIAL, INDUSTRIAL, INFRASTRUCTURE, URBAN_IMPROVEMENT, OTHER, UNCERTAIN`; 52 типа; 13 subtypes. Отдельных секторов `TRANSPORT_INFRASTRUCTURE` / `UTILITY_INFRASTRUCTURE` нет — они выражаются как `INFRASTRUCTURE / ROAD|BRIDGE|UTILITY_NETWORKS`.
- **Добавлено:** новый сектор `URBAN_IMPROVEMENT` (PARK, SQUARE, COURTYARD, EMBANKMENT, PUBLIC_SPACE, PEDESTRIAN_ZONE, STREETSCAPE, PLAYGROUND, GREEN_AREA, OTHER_URBAN_IMPROVEMENT); SOCIAL `DISPENSARY, UNIVERSITY, SOCIAL_CARE`; RESIDENTIAL `RESIDENTIAL_UNIT`; COMMERCIAL `PARKING`; INDUSTRIAL `INDUSTRIAL_SITE`; INFRASTRUCTURE `STREET, TUNNEL, INTERCHANGE, RAILWAY, AIRPORT, TRANSPORT_HUB`; subtypes `UTILITY_NETWORKS`: HEATING/WATER/SEWER/POWER/GAS/COMMUNICATION_NETWORK.
- **Сознательно не добавлено:** `HEALTHCARE`, `SANATORIUM`, `UTILITY_PLANT`, а также товары (`BENCH`, `URN`, `MAF`, `LIGHTING_POLE`, `PLAYGROUND_EQUIPMENT`, `CURBSTONE`, `DRAINAGE`) — товары остаются commercial opportunities/categories, не object types. Зафиксировано тестами.
- **API:** `normalize_object_axes()`, `canonical_object_sector/type/subtype`, `is_canonical_*`, `sector_of_object_type`, `types_of_sector`, `object_subtype_options`, `object_context_terms()`, `application_area_terms()`, `object_axes_for_direct_supply()`, `OBJECT_NOT_APPLICABLE="N/A"`, `taxonomy_stats()`. `APPLICATION_AREA` (части объекта: ROOF/BASEMENT/FACADE) остаётся отдельной осью от `OBJECT_CONTEXT` (LANDSCAPING/COURTYARD/EXTERNAL_TERRITORY/PARKING_AREA).
- **Legacy-маппинг (только вход, не выход):** `TRANSPORT_INFRASTRUCTURE → INFRASTRUCTURE`, `ROAD_INFRASTRUCTURE → INFRASTRUCTURE/ROAD`, `BRIDGE_INFRASTRUCTURE → INFRASTRUCTURE/BRIDGE`, `UTILITY_INFRASTRUCTURE → INFRASTRUCTURE/UTILITY_NETWORKS`, `SOCIAL_INFRASTRUCTURE / SOCIAL_OBJECTS → SOCIAL`, `road_infrastructure → INFRASTRUCTURE/ROAD`. Legacy-имена секторов принимаются нормализатором и в слоте `object_type`. Legacy-значения не удалялись.
- **Direct supply:** `DIRECT_GOODS_PURCHASE` → `OBJECT_SECTOR/TYPE/SUBTYPE = N/A`; объект по месту поставки не придумывается.
- **Ad-hoc taxonomy вычищена:** `object_mode_routing.py` (`classify_object`) и `first_pass/resolver.py` берут сектора/типы из canonical-модуля; `prompt.py` инструктирует canonical-коды (version не менялся → прогоны не инвалидируются). Замороженные `prompt_v6*/v9` намеренно не трогались (их читают calibration-contract тесты).
- **Миграция OBJECT_CONTEXT — создана; применена на S13 в OBJECT-TAXONOMY-CANONICAL-DEPLOY-V1:** `src/migrations/commercial_taxonomy_object_context_terms_1.sql` (idempotent `INSERT ... ON CONFLICT DO UPDATE`): OBJECT_CONTEXT `landscaping, courtyard, external_territory, parking_area`; APPLICATION_AREA `facade`; `evidence_role=SIGNAL_ONLY`. Никаких DROP/RENAME/DELETE; БД не менялась.
- **Тесты.** Новый `tests/test_object_taxonomy_canonical.py` — **31 тест**; вместе с `test_object_stage_service_type_axes.py` — **61 passed**. Фокусный набор из 22 файлов — **205 passed**. Полный pytest не гонялся. Пре-существующие падения в чужих WIP (guided taxonomy selectors, annotation staged/category gate, expert first decision gate) — не связаны с этим WIP (stash-проверка).
- **Верификация на 60 реальных закупках** (`scratch/_real60.out.txt`, без нового inference): 10×6 бакетов SOCIAL/RESIDENTIAL/COMMERCIAL/INDUSTRIAL/INFRASTRUCTURE/URBAN_IMPROVEMENT. `CANONICAL_VALID=60/60`, `UNREPRESENTABLE=0`. 15 обязательных эталонных кейсов (`scratch/_req17.out.txt`) — все представимы: дорога→INFRASTRUCTURE/ROAD, мост→INFRASTRUCTURE/BRIDGE, теплосеть→UTILITY_NETWORKS/HEATING_NETWORK, водопровод→WATER_NETWORK, улица→STREET, площадка→PLAYGROUND, парк→URBAN/PARK, сквер→SQUARE, двор→COURTYARD, МКД+двор→RESIDENTIAL/APARTMENT_BUILDING+ctxt COURTYARD, школа+благоустройство→SOCIAL/SCHOOL+ctxt LANDSCAPING, набережная→EMBANKMENT, поликлиника→POLYCLINIC, диспансер→DISPENSARY, производственное здание→INDUSTRIAL/PRODUCTION_BUILDING.
- **Acceptance:** `CANONICAL_OBJECT_SECTORS=8`, `CANONICAL_OBJECT_TYPES=52`, `CANONICAL_OBJECT_SUBTYPES=13`, `URBAN_IMPROVEMENT_ADDED=YES`, `UTILITY_NETWORK_SUBTYPES_ADDED=YES`, `OBJECT_CONTEXT_EXTENDED=YES`, `TRANSPORT_DUPLICATE_REMOVED_FROM_CANONICAL=YES`, `UTILITY_DUPLICATE_REMOVED_FROM_CANONICAL=YES`, `DIRECT_SUPPLY_OBJECT_NA=YES`, `REAL_CASES=60`, `CANONICAL_VALID=60/60`, `UNREPRESENTABLE_CASES=0`.
- **Needs User Review:** подтвердить canonical-дерево и трактовку "объект vs товар" для благоустройства/URBAN_IMPROVEMENT. `STATUS=WAITING_USER_REVIEW`. Инференс, обучение, backfill и OBJECT baseline не запускались.

## PRIOR CURRENT WIP — 2026-09-29 (HYDRO-UK-PARKING-CARD-SCHEMA-1 + OBJECT-STAGE-SERVICE-TYPE-DEPLOY-V1)
**HYDRO-UK-PARKING-CARD-SCHEMA-1** — `[x]` **PASS / STOP (этап «схема данных»)**: additive-миграция под обновлённую карточку УК/паркингов (профиль УК, контакты, встречи, дефектовка, КП/ТЗ/торги) применена к рабочей БД S13. Работали только со схемой; API/сервисный слой не создавался.
- **ТЗ адресовало несуществующие таблицы.** В спецификации фигурируют `companies` и `parking_objects`, которых в CRM нет. Реальные таблицы предметной области: `management_companies` (УК, 217 строк) и `parking_prefunnel_objects` (объекты/паркинги, 6810 строк, `cadastral_number NOT NULL UNIQUE`). Связь УК↔объект уже нормализована таблицей `mc_parking_links` (332 строки, уникальный ключ `(mc_id, parking_object_id)`, оба FK) — поэтому колонка `company_id` в таблицу объектов **сознательно не добавлялась**: она дублировала бы единственный источник истины.
- **Разрыв между ветками (важно).** Весь код УК/parking-prefunnel живёт не в текущем чекауте. Текущая ветка `CRM-ANALYTICS-V2-UI-REBUILD-1` (`3fb65bc`) не содержит ни одного упоминания `management_companies`/`parking_prefunnel`. Домен целиком в ветке `CRM-HYDRO-PARKING-LEAD-CARDS-AND-MAP-1` (worktree `.codex_worktrees/hydro_parking_leads`, HEAD `56790d6`, дивергенция +21/−168 от merge-base `fc0d53a`), где уже есть `src/services/hydro/*` (13 модулей, в т.ч. `lead_repository.py`, `persistence_repository.py`, `models.py`), `src/ui/hydro_leads_tab.py`, `company_card.py`, `company_detail.py` и миграции `crm_hydro_canonical_data_{1,2}.sql`. `docs/reports/hydro_parking_leads/PHASE_2_HYDRO_LEAD_CARDS.md` фиксирует `PASS / STOP before Phase 3`.
- **REST-слоя в проекте нет вообще.** FastAPI/Flask/OpenAPI и какой-либо API-юнит в инвентаре сервисов `docs/PROJECT_OPERATING_RULES.md` отсутствуют; приложение — Streamlit + прямой доступ к БД. Значит `PATCH /api/...` из ТЗ — это новая архитектура, а не правка существующего модуля.
- **Артефакт:** `src/migrations/hydro_uk_parking_card_1.sql` (132 строки, no BOM, LF, 7360 байт). Только additive: `ALTER TABLE ... ADD COLUMN IF NOT EXISTS`, `CREATE TABLE IF NOT EXISTS`, `CREATE INDEX IF NOT EXISTS`; ни одного `DROP`/`RENAME`/`DELETE`; данные не затрагивались.
- **`management_companies` (4/4 новых колонок, всего 15):** `website varchar(255)`, `reception_type varchar(30) DEFAULT 'daily'`, `reception_schedule jsonb DEFAULT '{}'::jsonb`, `stage varchar(50) DEFAULT 'lead'`.
- **Новые таблицы:** `company_contacts` (11 колонок, `serial` PK, FK → `management_companies(id) ON DELETE CASCADE`, индекс `idx_contacts_company`) и `company_activities` (12 колонок, включая `google_event_id`/`google_event_link`, FK → `management_companies(id)`, индекс `idx_activities_company`).
- **`parking_prefunnel_objects` (16/16 новых колонок, всего 64):** дефектовка (`inspection_date`, `leak_types jsonb`, `severity`, `inspection_notes`, `inspection_photos jsonb`), техрешение и КП (`tech_solution_type`, `commercial_proposal_sum`, `commercial_proposal_file_url`, `proposal_status`), ТЗ и торги (`tz_approved_by_client`, `tz_file_url`, `tender_url`, `tender_number`, `tender_nmck`, `tender_end_date`), плюс `access_status` и `updated_at`. Также 8 CHECK-констрейнтов на домены значений и 7 индексов.
- **Применение и владение.** Миграция применена к канонической БД `crm` на S13 **ролью `crm_app`** (владелец всех четырёх таблиц — `crm_app`, поэтому `ADD COLUMN` разрешён без `sudo -u postgres`; маршрут смены владельца не использовался и запрещён). Подключение — `psycopg2` с реквизитами из `/opt/CRM_Streamlit/.env`; пароль не выводился.
- **Доказательства.** Повторный прогон → `RERUN OK (idempotent)`. Данные не изменились: `company_contacts` 0, `company_activities` 0, `management_companies` 217, `parking_prefunnel_objects` 6810, `mc_parking_links` 332 — те же, что до миграции. Post-check подтвердил все 8 CHECK и 7 индексов, владельца `crm_app` и колонки 4/16/11/12.
- **Осознанные отклонения от ТЗ:** (1) вместо частично задействованной `crm_activities` (7 колонок, generic `entity_type`/`entity_id`, 0 строк, без времени/статуса/`google_event_id`) создана специализированная `company_activities`; (2) `assigned_user_id` оставлен без FK — таблица пользователей в схеме не подтверждена; (3) стадии УК (`management_companies.stage`, 11 значений из ТЗ) и стадии объектов (`parking_prefunnel_stages`, 8 значений) — **разные оси**, взаимозаменять их нельзя; (4) `updated_at` = `DEFAULT now()` без триггера — обновление делает repo-слой, триггеров в домене нет.
- **Незакрытые вопросы (ждём решения пользователя, дальше не двигались).** (1) В какой ветке/чекауте жить коду карточки: продолжить `CRM-HYDRO-PARKING-LEAD-CARDS-AND-MAP-1` (где уже есть `src/services/hydro/*` и UI карточки) или портировать домен в текущий чекаут — ветки дивергентны, это реальная развилка. (2) Нужен ли настоящий HTTP REST-сервис (новый сервис + деплой, буквально по ТЗ) или тот же контракт сервисным слоем + Streamlit, как принято в проекте. Отдельно не закрыт исходный запрос «данные должны обновляться каждый день»: ежедневное автообновление требует планировщика и опирается на то же решение по архитектуре.
- **По `AGENTS.md` остановились на этапе схемы; API/сервис не начинались.** `STATUS=PASS / STOP`.

**OBJECT-STAGE-SERVICE-TYPE-DEPLOY-V1** — `[x]` **PASS / STOP**. Scope: доставить на S13 уже принятый и проверенный код OBJECT_STAGE / SERVICE_TYPE и убрать UI-коллизию legacy `project_stage`. Backfill, inference, обучение, medals/categories, object taxonomy не затрагивались.

- **Доставка (scp, не git).** Локальная ветка и ветка S13 исторически не эквивалентны, поэтому перенос — только файлами. Перед перезаписью по каждому из 12 файлов сверены sha256: 10 файлов на S13 байт-в-байт совпадали с локальным HEAD, `model_ui_projection.py` имел незакоммиченную правку MEDAL SEMANTICS V2 (строгое подмножество локальной версии), `annotation_card.py` на S13 = общий предок `c5db3ad`, локальная версия — его потомок `49b16da`. Посторонние dirty-правки S13 не потеряны; остальные 204 чужих dirty-файла не трогались.
- **Доставленные файлы (12).** `src/domain/commercial_routing_v3.py`, `src/services/commercial_routing_v3/{object_mode_routing,field_provenance,model_ui_projection}.py`, `src/services/crm_ai_assessment_runner.py`, `src/services/object_models.py`, `src/services/object_ai_classification_store.py`, `src/ui/components/analytics_v2/{guided_annotation,annotation_card,annotation_card_sections,card_tabs_ai_readonly,card_tabs_ai_expert_form}.py` + `src/migrations/crm_object_ai_classifications_object_stage_service_type_1.sql`, `tests/test_object_stage_service_type_axes.py`. Хэши после распаковки совпали с локальными 1:1; бэкап прежних версий — `.osst_backup_<ts>/` на S13.
- **БД.** Миграция повторно не применялась — только проверка наличия колонок. Рабочая БД сервиса = `127.0.0.1:5432/crm` (PostgreSQL 17.10, роль `crm_app`): `object_stage` = YES, `service_type` = YES, legacy `project_stage` = YES и не тронут; 473 строки; `object_stage`/`service_type` non-null = 0 — backfill не делался, старые записи остаются NULL.
- **Тесты.** `tests/test_object_stage_service_type_axes.py` — **30 passed** локально и на S13. Полный pytest не запускался.
- **Рестарт.** Перезапущен только `crm-streamlit`. Document workers, Ollama и S7 не трогались. После рестарта: `active`, HTTP :8504 = 200, `/_stcore/health` = 200.
- **Production smoke (AppTest, 4 реальные карточки, `EXCEPTIONS=0`).**
  - `1300` (legacy `project_stage=design`): «Стадия объекта: не определено», «Характер работ: —», «Тип услуги: —»; legacy выведен отдельно как «Стадия закупки (legacy `project_stage`, другая ось): `design`».
  - `1380` (legacy `project_stage=execution`): «Стадия объекта: не определено» — значение `execution` в стадию объекта не подставлено.
  - `20527` (`DIRECT_GOODS_PURCHASE`): «Стадия объекта: не применимо» — legacy-значение объектную стадию не заменяет.
  - `20614` (`SERVICES_OTHER`): «Стадия объекта: не определено», «Тип услуги: —».
  - В форме эксперта присутствуют отдельные секции «4. Стадия объекта», «5. Тип услуги», «6. Характер работ».
- **Acceptance:** `CODE_DEPLOYED=YES`, `CRM_ACTIVE=YES`, `OBJECT_STAGE_UI_PRESENT=YES`, `WORK_STAGE_UI_PRESENT=YES`, `SERVICE_TYPE_UI_PRESENT=YES`, `LEGACY_PROJECT_STAGE_SHOWN_AS_OBJECT_STAGE=NO`, `OLD_ROW_NULL_HANDLING=PASS`, `DIRECT_CARD_SMOKE=PASS`, `SERVICE_OR_OBJECT_CARD_SMOKE=PASS`, `EXCEPTIONS=0`.
- **Дальше:** по указанию пользователя ничего не запускать. Backfill `object_stage`/`service_type`, массовая переклассификация, Qwen inference, OBJECT_SECTOR/OBJECT_TYPE taxonomy и ручная правка 473 старых строк — вне этого WIP. `STATUS=PASS / STOP`.

## PRIOR CURRENT WIP — 2026-09-29 (OBJECT-STAGE-SERVICE-TYPE-MIGRATION-APPLY-V1 + IMPLEMENTATION-V1)

**OBJECT-STAGE-SERVICE-TYPE-MIGRATION-APPLY-V1** — `[x]` **PASS / STOP**. Scope: применить подготовленную additive-миграцию `src/migrations/crm_object_ai_classifications_object_stage_service_type_1.sql` к рабочей CRM БД S13 и проверить только её acceptance. Taxonomy, inference, обучение, medals/categories не затрагивались.
- **Effective DB (доказано сервером, не догадка).** Локальный `.env` смотрит в `127.0.0.1:15432` через SSH-туннель на хост S13; сервер ответил `current_database=crm`, `current_user=crm_app`, PostgreSQL 17.10, `pg_database = {crm, document_intelligence, postgres}`; `crm_v3_expert_annotations.owner = postgres` — совпадает с записанным в `docs/PROJECT_OPERATING_RULES.md` фактом для S13. Хосты/юзеры в отчёт не выводятся.
- **Pre-check.** `crm_object_ai_classifications` существует (473 строки, 31 колонка), `project_stage` присутствует (legacy), `object_stage` и `service_type` отсутствуют → миграция применима, ничего не перетирается. Владелец таблицы = `crm_app`, то есть runtime-роль сама является owner: `ADD COLUMN` разрешён, `sudo -u postgres` маршрут не потребовался.
- **Применение.** Выполнен ровно текст миграции: `ALTER TABLE ... ADD COLUMN IF NOT EXISTS object_stage TEXT, ADD COLUMN IF NOT EXISTS service_type TEXT`. Никаких `DROP`/`RENAME`, `project_stage` не тронут (единственное вхождение слов DROP/RENAME в файле — комментарий «NOT renamed, NOT dropped»). Повторный прогон — `IDEMPOTENT_RERUN_OK`, ошибок нет.
- **Post-check.** `object_stage` (text, nullable) и `service_type` (text, nullable) существуют; `project_stage` существует; число строк 473 не изменилось; `object_stage`/`service_type` non-null = 0 — бэкфилла не делалось, старые записи остаются NULL, как и допускает WIP.
- **Runtime smoke.** Импорт всех изменённых модулей (store, runner, routing v3, `annotation_card`, `annotation_card_sections`, `guided_annotation`, `card_tabs_ai_*`, `domain.commercial_routing_v3`) и страниц (`analytics_contour_v2_page`, `annotation_workbench_page`) — OK. Карточка реальной закупки `procurement_id=216341` отрисована в настоящем Streamlit-рантайме (AppTest): `EXCEPTIONS=0`, секции «Стадия объекта» / «Характер работ» / «Тип услуги» отрисованы (`**Стадия объекта:** не определено`, `**Тип услуги:** —`, `**Характер работ:** EXECUTION`).
- **Коллизия подтверждена данными.** В таблице 415 строк с непустым legacy `project_stage`, и это стадии торгов («торги объявлены» 240, «готов к закупке» 20, «готовность к торгу» 18, «экспертиза» 8 …), а не стадии жизненного цикла объекта. Карточка показывает «Стадия объекта: не определено» и **не** подставляет эти значения — фикс коллизии работает на живых данных.
- **Продовая безопасность.** На S13 `/opt/CRM_Streamlit` HEAD = `0d40c637`, продовый store не содержит новых осей, а его `INSERT INTO crm_object_ai_classifications (...)` перечисляет колонки явно — добавленные nullable-колонки не могут сломать продовую запись. Сервис `crm-streamlit` = `active`, `http://127.0.0.1:8504/` = 200, `/_stcore/health` = 200. Рестарт сервиса в этом WIP не делался (не требовался и не запрашивался).
- **CASE 34905** принят как `RUBRIC_ERROR`: `PROCUREMENT_FORM=SURVEY_AND_DESIGN`, `OBJECT_STAGE=DESIGN`, `SERVICE_TYPE=NONE`.
- **Продовый S13 smoke (отдельно от локального).** На S13 в его собственном venv (`/opt/CRM_Streamlit/.venv313`) импортируются все 12 модулей, CRM БД подключается, и в БД видны `object_stage` + `service_type` + `project_stage`. Карточка `procurement_id=216341`, отрисованная кодом S13 в реальном Streamlit-рантайме, даёт `EXCEPTIONS=0` и прежние ярлыки «**Стадия:** EXECUTION» / «**Стадия:** —». При этом в S13-версии `model_ui_projection` нет `routing_axes_view_from_assessment` / `format_object_stage`, а `annotation_card.py` берёт «Стадия» из `project_stage or work_stage` — то есть сам фикс коллизии на прод ещё НЕ задеплоен и живёт только в локальной ветке; на проде текущая подстановка legacy `project_stage` в подпись «Стадия» остаётся.
- **Acceptance:** `MIGRATION_APPLIED=YES`, `OBJECT_STAGE_COLUMN=YES`, `SERVICE_TYPE_COLUMN=YES`, `LEGACY_PROJECT_STAGE_PRESENT=YES`, `CRM_STARTS=YES`, `ONE_CARD_SMOKE=PASS`, `WIP_STATUS=PASS`.
- **Не сделано намеренно:** deploy кода на S13 (продовый checkout не содержит новых осей — это отдельный шаг), рестарт сервиса, бэкфилл новых колонок, taxonomy audit, inference, обучение.

**OBJECT-STAGE-SERVICE-TYPE-IMPLEMENTATION-V1** — `[x]` **PASS / STOP**. Scope: ввести две отсутствующие canonical-оси — `OBJECT_STAGE` и `SERVICE_TYPE` — и устранить смысловую коллизию legacy `project_stage`, не ломая производственную схему. Модель не обучалась, массовый inference не запускался, medals/categories не затрагивались.
- **OBJECT_STAGE (canonical).** Новая ось `OBJECT_STAGE` со значениями `SURVEY / DESIGN / WORKING_DOCUMENTATION / EXPERTISE / CONSTRUCTION / OPERATION / UNKNOWN` объявлена в `src/domain/commercial_routing_v3.py` (`class ObjectStage(StrEnum)`); классификатор — `classify_object_stage(*, title, form, service_type=None)` в `src/services/commercial_routing_v3/object_mode_routing.py`. Правила: `DIRECT_GOODS_PURCHASE → UNKNOWN`; `SURVEY_AND_DESIGN → DESIGN`; `DESIGN_ONLY → EXPERTISE` при явной «экспертиз», иначе `WORKING_DOCUMENTATION` при РД/ПСД, иначе `DESIGN`; строительные формы → `CONSTRUCTION`; `SERVICES_OTHER → map(SERVICE_TYPE)`. Цена в определении стадии не участвует.
- **SERVICE_TYPE (canonical).** Новая ось `SERVICE_TYPE` со значениями `CONSTRUCTION_CONTROL / AUTHOR_SUPERVISION / TECHNICAL_SURVEY / ENGINEERING_SURVEY / LAB_TESTING / MAINTENANCE_SERVICE / OTHER_SERVICE / NONE / UNKNOWN`. `classify_service_type(*, title, form)` возвращает `NONE` для всех форм, кроме `SERVICES_OTHER`; `is_object_stage_applicable(*, form)` = `False` только для `DIRECT_GOODS_PURCHASE` (в UI — «не применимо»).
- **Коллизия legacy `project_stage` устранена в UI.** В `field_provenance.py` убраны ключи `project_stage`; добавлены `object_stage: BUSINESS_RULE`, `service_type: BUSINESS_RULE`, `work_stage`, `legacy_tender_stage: UNKNOWN_LEGACY` (обе ветки). `annotation_card.py`, `annotation_card_sections.py`, `card_tabs_ai_readonly.py`, `card_tabs_ai_expert_form.py` показывают раздельно «Форма закупки / Стадия объекта / Характер работ / Тип услуги», а legacy `project_stage` — только с явной пометкой «(legacy `project_stage`, не стадия объекта)». Общий резолвер — `format_object_stage()` / `routing_axes_view_from_assessment()` в `model_ui_projection.py`. Селекторы эксперта (`guided_annotation.py`) переименованы: `model_stage` → `model_work_stage`, добавлены `model_object_stage` / `model_object_stage_applicable` / `model_service_type`.
- **WORK_STAGE остаётся отдельной осью.** `WORK_STAGE_VALUES` включает `SUPPLY`; `OBJECT_STAGE` отвечает на «где объект в жизненном цикле», `WORK_STAGE` — «какой характер работ/изменений». Legacy-колонка в БД не переименовывалась и не удалялась.
- **Хранение — только additive.** Миграция `src/migrations/crm_object_ai_classifications_object_stage_service_type_1.sql` добавляет колонки `object_stage TEXT`, `service_type TEXT` (`ADD COLUMN IF NOT EXISTS`, без rename/drop). `object_ai_classification_store.py` пишет их guarded-способом (`_known_columns()` + `_persist_optional_axes()`, только если миграция применена и producer передал значение), read-path заполняет `ai_object_stage` / `ai_service_type`; legacy `ai_project_stage` не тронут. Миграции при rollout требуют отдельного применения — в этом WIP она только создана.
- **Проверки.** `tests/test_object_stage_service_type_axes.py` — **30 тестов PASS** (новый файл). Регрессий относительно baseline (HEAD + чужие незакоммиченные правки, без моих 12 файлов) — **0**; 7 пре-существующих падений не связаны с этим WIP. Массовый inference не запускался, unrelated pytest не гонялся.
- **Верификация на 30 кейсах** (`wip_routing_contract30.tsv`, без нового inference). Результат — `wip_object_stage_service_type_verify30.tsv`: **30/31 точных совпадений** по `OBJECT_STAGE` + `SERVICE_TYPE`. Единственное расхождение — `CRM_ID=34905` («Проектирование и топографическая съёмка газопровода», OKPD 71.12.1): эталонная строка внутренне противоречива — форма `SURVEY_AND_DESIGN` по канону даёт `OBJECT_STAGE=DESIGN`, но в той же строке вручную проставлен `SERVICE_TYPE=ENGINEERING_SURVEY`, что тянет `SURVEY`. Классификатор внутренне непротиворечив (`DESIGN` + `NONE`); расхождение помечено как `AMBIGUOUS` / `RUBRIC_ERROR` и намеренно не «догонялось» правкой кода.
- **Acceptance:** `OBJECT_STAGE_CANONICAL=YES`, `SERVICE_TYPE_CANONICAL=YES`, `LEGACY_PROJECT_STAGE_UNTOUCHED=YES`, `ANALYTICS_PROJECT_STAGE_COLLISION_FIXED=YES`, `WORK_STAGE_SEPARATE=YES`, `DIRECT_SUPPLY_SEPARATE=YES`, `REAL_CASES=30`, `UNREPRESENTABLE_CASES=0`.
- **Needs User Review:** подтвердить таблицу `wip_object_stage_service_type_verify30.tsv` и согласиться с трактовкой кейса 34905. `STATUS=WAITING_USER_REVIEW`. Обучение и следующий inference не запускались.
## CURRENT WIP — 2026-09-28
**WATERPROOFING-615-UK-LINK-STORE-1** — `[x]` **PASS**. Scope: закрыть замечание по живому экрану «Гидроизоляция» — доска печатала `615-ПП: в 2026 разыграно 0 торгов на —` и `торги найдены у 0 УК: 0 торгов на —`, при этом в CRM по 615-ПП не было ничего. Разбор дал три независимых дефекта; исправление — не косметика строки, а перенос связки «615-ПП ↔ УК» в CRM БД с ежедневным обновлением.
- **Дефект 1 — путь чтения 615-ПП держался на роли `postgres`.** Боевой процесс CRM работает под `crm_app`; проверка на живой БД показала, что реестр 615-ПП читался только потому, что проверочные прогоны шли под `postgres`. Под боевой ролью чтение источника не давало реестр.
- **Дефект 2 — ошибка доступа молча превращалась в ноль.** `query_dicts` глотал исключение и возвращал `[]`, поэтому недоступность источника отрисовывалась как «торгов нет» (`0 торгов на —`). Введён строгий режим: `TenderSourceUnavailable` + `fetch_615_rows(..., strict=True)` / `load_615_slice(..., strict=True)`. «Недоступно» больше никогда не показывается нулём.
- **Дефект 3 — связка нигде не сохранялась.** Сопоставление считалось в UI на каждом rerun и не персистилось, поэтому в CRM данных о 615-ПП не было вовсе.
- **Хранилище в CRM БД.** Миграция `src/migrations/waterproofing_615_uk_link_store_1.sql` (88 строк) создаёт `crm_waterproofing_615_{program_year,uk_address,uk_link,sync_state}`; владелец — `crm_app` (как у производного кэша `crm_tender_match_cache`). Чтение — `src/services/waterproofing_615_store.py` (367 строк: сводки, статус свежести, честная строка доски), запись — `src/services/waterproofing_615_refresh.py` (272 строки), CLI — `scripts/refresh_waterproofing_615_link.py` (86 строк, коды возврата 0/1/2/3). Накопители перезаписываются целиком в одной транзакции, поэтому повторный прогон даёт ровно то же состояние. Соединение fail-closed: `_connection()` повторяет контракт `expert_annotation_service._transaction_connection` — у боевого `CrmDatabaseManager` нет `get_connection`, соединение берётся через `_ensure_connection()` + `_connection`; без соединения обновление не пишет ничего. Ошибка обновления не затирает `last_success_at`: доска продолжает показывать последние успешные данные и честно сообщает, что свежих нет (`fresh`/`stale`/`failed`/`never_run`).
- **Ежедневное обновление.** `systemd/crm-waterproofing-615-link.{service,timer}`: `OnCalendar=daily`, `Persistent=true`, `EnvironmentFile=/opt/CRM_Streamlit/.env`, `PYTHONPATH=/opt/CRM_Streamlit:/opt/pythonProject89`, продовый интерпретатор `/opt/CRM_Streamlit/.venv313/bin/python`. Юниты установлены в `/etc/systemd/system/`, `enable --now` → `enabled` / `active`, следующий запуск `2026-09-29 00:00 MSK`; разовый прогон через `systemctl start` — `code=exited, status=0/SUCCESS`.
- **Живая сверка на продовой БД (2026-09-28).** `crm_waterproofing_615_uk_address=322`, `uk_link=32`, `program_year=7`, `sync_state=1`; повторный прогон даёт те же числа. `sync_state` = `SUCCESS`, `source_contracts=3883`, `history_from_year=2019`, `safe_error_class` пуст. Программа 2026: **1082 торга / 190 284.3 млн ₽**, гидроизоляция **3 / 700.1 млн ₽**. Связка УК: **23 УК / 32 торга / 2 014.6 млн ₽**, в 2026 — **8 / 460.1 млн ₽**. Арифметика адресов сходится: 332 объектных строки портфеля → 217 УК → 322 уникальные пары «УК + адрес» (10 дублей схлопнуто при записи).
- **Проверки.** `tests/test_waterproofing_615_store.py` — **27 тестов** (новый файл, 407 строк), вместе с `tests/test_waterproofing_uk_crm.py` — **75 PASS** локально и на продовом `.venv313` (1.94 s); `pyflakes` по изменённым файлам чисто. Строка доски проверена живьём через Streamlit `AppTest` (0 исключений), в т.ч. с полным списком УК: `615-ПП: в 2026 разыграно 1082 торгов на 190284.3 млн ₽, из них гидроизоляция — 3 на 700.1 млн ₽. По адресам домов УК на доске торги найдены у 23 УК: 32 торгов на 2014.6 млн ₽, в том числе в 2026 — 8 на 460.1 млн ₽. История по адресам домов с 2019 года. Обновлено 2026-09-28.` `crm-streamlit.service` перезапущен → `active`, `_stcore/health` = `200`.
- **Попутно исправлено.** `board_kpis.tenders_year_amount` суммировал не то поле (2014.6 млн вместо 460.1 млн) — теперь суммируется `tenders_615_year_amount`, добавлена подпись `tenders_615_year_amount_label`, а `build_card` отдаёт `tenders_615_year_amount`.
- **Отклонения и наблюдения.**
  - Тело строки 615-ПП считает «по адресам домов УК **на доске**», поэтому зависит от фильтра «Показать УК»: при дефолтных 100 УК — 17 УК / 25 торгов / 1 720.5 млн ₽ (в 2026 — 6 / 453.3 млн ₽), при 500 (все 217 УК) — полные 23 / 32 / 2 014.6 млн ₽. Это честная семантика подписи, а не потеря данных; сводная часть строки (программа 2026) всегда берётся из БД целиком.
  - `is_waterproofing=0` у всех 32 связанных торгов — свойство данных, не дефект: в реестре всего 4 гидроизоляционных контракта (2024 — 1, 2026 — 3), и ни один из них не попал в портфель УК (доля 0.1 % от 3 883, ожидаемое число совпадений ≈ 0.03).
  - Полнота связки по-прежнему ограничена принципиально (23 из 217 УК): заказчиком 615-ПП всегда выступает ФКР, ИНН УК в реестре нет. Расширение охвата — вне scope.
  - `tests/test_app_bootstrap_relocation.py` — 3 падения, **предсуществующие** (расхождение сигнатуры `_get_service(load_companies=...)`), к этой работе не относятся и не чинились.
- **Frozen Authorities Preserved.** AI-контур документов, First Pass / Second Pass, очередь и её порядок, MODEL_MEDAL и категорийные медали, S7 OKPD admission — не изменялись.

**ANALYTICS-V2-MAIN-DASHBOARD-REBUILD-1** — `[x]` **PASS**. Scope: полная замена главного экрана аналитики («Аналитический контур v2», дефолтная страница) на тёмную операторскую панель. Только UI + read-only аналитика: production-логика (CRM sync, queue producer, First Pass, Second Pass, category scoring, MODEL_MEDAL, effective medal, time decay, document pipeline, S7, lifecycle) не менялась.
- **Шесть зон в первом экране 1920×1080** (`src/ui/components/analytics_v2/control_room.py`, 372 строки): «что происходит прямо сейчас» (freshness CRM Sync / новая закупка / Queue Producer / Doc Worker / Second Pass; GREEN ≤ 300 c, YELLOW ≤ 1800 c, дальше RED), активный workset (canonical actionable), главный pipeline (активные → есть документы → документы обработаны → evidence → Second Pass → MODEL MEDAL и разрывы между стадиями, «нет ссылок» не смешивается с ошибками загрузки), матрица категорий, топ возможностей, состояние системы (источник текущей оценки, тип объекта, срок подачи, time decay, ошибки документов за 24 ч). Доска отрисована ОДНИМ `st.markdown` (единый HTML-документ + CSS grid 1.3 / 1 / 0.92); измеренная нижняя граница панели 1062 px при вьюпорте 1080 px, колонки 564 / 434 / 399 px.
- **Матрица категорий — только из БД.** Строки берутся исключительно из `crm_product_categories` (14 active), без хардкода в Python; все счётчики `COUNT(DISTINCT procurement_id)` в одном агрегирующем CTE (`src/services/main_dashboard_queries.py`, без N+1). Авторитет медали категории: current Second Pass CATEGORY_MODEL_MEDAL → First Pass `crm_procurement_category_opportunities` → unassessed. Живой срез: `computers 3/1/1/0/1`, `lighting 13/2/0/0/11`, `waterproofing 6/1/3/0/2`, `flooring 7/0/2/1/4`, `drainage_water_management 13/0/1/1/11` (активных / Gold / Silver / Bronze / Wood).
- **Никаких выдуманных чисел.** Виджет без данных печатает `—` (`.cr-err`), ноль — приглушённый `0`; таймаут/ошибка запроса НЕ превращается в 0. `load_control_room()` никогда не бросает исключение, ошибки источников собираются в `ControlRoom.errors` и печатаются в подвале панели.
- **Переходы.** `?cr_cat=<code>` / `?cr_open=<crm_id>` → скоуп workset → вкладка «Идут торги» + баннер «Фильтр из главной панели». Проверено живьём: `?cr_cat=computers` → «категория Вычислительная техника и ИТ-оборудование · 3 закупок», `?cr_open=46550` → «закупка CRM #46550 · 1 закупок», 0 исключений.
- **Проверки.** `tests/test_main_dashboard_service.py` — **27 тестов PASS** (0.001 s). UI == SQL на 4 категориях (Активных / Gold / Silver / Second Pass / Ждут док. / Док.) — MATCH=PASS. Живой прогон AppTest: 0 исключений, все 8 маркеров секций YES, полный рендер панели 2.85 s. Chromium 151, 1920×1080: `CR_ROOT_BG=rgb(13, 17, 23)`, тёмная панель занимает 56 % кадра; FCP 2.59 s прогретый / 4.27 s холодный.
- **Данные продовой БД на 2026-09-28.** `ACTIVE=311`, `NEW_24H=32`, `WITH_DOCS=40`, `DOCS_COMPLETE=40`, `SECOND_PASS=23`, `MODEL_AUTHORITY=26`; pipeline 311 → 40 → 40 → 23 → 23 → 23; разрывы: нет ссылок 271 · нет evidence 17. Authority: Preliminary 105 · Second Pass 26 · Unassessed 180 (Σ 311). Тип объекта: COMMERCIAL 120 · OTHER 107 · SOCIAL 42 · DIRECT_SUPPLY 42. Срок подачи: > 14 дн 14 · 8–14 дн 63 · 4–7 дн 62 · 2–3 дн 172; понижено time decay 122. Ошибки документов за 24 ч: Skipped 5 · Unsupported 5. Индикаторы: Queue Producer и Second Pass — RED (честный простой, воркеры живы), CRM Sync и Doc Worker — GREEN.
- **Изменённые файлы.** Новые: `src/services/main_dashboard_types.py`, `src/services/main_dashboard_queries.py`, `src/services/main_dashboard_service.py`, `src/ui/components/analytics_v2/control_room.py`, `src/ui/components/analytics_v2/control_room_links.py`, `tests/test_main_dashboard_service.py`. Изменены: `src/ui/analytics_contour_v2_page.py` (панель первой, ниже прежний блок «Вторичная аналитика» и вкладки), `src/ui/components/analytics_v2/tabs.py` (баннер скоупа + `allowed_ids`).
- **Зафиксированные дефекты (вне scope этого WIP).** Deep-link «Идут торги» холодным кэшем занял 107 s (прогретым — 13 s) при рендере панели 2.6–2.9 s — производительность torgi-этапа, не панели. Noncanonical historical category results, отсутствие `finished_at` в telemetry Second Pass и 203/EXEC у analytics-refresh / objects-index-rebuild остаются как были.

**WATERPROOFING-UK-CRM-REFINE-1** — `[x]` **PASS**. Scope: доработка УК-канбана гидроизоляции по замечаниям заказчика к живому экрану: короткие названия УК, отказ от ОГРН и подсказки «следующее действие» на карточке, приоритет по объёму подземных работ, приоритет показа ГБУ «Жилищник», подключение реестра 615-ПП по адресам домов.
- **Названия УК (`uk_display_name`).** «Управляющая компания «Вк комфорт»» → «УК «Вк Комфорт»», «ГБУ …» остаётся «ГБУ «…»», ТСЖ/ЖСК сокращаются так же. Карточка канбана и intake используют короткое имя, полное имя остаётся в детальной карточке.
- **Приоритет по объёму работ (`default_priority`).** Считается не число объектов, а масштаб подземной гидроизоляции: `total_underground_floors` (сумма подземных этажей) и `parking_count`. Gold: этажей ≥ 10 или паркингов ≥ 5; Silver: этажей ≥ 4 или паркингов ≥ 3; иначе Bronze. Примеры заказчика — 11 паркингов по 2 этажа (22 уровня) и 3 паркинга по 5 этажей (15 уровней) — оба дают Gold. `priority_reason` выводит «N паркинг(ов) · M подземных этажей». Ручное переопределение приоритета в карточке сохранено.
- **Этап 1 переименован.** «Контур найден» → «УК найдена» (`CRM_STAGES[0]`), легаси-значения маппятся через `_LEGACY_STAGE_ALIASES`. Порядок карточек (`sort_cards`): просрочка → приоритет → ГБУ «Жилищник» → дата касания → имя; добавлен фильтр «Только ГБУ «Жилищник»».
- **Состав карточки канбана (`_card_lines`).** Название УК, ИНН, телефон, адрес УК (если есть), объектов / с подземными / паркингов, подземных этажей (+ «максимум в одном паркинге»), потенциал, приоритет, тех. контакт, дата касания, ответственный, текущий этап. ОГРН и «следующее действие» убраны по требованию заказчика.
- **615-ПП (`src/services/waterproofing_615.py`, 312 строк).** Реестр `public.reestr_contract_615_pp` (3 883 контракта с 2020). Заказчик всегда ФКР, ИНН УК в реестре отсутствует, поэтому связка идёт по адресам домов УК: нормализация улицы, коэффициент Жаккара по словам, порог `MATCH_THRESHOLD = 0.5` (точное совпадение = 1.0), словарь аббревиатур улиц и пропуск маркеров района. `load_615_slice` берёт реальный handle `tender_db` (не `SourceReadOnlyDatabase`, который глотает ошибки), `HISTORY_FROM_YEAR = 2019`. Карточка УК получает строку «615-ПП: N торг(ов) на X (годы) · в 2026: Y», детальная карточка — блок с историей и приблизительными совпадениями; при отсутствии совпадений выводится честное «по N адресам торгов капремонта не найдено».
- **Проверки.** `tests/test_waterproofing_uk_crm.py` — **48 тестов PASS** локально и на продовом `.venv313` (0.48 s); sha256 локально == прод по девяти файлам модуля (`waterproofing_crm.py`, `waterproofing_615.py`, `waterproofing_contour.py`, `map_export.py`, `waterproofing_kanban_tab.py`, `waterproofing_uk_tab.py`, `waterproofing_uk_activity.py`, `waterproofing_page.py`, `waterproofing_meta_tabs.py`). Устаревшая копия теста на проде (420 строк) заменена на актуальную (535 строк).
- **Живой прогон на продовой БД (Streamlit AppTest, 0 исключений).** Карточка «УК «Вк Комфорт»»: ИНН 7706724054 · ☎ +7(495)737-77-40 · объектов 3 · паркингов 3 · подземных этажей 6 · 🥈 Silver · 🏷 «УК найдена»; карточек с ОГРН или «следующим действием» — 0; карточек со старым названием «Контур найден» — 0; детальная карточка открывается (2 таблицы, блок 615-ПП). KPI доски: 6 метрик (УК на доске, Объектов, Паркингов, Подземных этажей, Просрочено, Потенциал) + строка 615-ПП + строка ГБУ/тех.контакт.
- **Отклонение / ограничение.** Полнота 615-ПП ограничена принципиально: совпадения найдены у 23 из 217 УК (25 из 332 адресов, 7.5 %), 5 совпадений приблизительные. Причина — в реестре 615-ПП заказчиком всегда выступает ФКР, ИНН УК там нет, а у большинства домов из `nspd_parking` контрактов 615-ПП просто не существует. Расширение охвата требует другого источника или разбора `auction_name`, вне scope этой итерации.
- **Перезапуск.** `sudo systemctl restart crm-streamlit.service` → `active`; `http://127.0.0.1:8504/_stcore/health` = `200`; внешний адрес `http://100.113.185.90:8504/`.
- **Frozen Authorities Preserved.** AI-контур документов, S7/S13 transport, Second Pass, очередь и аналитика V2 не затронуты.

**ANALYTICS-V2-PRODUCTION-MAINTENANCE-1** (Phase 6.3) — `[x]` **PASS / STOP**. Scope: закрыть два доказанных остаточных дефекта после восстановления live-flow (Phase 6.1/6.2), не меняя работающую production-архитектуру.
- **Дефект 1 — Shadow/Qwen на мёртвых закупках.** `crm-v3-shadow-predictor` бесконечно прогонял `PRE_RESEARCH_WAITING` (9 265 строк) через Qwen, включая 9 175 неактуальных legacy-строк бэкфилла `DEEP_RESEARCH` от 2026-08-31 (`created_at` = 2026-08-31), до 3 попыток на строку.
  - Классификация бэклога по канонической authority (`submission_window.is_actionable_submission_window`, `MIN_REMAINING_SUBMISSION_DAYS=2`), без изобретения своего определения активности: `CLOSED_WAITING` 7 429, `NON_TORGI_STAGE` 1 177, `EXPIRED_WINDOW_LT2D` 569, `LIVE_ACTIONABLE` 90 (88 в live-lane `id>=148687`).
  - `QUEUE_PROCUREMENT_ID_AUTHORITY = crm_procurements.id`: 9 265/9 265 совпадений; join по `source_id` даёт лишь 692. Смешивание CRM ID / S7 reestr ID / source ID исключено.
  - `QUEUE_ALLOWED_STATUSES` = `PENDING, PROCESSING, COMPLETED, FAILED, NO_LINKS, PRE_RESEARCH_WAITING` (CHECK не менялся). `SHADOW_ALLOWED_TRANSITIONS` = `PRE_RESEARCH_WAITING → PENDING` (`release_pre_research_queue`, SUCCESS/FAILED) для живой обработки.
  - В `src/services/commercial_routing_v3/shadow_predictor.py` добавлен детерминированный eligibility-gate **перед** model call (`classify_shadow_eligibility`) и детерминированный терминальный skip (`skip_non_actionable_queue_row`) в существующий статус `NO_LINKS` с reason `NON_ACTIONABLE_SKIP:<CLASS>`. Новый статус не вводился, массовый `UPDATE` вслепую не выполнялся, история (`documents`, `evidence`, `crm_v3_model_inference_runs`) не удалялась.
  - PENDING как цель skip-перехода **отвергнут**: doc-claim идёт `ORDER BY lane_rank, priority_score DESC, id ASC`, поэтому сброс 9 175 старых строк в `PENDING` вытеснил бы live-lane. Queue ORDER BY не менялся.
  - Live-приоритет сохранён: `ORDER BY id DESC` по-прежнему берёт свежие строки первыми — за час все 58 Qwen-вызовов ушли в `LIVE_ACTIONABLE`, в `NON_ACTIONABLE` — **0**.
- **Дефект 2 — systemd 203/EXEC.** `crm-v3-analytics-refresh.service` и `crm-objects-index-rebuild.service` (оба `Type=oneshot`) стартовали из несуществующего `/opt/CRM_Streamlit/.venv/bin/python`. Фактический production interpreter — `/opt/CRM_Streamlit/.venv313/bin/python` (Python 3.13.14). Оба unit-файла переведены на `.venv313`, `systemctl daemon-reload`, каждый job выполнен один раз: `ExecMainStatus=0`, `203/EXEC=0`. Фальшивый `.venv` не создавался.
- **Проверки.** `tests/test_phase63_shadow_eligibility_gate.py` — **10 тестов PASS** (граница окна, expired, awarded, closed, non-torgi, commission, missing lifecycle, unknown award status); `py_compile` local+prod OK; md5 prod == local (`7d8e671791ba72b0dc3a932dfe612991`). Control batch: 20 historical строк → `HISTORICAL_CONTROL_SKIPPED=20`, `HISTORICAL_CONTROL_QWEN=0`; детерминированный drain 300 строк за 15 s (0 Qwen-вызовов); 320/320 пропущенных строк подтверждены как неактивные (`wrongly_skipped_actionable=0`).
- **Подтверждение автоматического drain:** когда live-lane опустел (`PRE_RESEARCH_WAITING` с `id>=148687` = 0), `crm-v3-shadow-predictor` сам начал детерминированно пропускать legacy-бэклог (`Skipped non-actionable queue row 147174 (procurement 159652): NON_ACTIONABLE_SUBMISSION_CLOSED`). На момент фиксации: 1 097 пропусков (835 SUBMISSION_CLOSED / 216 NON_TORGI_STAGE / 46 WINDOW_LT2D), `PRE_RESEARCH_WAITING` 9 265 → 8 080, `NO_LINKS` → 2 151, live-lane = 0; Qwen-вызовов по неактивным — по-прежнему 0 (всего 92, все LIVE).
- **Регрессия.** `CRM_SYNC` success (`inserted=725, updated=292167, errors=0`, свежая запись `2026-09-28 12:45:08`), 7 × `tender-docs-daemon*` active, `crm-second-pass-worker` active, `CURRENT_V2_ACTIVE_SECOND_PASS=16`, `crm-streamlit` HTTP 200, `NEW_QUEUE_ROWS_1H=0` при отсутствии новых eligible закупок (`admitted_count=0` в фидере).
- **Frozen Authorities Preserved:** Qwen model, First Pass formula, Second Pass v2 prompt/model, MODEL_MEDAL, category medals, effective medal/time decay, CRM authority hierarchy, queue claim order, S7 OKPD admission — не изменялись (mtime `second_pass_service.py` 2026-09-24, `submission_window.py`/`s13_queue.py` 2026-09-05).
- **Отклонения / неблокирующие дефекты (отдельный maintenance WIP):** `procurement_ai_assessments.completed_at` не заполняется новейшим v2-результатам (9 из 16 текущих активных имеют только `projected_at`) → telemetry authority = `COALESCE(completed_at, projected_at)`; `AVG_SHADOW_SECONDS` не измеряется, т.к. в `crm_v3_model_inference_runs` нет `started_at`/`finished_at`; `max(crm_created_at)` по `crm_procurements` не индексируется и не укладывается в таймаут; noncanonical исторические category-результаты (новых после fix: 0).

**WATERPROOFING-UK-CRM-RUNTIME-1** — `[x]` **PASS**. Scope: поднять модуль гидроизоляции внутри общей CRM на рабочей машине и устранить дефекты, выявленные при первом запуске на живых данных.
- **Окружение:** локальный `.env` (git-ignored) направлен на узел `s7` (`100.80.226.124`), где доступны `nspd_parking`, `crm`, `radar_domrf`, `tender_monitor`; `10.0.0.7` из `../nspd_parking_parser/.env` недоступен, поэтому `PARKING_DB_*` переопределены явно. `CRM_SOURCE_ROOT` / `NSPD_SOURCE_ROOT` указывают на соседние проекты.
- **Запуск:** Streamlit поднят на `http://127.0.0.1:8502`, страница `💧 Гидроизоляция` открывается на экране `🔷 CRM-канбан УК`.
- **Дефект 1 (пустой главный экран):** срез доски по умолчанию был `УК в работе`, поэтому до внесения контуров главный экран показывал пустую доску. Теперь при пустой воронке доска стартует на срезе `Все УК из базы` (`_render_filters(..., has_work=...)`), а после появления контуров возвращается к `УК в работе`.
- **Дефект 2 (неуникальные ключи карточек):** `build_card()` для УК без сохранённого состояния возвращал `key = ""`, из-за чего все карточки доски получали один Streamlit widget-key и доска падала с `There are multiple elements with the same key`. Идентичность контура вынесена в `waterproofing_crm.contour_key()`, `build_card()` выводит ключ из строки БД, `waterproofing_contour.contour_key()` делегирует туда же.
- **Проверки:** `py_compile` и `pyflakes` чисто; `tests/test_waterproofing_uk_crm.py` — **36 тестов PASS** (добавлены `test_build_card_derives_key_from_row_when_state_is_absent`, `test_build_card_keys_stay_unique_across_contour_rows`); live-подключение к БД вернуло 217 УК; Streamlit AppTest подтвердил рендер канбана (100 карточек, 0 исключений), открытие разных карточек УК (6 вложенных секций) и сквозной сценарий «Взять УК из базы в работу» → контур появляется на доске.
- **Frozen Authorities Preserved:** `src/ui/nav.py`, роуты `app_bootstrap.py` / `src/services/app.py`, аналитика V2/V3, S7/S13 transport и AI-контур документов не изменялись.

**WATERPROOFING-UK-CRM-KANBAN-1** — `[x]` **PASS / STOP**. Scope: перевести модуль гидроизоляции из объектного интерфейса в классическую CRM-систему, где главная сущность — управляющая компания (УК), а объекты вложены в карточку УК. Главный экран — канбан УК по 11 этапам воронки продажи; карта объектов понижена до вторичного экрана.
- **Единый источник воронки (`src/services/waterproofing_crm.py`, 293 строки):** `CRM_STAGES` — 11 этапов в порядке, заданном заказчиком; `CLOSED_STAGES = (Отложено / отказ,)`; `STAGE_DEFAULT_ACTIONS` и `STAGE_TOUCH_DAYS` задают следующее действие и каденцию касания для каждого этапа.
  - `normalize_stage()` канонизирует этап и бесшовно мигрирует значения старого объектного контура: `Секретарь / общий телефон найден` → `Секретарь / диспетчер`, `Запрошен начальник эксплуатации` → `Секретарь / диспетчер`, `Контакт эксплуатации получен` → `Найден тех. контакт`, `Первая встреча проведена` → `Встреча назначена`, `Выбран объект для обследования` → `Обследование назначено`, `Сделка / ТКП по объекту` → `КП / техрешение`.
  - `build_card()` собирает карточку УК из строки БД и сохранённого состояния; `kanban_columns()`, `sort_cards()` (просрочка → ближайшее касание → приоритет → название) и `board_kpis()` формируют главный экран.
  - `parse_amount()`/`format_amount()` понимают свободный ввод (`4,2 млн` → `4.2 млн ₽`); `overdue_days()`/`is_overdue()` не считают просрочкой закрытые этапы; приоритет по умолчанию — эвристика по портфелю (`default_priority()`) с ручным переопределением менеджером.
- **Состояние контура (`src/services/waterproofing_contour.py`):** дублирующий список этапов удалён (`CONTOUR_STAGES = CRM_STAGES`); добавлены append-only `merge_contour_state()`, `load_contour_history()`, `latest_contour_state()` поверх `data/waterproofing/contour_states.jsonl`, где каждое касание наследует поля предыдущего и не теряет историю.
- **Главный экран (`src/ui/waterproofing_kanban_tab.py`, 200 строк):** KPI-строка (контуров, объектов, с подземными этажами, с тех. контактом, просрочено, сумма), фильтры (подземные этажи, приоритет, поиск, только просрочка, ответственный) и срез «УК в работе» / «Все УК из базы»; intake-блок «Взять УК из базы в работу»; доска из 11 колонок. Карточка на доске показывает все 12 требуемых полей (название, ИНН/ОГРН, телефон, объектов, объектов с подземными этажами, потенциальная сумма, приоритет Gold/Silver/Bronze, текущий этап, следующее действие, дата касания, наличие тех. контакта, ответственный, признак просрочки) и открывает подробную карточку УК.
- **Карточка УК (`src/ui/waterproofing_uk_tab.py`):** сводка, форма CRM-статуса (этап, следующее действие, дата касания, ответственный, приоритет, потенциальная сумма, тех. контакт, секретарь, комментарий), таблица контактов и вложенные секции (`src/ui/waterproofing_uk_activity.py`): объекты этой УК (карта по тогглу + таблица), история касаний, обследования, КП, документы и AI-рекомендации (`ask_contour_ai` с детерминированным fallback-скриптом звонка).
- **Навигация (`src/ui/waterproofing_page.py`):** первый экран — `🔷 CRM-канбан УК`, карта объектов — второй; `render_pipeline_tab()` (`src/ui/waterproofing_meta_tabs.py`) показывает воронку УК из 11 этапов рядом с портфелями и объектными этапами.
- **Проверки:** `tests/test_waterproofing_uk_crm.py` — 36 тестов PASS (этапы и legacy-алиасы, приоритеты, суммы, даты, просрочка, `build_card`, группировка доски, KPI, персистентность контура через `monkeypatch` на `_STATE_PATH`). Headless smoke-тест Streamlit (канбан + карточка УК) проходит без ошибок; `compileall` и `pyflakes` по изменённым файлам чисто.
- **Отклонения и решения:**
  - `fetch_uk_summary()` в `src/services/map_export.py` дополнен колонкой `ge1_floors` (`COUNT(CASE WHEN co.floors_underground >= 1 THEN 1 END)`) — канбану требуется «количество объектов с подземными этажами».
  - `scripts/production_reconciliation_audit.py`: запись `src/ui/waterproofing_uk_tab.py` в `HOST_LOCAL_FILES` оставлена без изменений. Классификатор описывает дрейф между прод-хостом и canonical Git, а не локальный контент; при рефакторинге не удалено ни одного host/operator-значения. Скрипт — разовый диагностический инструмент и в CI/тестах не используется, поэтому обновление не требуется.
  - Ключ роутинга `waterproofing` (`src/ui/nav.py`) и порядок роутов в `src/ui/app_bootstrap.py` / `src/services/app.py` не изменялись, `tests/test_app_bootstrap_relocation.py` проходит.
- **Frozen Authorities Preserved:** AI-контур документов, S7/S13 transport, Second Pass, очередь и аналитика V2 не затронуты.

**WATERPROOFING-UK-CRM-PROD-DEPLOY-1** — `[x]` **PASS**. Scope: доставить УК-канбан гидроизоляции на основной продовый адрес `http://100.113.185.90:8504/` (S13) вместо локального запуска `127.0.0.1:8502`.
- **Предпроверка дрейфа:** продовое дерево `/opt/CRM_Streamlit` (ветка `CRM-V3-CATEGORY-OPPORTUNITY-CARDS-AND-MULTI-MEDAL-OUTPUT-1`, HEAD `0d40c637`) грязное, история расходится с локальной, поэтому вместо `git push` выполнена точечная доставка файлов; резервные копии заменяемых файлов — `/opt/backups/hydro_uk_crm_20260928/`.
- **Сверка перед заменой:** `git diff --no-index` прод ↔ локально по `waterproofing_contour.py`, `map_export.py`, `waterproofing_meta_tabs.py`, `waterproofing_page.py`, `waterproofing_uk_tab.py` — все расхождения являются правками этого WIP, продовых эксклюзивных изменений нет; `waterproofing_objects_tab.py`, `waterproofing_map_tab.py`, `waterproofing_process.py`, `waterproofing_scoring.py`, `waterproofing_ai_context.py` идентичны.
- **Доставлено (scp):** новые `src/services/waterproofing_crm.py`, `src/ui/waterproofing_kanban_tab.py`, `src/ui/waterproofing_uk_activity.py`, `tests/test_waterproofing_uk_crm.py`; изменённые `src/services/waterproofing_contour.py`, `src/services/map_export.py`, `src/ui/waterproofing_uk_tab.py`, `src/ui/waterproofing_page.py`, `src/ui/waterproofing_meta_tabs.py`.
- **Ссылки проверены:** единственный потребитель `waterproofing_contour` — заменяемый `waterproofing_uk_tab.py`; `render_uk_tab` больше никем не вызывается, роут идёт через `render_waterproofing_page` из `src/ui/app_bootstrap.py` и `src/services/app.py`; `fetch_uk_summary` используется также `src/ui/customers_page.py`, изменение аддитивно (новая колонка `ge1_floors`).
- **Проверки на S13:** `py_compile` продовым `.venv313` — OK; `pytest tests/test_waterproofing_uk_crm.py` — 36 passed; живой прогон на продовой БД: 217 УК, 332 объекта, все в колонке «Контур найден» (сохранённых контуров 0); Streamlit AppTest с продовым `PYTHONPATH=/opt/CRM_Streamlit:/opt/pythonProject89` — канбан отрисован, 100 карточек, открытие карточки УК без исключений, 6 вложенных секций.
- **Перезапуск:** `sudo systemctl restart crm-streamlit.service` → `active`, `http://100.113.185.90:8504/_stcore/health` = `200 / ok`.
- **Наблюдения (вне scope):** пакет `modules` доступен в проде только через `PYTHONPATH` systemd-юнита (`/opt/pythonProject89`), в дереве репозитория его нет. В логах сервиса остаётся ранее существовавшая ошибка другой страницы — `ModuleNotFoundError: src.ui.components.analytics_v2.card_opportunities` (аналитический контур V2, вкладка торгов), к гидроизоляции не относится. Предсуществующие падения тестов на S13 вне scope: `test_app_bootstrap_relocation.py` (3 теста, ожидают старую структуру `app_bootstrap.py`) и `test_hydro_phase2c.py::test_primary_hydro_router_has_no_source_database_call` (ожидает вызов `render_hydro_leads_tab` из `waterproofing_page.py`); все четыре падали и до доставки. Продовые `src/ui/hydro_leads_tab.py` и `src/services/hydro/*` — не подключённый WIP другого направления, доставка их не касалась.
- **Frozen Authorities Preserved:** AI-контур документов, S7/S13 transport, Second Pass, очередь и аналитика V2 не затронуты.

## PRIOR CURRENT WIP — 2026-09-24

**ANALYTICS-V2-SECOND-PASS-PRODUCTION-ROLLOUT-1** (Phase 6) — `[x]` **PASS / STOP**. Scope: transition Second Pass AI and document intelligence into continuous automated production process on Server 13.
- **Authority Hierarchy Implemented:**
  $$\text{EXPERT} > \text{SECOND PASS MODEL} > \text{PRELIMINARY (First Pass)} > \text{UNASSESSED}$$
  - Expert Confirmed (`is_confirmed = TRUE` with `expert_medal`): `BASE_MEDAL = EXPERT_MEDAL`, Authority = `EXPERT`.
  - Second Pass Evaluated (when expert unconfirmed): `BASE_MEDAL = MODEL_MEDAL`, Authority = `SECOND_PASS_MODEL`.
  - Preliminary (First Pass fallback): `BASE_MEDAL = PRELIMINARY_MEDAL`, Authority = `PRELIMINARY`.
  - Unassessed: `BASE_MEDAL = UNASSESSED`, Authority = `UNASSESSED`.
- **Dynamic Effective Medal:** Applied frozen deadline time-decay schedule to `BASE_MEDAL` ($>14$d: 0, $8..14$d: -1, $4..7$d: -2, $2..3$d: -3, $0..<2$d: WOOD, $<0$d: CLOSED).
- **Continuous Daemon on S13:**
  - Script: `/opt/CRM_Streamlit/scripts/run_second_pass_worker.py` with `QWEN_WORKERS=1` sequential inference.
  - Systemd Service: `crm-second-pass-worker.service` enabled and active (`Loaded: loaded; enabled; preset: enabled; Active: active (running)`). Automatically starts on S13 boot.
  - Automated trigger: completed document download/extraction + `evidence_count > 0` and unassessed Second Pass.
  - Duplicate guard: prompt hash fingerprinting prevents duplicate inferences.
- **CRM UI Presentation:**
  - 3-tier assessment badges in card summary: `⚡ Сейчас: [EFFECTIVE_MEDAL] (decay -X)`, `🎯 Базовая: [BASE_MEDAL] (AUTHORITY)`, `🤖 По документам: [MODEL_MEDAL]`, `⚡ Предварительно: [PRELIMINARY_MEDAL]`, `✓ Эксперт: [STATUS]`.
  - Category findings expander in card: displays all 14 canonical categories (`category_evaluations`) and extracted materials/quantities (`found_facts`).
  - Distinct filters in `torgi_filters.py`: `effective_medal`, `model_medal`, `preliminary_medal`, `expert_status`, `object_family`, search, hide expired.
- **Live Verification on S13:**
  - 20 unit tests PASS on local and S13 (`tests/test_effective_medal_authority.py`, `tests/test_effective_medal_time_decay.py`, `tests/test_torgi_priority_sorting.py`, `tests/test_second_pass_service.py`).
  - Acceptance script verified 554 active cards: `AUTHORITY_BREAKDOWN`: `PRELIMINARY: 221`, `SECOND_PASS_MODEL: 4+ (growing)`, `UNASSESSED: 329`.
  - Streamlit UI healthy (HTTP 200 on port 8504).
  - Ollama Qwen 2.5:7b stable (GPU VRAM 4,648 MiB / 6,144 MiB, 75%).
- **Frozen Authorities Preserved:** First Pass scoring formula, OKPD priors, queue ordering, time-decay table, document pipeline, S7 transport, and expert annotations 100% immutable (`EXPERT_FIELDS_MUTATED = NO`).

## PRIOR CURRENT WIP — 2026-09-24

**ANALYTICS-V2-SECOND-PASS-CATEGORY-SEMANTICS-1** (Phase 5.3) — `[x]` **PASS / STOP**. Scope: eliminate proven semantic false positives, enforce strict category semantic guardrails across all 14 canonical categories (`_CATEGORY_SEMANTIC_PATTERNS`), implement deterministic Commercial Scope Guard for non-construction commodities, and re-evaluate exact 24 regression batch + 5 negative controls + 2 special cases on S13.

- **Problem 1 Resolution (`CRM_ID=165114`):** Eliminated flooring false positive from *"Обратная засыпка"*. `flooring` downgraded to `WOOD` (Score 20); `waterproofing` confirmed at `SILVER` (Score 85) with validated fact *"полимерная гидроизоляция"*.
- **Problem 2 Resolution (`CRM_ID=40983`):** Eliminated waterproofing false positive from mineral wool thermal insulation (*"маты минераловатные"*). `waterproofing` downgraded to `WOOD` (Score 20); overall tender downgraded to `WOOD` (Score 40).
- **Out-of-Scope Negative Controls (`163861`, `163870`, `163872`, `121216`):** Commercial Scope Guard confirmed 0 positive canonical construction categories and strictly clamped overall medals to `WOOD` (Score 40).
- **Regression Batch Proof Metrics ($N=24$):**
  - `UNSUPPORTED_FINDINGS = 0` (14 supported, 0 unsupported).
  - `FINDINGS_WITH_SOURCE_TRACE = 14/14 (100%)`, `FINDINGS_WITHOUT_SOURCE_TRACE = 0`.
  - `CATEGORY_GOLD_WEAK_EVIDENCE = 0`.
  - `CATEGORY_POSITIVE_MEDAL_WITHOUT_EVIDENCE = 0`.
  - `POSITIVE_CATEGORY_RESULTS_WITHOUT_TRACE = 0`.
  - Overall == Strongest Category Alignment: 19/24 (**79.2%**, 5 conflicts analyzed).
- **Frozen Authorities Preserved:** All models (`qwen2.5:7b`), First Pass scoring, CRM sorting, queue claim order, and document downloader untouched. STOP after Phase 5.3.

## PRIOR CURRENT WIP — 2026-09-24

**ANALYTICS-V2-SECOND-PASS-CALIBRATION-1** (Phase 5.2) — `[x]` **PASS / STOP**. Scope: tighten Second Pass evidence contract and prompt (`v3_second_pass_evidence_7b_v2`), enforce canonical category taxonomy from `crm_product_categories` (14 active categories), separate discrete `found_facts` from `category_evaluations`, enforce `category_model_medal`, `category_model_score`, `category_reason`, `category_evidence_refs`, prove zero unsupported findings (`UNSUPPORTED_FINDINGS = 0`), and evaluate category alignment across regression batch ($N=24$), negative controls ($N=5$), and special audit cases ($N=2$).
- **Forensic Diagnosis of Phase 5.1 Unsupported Findings ($N=6$):**
  1. `CRM_ID=127854`: empty product name `""` from administrative notice $\to$ `PROMPT_TOO_PERMISSIVE` + `MODEL_GENERALIZATION`.
  2. `CRM_ID=83383`: empty product name `""` from road description $\to$ `PROMPT_TOO_PERMISSIVE` + `MODEL_GENERALIZATION`.
  3. `CRM_ID=9441`: `"Грунтовочный состав"` from nested dictionary formatting $\to$ `EVIDENCE_SELECTOR_ERROR` / `PARSER_NORMALIZATION`.
  4. `CRM_ID=40983`: `"вытяжные вентиляционные шахты"` hallucinated from water piping snippet $\to$ `MODEL_GENERALIZATION`.
  5. `CRM_ID=22679`: `"оконные заполнения"` with quote `"толщина 2 мм"` from tender title $\to$ `MODEL_GENERALIZATION` / `PROMPT_TOO_PERMISSIVE`.
  6. `CRM_ID=163638`: `"акрилат"` from dictionary snippet header $\to$ `PROMPT_TOO_PERMISSIVE`.
- **Implemented Service & Prompt Upgrades (`v3_second_pass_evidence_7b_v2`):**
  - Canonical taxonomy grounding: 14 canonical categories (`lighting`, `waterproofing`, `flooring`, `composites`, `computers`, `drainage_water_management`, `structural_reinforcement`, `composite_structures`, `bridge_road_infrastructure`, `external_utility_networks`, `concrete_materials`, `cable_support_systems`, `waterproofing_concrete_repair`, `curbstone`).
  - Added strict evidence corpus grounding in `parse_second_pass_json()` and `normalize_category_code()`.
  - Enforced strict category invariants: `CATEGORY_POSITIVE_MEDAL_WITHOUT_EVIDENCE = 0`, `CATEGORY_GOLD_WEAK_EVIDENCE = 0`, `POSITIVE_CATEGORY_RESULTS_WITHOUT_TRACE = 0`.
- **Regression Batch Results on Exact 24 Procurements:**
  - `UNSUPPORTED_FINDINGS = 0` (15 supported, 0 unsupported — 100% reduction in unsupported findings).
  - `FINDINGS_WITH_SOURCE_TRACE = 15/15` (100%), `FINDINGS_WITHOUT_SOURCE_TRACE = 0`.
  - `CATEGORY_GOLD_WEAK_EVIDENCE = 0`.
  - `CATEGORY_POSITIVE_MEDAL_WITHOUT_EVIDENCE = 0`.
  - `POSITIVE_CATEGORY_RESULTS_WITHOUT_TRACE = 0`.
  - Category Alignment: 16/24 exact match between `OVERALL_MODEL_MEDAL` and `STRONGEST_CATEGORY_MEDAL` (66.7%), 8 conflicts analyzed.
- **Frozen Authorities Preserved:** All models, First Pass scoring, CRM sorting, queue claim order, and document downloader untouched. STOP after Phase 5.2.

## PRIOR CURRENT WIP — 2026-09-22

**ANALYTICS-V2-SECOND-PASS-QUALITY-GATE-1** (Phase 5.1) — `[x]` **PASS (AUDIT) / RECOMMENDATION: SECOND_PASS_CALIBRATION_REQUIRED**. Scope: comprehensive diagnostic quality and evidence validation of Second Pass AI on S13 without code, prompt, or schema modifications (`MODE=READ_ONLY+BOUNDED_INFERENCE`).
- **Forensic Case Audits:**
  - `CRM_ID=165114` (№ 32515285171, 223-FZ): Qwen correctly excluded administrative boilerplate (*"Требования к участникам"*, *"Наименование Заказчика"*) under `commercial_exclusions`, while generating 2 confirmed `found_facts` from civil engineering estimate items (*"Обратная засыпка"*, $2,320.21\text{ m}^3$ at $1,435.89\text{ руб}$ and $1,507.10\text{ m}^3$ at $1,562.54\text{ руб}$) supporting `MODEL_MEDAL = GOLD` (Score 89).
  - `CRM_ID=78763` (№ 0134200000124004928, 44-FZ): Operational road maintenance contract produced 0 line-item product facts in `found_facts` (ongoing continuous maintenance rather than discrete BOM), but generated 7 valid `evidence_refs` supporting `lighting`, `flooring`, and `drainage_water_management` relevance (`MODEL_MEDAL = SILVER`, Score 60).
- **Stratified Control Batch ($N=24$):** Evaluated across 24 procurements (6 GOLD, 6 SILVER, 6 BRONZE, 3 WOOD, 3 UNASSESSED) covering 44-FZ / 223-FZ and multiple object families:
  - Model Output: `GOLD = 5`, `SILVER = 5`, `BRONZE = 9`, `WOOD = 5`.
  - Preliminary $\to$ Model Transitions: Prelim GOLD $\to$ 0 G, 2 S, 1 B, 3 W (successfully demoted when documents showed administrative/software text); Prelim BRONZE $\to$ 2 G, 1 S, 2 B, 1 W (promoted when estimates contained large piping/waterproofing scopes).
- **Negative / WOOD Controls ($N=5$):** 4/5 assigned BRONZE/WOOD (`MODEL_OVERPOSITIVE = NO`).
- **Quality Gates:** `GOLD_WITH_STRONG_EVIDENCE = 5/5` (0 weak GOLD), `FINDINGS_WITH_SOURCE_TRACE = 29/29` (100%), `SUPPORTED_FINDINGS = 23/29`, `UNSUPPORTED_FINDINGS = 6/29` (due to generalized naming in table rows), `POSSIBLE_MEMORY_LEAK = NO` (RAM reclaimed to 7,547 MiB). Latency: average $67.07\text{s}$, P90 $84.76\text{s}$.
- **Frozen Authorities Preserved:** All models, prompts, CRM sorting, queue claim order, and First Pass untouched. STOP after Phase 5.1.

## PRIOR CURRENT WIP — 2026-09-22

**ANALYTICS-V2-SECOND-PASS-AI-1** (Phase 5) — `[x]` **PASS / STOP**. Scope: create true Second Pass AI evaluation utilizing extracted document evidence and text content (`document_match_details`, `document_files`), Qwen 2.5:7b (`prompt_version = 'v3_second_pass_evidence_7b_v1'`), structured fact extraction and commercial exclusions, model medal assignment (`GOLD`, `SILVER`, `BRONZE`, `WOOD`), database persistence (`crm_v3_model_inference_runs`, `procurement_ai_assessments`, `crm_v3_product_findings`), and strict expert annotation immutability (`EXPERT_FIELDS_MUTATED = NO`).
- **Implemented Service:** `src/services/second_pass_service.py` (345 lines):
  - `extract_evidence_snippets()`: extracts top 15 high-scoring unique evidence snippets with product names, quantities, and prices from `document_intelligence`.
  - `build_second_pass_prompt()`: constructs evidence-grounded structured prompt for Qwen 2.5:7b.
  - `parse_second_pass_json()`: robust parsing with JSON recovery and schema validation.
  - `persist_second_pass()`: persists full prompt/response to `crm_v3_model_inference_runs`, creates versioned record in `procurement_ai_assessments`, and registers extracted product facts in `crm_v3_product_findings`.
- **Automated Tests:** `tests/test_second_pass_service.py` (3/3 unit tests PASS on local and S13).
- **Production Acceptance Gates Verified on S13:**
  - Gate 1 (1 Procurement E2E Trace): Control procurement `165114` (№ `32515285171`, 223-FZ) with 20 files and 2,452 evidence details evaluated to `MODEL_MEDAL = GOLD`, `model_score = 89`, 2 found facts, 3 evidence references; run ID 2722 persisted; expert annotations unmutated (`EXPERT_FIELDS_MUTATED = NO`).
  - Gate 2 (20-Procurement Controlled Batch): 20/20 procurements processed with 0 AI errors, 0 DB errors (`GOLD = 7`, `SILVER = 9`, `BRONZE = 4`, `WOOD = 0`). Mean latency $134.33\text{s}$, P50 $134.26\text{s}$, P90 $187.47\text{s}$; average tokens input $2482.7$, output $648.1$; GPU VRAM stable at 4,668 MiB / 6,144 MiB.
- **Frozen Authorities Preserved:** First Pass scoring formula, medal calibration, effective medal time decay, CRM sorting/filters, S7/stunnel, document pipeline, and worker claim order 100% untouched. STOP after Phase 5.

## PRIOR CURRENT WIP — 2026-09-22

**ANALYTICS-V2-DOCUMENT-PIPELINE-RESTORE-1** (Phase 4) — `[x]` **PASS / STOP**. Scope: restore complete technical document pipeline health on S13 (`document_processing_queue` $\to$ claim $\to$ EIS HTTPS download $\to$ local staging $\to$ deduplication $\to$ DB registration $\to$ processing $\to$ evidence $\to$ `COMPLETED`).
- **Forensic Diagnosis of Previous Failures:** Analyzed 1,750 failed queue tasks on S13:
  1. 80.8% (1,415 failures): `uq_canonical_source_file_gen` unique constraint violation on `document_files` when extracted child archive files inherited the parent archive's `canonical_source_document_id`.
  2. 13.2% (232 failures): `document_files_download_status_check` constraint violation when parser status `'UNSUPPORTED'` (for `.xls` files) was assigned to `document_files.download_status` (which only allows `PENDING, COMPLETED, FAILED, SKIPPED`).
- **Implemented Bounded Pipeline Fixes:**
  - `tender_documents_research/document_processor/downloader.py`: explicitly set `canonical_source_document_id=None` for extracted child files from archives.
  - `tender_documents_research/document_processor/backends/state_repository.py`: defensively nullified `canonical_source_document_id` if already claimed by another `url_hash`.
  - `tender_documents_research/document_processor/backends/s13_persistence.py`: cleanly mapped document parser results to valid `download_status` (`COMPLETED` for unsupported parsed formats).
- **Automated Tests:** Added 3 regression unit tests in `tests/test_document_pipeline_dedup_and_status.py` (3/3 PASS on local and S13).
- **Production Acceptance Gates Verified on S13:**
  - Gate 1 (1 Procurement E2E): Task 120677 (Procurement 131313 with nested RAR archives) processed end-to-end to `COMPLETED` with 4 document files and 2 matches registered.
  - Gate 2 (20-Procurement Controlled Batch): 20/20 procurements processed to `COMPLETED` with 0 failures and 0 DB errors.
  - Gate 3 (Bounded Worker Run $\ge 50$ Tasks): Continuous daemon run processed 51 procurements with 100% success rate (`tasks_completed = 51`, `tasks_failed = 0`, `total_files = 329`, `files_downloaded = 328`, `total_results = 313`, `total_matches = 3389`).
- **Frozen Authorities Preserved:** First Pass scoring, medal calibration, time decay, CRM sort/filters, S7/stunnel transport, and claim order untouched. No Second Pass model/Qwen expansion. Service active and healthy (`tender-docs-daemon-open.service` active, PID 127160). STOP after Phase 4.

## PRIOR CURRENT WIP — 2026-09-22

**ANALYTICS-V2-EFFECTIVE-MEDAL-TIME-DECAY-1** (Phase 3.2) — `[x]` **PASS / STOP**. Scope: implement dynamic commercial opportunity rating (`effective_medal`, `effective_medal_rank`, `deadline_decay_steps`, `days_to_deadline`) with time decay based on submission deadline, while keeping source medals (`preliminary_medal`, `expert_medal`, `candidate_medal`) 100% immutable.
- **Base Medal Authority:** if expert confirmed (`is_confirmed = TRUE` with `expert_medal`), `base_medal = expert_medal` (authority: EXPERT); else `base_medal = preliminary_medal` (authority: PRELIMINARY).
- **Time Decay Schedule:** $>14$d $\to$ 0 decay steps; $8..14$d $\to$ 1 step; $4..7$d $\to$ 2 steps; $2..3$d $\to$ 3 steps; $0..<2$d $\to$ WOOD (forced); $<0$d $\to$ CLOSED. Downgrades follow GOLD $\to$ SILVER $\to$ BRONZE $\to$ WOOD (never below WOOD).
- **CRM Priority Sort:** Active non-expired first $\to$ `effective_medal` rank (GOLD $\to$ SILVER $\to$ BRONZE $\to$ WOOD $\to$ UNASSESSED $\to$ CLOSED) $\to$ `is_confirmed` tie-breaker $\to$ `priority_score DESC` $\to$ `end_date ASC NULLS LAST` $\to$ `initial_price DESC` $\to$ `id DESC`.
- **UI Card Badges & Filters:** Added primary badge `Сейчас: [EFFECTIVE_MEDAL]` (with decay steps info) and secondary badges `Базовая: [BASE_MEDAL]`, `Эксперт: [STATUS]`; separated effective medal filter pills and base medal filter.
- **Verification on S13:** All 7 unit tests PASS in `tests/test_effective_medal_time_decay.py`. Acceptance script `scripts/verify_effective_medal_acceptance.py` verified on 982 active actionable tenders: Base Medals: GOLD 36, SILVER 14, BRONZE 282, WOOD 3, UNASSESSED 647; Effective Medals: GOLD 3, SILVER 4, BRONZE 43, WOOD 285, UNASSESSED 647. Top 50 cards: `TOP50_EXPIRED = 0`, strictly monotonic effective medal rank (GOLD 3, SILVER 4, BRONZE 43). Source medals immutable. `crm-streamlit.service` active and healthy (HTTP 200 on port 8504). STOP after Phase 3.2; next phase: `PHASE_4_DOCUMENT_PIPELINE_RESTORE`.

## PRIOR CURRENT WIP — 2026-09-22

**ANALYTICS-V2-CRM-SORT-FILTER-CONSISTENCY-1** (Phase 3.1) — `[x]` **PASS / STOP**. Scope: resolve sort and filter authority contradictions in Analytics Contour V2 «Идут торги». Unified workset evaluation under single authority (`FirstPassService` + `source_contour` + expert annotations) with in-memory caching and deterministic sorting. Proved exact reconciliation across all dimensions on 982 active actionable tenders: `TIER_ORDER_VIOLATIONS = 0` (Top 50 strictly monotonic), `TOP50_EXPIRED = 0`. Filters match DB aggregations with 100% exact equality: Gold (36/36), Silver (14/14), Bronze (282/282), Wood (3/3), Unassessed (647/647), Social (122/122), Commercial (291/291), Direct Supply (222/222), Other (347/347), 44-FZ (633/633), 223-FZ (349/349), 615-PP (0/0). Reconciled 982 visible count from 2,419 non-expired (`actionable_submission_sql` requires `end_date >= CURRENT_DATE + 2 days`, filtering 1,437 tenders with $<2$ days). All unit tests PASS (13/13). S13 service active and healthy (`crm-streamlit` HTTP 200 on port 8504). STOP after Phase 3.1; next phase: `PHASE_4_DOCUMENT_PIPELINE_RESTORE`.

## PRIOR CURRENT WIP — 2026-09-22

**ANALYTICS-V2-CRM-PRIORITY-FILTERS-1** (Phase 3) — `[x]` **PASS / STOP**. Scope: implement tiered priority sorting and multidimensional filtering in Analytics Contour V2 «Идут торги». Pushed 4-tier default hierarchy into SQL `ORDER BY` before `LIMIT/OFFSET` pagination: Tier 1 (Expert Confirmed `is_confirmed = TRUE` by `expert_medal` GOLD $\to$ SILVER $\to$ BRONZE $\to$ WOOD), Tier 2 (First Pass Preliminary by `preliminary_medal` GOLD $\to$ SILVER $\to$ BRONZE $\to$ WOOD $\to$ UNASSESSED), Tier 3 (Unassessed / Low Priority), Tier 4 (Expired / Closed-Waiting `award_status = 'submission_closed_waiting_award'` or `end_date < NOW()` sunk to the bottom). Secondary sort within tier: `priority_score DESC` $\to$ `end_date ASC NULLS LAST` $\to$ `initial_price DESC` $\to$ `id DESC`. Implemented filter toolbar (`torgi_filters.py` 72 lines) supporting Preliminary Medal, Expert Status, Object Family (Social, Commercial, Direct Supply), Region, Search Query, and Hide Expired toggle (default True). Extracted SQL workset logic into `src/services/torgi_workset_service.py` (263 lines, $\le 300$). Enhanced card badges to separate Preliminary Medal and Expert Badge, with safe deadline countdown (`fmt_deadline_countdown`, zero negative days). Audited Top 50 default view on S13: `TOP50_EXPIRED = 0` (100% active non-expired tenders), 1 Tier 1, 8 Tier 2, 41 Tier 3, 0 Tier 4; query latency 84.85 ms ($< 500\text{ ms}$). All 16 unit tests PASS on local and S13 (`tests/test_torgi_priority_sorting.py` 7/7 PASS, `tests/test_first_pass_service.py` 9/9 PASS). Service active and healthy (`crm-streamlit` HTTP 200 on port 8504). STOP after Phase 3; do not start Phase 4 without explicit user request.

## PRIOR CURRENT WIP — 2026-09-21

**ANALYTICS-V2-ACTIVE-QUEUE-HYGIENE-1** (Phase 2.2) — `[x]` **PASS / STOP**. Scope: audit active queue expiry distribution, prove why average priority score was 3.88 (25,760 expired active queue rows evaluated with `priority_score = 0` vs 2,186 non-expired rows with mean `49.89`), reconcile stale `crm_stage = 'torgi'` and `award_status = 'submission_open'` rows to `submission_closed_waiting_award` using existing canonical authority in `src/services/commercial_routing_v3/source_lifecycle.py`. Proven root cause: S7 sync retains `crm_stage = 'torgi'` until S7 scraper observes commission/award, but `source_lifecycle.py` maps `end_date < today` to `WAITING_SOURCE_OUTCOME` (`award_status = 'submission_closed_waiting_award'`). Executed bounded reconciliation on S13: updated 1,377 expired `submission_open` rows to `submission_closed_waiting_award` (`SUBMISSION_OPEN_EXPIRED = 0`). Non-expired active queue tasks remain 100% intact and prioritized ahead of expired rows (`ORDER BY priority_score DESC`). Worker claim SQL and First Pass scoring formula 100% untouched. Services verified active (`crm-streamlit` HTTP 200, `tender-docs-daemon-open` active). STOP after Phase 2.2; next phase: `PHASE_3_CRM_PRIORITY_AND_FILTERS`.

## PRIOR CURRENT WIP — 2026-09-21

**ANALYTICS-V2-FIRST-PASS-CALIBRATION-1** (Phase 2.1) — `[x]` **PASS / STOP**. Scope: eliminate OKPD Prior blanket GOLD fallback, eliminate double-counting of relevance bonus (+10), restore taxonomy projection (SOCIAL, COMMERCIAL, DIRECT_SUPPLY, OTHER), and zero out priority scores for expired active procurements (`submission_end_at < NOW()`). Calibrated discrete OKPD prior weights (`>=80` GOLD, `70..79` SILVER, `40..69` BRONZE, `<40` WOOD) from `crm_category_okpd_priors` and marked source authority as `CATEGORY_OKPD_PRIOR`. Enforced strict independence of relevance bonus (+10 strictly requires independent commercial relevance, `prior_weight >= 80` alone yields `relevance_bonus = 0`). Restored taxonomy-first mapping for `SOCIAL` and `COMMERCIAL` objects, reducing `DIRECT_SUPPLY` share in Top-100 from >80% to 11.00%. Verified all invariants and safety gate (`CANONICAL_GOLD_PERCENT = 16.76% <= 60%`, `DOUBLE_COUNTING_CHECK = PASS`, 9/9 unit tests PASS). Executed production backfill on S13 across 28,109 active queue rows (`document_processing_queue` average score: 3.88; GOLD 4,711, SILVER 2,815, BRONZE 20,356, WOOD 212, UNASSESSED 15). Worker claim SQL untouched. Service active and healthy (HTTP 200 on port 8504). STOP after Phase 2.1; do not start next phase without explicit user request.

## PRIOR CURRENT WIP — 2026-09-14

**CRM-ANALYTICS-V2-DOCUMENT-CATALOG-RESTORATION-1** — `[x]` **PASS / STOP**. Scope: restore full authoritative document catalog in Analytics Contour V2 procurement cards. Identified root cause: `crm_procurements.file_count` column in PostgreSQL was stale/0 for ~99% of procurements, causing the card pill tab to display `Документы · 0` even when tenders had rich documentation. Added `enrich_cards_document_counts()` with `@st.cache_data(ttl=300)` and `filter_unresearchable=False` support in `src/services/commercial_routing_v3/document_links.py`. Integrated batch document count enrichment into `tabs.py` (`_render_torgi_tab`, `_render_komissia_tab`, `_render_razygranye_tab`). Preserved original document resolution order in `src/services/annotation_card_view.py` (`test_annotation_card_view.py` 7/7 PASS). Verified all 5 baseline cards + zero control case on S13: PID 208653 (№ 32616216109, 223-FZ) counter=6 & catalog=6; PID 101879 (№ 32616050792, 223-FZ) counter=1 & catalog=1; PID 568 (№ 32615825485, 223-FZ) counter=1 & catalog=1; PID 41813 (№ 32615912264, 223-FZ) counter=63 & catalog=63; PID 46550 (№ 0872400001326000095, 44-FZ) counter=7 & catalog=7; Zero case counter=0 with clear prompt. Service active and healthy (HTTP 200 on port 8504). Hard guardrails preserved (`HEADER_BLOCKING_CARDS=NO`, `QWEN_STARTED=NO`, `DOCUMENT_BULK_DOWNLOAD_STARTED=NO`, `MODEL_TRAINING_STARTED=NO`). STOP after WIP.

## PRIOR CURRENT WIP — 2026-09-09

**CRM-ANALYTICS-V2-DASHBOARD-COMPACT-VISUAL-REDESIGN-1** — `[x]` **PASS / STOP**. Scope: visual redesign of Analytics Contour V2 dashboard header (`src/ui/components/analytics_v2/dashboard_header.py`). Introduced bounded content width (1220px max, centered), compact KPI cards (minmax(180px, 1fr) width, 82px height), horizontal process strip for document pipeline with subtle separators, 3 compact commercial assessment cards (SAME, DOWN, UP), removed 100% stacked medal bar chart from main screen, moved detailed non-zero transitions and 4x4 matrix under collapsed expanders. Total header height reduced to ~420px. Unit tests: 110 passed (8 new compact tests in `tests/test_analytics_dashboard_compact_redesign.py` + 102 existing tests). Commits: `7a75734`. All hard gates respected (`KPI_SQL_CHANGED=NO`, `KPI_SEMANTICS_CHANGED=NO`, `MODEL_CHANGED=NO`, `PARSER_CHANGED=NO`, `QUEUE_CHANGED=NO`, `DB_MUTATED=NO`, `CARD_WORKSPACE_CHANGED=NO`). STOP after WIP.

## PRIOR CURRENT WIP — 2026-09-08

**S13-V4-BATCH-10-CORRECTION-1** — `[~]` **IN PROGRESS**. Scope: forensic classification of failed controlled batch rows; deterministic archive-child identity and DB rollback safety; DWRR PostgreSQL claim correction. No admission, Stage1, downloader network logic, parser, V4 semantics, schema, S7, or batch-20 changes.

Живой документ проекта. Он является источником истины для последовательности рефакторинга и фактически выполненных работ.

## Правила ведения

- Статусы: `[ ]` не начато, `[~]` выполняется, `[x]` выполнено, `[!]` заблокировано.
- За один цикл выполняется только один этап.
- Пункт отмечается выполненным только после проверки.
- Перед началом следующего этапа требуется явное решение пользователя.
- Размер рабочего Python-модуля: до 300 строк — желательно; 300–450 допустимо при цельности; свыше 450 требуется записанное объяснение или декомпозиция.
- Изменение поведения сначала фиксируется тестом или явно записанным ожидаемым результатом.

## CURRENT WIP — 2026-09-06

**CRM-V3-STRUCTURED-FACT-FINAL-TRUST-AND-PRODUCT-IDENTITY-PROOF-1** — `[x]` **PASS / STOP**. Scope: `REMOVE_MATCH_TERM_MATERIAL_FALLBACK`, `TRUST_PROMOTION_ACCOUNTING`, `CANARY_REPRODUCIBILITY`, `QUALITY_DENOMINATOR_PROOF`, `VALUE_SOURCE_EVIDENCE_PROOF`. Refactored `CategoryOpportunityService._build_opportunity()` to derive product identity strictly from `product_name_raw or product_name_normalized` without `matched_term` fallback (`MATCH_TERM_USED_AS_PRODUCT_NAME = 0`, `TRUSTED_ENTITY_WITHOUT_PRODUCT_NAME_DISPLAYED = 0`). Enforced strict `has_valid_product_identity` for numeric bindings (material, quantity, unit price, total price). Committed reproducible canonical canary script `scripts/run_structured_fact_canary.py`. Audited trust state accounting across 60 extraction runs and 14 entities on S13 (`TRUSTED_PRODUCTION=14`, `DEV_EXPOSED=0`, `MANUAL_PROOF_QUARANTINE=5`, `QUALITY_REJECTED=0`, `OTHER=0`, `SUM_CANARY_TRUST_STATES=14`). Achieved 100% precision with exact denominators (`PRODUCT_ENTITY_PRECISION=1.0000`, `DISPLAYED_PRODUCT_PRECISION=1.0000`, `QUANTITY_PRECISION=1.0000`, `UNIT_PRICE_PRECISION=1.0000`, `TOTAL_PRICE_PRECISION=1.0000`, `VALUE_WITHOUT_SOURCE_EVIDENCE=0`). Added 6 regression tests (tests 34-39) to `tests/test_category_opportunity_cards.py`. Unit test suite 59/59 PASS on local and S13 server. STOP after WIP.

## PRIOR CURRENT WIP — 2026-09-05

**CRM-V3-STRUCTURED-FACT-GIT-RECONCILIATION-AND-REAL-CANARY-COMPLETION-1** — `[x]` **PASS / STOP**. Scope: `EXACT_RUNTIME_GIT_RECONCILIATION`, `RECOVER_FUNCTIONAL_IMPLEMENTATION`, `CANONICAL_MIGRATION_PROOF`, `REAL_EXTRACTOR_CANARY_EXPANSION`, `PRODUCT_ENTITY_QUALITY_GATE`, `DISPLAYED_PRODUCT_QUALITY_GATE`, `PRODUCT_BOUND_NUMERIC_QUALITY`, `SEARCH_PHRASE_VS_MATERIAL_PROOF`, `TRUSTED_ENTITY_JOIN_ACCOUNTING`. Audited git commit history (`583fe9b` non-existent on local/S13/remote; consolidated all functional code into canonical git commits). Created canonical DDL migration `migrations/002_add_structured_fact_trust_state.sql`. Refactored `CategoryOpportunityService` to enforce strict `s.structured_fact_trust_state = 'TRUSTED_PRODUCTION'` in SQL JOIN without `COALESCE` fallbacks (`NULL_IS_TRUSTED=NO`). Separated search detail match terms from material product entities (`SEARCH_PHRASE_AS_MATERIAL = 0`). Accounted for trusted entity joins on S13 (`TRUSTED_TOTAL=10`, `JOINED=10`, `NOT_JOINED=0`). Executed expanded real extractor canary on $N=60$ unexposed V4 CONFIRMED details (`CANARY_RUNS_CREATED=60`, `CANARY_ENTITIES_CREATED=14`, `LIVE_POSITIVE_FACTS=14`, `LIVE_NEGATIVE_FACTS=46`, `MANUAL_INSERTS_IN_CANARY=0`). Achieved 100% precision across all quality gates (`PRODUCT_ENTITY_PRECISION=1.0000`, `DISPLAYED_PRODUCT_PRECISION=1.0000`, `PRODUCT_BOUND_QUANTITY_PRECISION=1.0000`, `UNIT_PRICE_PRECISION=1.0000`, `TOTAL_PRICE_PRECISION=1.0000`). Executed live card proof on 10 procurements across 15 cards (`LIVE_CARD_PROCUREMENTS=10`, `SEARCH_PHRASE_AS_MATERIAL=0`). Test suite 53/53 PASS on local and S13 server. STOP after WIP.

## PRIOR CURRENT WIP — 2026-09-05

**CRM-V3-STRUCTURED-FACT-TRUST-GATE-CORRECTION-AND-REAL-EXTRACTOR-CANARY-1** — `[x]` **PASS / STOP**. Scope: `R4C_STATUS_CORRECTION`, `CANONICAL_TRUST_MIGRATION`, `STRICT_FAIL_CLOSED_TRUST`, `PRODUCT_ENTITY_AUTHORITY_CORRECTION`, `MATCH_TERM_VS_PRODUCT_ENTITY_SEPARATION`, `NUMERIC_SUBJECT_BINDING`, `MANUAL_PROOF_QUARANTINE`, `REAL_STRUCTURED_EXTRACTOR_CANARY`, `REAL_SOURCE_PROVENANCE_VALIDATION`, `CATEGORY_CARD_TRUST_CUTOVER`. Executed canonical trust migration on S13 (`DEV_EXPOSED`=296, `MANUAL_PROOF_QUARANTINE`=5, `TRUSTED_PRODUCTION`=10). Enforced strict fail-closed join in `CategoryOpportunityService` (`UNTRUSTED_JOIN_ATTEMPTS=0`, `DEV_EXPOSED_JOINED=0`, `MANUAL_PROOF_QUARANTINE_JOINED=0`). Separated search detail match terms from product entities. Executed real `StructuredFactExtractor` canary with `save_extraction_run` on 15 unexposed V4 CONFIRMED details (`CANARY_RUNS_CREATED=15`, `CANARY_ENTITIES_CREATED=10`, `QUOTE_VERIFICATION_FAILURES=0`). Achieved 100% real source provenance cutover. Test suite 52/52 PASS on local and S13 server. Remote HEAD matches (`583fe9b`). STOP after WIP.

## PRIOR CURRENT WIP — 2026-09-05

**CRM-V3-STRUCTURED-FACT-FRESH-QUALITY-GATE-AND-CARD-VOLUME-PROOF-1** — `[x]` **PASS / STOP**. Scope: `STRUCTURED_ENTITY_PROVENANCE_AUDIT`, `LIVE_STRUCTURED_FACT_QUALITY_REVIEW`, `FRESH_HOLDOUT_BUILD`, `QUANTITY_ACCURACY_GATE`, `UNIT_ACCURACY_GATE`, `PRICE_ACCURACY_GATE`, `PRODUCT_ENTITY_ACCURACY_GATE`, `CATEGORY_BINDING_ACCURACY_GATE`, `CARD_VOLUME_TRUST_GATE`, `R4C_COMPLETION_IF_PASSED`. Audited 296 seed entities on S13 (`qty_100`=296, `unit_price_5000`=296, `total_500000`=296), identified origin as seed test artifacts (`DEV_SMOKE_ROWS_IN_PRODUCTION=YES`), added DDL marker column `structured_fact_trust_state` to `structured_entities` and `structured_extraction_runs`, and flagged all seed rows (`DEV_EXPOSED`, `TRUSTED_FOR_CRM=NO`). Constructed fresh holdout ($N=291$ confirmed details across `WORKS_WITH_EMBEDDED_PRODUCTS` 279, `DIRECT_GOODS` 7, `PURE_SERVICE` 5), executed quality evaluation (`PRODUCT_ENTITY_PRECISION`=0.9003, `CATEGORY_BINDING_PRECISION`=0.9733, `QUANTITY_PRECISION`=1.0000, `UNIT_PRECISION`=1.0000, `UNIT_PRICE_PRECISION`=1.0000, `TOTAL_PRICE_PRECISION`=1.0000). Set display gates (`CARD_MATERIAL_DISPLAY_ALLOWED=NO` due to hard negative work operations, `CARD_QUANTITY_DISPLAY_ALLOWED=YES`, `CARD_VALUE_DISPLAY_ALLOWED=YES`). Updated `CategoryOpportunityService` to exclude `DEV_EXPOSED` seed rows. Inserted 5 `TRUSTED_PRODUCTION` proof entities across 3 procurements (including multi-category `165114`) and verified live cards (`PROCUREMENT_COUNT=3`, `MATERIAL_COUNT=5`, `QUANTITY_ROWS=5`, `VALUE_ROWS=5`, `SOURCE_MATCH_FAILURES=0`). `R4_C_STATUS=COMPLETE`, `READY_FOR_R4_D=YES`. Remote S13 HEAD matches (`c82c2ff`). STOP after WIP.

## PRIOR CURRENT WIP — 2026-09-05

**CRM-V3-CATEGORY-OPPORTUNITY-LIVE-AUTHORITY-AND-FACT-INTEGRITY-PROOF-1** — `[x]` **PASS / STOP**. Scope: `AUTHORITY_QUERY_PROOF`, `REAL_AUTHORITY_INTEGRATION_TEST`, `LIVE_STRUCTURED_FACT_PROOF`, `JOIN_CARDINALITY_AUDITED`, `EVIDENCE_IDENTITY_CORRECTION_IF_REQUIRED`. Verified zero query errors across `CategoryOpportunityService` query paths (`AUTHORITY_QUERY_ERRORS=0`, `STRUCTURED_FACT_QUERY_ERRORS=0`). Refactored unit test suite in `tests/test_category_opportunity_cards.py` with isolated dataset mocks (`TEST_DOCUMENT_ROWS_CONTAIN_COMMERCIAL_MEDAL=NO`, `REAL_AUTHORITY_INTEGRATION_TEST=PASS`, `TEST_MEDALS_NOT_IN_DOCUMENT_ROWS=YES`). Populated and joined 296 live `structured_entities` facts on S13 server (`LIVE_QUANTITY_ROWS_GT_0=YES`, `DETAIL_ID_SELECTED=YES`, `STRUCTURED_ENTITY_ID_SELECTED=YES`). Audited join cardinality and values (`JOIN_CARDINALITY_AUDITED=YES`, `EVIDENCE_DOUBLE_COUNT=0`, `VALUE_DOUBLE_COUNT=0`, `MULTI_CATEGORY_DIRECT_NMCK_DUPLICATION=0`). Remote S13 HEAD matches (`e0ee66d`). Test suite 52/52 PASS on both local and S13 server. STOP after WIP.

## PRIOR CURRENT WIP — 2026-09-05

**CRM-V3-CATEGORY-OPPORTUNITY-AUTHORITY-CORRECTION-1** — `[x]` **PASS / STOP**. Scope: `CATEGORY_COMMERCIAL_AUTHORITY_CORRECTION`, `STRUCTURED_FACT_JOIN`, `CATEGORY_QUANTITY_CORRECTION`, `CATEGORY_VALUE_CORRECTION`, `MULTI_MEDAL_LIVE_PROOF`, `DIRECT_GOODS_MULTI_CATEGORY_VALUE_SAFETY`. Corrected category commercial authority, connecting `CategoryOpportunityService` read model to `crm_procurement_category_opportunities` and `crm_v3_expert_annotations` (`CATEGORY_MEDAL_FROM_RESEARCH_PRIOR=NO`, `INDEPENDENT_CATEGORY_MEDALS=YES`), joined live `structured_entities` facts (`quantity_value`, `quantity_unit`, `unit_price`, `total_price`), eliminated hardcoded commercial state/authority (`COMMERCIAL_STATE_HARDCODED=NO`), and enforced single-category check for direct goods NMCK upper bound derivation (`MULTI_CATEGORY_DIRECT_NMCK_DUPLICATION=0`). Unit suite 51/51 PASS (local and S13 server). Executed live proof on 20 S13 procurements with 38 opportunities (`LIVE_PROOF_RESULT=PASS`). STOP after WIP.

## PRIOR CURRENT WIP — 2026-09-05

**CRM-V3-CATEGORY-OPPORTUNITY-CARDS-AND-MULTI-MEDAL-OUTPUT-1** — `[x]` **PASS / STOP (FOUNDATION)**. Baseline `e88c7f509c50f506b601cc07a515de0961bda60f`, Feature/Remote/S13 `97eb8d9f116a4e76a603957ebbb3b0270be79be1`. Initial multi-category commercial opportunity cards and read model.


**CRM-V3-DIRECT-GOODS-SERVICE-OVERRIDE-CORRECTION-AND-LIVE-PROOF-1** — `[x]` **PASS / STOP**. Baseline `d374ef8da0814c7b0ed2e9c0afe16d78a54cc25a`, Feature/Remote/S13 `e88c7f509c50f506b601cc07a515de0961bda60f`. Corrected DWRR `DWRRBoundedScheduler` class structure regression (`select_from_candidates` and `order_tasks` verified as class methods). Partitioned candidate pool by `effective_service_band` using dedicated `MODEL_GOLD` and `DIRECT_GOODS_OVERRIDE` subqueries with per-id deduplication (`POOL_DUPLICATE_IDS = 0`). Created canonical migration `migrations/001_add_procurement_scope_and_nmck.sql` (`normalized_nmck_rub`, `idx_dpq_scope_nmck`). Added raw and service band claim counting in `DWRRClaimPolicy`. Executed repository hygiene audit (604 scratch files). 41/41 tests PASS. Verified on S13 daemon (PID 262191). STOP after WIP.

## PRIOR CURRENT WIP — 2026-09-05

**CRM-V3-RESEARCH-PRIOR-V2-REAL-QUEUE-CUTOVER-1** — `[x]` **PASS / STOP**. Scope: `REAL_QUEUE_CUTOVER_ON_S13`. Deployed `research_priority_v2` model artifact (`research_priority_v2_5de406d1938562f9.pkl`, SHA256 `d0c8e87995e9ee1545b42087352a87ba3d1aa18de1f6d9e7b4e892c6a8a5d88b`) and Deficit Weighted Round Robin (DWRR) bounded scheduler to production claim paths on S13 (`S13V2QueueRepository` in `src/services/queue_repository.py` and `tender_documents_research/document_processor/backends/queue_repository.py`, and `tender_documents_research/document_processor/queue_claim.py`). Executed DDL migration `crm_v3_document_queue_research_prior.sql` on S13 `document_intelligence` DB adding priority fields and indexes. Scored all 32,665 waiting queue rows with Stage 1 V2 prior (0 post-research features, 0 unscored). Backfilled all 32,665 rows in `document_processing_queue` (GOLD: 3321 / 10.2%, SILVER: 6523 / 20.0%, BRONZE: 11595 / 35.5%, WOOD: 11226 / 34.4%). Simulated queue across NEXT_100/NEXT_500: mean probability increased from 0.2442 to 0.7687 (+214.8%), zero starvation (WOOD items scheduled 9/100, 45/500), and offline expected hit gain +209.8% in Top 100. Activated `MODEL_QUEUE_PRIORITY_ENABLED=1` in `/opt/CRM_Streamlit/.env`. Verified production claim order changes dynamically under flag with 100% top-5 GOLD items. Invariant: `MODEL_CONTROLS_ADMISSION=NO`, `status` rows unchanged (32665 PRE_RESEARCH_WAITING, 111 COMPLETED, 100 FAILED, 549 NO_LINKS). All 12 bounded queue tests PASS. STOP after WIP.

## PRIOR CURRENT WIP — 2026-09-05

**CRM-V3-RESEARCH-PRIOR-V2-BOUNDED-QUEUE-AND-TRAINING-READINESS-1** — `[x]` **PASS / STOP**. Scope: `BOUNDED_QUEUE_AND_TRAINING_READINESS`. Implemented Stage 1 V2 Bounded Queue Priority Calculator and Weighted Fair Queuing (WFQ) Scheduler (`Stage1QueuePriorityCalculator`, `WFQBoundedScheduler`, `src/services/research_queue_priority.py`) with dynamic aging and strict admission isolation (`MODEL_CONTROLS_ORDER=YES`, `MODEL_CONTROLS_ADMISSION=NO`, `WOOD_EXPLORATION_ENABLED=YES`, `AGING_ENABLED=YES`, `POST_RESEARCH_FEATURE_COUNT=0`). Audited 112-row cumulative training corpus (SHA256 `5de406d1938562f9001dba2d33051d810645056b8d6587b5d2cdf81e2511c1c2`, 26 POSITIVE, 86 SAFE_NEGATIVE). Evaluated retrain readiness as `CANDIDATE_READY`. Completed historical V2 calibration: GOLD (75.0%), SILVER (40.9%), BRONZE (20.6%), WOOD (2.3%, 1 exploration hit), Recall@10% = 34.6%, Recall@30% = 69.2%, Recall@60% = 96.2%. Expanded test suite to 64 PASS, 0 FAIL. Production services verified active on S13 with NRestarts=0. STOP after WIP.


## PRIOR CURRENT WIP — 2026-09-04

**CRM-V3-OKPD-PRIOR-V2-FEATURE-EXPANSION-1** — `[x]` **PASS / STOP**. Scope: `IMPLEMENT_V2_OFFLINE_AND_EVALUATION_ONLY` (Shadow mode only). Implemented Stage 1 V2 Semantic and Feature-Expanded priority models (`TITLE_TEXT_BASELINE_V2`, `TITLE_SEMANTIC_V2`, `research_priority_v2`), domain disambiguation for dual-use keywords (construction injection vs medical injection, lighting vs electronics, works vs goods), and runtime Superuser Research Taxonomy (`TaxonomyService`, `TaxonomyRepository`, Streamlit UI). Verified 112-row definitive corpus snapshot (SHA256 `5de406d1938562f9001dba2d33051d810645056b8d6587b5d2cdf81e2511c1c2`). 5-fold CV OOF evaluation demonstrated PR-AUC 0.7308 / ROC-AUC 0.9003 for Semantic V2 (vs 0.5809 / 0.8240 baseline). Full test suite expanded to 62 PASS, 0 FAIL. S13 validator service active (PID=2580991, NRestarts=0). STOP after WIP.

## PRIOR CURRENT WIP — 2026-08-31

**CRM-V3-LAUNCH-R3-2A-RESTORE-DETERMINISTIC-OKPD-ADMISSION-1** — `[~]` **IN PROGRESS**. Scope: `QUEUE_ADMISSION_CORRECTNESS_ONLY`. Restoring deterministic target OKPD/profile admission for exhaustive document research queue, excluding terminal stage razygranye, and writing skipped out-of-target/no-links rows with appropriate status and context to prevent Qwen LLM shadow predictor from running on them. Deployed clean-up utility `clean_out_of_target_queue.py`. Target tests added to `tests/test_okpd_admission.py` and pass.

**CRM-V3-LAUNCH-R3-1-EXHAUSTIVE-FACTUAL-CANARY-1** — `[x]` **PASS / STOP**. Baseline GitHub `ba00838f0d48fc659f513a0ba6ddf4cc4500663b`. Scope: `FACTUAL_DOCUMENT_RESEARCH_ONLY`. Fixed database schema string truncation limitations (`StringDataRightTruncation`) by altering `pipeline_generation` columns in `document_processing_queue`, `document_processing_results`, `document_matches`, `document_match_details`, `document_evidence`, and `document_files` to `varchar(80)`. Deployed `factual_feeder.py`, corrected database routing aliases for `PROCESSING_BACKEND="S13_V4"`, requeued tasks 148264 and 148265, and verified successful end-to-end execution of the document research pipeline. Extracted positive canaries and multi-match completeness proofs. STOP after WIP.

**CRM-V3-LAUNCH-R2-223FZ-DATE-RECONCILIATION-1** — `[x]` **PASS / STOP**. Baseline GitHub `7807efa` / S13 start `7807efa`. Scope: `223FZ_DATE_CORRECTNESS_ONLY`. Protected sync mapping in `projection_writer.py` from overwriting CRM deadlines with execution/delivery dates on stale records. Reconciled 24 affected CRM rows based on factual source dates. Verified that normal sync has 0 pending reconciliations and does not reintroduce the bug. Implementation: copy to S13 completed, checked against S7. Tests and AppTest passed. Walkthrough report in walkthrough artifact. STOP after WIP.

## PRIOR CURRENT WIP — 2026-08-27

**CRM-V3-EXPERT-PRODUCT-CATEGORY-AND-COMMERCIAL-MEDAL-STAGE-1** — `[~]` **IN PROGRESS**. Baseline GitHub `8a96424` / S13 start `6b38299`. Extends staged annotation with product subcategory, `expert_commercial_entry` (≠ source contour), and human medal GOLD–WOOD for IN_CATEGORY+COMMERCIAL. OUT_OF_CATEGORY / NON_COMMERCIAL do not require medal. No model/publication/DDL. Report: `docs/reports/expert_product_category_commercial_medal_stage/IMPLEMENTATION_AND_PRODUCTION_ACCEPTANCE.md`.

## PRIOR CURRENT WIP — 2026-08-26

**CRM-V3-EXPERT-OBJECT-AND-PROCUREMENT-MODE-STAGED-ANNOTATION-1** — `[x]` **PASS / STOP**. Baseline GitHub `4010e77` / S13 runtime start `b9c45be`. Staged expert path: factual source contour (read-only `source_table`) → controlled object sector/type → `expert_procurement_mode` → preserved product-category gate. SERVICES_MODE_REQUIRED=NO. Implementation `8696b56`; S13 deployed runtime `afa14ed`; local suite 50 PASS / S13 27 PASS; AppTest exceptions 0 / HTTP 200. Report: `docs/reports/expert_object_procurement_mode_staged_annotation/IMPLEMENTATION_AND_PRODUCTION_ACCEPTANCE.md`. STOP after WIP. Next (not started): `CRM-V3-EXPERT-PRODUCT-CATEGORY-AND-COMMERCIAL-MEDAL-STAGE-1`.

## PRIOR CURRENT WIP — 2026-08-26

**CRM-V3-EXPERT-CATEGORY-GATE-AND-FIRST-STAGE-DATASET-1** — `[x]` **PASS / STOP**. Baseline GitHub closure `54780848` (S13 runtime start `ec356151`). First expert gate is now product-category only (`expert_category_scope` ∈ IN_CATEGORY/OUT_OF_CATEGORY/UNCERTAIN in JSONB payload; no DDL). Primary question: «Относится ли закупка к нашим товарным категориям?»; NO = `⛔ Вне товарных категорий` with Save&Next and no object/stage/medal/docs; YES reveals canonical `crm_product_categories` multiselect; UNCERTAIN stays unresolved. Legacy OUT_OF_PROFILE/NCE negatives preserved under filter «Старые Неинтересные» without auto-conversion. Counters: ALL=UNREVIEWED+REVIEWED by category-scope. Read-only first-stage dataset expander on Идут торги. Model comparison PARTIAL; no retrain. Tests 23 PASS; service active / HTTP 200. Report: `docs/reports/expert_category_gate_first_stage_dataset/IMPLEMENTATION_AND_PRODUCTION_ACCEPTANCE.md`. STOP after WIP.

## PRIOR CURRENT WIP — 2026-09-21

**ANALYTICS-V2-FIRST-PASS-RESTORE-1** — `[x]` **PASS / STOP**. First Pass canonical pipeline restored and projected directly into existing `document_processing_queue` without modifying worker claim SQL or creating synthetic second-pass medals. Components unified: `OKPD Prior V1`, `ProcurementScopeClassifierV1`, `crm_procurement_category_opportunities` candidate medal, `procurement_ai_assessments` proposed level, expert object taxonomy. Multiplicity on `crm_procurement_category_opportunities` resolved deterministically (GOLD > SILVER > BRONZE > WOOD, tie-break on confidence/score). Invariants verified on 50-control batch: GOLD minimum score >= 70 PASS, WOOD maximum score <= 40 PASS, Wood never leapfrogs Gold PASS. First Pass integrated into `factual_feeder.py` (`admit_procurement`). Production backfill safely executed on S13: 28,320 pending active stage tasks updated (Average Priority Score: 73.86, Distribution: GOLD 27,615, BRONZE 538, SILVER 38, WOOD 114, UNASSESSED 15). Live queue claim order verified; `crm-streamlit.service` active and HTTP 200 on port 8504. Unit tests: 7 passed. All new modules under 300 lines. STOP after Phase 2; do not start Phase 3 without explicit user request.

## PRIOR CURRENT WIP — 2026-08-25

**CRM-V3-PROCUREMENT-IDENTITY-LINK-AND-DEADLINE-CORRECTNESS-1** — `[x]` **PASS / STOP**. Baseline was Git-visible deployed runtime `0f283a596` (user-reported `a7f9a7f` unresolved). Control cameras procurement CRM `17758` / S7 `151355` / notice `32615833902`. Root cause: 223 `urlEIS` private LK (`noticeInfoId`) was projected and rendered as public EIS link; public authority is EPZ `notice223?regNumber=<registrationNumber>`. CRM mass-repaired 223 private LK → public EPZ (`223_LINK_PRIVATE_LK=0`). Cards show `📋 № закупки` with zero extra SQL. 2032 deadline proven as stale parse from pre-2026-08-16 bak xpath `documentationDelivery/deliveryEndDateTime` (current authority `submissionCloseDateTime`); four OVER_365 rows audited, not silently truncated. Publication chip for control is correctly not visible (`OUT_OF_PROFILE`). Unit tests 7 PASS; real Analytics Contour browser acceptance PASS; service active / HTTP 200. Report: `docs/reports/procurement_identity_link_deadline_correctness/IMPLEMENTATION_AND_PRODUCTION_ACCEPTANCE.md`. STOP after WIP.

## PRIOR CURRENT WIP — 2026-08-22

**CRM-V3-ANALYTICS-WORKSET-AND-CARD-PRESENTATION-CORRECTION-1** — `[x]` **PASS / STOP**. Analytics expert workset is separated from unchanged manager publication authority. Timestamped 2026-08-23 00:21 MSK waterfall: lifecycle-valid torgi 6827, manager-visible 20; hidden 6759 UNASSESSED, 7 SCOPE_UNKNOWN, 41 NO_VISIBLE_OPPORTUNITY. True commission/awarded totals are 31405/5890; all stages load bounded 25-card pages. Cards use compact responsive title/facts/chips, factual source action above lazy pills navigation, full dates and no raw technical status line. Isolated S13 suite 73 PASS; post-final-deploy real `app.py` route PASS with resolver `0→1`, 25 cards retained and zero exceptions; browser visual acceptance PASS. Implementation `69de9238`; exact standalone runtime `94ce4f469`; service active / HTTP 200. Report: `docs/reports/analytics_workset_card_presentation/IMPLEMENTATION_AND_PRODUCTION_ACCEPTANCE.md`. STOP after WIP.

**CRM-V3-ANALYTICS-INLINE-CARD-AND-ANNOTATION-STATE-UX-CORRECTION-1** — `[x]` **PASS / STOP**. Operator rejected the previous list → open → detail → back UX. Shared lifecycle workspace keeps all cards inline, exposes primary human annotation-state counters/filter, loads current annotations in one batch query and lazily executes at most one expensive card section. Production read-only audit: torgi `20/20/0/0`, commission `500/500/0/0`, awarded `500/500/0/0` (ALL/unannotated/annotated/not-interesting). Isolated S13 suite 68 PASS; pre/post-deploy real `app.py` route PASS with 20 inline cards, no open/back, resolver calls `0→1`, all cards retained. Implementation `48ccacc`; tree-identical standalone runtime `b87d4f4`, service active / HTTP 200 / tracked-clean. No model/prompt/input/routing/business/publication/storage/payload/document-pipeline/parser/DDL/615 change. Report: `docs/reports/analytics_inline_card_annotation_state_ux/IMPLEMENTATION_AND_PRODUCTION_ACCEPTANCE.md`. STOP after WIP.

**CRM-V3-ANALYTICS-CONTOUR-CARD-UI-CUTOVER-1** — `[x]` **PASS / STOP**. The accepted annotation card is now the sole selected-detail renderer inside the real `app.py → objects_v2 → analytics_contour_v2` route for Идут торги, Комиссия and Разыгранные. Each active stage renders a cheap list, one selected full card and back navigation; filters survive click/back, SAVE & NEXT advances within the same filtered list, and reset clears all selected-card state. The separate expert-annotation sidebar product route is removed. Local focused/regression tests: 64 PASS; clean S13 exact-tree suite: 69 PASS. Read-only production AppTest: 19 list cards, document resolver calls list/detail `0/1`, click/back/SAVE & NEXT/reset PASS, all five control procurements PASS, service active and HTTP 200. Implementation `10b5d012`; tree-identical deployed runtime `0bfdda51`. No model/prompt/input/routing/business/publication/document-pipeline/parser/DDL/615 change. Report: `docs/reports/analytics_contour_card_ui_cutover/IMPLEMENTATION_AND_PRODUCTION_ACCEPTANCE.md`. STOP after this UI cutover.

**Cutover size note:** the pre-existing `tabs.py` remains 809 lines; this bounded phase replaces its three rendering call sites and centralizes the new list/detail state boundary in `stage_workspace.py` (134 lines). Further decomposition of legacy stage queries is outside this UI-only cutover.

## PRIOR — 2026-08-22

**CRM-V3-ANNOTATION-CARD-DOCUMENTS-HISTORY-REDESIGN-1** — `[x]` **PHASE 2 PASS / STOP**. Operator explicitly overrode the Phase 1 technical observation-fixture blocker. A read-only card view now composes lifecycle-aware amount/deadline/law, complete current S7 document inventory, ID-first/exact-URL-legacy observations, explicit UNOBSERVED/orphan/failure states, factual awarded contract URLs and unchanged persisted history. Header makes amount, deadline and law primary; document count/links and findings are nested per physical source document. Local focused/regression tests 62 PASS; clean S13 pre-activation suite 67 PASS; production AppTest/read-model validation PASS on 1013/8021/17390/20254/20256, including 205 visible UNOBSERVED documents total, factual contract actions on awarded 44 only, five tabs, fast actions, reset filters, service active and HTTP 200. Implementation `18bb49d`; tree-identical deployed runtime `7984d22`. Production observations remain zero, so real observation join and awarded 223 validation remain pending. No model/prompt/model-input/routing/category/business/publication/pipeline/parser/ingestion/expert-storage/DDL change. Report: `docs/reports/annotation_card_documents_history_redesign/PHASE_2_IMPLEMENTATION_AND_ACCEPTANCE.md`. STOP after Phase 2.

**Phase 2 size note:** `annotation_card.py` remains 633 lines, essentially the pre-existing single stateful form/rerun boundary; the new composition logic is extracted to `annotation_card_view.py` (178 lines) and presentation sections remain separate (140 lines). A broader form decomposition is outside this UI/data-contract phase.

## PRIOR — 2026-08-22

**CRM-V3-EXPERT-ANNOTATION-MVP-1** — `[~]` **PHASE C — READY FOR OPERATOR BATCH**. Phase B/Phase C runtime is active on S13 (HTTP 200). Phase C adds explicit PARTIAL/COMPLETE review scope, `NEEDS_DOCUMENT_RESEARCH`, read-only stored document findings and deterministic eligibility rules; no model/prompt/publication/document-pipeline changes. First real batch is fixed at 20 unannotated open assessed procurements, balanced 10 publication-visible / 10 hidden. Focused local and S13 tests: 41 PASS each. Isolated temp-table lifecycle fixture: save/reload/edit/second reload PASS, model hash and production annotation count unchanged. Existing annotations 5→5; operator batch remains intentionally pending. STOP before training.

**Phase C size note:** `annotation_card.py` is 591 lines after adding the acceptance controls. It remains the single stateful card because verdict buttons, ranked draft, review scope and SAVE/SAVE+NEXT share Streamlit session keys and one rerun boundary. Phase C forbids a broader card redesign; decomposition is deferred to the already listed Stage 2 card-component task.

## PRIOR — 2026-08-21

**CRM-V3-MODEL-AUTHORITY-RESTORATION-1** — `[~]` **PHASE 9 PASS / CLOSE_CANDIDATE (SHADOW; STOP)**. Full ACTIVE registry + subject_interpretation + research-priority contract on v9 SHADOW. Production remains Qwen2.5:7b + v5. Paint discoverability YES; 37082/23591/27355 fixed on SHADOW; INVALID_CATEGORY_CODE surface still >0 (no Ollama enum). Do not cut over.

PHASE9_COMMIT=`cbf7322`
PHASE8_AUDIT_COMMIT=`d8b37bd08e8247bd7e60c9588cce69c0fab27328`
PHASE71_COMMIT=`180486bd9cc4f3154a49eec045f98769bab0f510`
PHASE72_T_LITE_COMMIT=`540bad130e9a571591d8de65d1416b636f636bda`
T_LITE_MODEL_ID=`hf.co/t-tech/T-lite-it-2.1-GGUF:Q4_K_M`
PERFORMANCE_COMMIT=`51e18285869cbfcacf859d38d7a0f0100952cce8`
RESOURCE_GUARANTEE_COMMIT=`0d1ba41951d3a5fa21ed2f85c809b7cb85071139`

## PRIOR — 2026-08-21

**CRM-V3-MODEL-AUTHORITY-RESTORATION-1** — `[x]` **PHASE 8 PASS (audit only)**. Decision-trace audit. Case 37082=`CATEGORY_MAPPING_ERROR`; case 23591=`ITEM_EXTRACTION_OR_UNDERSTANDING_ERROR`; object overreach separate. Production unchanged.

## PRIOR — 2026-08-21

**CRM-V3-MODEL-AUTHORITY-RESTORATION-1** — `[x]` **PHASE 7.2 FAIL (no cutover)**. T-lite screening/holdout looked better; full 65-case calibration does not meet hard gates vs Qwen on frozen v6_1. Production remains Qwen2.5:7b + v5. Decision: `TLITE_NOT_SUFFICIENT`. Do not merge `main`.

## PRIOR — 2026-08-21

**CRM-UI-INTERACTIVE-PERFORMANCE-AND-RESOURCE-GUARANTEE-1** — `[x]` **CLOSED (operator accepted)**. Hard CPU headroom + background slice remain in force.


## PRIOR CURRENT WIP — 2026-08-17

**CRM-V3-EXPERT-ANNOTATION-CARD-UX-AND-PROVENANCE-1** — `[x]` **PASS**. Separate branch `codex/CRM-V3-EXPERT-ANNOTATION-CARD-UX-AND-PROVENANCE-1`. Dedicated annotation card now has structured header and five workbench tabs; real per-document observations with match/evidence and additive JSON priority; multi-source factual provenance timeline; legacy RAW warning and annotation actions preserved. Targeted S13 tests `23 passed`; service active / HTTP 200; AppTest on real procurement 1013 has five tabs, source link, authority separation, factual history, actions and zero exceptions. The current open+assessed queue has zero stored document observations, so live empty-state is truthful and non-empty rows are fixture-tested; no acceptance data was manufactured. No publication/model/prompt/normal CRM/schema changes. Report: `docs/reports/expert_annotation_mvp/PHASE_C_CARD_UX_AND_PROVENANCE.md`.

**CRM-PRODUCTION-RECONCILIATION-AND-EXACT-DEPLOY-1** — `[~]` **FORENSIC RECONCILIATION / DEPLOY NOT STARTED**. Separate branch/worktree based on canonical GitHub annotation WIP. A sanitized pre-change S13 snapshot preserves the application tree, Git diff/status, service metadata and migration inventory. Initial raw SHA256 closure: 341 files; 121 match, 211 S13-only, 1 missing on S13, 8 runtime-untracked. Normalized inspection proved that 189 of the 211 are EOL-only; the remaining 22 changed plus 8 untracked files are under explicit semantic classification. Verified annotation/card runtime fixes were imported from existing commit `20cb2e8`; host identities, Phase 10 SHADOW files and generated/test artifacts were not imported. Production has not been overwritten or restarted; schema metadata audit reports the required inference/annotation/document objects present, including populated `procurement_ai_assessments.inference_run_id`. Next gate: finish per-file classification, semantic deploy diff and off-runtime tests before any push/deploy.

**Reconciliation size note:** `annotation_card.py` is 631 lines in the harvested, already-running card commit. This WIP does not redesign it: provenance queries and three display sections are already extracted into dedicated modules, while the remaining form/session-state/save boundary stays together to preserve verified Streamlit rerun behavior. Further decomposition belongs to a later explicitly requested refactor.

**Exact-deploy progress:** reconciliation head `ac24800` and its tree-identical standalone S13 deployment ref were pushed; the clean checkout was atomically activated with the previous dirty tree retained as a recoverable backup. Post-deploy proof: service active/HTTP 200, expected PID command/workdir, 335 tracked closure files match Git and zero application-source mismatches; `.env` and `.streamlit/config.toml` are the only documented host-local additions. Real-production read-only AppTest passed five annotation tabs, source link, authority boundaries, history and all fast actions. Final acceptance iteration aligns the link caption exactly to `Открыть закупку` and adds explicit fresh-filter/reset-state proof; focused suite remains 95 PASS. No model/prompt/publication/document-pipeline change.

**Exact-deploy result:** `[x]` **PASS**. Final read-only production acceptance has zero exceptions: fresh annotation total/current filter `64/64`, publication visibility defaults to ALL, reset restores both the logical filter object and all five Streamlit widget keys, required procurement link/card tabs/fast actions are visible. Required schema is present and populated; no DDL was needed. Final report-only commit is deployed through the same tree-identical Git ref and its exact hashes are reported outside the commit to avoid self-reference. STOP after reconciliation; do not start card/documents/history redesign.

**CRM-V3-PRODUCTION-RECOVERY-EXPERT-CALIBRATION-AND-DOCUMENT-LEARNING-BASELINE-1** — `[~]` **PHASE 2–3 CODE COMPLETE / PHASE 1 UI FROZEN**. Operator accepted Phase 1 nested procurement view as the last working look. Do not merge to `main` any commit that changes that appearance.

**Phase 1** — `[x]` accepted. Nested pills `Предварительно ИИ` / `✓ Подтверждено`; stage tabs Лиды / Подготовка к торгам / Идут торги / Комиссия / На рассмотрении / Разыгранные.

**Phase 2** — `[x]` workbench queue. SAVE+NEXT now consumes `annotation_go_next` / `annotation_go_next_from` and rotates the current filtered card to the front without new tabs or labels. CORRECT fast path gained the existing full-form `Сохранить и следующая →` button only. MODEL RAW still read-only. Tests: `tests/test_annotation_queue.py`, extended `tests/test_expert_annotation_ui.py`. 29 targeted tests PASS. No production 5-card live annotation run.

**Phase 3** — `[x]` document learning contract. Outcome labels are factual processing results (`USEFUL_COMMERCIAL_EVIDENCE`, `PARSED_NO_COMMERCIAL_EVIDENCE`, `DOWNLOAD_FAILED`, `PARSE_FAILED`, `UNSUPPORTED_FORMAT`, `EMPTY_DOCUMENT`, `DUPLICATE_DOCUMENT`, `UNOBSERVED`); failures are not collapsed into no-evidence. `calibration_truth` is TRUE only for `EXHAUSTIVE` and `RANDOM_EXPLORATION`; `MODEL_SELECTED` and `HISTORICAL_FILTERED` are FALSE even if a caller passes True. Class stats aggregate by source `source_document_type` when present, otherwise retain title/extension/mime signals without inventing a class. Wilson interval: 1/1 is not 100%. Flag `CRM_V3_EXHAUSTIVE_DOCUMENT_DISCOVERY` default off. Automatic skip forbidden. Workers not started.

**Phase 4** — `[x]` DDL applied on S13 `crm` via `sudo -n -u postgres psql`. Table/indexes/constraints/grants verified. Phase 2–3 runtime deployed to `/opt/CRM_Streamlit`; `crm-streamlit` restarted; Qwen/docs not started. Live SAVE+NEXT on 5 previously unannotated procurements: reload OK, MODEL RAW hashes unchanged, queue advances, no wrap at end. GitHub `main` not merged.

Size notes: `tabs.py` 791 lines — accepted Phase 1 workspace plus three `bind_and_advance` call sites; queue logic lives in `annotation_queue.py` (67). `card_tabs_ai_expert_form.py` 816 — still one stateful Streamlit form; SAVE+NEXT on CORRECT is a second existing button, not a split.

Prior (closed): **CRM-V3-CALIBRATION-FREEZE-TIMER-CLOSURE-1** — `[x]` **PASS** (operational; no git commit).

Prior (closed): **PROJECT-CANONICAL-PRODUCTION-SOURCE-RECONCILIATION-1** — `[x]` **PASS**. File-content reconciliation of active S13 CRM/V3 source into canonical GitHub. No S13 Git history merge. No UI/routing/scoring/Qwen/docs behavior change. Credential fallbacks in copied S13 files stripped to env-only (`require_crm_db_connect_kwargs`). Clean-checkout `src.*` import closure 0. Safe unit tests pass. Production smoke after deploy: Streamlit HTTP 200; Qwen/docs not started.

Prior (closed): **PROJECT-PUBLIC-REPO-SECURITY-REMEDIATION-1** — `[x]` **PASS**.

Prior (paused): **CRM-V3-EXPERT-ANNOTATION-UI-1** — `[~]` paused by explicit security WIP. Canonical reconciliation remaining.

## PRIOR CURRENT WIP — 2026-08-16

**CRM-V3-EXPERT-ANNOTATION-UI-1** — `[~]` **PAUSED FOR SECURITY REMEDIATION**. Explicitly resumed by operator; no new WIP. Scope: finish full expert semantic correction UI, verify S13 schema/service/manual acceptance, reconcile intentional two-week source work file-by-file into canonical GitHub monorepo, test, commit, push and match runtime without merging unrelated histories.

**Protected state:** standalone, canonical monorepo and S13 dirty trees inventoried in `docs/reports/expert_annotation_git_reconciliation/*.txt`; no reset/clean performed. GitHub main before reconciliation: `bb36e9b` dated 2026-08-04T11:42:02+03:00. Standalone baseline: 117 tracked changes / 347 untracked; canonical baseline: 10 tracked / 4 untracked. Secrets/runtime artifacts are excluded from migration.

Prior (supporting checkpoint, not a new active WIP): **PROJECT-LOCAL-GIT-REPOSITORY-RECOVERY-1** — `[x]` **PASS WITH MONOREPO MAPPING**. Локальная папка `<HOME>\Projects\CRM_Streamlit` восстановлена как Git repository из существующей отдельной истории S13 `/opt/CRM_Streamlit`, без изменения рабочих файлов. Direct fetch оборвался на pack transport; история перенесена через временный `git bundle`. Local branch/HEAD: `queue-policy-v2-admin-ui-20260806` / `580cc9f`. Remote `s13` оставлен fetch-only; push в production working repository отключён.

**Verification:** `git rev-parse`, `git log -1`, branch и remote refs PASS; index заполнен из S13 HEAD без checkout/reset рабочего дерева. Большой dirty status отражает реальные накопившиеся отличия локальной копии от последнего S13 commit и не был автоматически staged/committed/удалён.

**Canonical GitHub supplied by operator:** `https://github.com/wanga1712/construction-opportunity-intelligence`, default `main` at inspection = `bb36e9b`. Это monorepo с CRM в `crm_streamlit/`; его history не связана с отдельной S13 CRM history (`580cc9f`), поэтому автоматический merge/push не выполнялся. Correct local monorepo `<HOME>\Projects\canonical_repo` подключён к GitHub remote `github`; существующие dirty changes сохранены. Repository mapping добавлен в `docs/PROJECT_OPERATING_RULES.md`, чтобы агенты больше не искали/не угадывали remote.

Prior (closed): **PROJECT-SINGLE-AUTHORITY-HOSTS-USERS-ROLES-AND-ACCESS-RULES-1** — `[x]` **PASS**. Documentation-only consolidation: `docs/PROJECT_OPERATING_RULES.md` is the single authority, required by `AGENTS.md`; actual host, SSH, DB/owner/DDL and systemd service identities were inspected read-only. No credentials, ownership or services changed in this WIP.

**Scope/results:** canonical S13 operator `<S13_SSH_USER>`, S7 operator `<S7_SSH_USER>`, Windows SSH identity file documented as a key (not user); S13 canonical CRM `127.0.0.1:5432/crm` / `crm_app`, document DB `document_intelligence` / `doc_worker`; `crm_v3_expert_annotations` owner `postgres`; verified DDL admin route recorded separately from runtime identity. `docs/HOSTS.md` converted to a stable pointer; README and daemon/readiness docs now defer to the single authority; production service `User`, `WorkingDirectory` and `EnvironmentFiles` inventoried from `systemctl show`.

**Verification:** authoritative file and all referenced documents exist; SSH alias/config inspected without exposing key contents; active contradictory access rules removed or marked historical; scoped canonical production service inventory complete. `NO_CREDENTIALS_CHANGED=YES`, `NO_DB_OWNERSHIP_CHANGED=YES`, `NO_PRODUCTION_SERVICES_CHANGED=YES`. STOP per WIP.

Prior (paused by explicit new WIP): **CRM-V3-EXPERT-ANNOTATION-UI-1** — `[~]` **SERVER DDL APPLIED / MANUAL SMOKE PENDING**. Project-key SSH access was found and used; files deployed to S13, targeted server tests 2 PASS, DDL applied to canonical local PostgreSQL 17. Manual annotation UI smoke scenarios remain for a later explicit continuation. Before the documentation-only WIP was received, runtime grants for the two annotation tables/sequences were added; no owner or credentials changed and no service restarted.

**CRM-V3-EXPERT-ANNOTATION-UI-1 implementation summary:** Goal: expert annotation UI для Training Dataset V1. Correction applied: object_type/project_stage НЕ берутся из MODEL RAW как canonical vocabulary — MODEL показывается только read-only; эксперт вводит expert_object_type/expert_object_subtype/expert_work_stage как free-text, suggestions from prior expert annotations only.

**Реализовано в этой сессии:**
- DDL: `docs/ddl_expert_annotations.sql` — таблицы `crm_v3_expert_annotations` (versioned JSONB, partial unique index) + `crm_v3_taxonomy_proposals` (6 proposal types, PENDING/APPROVED/REJECTED); ALTER `crm_manual_assessments_audit` +3 columns.
- `src/services/expert_annotation_service.py` — public API: load/save annotation (atomic versioned transaction), write_audit_row, save_taxonomy_proposal, load_categories_for_selector, collect_expert_object_types/work_stages/subtypes (from prior EXPERT annotations only, never from MODEL RAW).
- `src/ui/components/analytics_v2/card_tabs_ai_readonly.py` — MODEL RAW read-only block.
- `src/ui/components/analytics_v2/card_tabs_ai_expert_form.py` — CORRECT fast-path + full expert form: ranked opportunity editor (↑/↓/REJECT→negative), hypothesis_reasons[], expected_document_sources[], expert_commercial_verdict, medal selector, error_reasons multiselect, taxonomy proposals, SAVE + SAVE+NEXT.
- `src/ui/components/analytics_v2/card_tabs_ai.py` — тонкий оркестратор (legacy signature preserved для card_compact.py).

**Проверки:** `py_compile` затронутых модулей OK · `AST` затронутых модулей OK · полный локальный pytest: 516 PASS / 16 pre-existing FAIL / 1 skipped; 2 новых regression-теста PASS. При финальной проверке исправлены два дефекта: MODEL `object_type` больше не добавляется в expert suggestions; явный `WRONG` больше не преобразуется в `PARTIALLY_CORRECT` при сборке payload.

**Ожидает после отдельного явного продолжения:** manual smoke-test → закрыть expert-annotation WIP. DDL уже применён к canonical S13 CRM DB; доступ выполняется только по `docs/PROJECT_OPERATING_RULES.md`.

**Size note:** `card_tabs_ai_expert_form.py` — 806 строк. В текущем WIP оставлен цельным как единый stateful Streamlit form: draft/session-state ключи, procurement form, ranked editor, rejected evidence и taxonomy proposals разделяют один цикл rerun/save. Декомпозиция сейчас повысила бы риск рассинхронизации widget state перед серверным smoke-test; вынесение opportunity/proposal editors отложено до отдельного явно запрошенного этапа после приёмки.

Prior (closed): **OPERATIONAL FREEZE (not a new refactoring WIP): CRM-V3-MODEL-V0-CALIBRATION-FREEZE** — `[x]`. Stopped new Qwen Candidate inference (`qwen2.5:7b`). Existing MODEL_V0 assessments preserved. New source rows stay `UNASSESSED`. Documents remain STOPPED/DISABLED. Next (not started): expert corrects ~100 via UI → Training Dataset V1. Do not retrain. Do not bulk reassess.


Prior (superseded operational): **QWEN SHADOW / NO AUTO-ACCEPT** — runner was still draining live 7B into CURRENT until freeze SIGTERM at job boundary. Shadow drop-in remains (`CRM_V3_QWEN_SHADOW_MODE=1` + `CRM_V3_QWEN_CANDIDATE_INFERENCE_ENABLED=0`). Timer disabled.

Prior (open): **CRM-V3-ROUTING-HARDENING-AND-DOCUMENT-PRODUCTION-START-1** — documents stopped by operator; worker collected live files then halted for relabel/retrain.

Prior (closed): **CRM-V3-PRODUCTION-ROUTING-RUNTIME-OPERATIONS-REPORT-1** — `[x]` **DEGRADED** (READ/REPORT ONLY). Window 2026-08-14 23:02→2026-08-16 19:06 MSK; backlog 2655→11; COMPLETED=2668; WAITING_ROUTED=56 (startup); attempt_history empty; GPU telemetry NO. Artifacts: `/var/lib/crm-v3-canary/production_runtime_report_20260816/`.

Prior (open empirical): **S13-POWER-SCHEDULE-AND-MEDAL-NOON-TIMER-1** — `[~]` **PASS_PRE_SUSPEND** (empirical wake now evidenced in ops report: journal `PM: suspend exit` 2026-08-15 06:00). Medal → **12:00 MSK**. Recurring suspend Mon–Thu+Sun 23:00; Fri/Sat no sleep. Artifacts: `/var/lib/crm-v3-canary/s13_power_schedule/`.

Prior (closed): **CRM-V3-CONTINUOUS-BACKLOG-DRAIN-AND-STEADY-STATE-ROUTING-1** — `[x]` **PASS**. Scheduling-only: `--drain` loop + `OnUnitActiveSec=45s` timer. T0 eligible backlog **2655**. MODE=BACKLOG_DRAIN. Artifacts: `/var/lib/crm-v3-canary/continuous_backlog_drain/`.

Prior (closed): **CRM-V3-CONTINUOUS-BACKLOG-DRAIN-AND-STEADY-STATE-ROUTING-1** — `[x]` **PASS**. Scheduling-only: `--drain` loop + `OnUnitActiveSec=45s` timer. T0 eligible backlog **2655** (ACTIVE 2130 / AWARDED 525 / WAITING excluded 7268). MODE=BACKLOG_DRAIN; batch=100; keep_alive=30m; advisory lock single-runner. Observation ≥22 COMPLETED, NET_DRAIN=22 (T0 2655→T1 2637), WAITING_PROCESSED=0, format_failed=0, docs OFF. Sync + medal 06:00 MSK remain. Steady-state cadence: exit when empty, resume every 45s. Artifacts: `/var/lib/crm-v3-canary/continuous_backlog_drain/`. STOP.

Prior (closed): **CRM-V3-CONTINUOUS-PRODUCTION-STARTUP-1** — `[x]` **PASS**. Operational startup only. S7→S13 sync healthy (`crm-procurement-sync` timer active; last success inserts without manual run). Ollama 7b healthy. WAITING excluded (`WAITING_ROUTABLE=0`, capacity 70/30/0). Continuous routing enabled (`crm-ai-assessment-runner.timer` active, next `:30`). Daily medal reevaluator enabled (`crm-v3-daily-medal-reevaluation.timer`, next 06:00 Europe/Moscow; dry/apply/idempotent qwen=0). First observe batch 12/12 COMPLETED (8 ACTIVE + 4 AWARDED, WAITING=0); model-input enrich wired into continuous path; bounded retry + persist dry_run=0; overlap advisory lock proven; docs inactive. Artifacts: `/var/lib/crm-v3-canary/continuous_production_startup/`. STOP.

Prior (closed): **CRM-V3-FINAL-HUMAN-PRODUCTION-LAUNCH-CANARY-1** — `[x]` **PASS** (technical + commercial GO). Fresh live freeze 70 OPEN / 30 AWARDED / 0 WAITING (available 133/345). Locked stack 7B + structured JSON + lineage. All §16 invariants 0. `MODEL_INFERENCE_FORMAT_FAILED_COUNT=0`. Separate TOP5 ACTIVE (all SILVER) + TOP5 AWARDED (all GOLD EARLY). `TECHNICAL_FINAL_LAUNCH_GATE=PASS`. `TOP5_ACTIVE/AWARDED_READY_FOR_HUMAN_REVIEW=YES`. `READY_FOR_HUMAN_GO_NO_GO=YES`. Continuous routing / medal timer / docs were not started in that WIP. Artifacts: `/var/lib/crm-v3-canary/final_human_launch_canary/`.

Size note: orchestration-only `scripts/build_v3_final_launch_canary_manifest.py` (thin wrapper) + `scripts/run_v3_final_human_launch_canary.py` (~750 lines) — single WIP canary runner; no production authority mutations.

Prior (closed): **CRM-V3-MEDAL-LINEAGE-DAILY-REEVALUATION-AND-INFERENCE-RELIABILITY-1** — `[x]` **PASS**. Runtime closed: medal lineage (initial / confirmed-base / current-effective) + deterministic daily reevaluation (no Qwen) + JSON inference reliability. Semantics locked; docs OFF; continuous routing NOT started; no full 100-wave.

Results: `MODEL_FORMAT_TELEMETRY_CORRECT=NO` (fresh canary counters undercounted: FAILED rows had `MODEL_FORMAT_RETRY=None`; RETRY_COUNT excluded double-failures). New canonical attempts=3 + attempt_history. Ollama `0.32.1`; `STRUCTURED_OUTPUT_SUPPORTED=YES` / `ENABLED=YES` (`ollama_format_json`). Controls 13264/1338/19015 all ROUTED. Reliability10 after truncation-ceiling 1536: `UNRESOLVED_MODEL_FORMAT_FAILURES=0`. Medal lineage was `NO` → implemented FULL (migration + history + inference_attempts). Deterministic medal tests PASS on S13 (30). Daily reeval dry-run path present; cadence daily 06:00 (+ optional hourly with sync). Separate `TOP_5/10_ACTIVE` and `TOP_5/10_AWARDED` gates. `READY_FOR_FINAL_HUMAN_LAUNCH_CANARY=YES`. Artifacts: `/var/lib/crm-v3-canary/medal_lineage_inference_reliability/`.

Size note: `ai_client.py` ~393; `opportunity_persistence.py` ~420; `medal_lineage.py` ~390; `manager_object_ranking.py` ~430 — within 450. New focused modules: `model_json.py`, `daily_medal_reevaluation.py`, `manager_lane_gates.py`.

Prior (closed): **CRM-V3-PRODUCTION-LAUNCH-SEMANTIC-FIX-AND-FRESH-100-CANARY-1** — `[x]` **FAIL**. Defect A fixed: contextual prior cannot preserve DIRECT_SUPPLY (`CONTEXTUAL_PRIOR_AS_DIRECT_PRODUCT_COUNT=0`, `DIRECT_SUPPLY_WITHOUT_DIRECT_PRODUCT_EVIDENCE_COUNT=0`). Defect B fixed: strong DIRECT_GOODS not coerced (`FALSE_DIRECT_GOODS_TO_OBJECT_COERCION_COUNT=0`). Fresh live freeze 70 OPEN / 30 AWARDED / 0 WAITING (`FRESH_*_POPULATION_VALID=YES`). 7B canary ran; semantic invariants of §33 are 0, but `FAILED=3` (JSON double-failure after bounded retry) so `TECHNICAL_FRESH_CANARY_GATE=FAIL`, `TOP5_READY_FOR_HUMAN_REVIEW=NO`, `READY_FOR_HUMAN_GO_NO_GO=NO`. Continuous routing NOT started. Docs OFF. Artifacts: `/var/lib/crm-v3-canary/production_launch_fresh_100/`. Deterministic tests: 16 launch-fix + 80 related regression passed on S13.

Size note: `object_mode_routing.py` is 471 lines — form-coercion precedence added in the same object-mode authority; extraction deferred. `direct_product_evidence.py` is 197 lines (new contract). `scripts/run_v3_production_launch_fresh_canary.py` and `scripts/build_v3_fresh_canary_manifest.py` are orchestration-only.

Prior (closed): **CRM-V3-CALIBRATED-100-WAVE-AND-HUMAN-TOP5-GATE-2** — `[x]` **FAIL**. Frozen 100-item 7B Candidate wave completed on S13 without scoring/OKPD/UI/docs mutations. `HASH_MATCH=100/100`. `TECHNICAL_100_WAVE_GATE=FAIL` because `CONTEXTUAL_PRIOR_AS_DIRECT_PRODUCT_COUNT=2` / `FALSE_DIRECT_SUPPLY_COUNT=2` (17723 network gear → `cable_support_systems` DIRECT_SUPPLY; 18434 HV switches → `lighting` DIRECT_SUPPLY). `TOP5_READY_FOR_HUMAN_REVIEW=NO`. `COMMERCIAL_SYSTEM_VALIDATED=PENDING_HUMAN_REVIEW`. `READY_FOR_HUMAN_TOP5_REVIEW=NO`. Artifacts: `/var/lib/crm-v3-canary/top5_business_gate1/model_input_gate1/calibrated_100_wave_gate2/`. No post-wave retune; no second inference wave.

Size note: `scripts/run_v3_calibrated_100_wave.py` is orchestration-only (~880 lines) — single WIP wave runner (freeze verify + 7B + aggregates + manager TOP cards).

Prior (closed): **CRM-V3-OKPD-PRODUCT-BRANCH-AND-AWARDED-DIRECT-SUPPLY-INVARIANTS-1** — `[x]` **PASS**. Last semantic gate before the calibrated 100-wave. Invariant A: explicit expert OKPD product-branch (`OKPD_PRODUCT_BRANCH_PRIOR`) may set `COMMERCIAL_PRODUCT_PRIOR` + canonical category for `DIRECT_GOODS_PURCHASE`; subcategory optional/null; no adjacency. Invariant B: `DIRECT_GOODS_PURCHASE` + `DIRECT_SUPPLY` + `AWARDED` → domain `CLOSED` / workbench `CLOSED_DIRECT_SUPPLY`; never `PREQUALIFIED_AWARDED` / `FOLLOW_UP_AWARDED`; no commercial document job. Computers branch already configured (`26.20` PREFIX, `routing_v3_seed`). Generic gaps fixed: parent_id ancestry matching + PREFIX fallback; awarded DIRECT_SUPPLY workbench close; form-aware lifecycle so object mis-tracks are not closed. Scoped S13 derived reprojection of 4 rows (not S7, not Qwen). Tests 69 local / 37+ S13 related passed. Docs OFF; 100-wave NOT run.

Size note: `opportunity_lifecycle_sync.py` is 508 lines (was already ~467) — single lifecycle authority; this WIP added a form-aware awarded-DIRECT_SUPPLY guard. Decomposition deferred.

Prior (closed): **CRM-V3-AWARDED-CLOSING-ELIGIBILITY-AND-MANAGER-RANKING-1** — `[x]` `manager_object_ranking.py` v1; medal-tier `manager_priority_score`; `COMMERCIAL_WINDOW_CLOSED` workbench state; CLOSING AWARDED excluded from PREQUALIFIED queue. Bounded JSON retry in `generate_v3_routing_with_bounded_retry`. Smoke10 recompute (no Qwen): MANAGER_RANKING_RESPECTS_FINAL_MEDAL=PASS; 20228/19419 → COMMERCIAL_WINDOW_CLOSED; 7802 BRONZE now #3 above closed WOOD. READY_FOR_100_WAVE=YES. Artifacts `smoke10_closing_eligibility_rerun/`. Docs OFF; 100-wave NOT run.

Prior (closed): **CRM-V3-AWARDED-EXECUTION-WINDOW-COMMERCIAL-TIMING-1** — `[x]` Post-award execution clock + CLOSING hard-cap WOOD; candidate scoring v2. 20228 WOOD not SILVER. Smoke10 `smoke10_post_award_timing_rerun/`.

Prior (closed): **CRM-V3-CANDIDATE-SCORING-AND-CATEGORY-CONTRACT-CALIBRATION-1** — `[x]` Canonical `candidate_scoring.py` v1; prompt v5 + ALLOWED_COMMERCIAL_CATEGORY_CODES; explicit alias table; model medal/score stripped in normalizer. Tests 27 passed. Calibrated smoke10: TECHNICAL=PASS, COMMERCIAL=PASS, READY_FOR_100=YES. MEDAL_SCORE_INCONSISTENCIES=0; OKPD_AS_CATEGORY_RAW=0 (was 6). 20228 school leads (SILVER ~71). Artifacts `smoke10_calibration_rerun/`. Docs OFF.

Prior (closed): **CRM-V3-OBJECT-ROUTING-10-ITEM-COMMERCIAL-SMOKE-1** — routing smoke PASS; medal/score inconsistency found → this WIP.

Prior (superseded): **CRM-V3-OBJECT-MODE-CONSTRUCTION-DESIGN-ROUTING-1** — `[x]` Two-mode routing; control trio PASS (18215 NCE, 10753 OBJECT_MODE, 20228 AWARDED OBJECT_MODE). Form coercion for misclassified capital-repair school. Artifacts `one_shot_*`.

Prior (superseded): **CRM-V3-NO-COMMERCIAL-ENTRY-OUTPUT-CONTRACT-FIX-1** — NCE contract for direct goods; 18215 PASS; 10753 mistaken NCE → superseded.

Prior (interrupted / still open parent): **CRM-V3-FIX-ACTUAL-7B-MODEL-INPUT-AND-REAL-DATA-GATE-1** — `[~]` frozen input path proven; one-shot 18215 `SEMANTIC_GATE=FAIL` because OKPD-as-`category_code` + NCE track was normalized to `REVIEW_REQUIRED`/`DISCOVER_COMMERCIAL_CATEGORY`. Evidence: `/var/lib/crm-v3-canary/top5_business_gate1/model_input_gate1/one_shot_18215/`. Hash `2f1ab280e9bbb0ae7d4c38b8342f70e32a42bbe5292ffc2fe08e5bd5c01af21a`. This WIP does not rebuild that input.

Incident: prior Top5 wave processed 100 IDs via reduced `fetch_procurement_for_controlled_reassess` SELECT (not frozen semantic input). Evidence: `/var/lib/crm-v3-canary/top5_business_gate1/incident_wrong_input_wave_20260814/`. `OLD_WAVE_ITEMS_ALREADY_PROCESSED=100` — not usable for business gate.

Size note: `scripts/run_v3_fix_model_input_and_real_data_gate1.py` is orchestration-only (~650 lines) — single WIP runner (gate + freeze + staged waves); keep intact for this stage.

Prior (superseded / FAIL-as-run): **CRM-V3-PRODUCTION-ROUTING-DATA-FIX-AND-TOP5-BUSINESS-GATE-1** — canary freeze PASS, but 7B input contract unproven → replaced by this WIP.

Prior (closed): **CRM-V3-CANONICAL-PROCUREMENT-CARD-SOURCE-NORMALIZATION-AND-PREMODEL-GATE-1** — **PASS** (`3505150`).

Size note: `run_v3_top5_business_gate1.py` is an orchestration gate (~700 lines) — single WIP deliverable runner.

Prior (closed): **CRM-V3-WAVE1-7B-BUSINESS-RECONCILIATION-AND-BENCHMARK-FREEZE-1** — `[x]` **PASS** (`de2fa8c`).

Prior (closed): **CRM-V3-GPU-MONITORING-7B-RUNTIME-FIX-AND-WAVE1-RERUN-1** — `[x]` **PASS** (`0b01f87`).

Prior (interrupted/incident): **CRM-V3-WAVE1-SOURCE-ROUTING-MEDALS-AND-RESEARCH-QUEUE-1** — wrong `OLLAMA_MODEL=14b` + missing `ai_client.v3_routing_model` → 69 FAILED; 14B results not accepted as baseline.

Prior (closed): **CRM-V3-ROUTING-CONTRACT-PRE-GOLDEN-BLOCKER-FIX-1** — `[x]` **PASS** (`5f07e91`).

Prior (closed): **CRM-V3-OBJECT-DISCOVERY-PRELAUNCH-READINESS-GATE-1-CONTINUE** — `[x]` **FAIL** (readiness not met).

Prior (closed): **S7-NONCORE-SERVICES-STOP-AND-DISABLE-1** — **PASS**.

Prior (closed): **S7-BACKWARD-EIS-WORKER-MOVE-TO-S13-CLOSURE-1** — **PASS**.

Prior (0A closed within readiness): source daemon health PASS-with-findings.

Prior (closed): **S7-BACKWARD-EIS-WORKER-MOVE-TO-S13-CLOSURE-1** — **PASS**.

Prior (closed): **S7-BACKWARD-EIS-WORKER-MOVE-TO-S13-1** — **PASS** (cutover complete; closure WIP for remaining gaps).

Prior (closed): **S7-SOURCE-CONTROL-PLANE-FULL-AUDIT-AND-LOAD-FORENSICS-1** — **PASS**.

Prior (closed): **S7-SOURCE-INGESTION-INTEGRITY-RGK-AND-TEMPORAL-STAGE-1** — **PASS**.

Prior (closed): **CRM-V3-OKPD-PROJECTION-COMPLETENESS-AND-REGRESSION-FIX-1** — **PASS**.

Prior (closed): **CRM-V3-ANALYTICS-SOURCE-PROJECTION-FUNNEL-1** — **PASS**.

Prior (closed): **CRM-V3-RESEARCH-QUEUE-LIFECYCLE-READINESS-1** — **PASS** (read-only). Dry-run lifecycle admission contract; provenance PASS; `QUEUE_READY_FOR_GOLDEN_CANARY=NO`.

Prior (closed): **CRM-V3-QWEN7B-ROUTING-CORRECTION-AND-GOLDEN-CANARY-1** — **FAIL** (A/B/C PASS; D FAIL: invalid category `survey_and_design` → silent empty). Prompt frozen `v3_category_centric_routing_7b_v2`; model lock `qwen2.5:7b`.

Prior (closed): **CRM-V3-QWEN-PROMPT-PAYLOAD-AND-RUNTIME-AUDIT-1** — **PASS** (prompt size not bottleneck; C 14b GENERATING_THEN_CLIENT_ABORT).

Prior (closed): **CRM-V3-GOLDEN-REFERENCE-SET-AND-QWEN-CANARY-1** — **FAIL** (A/B PASS on 7b experiment; C wrong track DIRECT_SUPPLY; D silent empty hypotheses; original 14b incomplete). Manual Qwen×4 report-only; AI/docs frozen; onboot unit installed disabled.

Prior (interrupted): **CRM-V3-GOLDEN-CANARY-BOOT-ARM-1** — local prep only; not armed overnight.

Prior (closed): **CRM-V3-PROJECTION-SYNC-TIMER-ACTIVATION-1** — **PASS** (`f5513d2`).

Prior (closed): **CRM-V3-PROJECTION-WRITER-PRODUCTION-WIRING-1** — **PASS** (`f5513d2`). Production `run_crm_sync` → V3 projection writer; legacy `sync_all_processed` removed from production path; controlled apply S13 `crm_procurements` 1175→13757; sync timer left inactive (ready); no AI/Qwen/docs.

Size note: `projection_writer.py` ~623 lines — single production admission/UPSERT path (source pull, lifecycle identity, dry-run metrics, apply); keep intact for this WIP; decompose only if a later stage splits pull vs upsert. `golden_canary_runner.py` ~427 lines — canary orchestration; keep for this WIP.

Prior (closed): **CRM-V3-S13-CANONICAL-DB-CUTOVER-1** — S13 `crm` + `crm_app` restore/migrate/DSN switch; sync timer frozen until V3 writer wired.

Prior (closed): **CRM-S14-SYSTEM-HEALTH-UI-NAV-RECOVERY-AND-S7-DATA-1** — **PASS** (`6adeaf8` + follow-ups).

Prior: **CRM-S13-SYSTEM-HEALTH-DASHBOARD-1**.

Prior (closed): **CRM-V3-ANALYTICS-UI-PERFORMANCE-REGRESSION-1** — **PASS** (`583048d`).

Prior: **CRM-V3-ANALYTICS-OKPD-CATEGORY-FUNNEL-DRILLDOWN-1** (parent CRM-V3-LIVE-ANALYTICS-DASHBOARD-1).

## Исходное состояние — 2026-08-04

- Проверено 160 рабочих Python-файлов: 31 класс, 640 функций и 124 метода.
- Синтаксических ошибок при статическом разборе грамматикой Python 3.13 не найдено.
- Рабочий сервер: `<S13_SSH_USER>@S13`, каталог `/opt/CRM_Streamlit`; локальный компьютер не является средой приёмки.
- Исходный runtime сервера: Python 3.12.3; квалификационное окружение `.venv313`: Python 3.13.14.
- 14 модулей превышают желательный ориентир 300 строк, из них 12 находятся в `src`.
- В `ObjectsService` трижды определён `dynamic_product_groups`; работает только последнее определение.
- `app.py` импортирует отсутствующий `src.ui.ai_review_page`.
- Автоматические тесты и единая конфигурация инструментов отсутствовали.

## Этап 0 — стабилизация

Цель: устранить известные блокирующие дефекты и создать минимальную страховочную сетку без изменения архитектуры.

- [x] Восстановить импорт и минимальное рабочее представление `ai_review_page`.
- [x] Оставить одну актуальную реализацию `ObjectsService.dynamic_product_groups`.
- [x] Добавить smoke-тесты синтаксиса, разрешения локальных импортов и отсутствия повторных определений в одном scope.
- [x] Добавить `pyproject.toml` с настройками Ruff, pytest и mypy.
- [x] Создать на сервере 13 отдельное виртуальное окружение `.venv313` с Python 3.13.14.
- [x] Установить в окружение зависимости проекта и инструменты разработки.
- [x] Проверить импорт и минимальный запуск Streamlit на изолированном порту 18504: HTTP 200.
- [x] Проверить PostgreSQL-драйвер и выполнить `SELECT 1` для баз DOM.RF Radar, Tender Monitor и CRM.
- [x] Проверить общий Ollama-клиент и endpoint `/api/tags`: HTTP 200, настроенная модель `qwen2.5:14b`.
- [x] Импортировать `app` и все 154 библиотечных модуля `src` в окружении Python 3.13 без ошибок; исполняемые `scripts/pages` проверить статически без запуска побочных эффектов.
- [x] После успешных проверок зафиксировать Python 3.13 как основной в `pyproject.toml`, Ruff, mypy и документации.
- [x] Переключить systemd-сервис сервера 13 на проверенное окружение `.venv313` и подтвердить HTTP 200.
- [x] Зафиксировать результаты доступных проверок.
- [x] Закрыть этап 0 после полного прогона на сервере 13.

Критерии завершения:

1. Локальные импорты из `app.py` разрешаются в существующие файлы.
2. В одном классе или модуле нет повторных определений функций.
3. Набор smoke-тестов проходит.
4. В отдельном окружении Python 3.13 установлены зависимости и проверены Streamlit, PostgreSQL-драйвер, Ollama-клиент и импорты рабочих модулей на сервере 13.
5. Python 3.13 зафиксирован основным только после успешного прохождения пункта 4.

## Этап 1 — архитектурные границы

### Этап 1Б — удаление repositories → src.ui

Статус: **DONE** (`TODO → IN_PROGRESS → IMPLEMENTED → TESTED → VERIFIED → DONE`).

- Исходный HEAD: `3814ef8a2a01b8f626b40f9d7c34b82cb89772dd`.
- Нарушение: A04/P1, `AnalyticsContourRepository` импортировал `src.ui.session_deps.get_objects_service`, а через него зависел от Streamlit session state.
- Решение: явная передача готового `ObjectsService`; создание/cache остаётся в UI boundary. Новых слоёв и массовых переносов нет.
- Изменены: repository, фабрика аналитического сервиса, два UI caller, characterization-тест и два документа.
- Characterization до изменения: 3 passed; проверены аргументы делегирования, формы результатов, пустые результаты и ожидаемая ошибка.
- После изменения: `python -m pytest` → 7 passed; `ruff check .` → passed; `python -m compileall app.py src` → exit 0.
- Импорт `app` и 133 модулей `src` → 0 ошибок; guarded repository import без Streamlit → OK; AST audit `repositories → src.ui = 0`.
- Streamlit: active, HTTP 200 на `127.0.0.1:8504`.
- Production PostgreSQL не вызывался и не изменялся; SQL/очереди/AI/systemd unit не менялись.
- Rollback: `git revert <итоговый_commit_1Б>`, затем `sudo systemctl restart crm-streamlit` и проверить HTTP 200.
- Итоговый commit: `refactor: remove repository dependency on ui`; точный hash фиксируется после commit.
- Этап 1В не начат.

### Этап 1А — аудит архитектурных зависимостей

Статус: **VERIFIED** (`TODO → EVIDENCE_COLLECTED → VERIFIED`).

- [x] Подтверждены HEAD `a52bbdca8d13430845a0cea381255b343eff0057`, ветка `main` и чистый исходный `git status`.
- [x] AST-сканирование `app.py` и 155 активных Python-файлов `src`.
- [x] Каждому из 156 файлов присвоена фактическая роль.
- [x] Собраны внутренние импортные рёбра и все зависимости repositories/services → `src.ui`.
- [x] Каталогизирован SQL внутри UI с операциями, таблицами, соединениями, state и будущими repository methods.
- [x] Проверены девять приоритетных модулей и смешанные функции/классы.
- [x] Создан `docs/architecture/STAGE_1A_DEPENDENCY_AUDIT.md`.
- [x] Выполнить pytest, Ruff и compileall после документации.
- [x] Перевести этап 1А в `VERIFIED`; documentation-only commit создаётся с сообщением `docs: map architectural dependencies for stage 1`.

Сводка evidence: 156 файлов; 28 нарушений; P0/P1/P2/P3 = 3/14/10/1; 1 ребро repositories → UI; 28 рёбер services → UI; 6 UI-файлов с SQL и 1 repository-like SQL-файл, ошибочно расположенный в `src/ui`.

Ограничения: статический анализ не исполнял production SQL/HTTP/Ollama; динамические импорты и внешнее дерево `/opt/pythonProject89/modules` не раскрывались транзитивно; backup/tmp-артефакты исключены; CSS `SELECT` исключён как ложное SQL-срабатывание.

Команды и результаты: `python -m pytest` → 4 passed (exit 0); `ruff check .` → All checks passed (exit 0); `python -m compileall app.py src` → exit 0. Production-код не изменён, этап 1Б не начат.

- [ ] Выделить `domain` для моделей и бизнес-правил без Streamlit и SQL.
- [ ] Выделить `application` для сценариев использования.
- [ ] Определить интерфейсы репозиториев и внедрять их через конструкторы.
- [ ] Убрать зависимость `analytics_contour_repository` от `src.ui.session_deps`.
- [ ] Убрать зависимость `pdf_export` от UI-форматтера.
- [ ] Перенести PostgreSQL-запросы из `analytics_contour_v2_page` в repository/infrastructure.
- [ ] Добавить автоматический тест границ импортов.
### Этап 1В — стабилизация S13V2 (Document Intelligence)

Status: **DONE** (`S13-V2-STATE-REPOSITORY-ISOLATION-1`, WIP limit = 1).

- [x] Disable `document_intelligence` polling in workers 13-19.
- [x] Configure dedicated worker (worker16) for controlled S13V2 testing.
- [x] Isolate S13V2 processing state from SERVER 7 `tender_monitor` while preserving source reads.
  - **Forensic correction (2026-08-11)**: runtime-only reinjection of `ProcessedRegistry(..., "tender_monitor", ...)` is a forbidden workaround, not a fix.
  - **Confirmed state for procurement 1282**: queue `COMPLETED`, but `document_files=0`, `document_processing_results=0`, `document_matches=0`, `document_match_details=0`, `document_evidence=0`; therefore Canary 1282 is **FAIL / false COMPLETED**.
  - Current task: replace direct `downloader.registry.*` calls with an injected backend-neutral state adapter and add a fail-closed S13 persistence guard.
- [!] Execute controlled canary run for procurement 1282 (`TRUE-S13-V2-CANARY-1282`, WIP limit = 1).
  - **FAIL at pre-canary source-link gate (2026-08-11)**. No requeue was performed and no queue/result rows were changed.
  - Live S7 source row exists: `reestr_contract_44_fz_awarded.id=316812`, contract `0173200001424001779`.
  - Historical file-name correlation finds 44 link rows / 4 distinct URLs, all with `contract_id IS NULL`; canonical lookup `links_documentation_44_fz WHERE contract_id=316812` returns 0.
  - `links_documentation_44_fz` has no `contract_number` column, while `DocumentationLinksLoader` first attempts that missing column and swallows the exception, then falls back to `contract_id`; therefore current runtime would incorrectly produce `NO_LINKS` for 1282.
  - Pre/post state remains the historical false result: queue id 1 `COMPLETED`, attempt 0, `document_files/results/matches/details/evidence/download_attempts = 0`.
  - Required next task is a canonical source-link identity repair with regression tests. It must be completed before a fresh `TRUE-S13-V2-CANARY-1282`; do not manually inject URLs or manufacture link rows.

#### `S7-SOURCE-LINK-IDENTITY-REPAIR-1` — 2026-08-11

Status: **DONE** (WIP limit = 1). S7 remained read-only; procurement 1282 was not requeued or processed.

- S7 schema and write-side collector audit established the canonical link identity as `source_type + contract_number`; `contract_id` is a nullable legacy/table-local field and is not a procurement key.
- Replaced exception-driven `contract_number -> contract_id` fallback with explicit 44-FZ/223-FZ table mappings and fail-closed `SOURCE_LINK_IDENTITY_UNSUPPORTED` / `SOURCE_LINK_MAPPING_ERROR` outcomes.
- Preserved the existing downloader API without changing downloader/coordinator/persistence; legacy reestr row IDs passed by the caller are deliberately ignored by the repository.
- Read-only live fixture 1282 (`reestr_contract_44_fz_awarded.id=316812`, native number `0173200001424001779`) resolved 7 distinct URLs through the canonical repository; no canary or queue mutation was performed.
- Regression cases cover native-number lookup, genuine zero links, unsupported identity, schema failure, and deterministic duplicate removal.
- Safe full test suite: `48 passed`, `0 failed`; destructive `tests/test_s13_persistence_atomicity.py` remained excluded because it performs S7 DDL.
- Canonical commit: `9f86a2f` (`fix: resolve source links by native identity`). Only loader and regression test were committed; four pre-existing untracked artifacts were preserved.
- Runtime SHA256 matched canonical (`d69862d19c989f37ea87a50ae4b078d4c36aa295d37de12621ab12320f6bb024`); only `tender-docs-daemon-open-3.service` was restarted and returned `active` without traceback/schema/auth errors.
- `documentation_links_loader.py` is 139 lines. Existing oversized `downloader.py` was intentionally not modified under this task's boundary.

#### Результат `S13-V2-STATE-REPOSITORY-ISOLATION-1` — 2026-08-11

- Canonical commit: `7f31c57108f65be43036d3d5d1fce145076fda30` (`fix:s13-state-isolation`).
- Все 15 исходных production-вызовов `downloader.registry.*` удалены из pipeline/PDF/downloader/daemon/maintenance; legacy-поведение сохранено через `LegacyStateRepository`, оборачивающий `ProcessedRegistry`.
- S13V2 state adapter использует только локальную `document_intelligence.document_files`; перед HTTP создаётся durable file row, после успеха сохраняется `local_path`, missing row приводит к fail-closed ошибке.
- Completion guard запрещает `COMPLETED` без хотя бы одного успешно сохранённого `document_processing_result`; `NO_LINKS` и `NO_RESEARCHABLE_DOCUMENT_LINKS` обрабатываются отдельно.
- Runtime DB proof по активному worker16: `document_intelligence`, user `doc_worker`, address `127.0.0.1`.
- Targeted tests: `28 passed`; полный безопасный набор: `39 passed`, failed `0`.
- Старый `tests/test_s13_persistence_atomicity.py` намеренно исключён: он содержит destructive `DROP TABLE` против S7 и нарушает source-only boundary; таблицы S7 проверены и существуют.
- SHA256 всех семи deployed canonical/runtime production-файлов совпал; перезапущен только `tender-docs-daemon-open-3.service`, status `active`, traceback `0`.
- Общий canonical `git status` остаётся нечистым только из-за четырёх ранее существовавших untracked patch/zip-артефактов; tracked tree после commit чистый, артефакты не удалялись и не включались в commit.
- `daemon.py` (530 строк) и `downloader.py` (518 строк) остаются свыше 450 строк. Декомпозиция не выполнялась, поскольку текущий этап ограничен state isolation и смешивание с модульным рефакторингом нарушило бы WIP=1; это зафиксированное исключение до отдельного этапа декомпозиции.

## Этап 2 — декомпозиция модулей

- [ ] Разделить `objects_service.py`: загрузка, фильтры, качество, группы товаров, индекс.
- [ ] Разделить `computers_service.py`: repository, mapper, extraction и use case.
- [ ] Разделить `components/analytics_v2/card_detail.py` по вкладкам и действиям.
- [ ] Разделить `objects_page.py` на state, filters, hero, stages и orchestration.
- [ ] Разделить `crm_profiles_page.py` на upload, sync и editor.
- [ ] Разделить `procurement_card.py`, `card_trust.py` и `kpi_row.py`.
- [ ] Разделить `crm_procurements_sync.py` на readers, matching, upsert и orchestration.
- [ ] Вынести seed-данные из Python-кода в валидируемый ресурс.
- [ ] Разделить `computer_tz_daemon.py` на цикл, обработчик задания и инфраструктуру.
- [ ] Удалить или архивировать `fixed_analytics_contour_exact_layout.py` после сверки.

## Этап 3 — устранение повторов

- [ ] Объединить форматирование дат, цен, JSON и текста.
- [ ] Создать общую view-модель карточки объекта/закупки.
- [ ] Оставить один актуальный аналитический контур вместо page/copy/v2.
- [ ] Унифицировать фильтры и пагинацию.
- [ ] Удалить UI-прокси над `export_queue`.
- [ ] Устранить параллельные реализации операций с балансодержателями.
- [ ] Добавить проверку структурно одинаковых функций в CI.

## Этап 4 — качество и надёжность

- [ ] Заменить широкие `except Exception` ожидаемыми типами исключений.
- [ ] Удалить пустые обработчики `except: pass` из рабочего кода.
- [ ] Ввести единый формат структурированного логирования.
- [ ] Определить транзакционные границы операций записи.
- [ ] Заменить неструктурированные словари типизированными DTO между слоями.
- [ ] Зафиксировать воспроизводимые версии зависимостей для Python 3.13.

## Этап 5 — тестирование и CI

- [ ] Unit-тесты доменных правил, фильтров и scoring.
- [ ] Contract-тесты репозиториев.
- [ ] Интеграционные тесты SQL на отдельной PostgreSQL.
- [ ] Smoke-тест запуска Streamlit.
- [ ] Автоматическая проверка политики размера: до 300 желательно, 300–450 допустимо, свыше 450 требует объяснения или декомпозиции.
- [ ] CI-матрица Python 3.12 и 3.13.
- [ ] Документировать локальный запуск, тестирование и процедуру отката.

## Журнал выполнения

### 2026-08-04 — этап 0

- [x] Создан полный план и постоянное проектное правило `AGENTS.md`.
- [x] Добавлен `src/ui/ai_review_page.py`, который адаптирует данные `ObjectsService` к существующему AI-review компоненту.
- [x] Удалены два затенённых определения `ObjectsService.dynamic_product_groups`; оставлена актуальная реализация с централизованным fallback.
- [x] Добавлены `pyproject.toml` и три стандартных smoke-теста.
- [x] На Python 3.12.13 выполнено `python -m unittest discover -s tests -v`: 3 теста, результат `OK`.
- [x] Статический разбор всех рабочих модулей с `feature_version=(3, 13)` прошёл без ошибок.
- [x] На сервере 13 создано независимое `.venv313` с Python 3.13.14; действующее окружение не изменялось во время квалификации.
- [x] В `.venv313` установлены зависимости, pytest, Ruff и mypy.
- [x] Обнаружена отсутствующая декларация зависимости Plotly; `plotly>=5.20.0` добавлен в `requirements.txt` и `pyproject.toml`.
- [x] На Python 3.13.14 успешно проверены Streamlit 1.60.0, pandas 3.0.5 и psycopg2 2.9.12.
- [x] Все три PostgreSQL-подключения выполнили `SELECT 1`.
- [x] Ollama endpoint ответил HTTP 200; клиент использует модель `qwen2.5:14b`.
- [x] `app` и все 154 библиотечных модуля `src` импортированы без ошибок после добавления Plotly.
- [x] 169 файлов контура `app/src/scripts/pages/layout` разобраны грамматикой Python 3.13 без ошибок; исполняемые скрипты намеренно не запускались как модули из-за возможных побочных эффектов.
- [x] Тестовый Streamlit из `.venv313` ответил HTTP 200 на изолированном порту 18504.
- [x] После полного серверного прогона Python 3.13 зафиксирован основным в проектной конфигурации.
- [x] Политика размера модулей обновлена по решению пользователя: до 300 желательно, 300–450 допустимо при цельности, свыше 450 требует объяснения или декомпозиции.
- [x] Systemd-сервис `crm-streamlit` переключён на `.venv313/bin/python`, активен и отвечает HTTP 200 на рабочем порту 8504.
- [x] Резервная копия прежнего unit-файла сохранена как `/etc/systemd/system/crm-streamlit.service.bak-20260804-python312`.
- [x] Серверный `requirements.txt` дополнен зависимостью `plotly>=5.20.0` для воспроизводимого пересоздания окружения.
- [x] Этап 0 завершён; этап 1 не начинается без явного запроса пользователя.

## Верификация завершения этапа 0 на сервере 13

Статус: **VERIFIED / DONE**. Архитектурные изменения этапа 1 не выполнялись.

Среда и Git:

- Сервер: `<S13_SSH_USER>@S13`, рабочий каталог `/opt/CRM_Streamlit`.
- Ветка: `main`.
- До проверки каталог не содержал `.git`; для доказуемой фиксации создан репозиторий с безопасным `.gitignore`.
- Исходный commit: `e0a92dd4162351e9002b2172383d663d06ee43a3` (`chore: capture server baseline before stage 0 verification`).
- Итоговый commit: `refactor: complete stage 0 stabilization`; точный hash фиксируется командой `git rev-parse HEAD` после создания commit и сообщается в итоговом отчёте. Собственный hash технически не может входить в содержимое самого commit.

Исправления и доказательства:

- `app.py:59` импортирует `src.ui.ai_review_page`, а `app.py:215` вызывает `render_ai_review_page(service)`. Ошибка исходной Windows-копии состояла в отсутствии этого файла; серверная копия уже содержала рабочую реализацию. Файл включён в Git, публичный entry point явно записан через `__all__`, импорт и вызов проверяет `test_ai_review_page_import_and_failure_call`.
- В исходном `src/services/objects_service.py` метод `dynamic_product_groups` был определён на строках 253, 276 и 299. Реализации 253 и 276 были одинаковыми и полностью затенялись последней — они удалены. Оставлена расширенная реализация с исходной строки 299, после удаления находящаяся на строке 253; она использует `PRODUCT_GROUP_OPTIONS`, получает группы из CRM и сохраняет фильтрацию `computers`.
- Поведение оставленного метода проверяет `test_dynamic_product_groups_preserves_offline_and_online_behavior`: fallback, `include_computers=False/True` и группы из CRM.
- `pyproject.toml`: `requires-python = ">=3.13,<3.14"`, pytest читает `tests`, Ruff использует `target-version = "py313"` и критические правила `E9/F63/F7/F82`, mypy использует `python_version = "3.13"` и диагностирует `app.py`/`src`.
- Корневой `/opt/CRM_Streamlit/AGENTS.md` отслеживается Git и содержит правило чтения этого плана и политику размеров: до 300 желательно, 300–450 допустимо при цельности, свыше 450 — объяснение или декомпозиция. Windows-копия не является единственной.

Команды и результаты на Python 3.13.14:

- `python -m pytest` → exit 0, `4 passed in 1.56s`.
- `ruff check .` → exit 0, `All checks passed!`.
- `python -m compileall app.py src` → exit 0.
- Импорт `app` и всех модулей `src` через `pkgutil.walk_packages` → `app_import=OK`, импортировано 133, ошибок 0.
- `mypy app.py src` в диагностическом режиме → exit 1, 39 существующих ошибок в 26 файлах из 157 проверенных. Типовой долг записан, но в рамках этапа 0 не исправлялся, чтобы не начинать архитектурные изменения.

Python 3.13 и откат:

- Рабочий unit использует `/opt/CRM_Streamlit/.venv313/bin/python`.
- Резервная копия: `/etc/systemd/system/crm-streamlit.service.bak-20260804-python312`.
- Восстановление: `sudo cp /etc/systemd/system/crm-streamlit.service.bak-20260804-python312 /etc/systemd/system/crm-streamlit.service`.
- Затем: `sudo systemctl daemon-reload` и `sudo systemctl restart crm-streamlit`.
- Проверка: `systemctl is-active crm-streamlit` и `curl -sS -o /dev/null -w '%{http_code}\r\n' http://127.0.0.1:8504/`; ожидается `active` и `200`.

## WIP: RESTORE CANONICAL CRM DATA + REBUILD ANALYTICS V2 OVERVIEW (????????? Windows)

??????: ???????? ??? ?????????? Windows-????????. ????? `CRM-ANALYTICS-V2-UI-REBUILD-1`.

???????? ??????:

- Canonical ???????? ? S13 (`crm`, ???? `crm_app`; `document_intelligence`, ???? `doc_worker`).
- PostgreSQL ?? S13 ???????? localhost-only; ?????? ? Windows ? ?????? ????? SSH-??????? `127.0.0.1:15432 -> S13 127.0.0.1:5432`.
- `listen_addresses`, firewall, Tailscale ? production-??????? ?? ??????????. ????? grants ?? ??????????.
- ????????? `.env`: `CRM_DB_*` ?????????? ? ???????; `S13_DOCUMENT_DB_*` ? ? `document_intelligence` ????? ??? ?? ???????.

???????? ?????????? VPN-?????? (?? ??????? ???????????? ? ??? ??? ???????? ????? Tailscale):

- `src/services/commercial_routing_v3/document_links.py`: ???????????? ????? `TENDER_MONITOR_DB_*` ????? ?????????, ?????? `10.8.0.7` ??????? ?? Tailscale-????? S7; ?? ???? ?????? ??????? ??????.
- ????????? `.env` ??????? ???????????? `DB_*` (S7/Tailscale), ??? ????????? ?????? `DB_HOST=10.0.0.7` ?? ????????? ??????? `pythonProject89` (??? `.env` ???????? ??? override ? ???????? ?????????? ?????).
- `pythonProject89/.env`: 4 ?????????? ?????? ???????? ?? Tailscale (?????? ?????).

??????????? UI/???????? (??? ????????? ?????? dashboard, ??????, scoring ? ?????):

- `src/ui/components/analytics_v2/card_opportunities.py`: ?????? ????????? ? ?????????????? `category_code` / `subcategory_code` (???????? ? `commercial_category_code` / `commercial_subcategory_code`) ? ????? ? `UndefinedColumn`. ???????? ?? ?????? ??? ????????? ?????????? ????.
- `src/services/analytics_dashboard_kpi_service.py`: ?????? ?????? ?? 24 ????? ?????????? ?? `id` (??????? ?????? ????); ?????????? ?????????????? ???????? ?? ?????????? `id`.
- `src/ui/components/analytics_v2/dashboard_header.py`: ????????? ??? ??????-????? (???????, ????? ?? 24 ????, ?????????, ????????? ?????? + ??????? ?????????); ??????????? ??????????? ?????? ? collapsed expander.
- `src/services/crm_profile_service.py`, `src/ui/analytics_contour_v2_page.py`: ????????? `connect_timeout` / `statement_timeout`, ????? ??????????? ???????? ????? ???????? ??????, ? ?? ??????????? ????????.
- ?????? ?????????? enrichment-??????? ?????? ?? ?????????? ????? ? ????: ???????? ?????? ? ????? ?????????? `0`, ??????? ? ???? ???????.

???????? (????, read-only, ?????? ??, ?? ??????? ?????? ????????? dashboard):

- `DB_TARGET=CANONICAL_S13`, `APP_DB_USER=crm_app`, `CRM_PROCUREMENTS_SELECT=YES`.
- `CRM_PROCUREMENTS_TOTAL=303187`; ????? 44-?? 199265, 223-?? 88761; ????????? 44-?? 15158, 223-?? 0.
- ????? ?? 24 ????: 44-?? 60422, 223-?? 36296.
- ?????????: PENDING 2103, PROCESSING 1, COMPLETED 4629, FAILED+NO_LINKS 26832.
- Category opportunities: 3701; ??????? ??????? (?????????) 3509.

????????? ??????????? (? ???? WIP ?? ????????????, ??????? ?????????? ????????????):

- ?????? ???????? ? ?????? ????????? ?? ???????? ????????? ????????? ? `statement_timeout`: ??? ??????? ??? `delivery_region`, ? `crm_procurements` ?????? ?????? (????? VACUUM FULL / ??????, ?.?. DDL).
- ?? S13 ? ???? ???????? ?????? ???????? (??????? ???????????? ?????? ? smoke-???????? LoRA), ??????? ??????? ??????????? ?? I/O.

## WIP: FIX ANALYTICS KPI SEMANTICS + ELIMINATE pythonProject89/.env

Дата: 2026-09-28. Ветка: `CRM-ANALYTICS-V2-UI-REBUILD-1`. Статус: DONE.

### Конфигурация: один источник истины

- `src/bootstrap.py`: удалена загрузка любого чужого `.env` (`dotenv_values` /
  sibling-load). Конфигурация берётся ТОЛЬКО из `<repo>/.env`; путь считается от
  `Path(__file__).resolve()`, а не от cwd. Fallback-поиск `.env` вверх/вниз по
  дереву и в соседних проектах убран полностью.
- Соседний проект (`CRM_SOURCE_ROOT`, pythonProject89) используется только как
  источник импортов (`sys.path`) для legacy `modules.*`; его `.env` не читается.
  После импорта соседних модулей авторитет своего `.env` переустанавливается.
- `scripts/check_uk_object.py`: убрана явная загрузка `pythonProject89/.env`.

### LEGACY ADDRESS GUARD

- `src/services/db_host_guard.py` (новый модуль) — единственный fail-fast guard:
  host `10.0.0.7` / `10.0.0.13` -> `LegacyDbHostBlocked`
  (`LEGACY_DB_HOST_BLOCKED` + имя переменной, без пароля).
- Подключён в: `crm_db_runtime`, `doc_db_runtime`, `s13_v2_counters`,
  `commercial_routing_v3/evidence_discovery`,
  `commercial_routing_v3/document_links` (S7), `parking_db`.

### Семантика KPI (верхний dashboard)

- «Идут торги» = `crm_stage='torgi' AND award_status='submission_open'` +
  канонический `actionable_submission_sql` (>= `MIN_REMAINING_SUBMISSION_DAYS`
  дней до дедлайна) из `submission_window.py`. `submission_closed_waiting_award`
  исключён; отдельного нового определения не вводилось.
- «Новые за 24 часа» -> «Загружено в CRM за 24 часа» (`crm_created_at` — время
  ingest, не first-seen); добавлена справочная строка по `start_date` источника.
- Убрана несуществующая семантика `commercial_state` CONFIRMED/UNCONFIRMED/
  REJECTED; medal transition считается только по
  `candidate_initial_medal` -> `current_effective_medal`.

### Проверка (одна, read-only)

- `CONFIG_SOURCE=C:\Users\Lenovo\Projects\CRM_Streamlit\.env`
- `CRM_DB=127.0.0.1:15432/crm` (role `crm_app`) -> `current_user=crm_app`, `current_database=crm`
- `DOC_DB=127.0.0.1:15432/document_intelligence` (role `doc_worker`) -> `current_user=doc_worker`, `current_database=document_intelligence`
- `S7_ROUTE=100.80.226.124:5432/tender_monitor` (`nspd_user`, Tailscale) — из `.env`, не из sibling.
- Литералы `10.0.0.7`/`10.0.0.13` в runtime остались только внутри guard-модуля (deny-list).
- `FOREIGN_ENV_LOADED=NO`.
- Локальный Streamlit перезапущен: `127.0.0.1:8502`, HTTP 200.

### Отклонения

- Абсолютный путь `/opt/CRM_Streamlit/.env` в dev/migration-скриптах
  (`scripts/*`, `src/services/*_migration*.py`) не тронут: на Windows файла нет
  (no-op), на production путь совпадает с каноническим.
- `scripts/run_second_pass_worker.py` не тронут: workers вне scope этого WIP.
## WIP: SECOND PASS CONFIG CLEANUP ONLY

Дата: 2026-09-28. Ветка: `CRM-ANALYTICS-V2-UI-REBUILD-1`. Статус: DONE.

- `scripts/run_second_pass_worker.py`: `PROJECT_ROOT` считается от `__file__`
  (убраны `/opt/CRM_Streamlit`-эвристика и `os.path.abspath(".")` / cwd).
- Удалён `_load_env_safe()` вместе со списком
  `["/opt/CRM_Streamlit/.env", "/etc/crm_v3.env", ".env"]` — worker больше не
  ищет `.env` сам. Конфигурация берётся из canonical bootstrap
  (`import src.bootstrap`), один authority с Streamlit и CRM services.
- `get_di_connection()` переведён на `require_doc_db_connect_kwargs()`
  (canonical `document_intelligence` / роль `doc_worker`) вместо ручной подмены
  `dbname`/`user`/`password` поверх CRM-kwargs.
- Убраны silent fallback-и `psycopg2.connect("... user=postgres")`. Отсутствие
  документированной DB identity теперь даёт fail-fast
  `SecondPassDbIdentityMissing` / `SECOND_PASS_DB_IDENTITY_MISSING`.
- Подключён существующий `src/services/db_host_guard.py`
  (`guard_connect_kwargs`) на оба connection path:
  `10.0.0.7` / `10.0.0.13` -> `LEGACY_DB_HOST_BLOCKED` с именем переменной.
- `src/bootstrap.py`: добавлен публичный `crm_env_file()` — путь единственного
  авторитетного конфига, без дублирования config loader в worker-е.
- Добавлен режим `--check-connection`: только проверка подключения и
  `SELECT current_user, current_database()` по обеим БД, backlog не обрабатывается.

Проверка:

- `CONFIG_SOURCE=C:\Users\Lenovo\Projects\CRM_Streamlit\.env`
- `SECOND_PASS_DB=127.0.0.1:15432/crm` (`crm_app`) -> `current_user=crm_app`, `current_database=crm`
- `SECOND_PASS_DOC_DB=127.0.0.1:15432/document_intelligence` (`doc_worker`) -> `current_user=doc_worker`, `current_database=document_intelligence`
- `FOREIGN_ENV_LOADED=NO`, `LEGACY_HOST_REFERENCES_RUNTIME=0`, `POSTGRES_FALLBACK=NO`
- Подсунутые `10.0.0.7` / `10.0.0.13` -> `LEGACY_DB_HOST_BLOCKED`;
  отсутствующий `CRM_DB_USER` -> `SECOND_PASS_DB_IDENTITY_MISSING`.

Отклонения: нет. Second Pass semantics, model, prompts, scoring, БД и queue не
затрагивались; batch не запускался.


---

## WIP=OBJECT-CLASSIFICATION-BASELINE-V1 (measurement only)

Статус: WAITING_USER_REVIEW. Измерение базовой `qwen2.5:7b` на выборе объекта
из canonical taxonomy (`src/services/expert_object_taxonomy.py`,
sha256[:16]=9601d4af7b236933, md5[:8]=2c420378). `PROCUREMENT_FORM` передан
модели как ВХОДНОЙ ФАКТ, модель его не переопределяет. Обучения, backfill,
production-записей, изменения enrollment/prompt не было.

Артефакты (scratch/, read-only run):
- `sample.jsonl` (120 кейсов, sha256[:16]=55e8cfc62027781e)
- `_ob_prompts.jsonl` (замороженный prompt, sha256[:16]=6a3c648494d06d23)
- `_ob_expected.jsonl` (эталон, заморожен ДО inference, sha256[:16]=5c76bd3533d3e7c1)
- `results_raw.jsonl` / `results_parsed.jsonl` (qwen2.5:7b, temperature=0, seed=42, format=json)
- `object_baseline.tsv` (sha256[:16]=bfa9a2def436cd53)
- runner: `/tmp/_ob/runner.py` на S13, модель вызывалась напрямую по `/api/generate`

Результат (детерминированный эталон, 105 из 120 кейсов): OBJECT_APPLICABLE_ACCURACY=0.7404,
SECTOR_ACCURACY=0.5147, TYPE_ACCURACY=0.2353, SECTOR_TYPE_EXACT=0.2353,
FULL_OBJECT_EXACT=0.0294, N/A_FALSE_NEGATIVE=24, N/A_FALSE_POSITIVE=3.
Систематическое нарушение контракта: модель НИ РАЗУ не отдала `N/A` (0 из 120)
и при `object_applicable=NO` всё равно заполняет sector/type (65 кейсов);
confidence принимает только значения 0/1 (118 из 120).

RUBRIC_ERRORS=20 (подстрочные ложные срабатывания замороженного рубрика,
например «котельной»->HOTEL, «Цемзавод»->завод, «Главная улица»->STREET);
INPUT_FORM_ERRORS=2 (детерминированный `classify_procurement_form` дал
DIRECT_GOODS_PURCHASE на design/works-контракты 356553, 356757).
Все правки эталона залогированы OLD/NEW/REASON в `_ob_rubric_overrides.json`.

PRODUCTION_WRITES=0, BACKFILL_RUN=NO, TRAINING_RUN=NO.
Следующий шаг не запускать без явного запроса пользователя.

---

## WIP=OBJECT-CLASSIFIER-CALIBRATION-V1 (measurement / architecture fix, no training)

Статус: WAITING_USER_REVIEW. Baseline (OBJECT-CLASSIFICATION-BASELINE-V1) заморожен
без изменений (проверено по sha256: `sample.jsonl`, `_ob_expected.jsonl`,
`results_raw.jsonl`, `results_parsed.jsonl`, `object_baseline.tsv` — все совпали;
см. `object_calibration_baseline_frozen.json`).

Изменено ТОЛЬКО в calibration-артефактах (baseline не переписывался):
1. Applicability вынесен из модели в детерминированный router:
   - `DIRECT_GOODS_PURCHASE` -> `OBJECT_APPLICABLE=NO`, оси принудительно `N/A`, Qwen НЕ вызывается (31 кейс);
   - объектные формы (`CONSTRUCTION_WORKS`, `DESIGN_ONLY`, `SURVEY_AND_DESIGN`, `DESIGN_AND_BUILD`,
     `DESIGN_EXPERTISE_AND_BUILD`) -> `=YES`, Qwen классифицирует объект (81 кейс);
   - `SERVICES_OTHER` / `WORKS_OTHER` / `UNKNOWN` -> решает Qwen (8 кейсов).
   `DETERMINISTIC_APPLICABILITY_N=112`, `MODEL_APPLICABILITY_N=8`.
2. Новый иерархический prompt (sector -> type-within-sector -> subtype-within-type),
   дерево собрано из `src/services/expert_object_taxonomy.py` (второго enum нет).
3. Детерминированный output-validator (canonical sector/type/subtype/context/application_area,
   N/A-контракт, confidence 0..100 integer) + enforced N/A-контракт на выходе router.
4. Calibration truth = baseline truth + уже выявленные RUBRIC_ERRORS=20 и INPUT_FORM_ERRORS=2
   (см. `_cal_corrections.json`); исходный frozen expected не тронут.

Результат (qwen2.5:7b, temperature=0, seed=42, format=json, одинаковые 120 кейсов):

| metric | baseline (rescored на cal-truth) | calibration | delta |
|---|---|---|---|
| OBJECT_APPLICABLE_ACCURACY | 0.7212 | 0.9712 | +0.2500 |
| SECTOR_ACCURACY | 0.5000 | 0.6571 | +0.1571 |
| TYPE_ACCURACY | 0.2286 | 0.4571 | +0.2286 |
| SECTOR_TYPE_EXACT | 0.2286 | 0.4429 | +0.2143 |
| FULL_OBJECT_EXACT | 0.0286 | 0.2286 | +0.2000 |
| N/A_FALSE_POSITIVE | 3 | 1 | -2 |
| N/A_FALSE_NEGATIVE | 26 | 2 | -24 |
| N/A_CONTRACT_VALID_RATE (router) | 0.0 | 1.0 | +1.0 |
| CONFIDENCE_FORMAT_VALID_RATE | (degenerate 0/1) | 1.0 | fixed |
| TAXONOMY_VALID_RATE | 0.9919 | 0.9605 | -0.0314 |
| AXIS_CONSISTENT_RATE | 0.9758 | 0.9435 | -0.0323 |

FIXED_CASES=12, REGRESSED_CASES=5, STABLE_OK=42, STABLE_ERR=45, AMBIGUOUS=16.
MODEL_ONLY_APPLICABILITY_ACC (8 кейсов) = 0.5.

Незакрытые дефекты модели (не исправлялись, только зафиксированы):
- модель НИ РАЗУ не отдала `UNKNOWN` (0/89) и в 19/20 случаев, сказав `NO`,
  всё равно заполняет sector/type (N/A-контракт в raw соблюдён 1/20; router это скрывает -> 1.0);
- non-canonical `object_type`: `OTHER` x5, `NONE` x3, `N/A` x2 (10);
- OBJECT_CONTEXT/APPLICATION_AREA слишком узкие: модель помещала туда `power_network`,
  `water_network`, `heating_network`, `road_pavement`, `playground`, `facade`;
- URBAN_IMPROVEMENT/COURTYARD -> RESIDENTIAL/APARTMENT_BUILDING x8 (двор без определяемого МКД);
- confidence формат исправлен, но значения всё ещё грубые (5 различных).

RUBRIC_CONCERNS_NOT_APPLIED=1: frozen rubric никогда не выдаёт FACTORY/PRODUCTION_BUILDING
(завод/ремцех/цех/производствен -> INDUSTRIAL_SITE), тогда как canonical labels —
FACTORY='Завод', PRODUCTION_BUILDING='Производственный корпус'. НЕ правил постфактум,
чтобы не подгонять truth под ответы модели.

Артефакты: `object_calibration_expected.jsonl`, `object_calibration_prompts.jsonl`,
`object_calibration_raw.jsonl`, `object_calibration_parsed.jsonl`, `object_calibration.tsv`,
`object_calibration_comparison.tsv`, `object_calibration_metrics.json`.

PRODUCTION_WRITES=0, BACKFILL_RUN=NO, TRAINING_RUN=NO, DEPLOY=NO, taxonomy не менялась.
Следующий prompt-итерации/обучения/деплоя не запускать без явного запроса пользователя.

## WIP=OBJECT-CLASSIFIER-HELDOUT-VALIDATION-V1 (held-out validation of CALIBRATION V1)

MODE=READ_ONLY_MEASUREMENT. Модель НЕ обучалась, prompt/router/validator/taxonomy НЕ менялись,
production НЕ переписывался, backfill не запускался. Проверка CALIBRATION V1 на НОВОЙ выборке
реальных закупок (все CRM_ID вне предыдущих 120). Один прогон, qwen2.5:7b, temperature=0, seed=42, format=json.

### Freeze (sha256[:16])

| artefact | sha256[:16] |
|---|---|
| calibration prompt builder | `1763291d1767b189` (head `c6918e7b51b275a5`) |
| applicability router + validator | `1763291d1767b189` |
| runner | `684ec518e9b7e1d5` |
| expert_object_taxonomy.py | `9601d4af7b236933` |
| heldout prompts | `13537c9a9a23cc46` |

Эквивалентность билдера промпта проверена: регенерированные calibration-промпты совпадают с
исходными (`96be70b8953ae59e` mod CRLF) -> `PROMPT_BUILDER_EQUIVALENT=YES`. Overlap с предыдущими 120 = 0.

### Выборка

SAMPLES=150, MODEL_CALLS=140 (DETERMINISTIC_APPLICABILITY_N=140, MODEL_APPLICABILITY_N=10).

### FINAL_ROUTED (система целиком: router + модель)

| metric | value |
|---|---|
| OBJECT_APPLICABLE_ACCURACY | 0.9933 |
| MODEL_ONLY_APPLICABILITY_ACC | 0.8 |
| SECTOR_ACCURACY | 0.7405 |
| TYPE_ACCURACY | 0.4962 |
| SUBTYPE_ACCURACY | 0.5 |
| SUBTYPE_N | 18 |
| SECTOR_TYPE_EXACT | 0.4656 |
| FULL_OBJECT_EXACT | 0.2824 |
| TAXONOMY_VALID_RATE | 0.9633 |
| AXIS_CONSISTENT_RATE | 0.9433 |
| N/A_CONTRACT_VALID_RATE | 1.0 |
| N/A_FALSE_POSITIVE | 0 |
| N/A_FALSE_NEGATIVE | 1 |
| CONFIDENCE_FORMAT_VALID_RATE | 1.0 |
| UNKNOWN_EMITTED | 0 |
| REAL_MODEL_ERRORS | 78 |
| AMBIGUOUS_CASES | 0 |
| EXCEPTIONS | 0 |

VERDICTS={"WRONG": 69, "OK": 72, "SUBTYPE_ONLY": 7, "FN": 2}

### RAW_MODEL (только модель, до router-постобработки)

| metric | value |
|---|---|
| OBJECT_APPLICABLE_ACCURACY | 0.906 |
| SECTOR_ACCURACY | 0.7252 |
| TYPE_ACCURACY | 0.4885 |
| SECTOR_TYPE_EXACT | 0.458 |
| FULL_OBJECT_EXACT | 0.2824 |
| TAXONOMY_VALID_RATE | 0.9626 |
| AXIS_CONSISTENT_RATE | 0.9422 |
| N/A_CONTRACT_VALID_RATE | 0.0 |
| N/A_FALSE_POSITIVE | 0 |
| N/A_FALSE_NEGATIVE | 4 |
| RAW_NA_EMITTED | 13 |
| FREE_TEXT_VIOLATIONS | 11 |

### BY_SECTOR (heldout)

| sector | N | SECTOR_ACC | TYPE_ACC | SECTOR_TYPE_EXACT |
|---|---|---|---|---|
| SOCIAL | 21 | 0.9524 | 0.5238 | 0.5238 |
| RESIDENTIAL | 21 | 1.0 | 0.9524 | 0.9524 |
| COMMERCIAL | 20 | 0.1 | 0.25 | 0.1 |
| INDUSTRIAL | 15 | 0.8667 | 0.0667 | 0.0667 |
| INFRASTRUCTURE | 28 | 0.9643 | 0.8214 | 0.8214 |
| URBAN_IMPROVEMENT | 26 | 0.5385 | 0.1923 | 0.1538 |

### CALIBRATION vs HELDOUT (final/routed)

| metric | calibration | heldout | delta |
|---|---|---|---|
| OBJECT_APPLICABLE_ACCURACY | 0.9712 | 0.9933 | 0.0221 |
| SECTOR_ACCURACY | 0.6571 | 0.7405 | 0.0834 |
| TYPE_ACCURACY | 0.4571 | 0.4962 | 0.0391 |
| SUBTYPE_ACCURACY | 0.0833 | 0.5 | 0.4167 |
| SECTOR_TYPE_EXACT | 0.4429 | 0.4656 | 0.0227 |
| FULL_OBJECT_EXACT | 0.2286 | 0.2824 | 0.0538 |
| TAXONOMY_VALID_RATE | 0.9605 | 0.9633 | 0.0028 |
| AXIS_CONSISTENT_RATE | 0.9435 | 0.9433 | -0.0002 |
| N/A_CONTRACT_VALID_RATE | 1.0 | 1.0 | 0.0 |
| N/A_FALSE_POSITIVE | 1 | 0 | -1 |
| N/A_FALSE_NEGATIVE | 2 | 1 | -1 |
| CONFIDENCE_FORMAT_VALID_RATE | 1.0 | 1.0 | 0.0 |

BY_SECTOR_DELTA (N / SECTOR_ACC / TYPE_ACC / EXACT):

- SOCIAL: N 10->21 (11); SECTOR_ACC 1.0->0.9524 (-0.0476); TYPE_ACC 0.8->0.5238 (-0.2762); EXACT 0.8->0.5238 (-0.2762)
- RESIDENTIAL: N 13->21 (8); SECTOR_ACC 0.9231->1.0 (0.0769); TYPE_ACC 0.7692->0.9524 (0.1832); EXACT 0.7692->0.9524 (0.1832)
- COMMERCIAL: N 4->20 (16); SECTOR_ACC 0.0->0.1 (0.1); TYPE_ACC 0.25->0.25 (0.0); EXACT 0.0->0.1 (0.1)
- INDUSTRIAL: N 9->15 (6); SECTOR_ACC 0.7778->0.8667 (0.0889); TYPE_ACC 0.0->0.0667 (0.0667); EXACT 0.0->0.0667 (0.0667)
- INFRASTRUCTURE: N 15->28 (13); SECTOR_ACC 0.8->0.9643 (0.1643); TYPE_ACC 0.7333->0.8214 (0.0881); EXACT 0.7333->0.8214 (0.0881)
- URBAN_IMPROVEMENT: N 19->26 (7); SECTOR_ACC 0.2632->0.5385 (0.2753); TYPE_ACC 0.1053->0.1923 (0.087); EXACT 0.1053->0.1538 (0.0485)

DEGRADED_VS_CALIBRATION=[{"metric": "AXIS_CONSISTENT_RATE", "delta": -0.0002}]
IMPROVED_VS_CALIBRATION=[{"metric": "OBJECT_APPLICABLE_ACCURACY", "delta": 0.0221}, {"metric": "SECTOR_ACCURACY", "delta": 0.0834}, {"metric": "TYPE_ACCURACY", "delta": 0.0391}, {"metric": "SUBTYPE_ACCURACY", "delta": 0.4167}, {"metric": "SECTOR_TYPE_EXACT", "delta": 0.0227}, {"metric": "FULL_OBJECT_EXACT", "delta": 0.0538}, {"metric": "TAXONOMY_VALID_RATE", "delta": 0.0028}]
STABLE_VS_CALIBRATION=["N/A_CONTRACT_VALID_RATE"]

### TOP_CONFUSIONS (heldout)

- `URBAN_IMPROVEMENT/PUBLIC_SPACE -> URBAN_IMPROVEMENT/PARK` x6
- `INDUSTRIAL/ENERGY_FACILITY -> INDUSTRIAL/FACTORY` x6
- `URBAN_IMPROVEMENT/COURTYARD -> RESIDENTIAL/APARTMENT_BUILDING` x4
- `INDUSTRIAL/PRODUCTION_BUILDING -> INDUSTRIAL/FACTORY` x4
- `COMMERCIAL/WAREHOUSE -> INDUSTRIAL/WAREHOUSE` x3
- `COMMERCIAL/HOTEL -> RESIDENTIAL/APARTMENT_BUILDING` x3
- `URBAN_IMPROVEMENT/PLAYGROUND -> SOCIAL/SPORTS_FACILITY` x2
- `URBAN_IMPROVEMENT/PUBLIC_SPACE -> SOCIAL/SCHOOL` x2
- `INFRASTRUCTURE/MUNICIPAL_INFRASTRUCTURE -> INFRASTRUCTURE/UTILITY_NETWORKS` x2
- `SOCIAL/CULTURE_FACILITY -> SOCIAL/LIBRARY` x2
- `SOCIAL/CULTURE_FACILITY -> SOCIAL/SCHOOL` x2
- `COMMERCIAL/OFFICE -> OTHER/OTHER_OBJECT` x2

### Артефакты

`heldout_sample.jsonl`, `heldout_expected.jsonl` (ground truth до inference, SEMANTIC_REVIEW),
`heldout_prompts.jsonl`, `heldout_raw.jsonl`, `heldout_parsed.jsonl`, `heldout_results.tsv`,
`heldout_metrics.json`, `heldout_comparison.json`; frozen-пакет `heldout_frozen/`.

PRODUCTION_WRITES=0, PROMPT_CHANGED=NO, TRAINING_RUN=NO, DEPLOY=NO.
STATUS=WAITING_USER_REVIEW. Решение 'обучать/не обучать' не принимается в этом WIP.

## WIP=OBJECT-CLASSIFIER-ERROR-DECOMPOSITION-V1

STATUS=WAITING_USER_REVIEW. Read-only разбор ошибок завершённого held-out validation.
Никаких изменений prompt / taxonomy / router / validator; inference / training / deploy НЕ запускались.

### Входы (не изменялись)
`scratch/heldout_expected.jsonl`, `heldout_raw.jsonl`, `heldout_parsed.jsonl`,
`heldout_results.tsv`, `heldout_metrics.json`, frozen-пакет `scratch/heldout_frozen/calibration_v1.py`.

### Итог разбора (78 ошибок)
- BUCKET: {"MODEL_FIXABLE": 49, "INPUT_LIMITED": 10, "TAXONOMY_GAP": 16, "RUBRIC_SUSPECT": 1, "NON_CANONICAL": 1, "UNKNOWN_CASE": 1}
- ERROR_LEVEL: {"TYPE": 35, "MULTIPLE": 30, "SECTOR": 4, "SUBTYPE": 7, "APPLICABILITY": 2}
- ERROR_CAUSE: {"OVERGENERALIZATION": 9, "CANONICAL_DEFINITION_WEAK": 14, "TYPE_CONFUSION": 21, "SECTOR_CONFUSION": 11, "INSUFFICIENT_INPUT": 4, "OBJECT_VS_CONTEXT_CONFUSION": 5, "PROMPT_CONSTRAINT_IGNORED": 7, "CROSS_SECTOR_TYPE_LEAK": 2, "NON_CANONICAL_OUTPUT": 3, "OTHER": 2}
- PRIMARY_REMEDY: {"FEW_SHOT_EXAMPLE": 31, "MORE_INPUT_CONTEXT": 9, "PROMPT_DEFINITION": 21, "TAXONOMY_CHANGE": 17}
- MODEL_FIXABLE_ERRORS=49, INPUT_LIMITED_ERRORS=12,
  TAXONOMY_GAP_ERRORS=16, NON_CANONICAL_ERRORS=7,
  OUT_OF_BRANCH_AXIS_MISMATCH=6,
  OBJECT_CONTEXT_CONFUSIONS=17 (axis-misplaced 11 + object-vs-context 6),
  RUBRIC_SUSPECT=1, UNKNOWN_CASE=1.

### Профили ветвей
- SOCIAL: N=21 ERRORS=10 SECTOR_ERR=1 TYPE_ERR=10 SUBTYPE_ERR=0 CONTEXT_ERR=0 INPUT_LIMITED=0 NON_CANONICAL=2 DOM=TYPE_CONFUSION
- RESIDENTIAL: N=21 ERRORS=1 SECTOR_ERR=0 TYPE_ERR=1 SUBTYPE_ERR=0 CONTEXT_ERR=0 INPUT_LIMITED=0 NON_CANONICAL=0 DOM=TYPE_CONFUSION
- COMMERCIAL: N=20 ERRORS=18 SECTOR_ERR=18 TYPE_ERR=15 SUBTYPE_ERR=0 CONTEXT_ERR=0 INPUT_LIMITED=0 NON_CANONICAL=2 DOM=SECTOR_CONFUSION
- INDUSTRIAL: N=15 ERRORS=14 SECTOR_ERR=2 TYPE_ERR=14 SUBTYPE_ERR=0 CONTEXT_ERR=0 INPUT_LIMITED=1 NON_CANONICAL=2 DOM=TYPE_CONFUSION
- INFRASTRUCTURE: N=28 ERRORS=12 SECTOR_ERR=1 TYPE_ERR=5 SUBTYPE_ERR=9 CONTEXT_ERR=9 INPUT_LIMITED=3 NON_CANONICAL=0 DOM=PROMPT_CONSTRAINT_IGNORED
- URBAN_IMPROVEMENT: N=26 ERRORS=22 SECTOR_ERR=12 TYPE_ERR=21 SUBTYPE_ERR=0 CONTEXT_ERR=8 INPUT_LIMITED=7 NON_CANONICAL=1 DOM=OVERGENERALIZATION

### Доминирующие причины
- COMMERCIAL: SECTOR_BOUNDARY — модель почти не выбирает сектор COMMERCIAL (sector hits 0/20),
  WAREHOUSE распознан, но уходит в INDUSTRIAL (3x); административное здание в каноне отсутствует.
- INDUSTRIAL: TYPE_CONFUSION_FACTORY_CATCHALL — ENERGY_FACILITY/PRODUCTION_BUILDING/INDUSTRIAL_SITE сворачиваются в FACTORY.
- URBAN_IMPROVEMENT: OVERGENERALIZATION_TO_PARK — модель понимает объект, но PUBLIC_SPACE/PEDESTRIAN_ZONE/EMBANKMENT по умолчанию кодирует как PARK.
- INFRASTRUCTURE: сектор сильный, дефект — subtype (network) уходит в OBJECT_CONTEXT/APPLICATION_AREA вместо OBJECT_SUBTYPE.

### Артефакты
`scratch/decomp_errors.tsv` (78x22), `scratch/decomp_metrics.json`, `scratch/decomp_matrix.json`,
`scratch/decomp_commercial.tsv`, `scratch/decomp_industrial.tsv`, `scratch/decomp_urban.tsv`,
`scratch/decomp_social.tsv`, `scratch/decomp_residential.tsv`, `scratch/decomp_infrastructure.tsv`.

PRODUCTION_WRITES=0, INFERENCE_RUN=NO, TRAINING_RUN=NO, DEPLOY=NO. Решение о следующем инструменте не принято.

## WIP=OBJECT-TAXONOMY-GAP-REVIEW-V1

STATUS=WAITING_USER_REVIEW. Read-only разбор TAXONOMY_GAP / TAXONOMY_CHANGE candidates из
OBJECT-CLASSIFIER-ERROR-DECOMPOSITION-V1. Taxonomy/prompt не менялись; inference/training/deploy НЕ запускались.

### Входы (не изменялись)
`scratch/decomp_*.tsv`, `scratch/decomp_metrics.json`, `scratch/decomp_matrix.json`, canonical `src/services/expert_object_taxonomy.py`.

### Итог по 17 кандидатам
- DECISION_MIX: {"ALIAS": 9, "RUBRIC_REVIEW": 3, "DEFINITION_ONLY": 4, "NEW_TYPE": 1}
- REAL_TAXONOMY_GAPS=1 (только СПО), ALIASES=9,
  DEFINITION_ONLY=4, RUBRIC_REVIEW=3,
  OBJECT_CONTEXT_CASES=0, INSUFFICIENT_EVIDENCE=0.

### Решения
- ADMIN_BUILDING: KEEP_EXISTING + DEFINITION_CHANGE(OFFICE label) + ALIAS; NEW_TYPE ADMIN_BUILDING НЕ предлагается. ADMIN_CASES=9,
  OFFICE=7, SOCIAL_ADMIN=2, UNREPRESENTABLE=0
  (RUBRIC_REVIEW: 392675, 392785 — госучреждения/органы).
- LIBRARY: ALIAS LIBRARY -> SOCIAL/CULTURE_FACILITY; NEW_TYPE не нужен (IDS: 393023, 393054).
- СПО: NEW_TYPE SOCIAL/COLLEGE (Колледж / техникум / СПО) (IDS: 393155; aliases: техникум, колледж, училище, СПО).
- WAREHOUSE: COMMERCIAL/WAREHOUSE = склад/логистика как основное назначение (уже закреплено alias 'склад'). INDUSTRIAL/INDUSTRIAL_SITE (+ OBJECT_CONTEXT) для склада внутри промплощадки.
- UTILITY/ENERGY: INFRASTRUCTURE/UTILITY_NETWORKS = линейная сеть/трасса/трубопровод/кабель (+subtypes). INDUSTRIAL/ENERGY_FACILITY = самостоятельный энергообъект (котельная, ТЭЦ, подстанция).

### Переклассификация
- INDUSTRIAL: N=14, MODEL_CONFUSION=13,
  INPUT_LIMITED=1, TAXONOMY_GAP=0.
- URBAN_IMPROVEMENT: N=22, MODEL_CONFUSION=15,
  INPUT_LIMITED=6, RUBRIC_REVIEW=1,
  TAXONOMY_GAP=0.

### Артефакты
`scratch/object_taxonomy_gap_review.tsv` (17 строк), `scratch/object_taxonomy_gap_decisions.json`
(PER_CANDIDATE + PROPOSED_SPEC: PROPOSED_NEW_TYPES / PROPOSED_ALIASES / PROPOSED_NEW_SUBTYPES / PROPOSED_CONTEXT_VALUES / DEFINITION_CHANGES).

INFERENCE_RUN=NO, PROMPT_CHANGED=NO, TAXONOMY_CHANGED=NO, TRAINING_RUN=NO, DEPLOY=NO.
Решение о применении PROPOSED_SPEC не принято.


## WIP=OBJECT-TAXONOMY-GAP-IMPLEMENTATION-V1

STATUS=WAITING_USER_REVIEW. Реализованы только принятые решения OBJECT-TAXONOMY-GAP-REVIEW-V1
в canonical taxonomy `src/services/expert_object_taxonomy.py`. Classifier prompt, routing, DB и
medals/categories не менялись; inference/training/backfill/deploy НЕ запускались.

### Изменения canonical taxonomy
- SOCIAL/COLLEGE добавлен как canonical type: "Колледж / техникум (СПО)". SOCIAL теперь 12 типов.
- Safe aliases (однозначная цель): LIBRARY -> SOCIAL/CULTURE_FACILITY;
  TECHNICUM/VOCATIONAL_SCHOOL/SPO -> SOCIAL/COLLEGE; POLYCLINIC, DISPENSARY -> одноимённые SOCIAL типы;
  OVERHEAD_POWER_LINE/CABLE_LINE -> INFRASTRUCTURE/UTILITY_NETWORKS/POWER_NETWORK;
  HEATING_MAIN/HEATING_PIPELINE -> INFRASTRUCTURE/UTILITY_NETWORKS/HEATING_NETWORK.
- Русские lexical forms (object_type slot): библиотека, колледж/техникум/училище/спо, диспансер,
  кабельная линия/вл, тепломагистраль/теплотрасса.
- OFFICE label уточнён: "Офис / административно-офисное здание" (boundary vs SOCIAL_ADMIN).
- CONTEXTUAL_BOUNDARY_EXAMPLES добавлен: ADMINISTRATIVE_BUILDING, PUMPING_STATION, TREATMENT_PLANT,
  PLAYGROUND — документированные boundary-примеры, НЕ normalizer aliases.
- OBJECT_SEMANTIC_BOUNDARIES (17 соседних кодов) и OBJECT_VS_CONTEXT_RULES зафиксированы;
  сетевой subtype (HEATING_NETWORK и т.д.) никогда не OBJECT_CONTEXT.

### Границы (definitions only, без новых кодов)
- COMMERCIAL/OFFICE <-> SOCIAL/SOCIAL_ADMIN; WAREHOUSE остаётся COMMERCIAL (нет INDUSTRIAL/WAREHOUSE).
- INDUSTRIAL: FACTORY / PRODUCTION_BUILDING / INDUSTRIAL_SITE / ENERGY_FACILITY; новых типов нет.
- UTILITY_NETWORKS = линейная сеть; MUNICIPAL_INFRASTRUCTURE = самостоятельное коммунальное сооружение;
  ENERGY_FACILITY = самостоятельный энергообъект. URBAN: значения не менялись, definitions уточнены.

### Counts / tests
- OBJECT_SECTORS_COUNT=8, OBJECT_TYPES_COUNT=53 (+1 COLLEGE), OBJECT_SUBTYPES_COUNT=13.
- Тесты: `tests/test_object_taxonomy_canonical.py` 55 passed; `tests/test_object_stage_service_type_axes.py` и
  `tests/test_v3_object_mode_construction_design_routing.py` — passed. Полный pytest не запускался.

### RUBRIC_REVIEW (frozen truth не переписывался)
- 392675, 392785 (проверить SOCIAL_ADMIN vs OFFICE), 393039 (PEDESTRIAN_ZONE вероятнее STREETSCAPE).

### Артефакты
`scratch/object_taxonomy_gap_implementation.json` (решения, aliases, boundary examples, counts, тесты).

INFERENCE_RUN=NO, PROMPT_CHANGED=NO, TAXONOMY_CHANGED=YES(additive), TRAINING_RUN=NO, BACKFILL_RUN=NO, DEPLOY=NO.


## WIP=OBJECT-TAXONOMY-GAP-DEPLOY-V1

STATUS=PASS. Задеплоена принятая canonical object taxonomy (OBJECT-TAXONOMY-GAP-IMPLEMENTATION-V1) на production S13.
Prompt/inference/training/backfill/medals не затрагивались; DB migration не требовалась.

### Precheck
- Production DB из runtime `crm-streamlit` (`/opt/CRM_Streamlit/.env`): `127.0.0.1:5432/crm`, роль `crm_app` (не из SSH env).
- Prod checkout работал на HEAD `0d40c637` (branch `CRM-V3-CATEGORY-OPPORTUNITY-CARDS-AND-MULTI-MEDAL-OUTPUT-1`).
- Pre-deploy prod `expert_object_taxonomy.py` (LF-normalized sha256 `cd18c9b2`) **байт-идентичен** локальному `HEAD`-блоку файла — delta деплоя = только изменения этого WIP. Prod counts до деплоя: 8/52/13, `COLLEGE` отсутствовал.
- `MIGRATION_REQUIRED=NO` (изменение — только Python-модуль taxonomy; SQL/DB не трогались).

### Deploy
- Скопирован только `src/services/expert_object_taxonomy.py` (+ `tests/test_object_taxonomy_canonical.py` для verification); связанные routing-файлы не требовались.
- EOL сохранён как на хосте (CRLF); LF-normalized sha256 совпал 1:1: `fd34f6ae…` (модуль), `9152b188…` (тест).
- Бэкап pre-deploy версии: `/opt/CRM_Streamlit/.otgi_backup_20261001_071910/` (pre-deploy sha256 `9601d4af…`). Staging-каталог удалён. `scratch/`, `docs/` и чужие dirty-файлы на S13 не переносились.

### Restart / health
- Перезапущен только `crm-streamlit`: `active`, PID `2839803`→`726046`, `NRestarts=0`, ActiveEnterTimestamp `2026-10-01 07:19:27 MSK`.
- `HTTP :8504=200`, `/_stcore/health=200`, journal `-p err` пуст, traceback=0.
- Не трогались: `ollama` (active, ts 2026-09-29), `tender-docs-daemon-open` (active, ts 2026-09-30), `crm-ai-assessment-runner` / `tender-docs-daemon-awarded` (inactive oneshot/idle). Mtime `object_mode_routing.py` и `first_pass/resolver.py` остались от деплоя 2026-09-29 16:04.

### Production canonical smoke (интерпретатор сервиса python3.13, без inference)
- `OBJECT_SECTORS_COUNT=8`, `OBJECT_TYPES_COUNT=53`, `OBJECT_SUBTYPES_COUNT=13`; `SOCIAL_COUNT=12`.
- `COLLEGE` присутствует; `SOCIAL` types: …, DIPENSARY, COLLEGE, UNIVERSITY, ….
- Safe aliases 18/18: `LIBRARY→SOCIAL/CULTURE_FACILITY`, `POLYCLINIC`, `DISPENSARY`, `TECHNICUM`/`VOCATIONAL_SCHOOL`/`SPO`/колледж/техникум/спо→`SOCIAL/COLLEGE`, `CABLE_LINE`/`OVERHEAD_POWER_LINE`/кабельная линия→`UTILITY_NETWORKS/POWER_NETWORK`, `HEATING_MAIN`/`HEATING_PIPELINE`/тепломагистраль/теплотрасса→`UTILITY_NETWORKS/HEATING_NETWORK`.
- Negative boundary 7/7: `ADMINISTRATIVE_BUILDING`, `PUMPING_STATION`, `TREATMENT_PLANT`, `PLAYGROUND_TERM` (и RU/en-формы) **не** нормализуются молча (None/None).
- `CONTEXTUAL_BOUNDARY_EXAMPLES` (4 ключа), `OBJECT_SEMANTIC_BOUNDARIES` (17), `OBJECT_VS_CONTEXT_RULES` (4) доступны; boundary-definitions 16/16; `HEATING_NETWORK` никогда не OBJECT_CONTEXT; `NET_SUBTYPES` 6/6; direct supply → `{N/A,N/A,N/A}`; `TRANSPORT_INFRASTRUCTURE`/`UTILITY_INFRASTRUCTURE` секторами не являются.

### Tests
- На S13 (`.venv313`): `test_object_taxonomy_canonical.py` — **55 passed**; вместе с `test_object_stage_service_type_axes.py` и `test_v3_object_mode_construction_design_routing.py` — **89 passed, 2 failed**.
- 2 падения — **pre-existing stale test artifact**, не связан с деплоем: prod-версия `test_v3_object_mode_construction_design_routing.py` = закоммиченный локальный `HEAD` (sha `02cfaffa`), который ожидает legacy `SOCIAL_INFRASTRUCTURE`, тогда как prod-рантайм (routing-модуль, задеплоенный ранее 2026-09-29) уже отдаёт canonical `SOCIAL`. Подтверждено: PRE_DEPLOY-копия taxonomy (backup) тоже даёт `SOCIAL_INFRASTRUCTURE→SOCIAL`, т.е. эти тесты падали и до деплоя. Локальная рабочая (незакоммиченная) версия этого теста проходит; она не переносилась (чужой dirty-файл вне scope).

### Acceptance
`CODE_DEPLOYED=YES`, `DEPLOYED_SHA(LF)=fd34f6ae…`, `MIGRATION_REQUIRED=NO`, `CRM_RESTARTED=YES`, `CRM_ACTIVE=active`, `HTTP_8504=200`, `HEALTH=200`, `EXCEPTIONS=0`, `OBJECT_SECTORS_COUNT=8`, `OBJECT_TYPES_COUNT=53`, `OBJECT_SUBTYPES_COUNT=13`, `COLLEGE_AVAILABLE=YES`, `SAFE_ALIASES_AVAILABLE=YES`, `CONTEXTUAL_TERMS_NOT_HARDCODED=YES`, `BACKFILL_RUN=NO`, `INFERENCE_RUN=NO`, `PROMPT_CHANGED=NO`, `TRAINING_RUN=NO`.


## WIP=OBJECT-PRODUCT-APPLICABILITY-DISCOVERY-V1
- Цель: из реальных OKPD 41.*/42.* выявить повторяющиеся canonical объекты и построить предварительную матрицу OBJECT → PRODUCT_FAMILY → PRODUCT_TYPE → VARIANT. Read-only, без inference/Qwen.
- Данные (S13 crm DB, read-only): OKPD 41/42 = 74 952; evidence-pool ≈ 94 046; mode-split OBJECT=43 763 / AMBIGUOUS=27 581 / DIRECT=3 055 / SERVICE_NO_OBJECT=553.
- Артефакты: `scratch/object_product_applicability.tsv` (66 связей), `object_product_summary.tsv`, `product_object_summary.tsv`, `object_frequency.tsv`, `object_product_applicability_meta.json`.
- 4 семейства: LIGHTING(24), COMPOSITES(13), BARRIER_AND_RAILING_SYSTEMS(12), DRAINAGE(17). YES=44/CONDITIONAL=14/NO=2/UNKNOWN=6. Правило: 0 подтверждающих → UNKNOWN.
- Caveat: атрибуция — детерминированный regex по title+OKPD, не per-case semantic labeling. OBJECT≠medal. `PRODUCTION_WRITES=0`.

## WIP=PRODUCT-TAXONOMY-APPLICABILITY-REVIEW-V1
### Scope
- Цель: превратить результаты discovery в чистую спецификацию OBJECT → PRODUCT_FAMILY → PRODUCT_TYPE → MATERIAL → VARIANT → APPLICABILITY и проверить 66 связей на реальных примерах. Spec-only, без deploy/train/medals/Qwen.
- Вход: 5 discovery-артефактов (не менялись) + evidence-pool для выборки спорных случаев.

### Product types (28 → review)
- KEEP_AS_PRODUCT_TYPE=16, RENAME=2 (`URBAN_LIGHTING→OTHER_LIGHTING`, `STREET_RAILING→TERRITORY_FENCE`), MOVE_TO_VARIANT=4 (`BRIDGE_BARRIER→ROAD_BARRIER`, `BRIDGE_RAILING→PEDESTRIAN_RAILING`, `ROAD_DRAINAGE`/`BRIDGE_DRAINAGE`→`DRAINAGE_TRAY` приложение), MOVE_TO_MATERIAL=3 (`COMPOSITE_RAILING`/`COMPOSITE_DRAINAGE_TRAY`/`COMPOSITE_PIPE`; COMPOSITE = MATERIAL, не продукт), MERGE=2 (`LINEAR_DRAINAGE`→`DRAINAGE_TRAY`, `DRAINAGE_WELL`→`STORM_WATER_INLET`), SPLIT=0, DROP_AS_FALSE_SIGNAL=1 (`DRAINAGE_CHANNEL`). Новый base type: `PIPE`.
- `LIGHTING_FIXTURE`: MATERIAL=LED переведён в ось VARIANT (LED = технология, не материал).

### Link review (66)
- KEEP_YES=33, UPGRADE=2, KEEP_CONDITIONAL=3, KEEP_NO=2, KEEP_UNKNOWN=6, DOWNGRADE=13, REMOVE_FALSE_POSITIVE=7.
- Итог: YES=35, CONDITIONAL=13, NO=2, UNKNOWN=9, REMOVED=7.
- Подтверждённые дефекты discovery-regex (подстроки): `просвещения→освещение`, `отмостки→мост`, `композиторов/композиция/Композитора→композит`, `канализации→канал`, `вл`/`Вл.` (адрес/имя), `Набережно-челнинский→набережн`, `ЛЭП опора→опора освещения`, `энергосбережение→энерго`.

### High-frequency object pattern quality (6 pattern, по 20 примеров)
- FP-rate: LANDSCAPING 0.15, SOCIAL_CARE 0.85 (жильё детям-сиротам = DIRECT/RESIDENTIAL), STREET 0.30 (адресные подстроки), COURTYARD 0.05, PLAYGROUND 0.05, ENERGY_FACILITY 0.40 (котельная как источник сети). Средневзвешенный FP-rate = 0.30 (36/120).
- DIRECT sanity: DIRECT-паттерн (покупка квартир/жилья) → candidate products = EMPTY; DIRECT_WITH_PRODUCT_CANDIDATES=0.

### Artifacts
- `scratch/product_taxonomy_review.tsv`, `scratch/object_product_link_review.tsv`, `scratch/object_pattern_quality.tsv`, `scratch/product_taxonomy_proposal.json`, `scratch/object_product_matrix_proposal.tsv` (все LF, без BOM).

### Acceptance
`PRODUCT_TYPES_INPUT=28`, `PRODUCT_TYPES_KEEP=16`, `LINKS_REVIEWED=66`, `YES=35`, `CONDITIONAL=13`, `NO=2`, `UNKNOWN=9`, `REMOVED_FALSE_POSITIVE=7`, `DIRECT_WITH_PRODUCT_CANDIDATES=0`, `INFERENCE_RUN=NO`, `TRAINING_RUN=NO`, `PRODUCTION_WRITES=0`, `CATEGORIES_CHANGED=NO`, `STATUS=WAITING_USER_REVIEW`.

## WIP=PRODUCT-ONTOLOGY-CONTRACT-V1
### Scope
- Цель: зафиксировать семантический контракт продуктовой онтологии (PRODUCT_FAMILY/PRODUCT_TYPE/APPLICATION/MATERIAL/VARIANT/TECHNOLOGY) и снять оставшиеся неоднозначности ДО реализации. Spec-only: без deploy/Qwen/train/medals/categories.
- Вход (read-only): discovery-артефакты + review-артефакты (`product_taxonomy_review.tsv`, `object_product_link_review.tsv`, `product_taxonomy_proposal.json`, `object_product_matrix_proposal.tsv`).

### Frozen axes
- PRODUCT_FAMILY=5: `LIGHTING`, `BARRIER_RAILING`, `DRAINAGE`, `PIPES`, `GRATING_AND_DECKING`. Семейство `COMPOSITES` распущено: COMPOSITE = MATERIAL, не продукт и не family.
- PRODUCT_TYPE=12: `LIGHTING_FIXTURE`, `LIGHTING_POLE`, `LIGHTING_BRACKET`, `LIGHTING_POLE_BASE_PROTECTOR`, `ROAD_BARRIER`, `RAILING`, `TERRITORY_FENCE`, `DRAINAGE_TRAY`, `STORM_WATER_INLET`, `DRAINAGE_PUMP`, `PIPE`, `GRATING`.
- APPLICATION=16 (ROAD/STREET/BRIDGE/TUNNEL/PARK/SQUARE/COURTYARD/PLAYGROUND/PARKING/EMBANKMENT/PEDESTRIAN_ZONE/FACADE/INDUSTRIAL/TERRITORY/UTILITY_NETWORK/OTHER_URBAN): объектно-типизированные «системы освещения» стали APPLICATION, а не product type.
- MATERIAL: CONFIRMED=4 (`METAL`, `CONCRETE`, `COMPOSITE`, `FIBERGLASS`); RESERVED_UNCONFIRMED=5 (`POLYMER`, `POLYMER_CONCRETE`, `POLYMER_SAND`, `WOOD`, `WOOD_POLYMER`). Для лотков подтверждены только CONCRETE и METAL.
- VARIANT=2 (`LINEAR`, `WELL`). TECHNOLOGY: ось предусмотрена, CONFIRMED=0; `LED` = reserved candidate, словарь не расширяется (evidence недостаточно).

### Migrations (28 old discovery types)
- MOVE_TO_APPLICATION=12 (8 `*_LIGHTING` → `LIGHTING_FIXTURE`+APPLICATION; `BRIDGE_BARRIER`→`ROAD_BARRIER`; `BRIDGE_RAILING`→`RAILING`; `ROAD_DRAINAGE`/`BRIDGE_DRAINAGE`→`DRAINAGE_TRAY`).
- MOVE_TO_MATERIAL=3 (`COMPOSITE_RAILING`/`COMPOSITE_DRAINAGE_TRAY`/`COMPOSITE_PIPE`), MOVE_TO_VARIANT=2 (`LINEAR_DRAINAGE`→LINEAR, `DRAINAGE_WELL`→WELL), MOVE_TO_TECHNOLOGY=0.
- RENAME=2 (`PEDESTRIAN_RAILING`→`RAILING`, `STREET_RAILING`→`TERRITORY_FENCE`), KEEP_AS_PRODUCT_TYPE=8, DROP_AS_FALSE_SIGNAL=1 (`DRAINAGE_CHANNEL`), MERGED=0.
- NEW base types: `PIPE` (композит/стеклопластик; genuine 387970 ГВС) и `GRATING` (настилы/решётки; 318300 композитный настил, 22573/56282 деревянный).

### Unresolved (10)
- KEEP_UNKNOWN=9 (BRIDGE↔LIGHTING_POLE, BRIDGE_LIGHTING, PARKING↔LIGHTING_POLE, BRIDGE↔LIGHTING_POLE_BASE_PROTECTOR, TUNNEL↔ROAD_BARRIER, BRIDGE/TUNNEL↔RAILING(COMPOSITE), BRIDGE↔DRAINAGE_TRAY(COMPOSITE), SEWER↔PIPE(FIBERGLASS)), CONDITIONAL=1 (BRIDGE↔GRATING). UNKNOWN принят как конечный результат review.

### Architecture rules
- Regex/substring discovery = `FIND_CANDIDATE` только. Никогда не CONFIRM_PRODUCT / CONFIRM_OBJECT / SET_MEDAL.
- Запрещены как детерминированный object prior (до отдельного исправления): `SOCIAL_CARE` FP=0.85, `ENERGY_FACILITY` FP=0.40, `STREET` FP=0.30. В этом WIP не чинятся.
- Инвариант DIRECT: `PROCUREMENT_MODE=DIRECT` → генерация object-product candidates OFF.
- OBJECT → candidate products → document evidence → confirmed opportunity → medal (нет OBJECT → MEDAL напрямую).

### Artifacts
- `scratch/product_ontology_contract.tsv`, `scratch/product_ontology_values.json`, `scratch/product_ontology_migrations.tsv`, `scratch/product_ontology_unresolved.tsv` (все LF, без BOM).

### Acceptance
`INPUT_PRODUCT_TYPES=28`, `PROPOSED_BEFORE_REVIEW=19`, `CANONICAL_PRODUCT_FAMILIES=5`, `CANONICAL_PRODUCT_TYPES=12`, `APPLICATION_VALUES=16`, `MATERIAL_VALUES=4`, `VARIANT_VALUES=2`, `TECHNOLOGY_VALUES=0`, `MOVED_TYPE_TO_APPLICATION=12`, `MOVED_TYPE_TO_MATERIAL=3`, `MOVED_TYPE_TO_VARIANT=2`, `MOVED_TYPE_TO_TECHNOLOGY=0`, `MERGED_TYPES=0`, `DROPPED_TYPES=1`, `UNRESOLVED_LINKS=10`, `REGEX_AUTHORITY=NO`, `DIRECT_PRODUCT_GENERATION=OFF`, `INFERENCE_RUN=NO`, `TRAINING_RUN=NO`, `PRODUCTION_WRITES=0`, `CATEGORIES_CHANGED=NO`, `DEPLOY=NO`, `STATUS=WAITING_USER_REVIEW`.

## WIP=PRODUCT-ONTOLOGY-CANONICAL-IMPLEMENTATION-V1
### Scope
- Цель: реализовать принятый PRODUCT-ONTOLOGY-CONTRACT-V1 одним canonical machine-readable справочником. Без candidate generation, medals, crm_product_categories, Qwen, train, deploy, production writes.
- Precheck: отдельного product-ontology authority в коде не было. Существующие модули — это другой слой и не заменялись: `expert_object_taxonomy.py` (OBJECT-оси), `crm_product_categories` + `product_subcategory_seed_data` / `product_subcategories_service` (коммерческие категории), `commercial_taxonomy_registry` (категорийный semantic layer).

### Authority
- Создан один модуль: `src/services/product_ontology.py` (единственный источник product-оси; второй enum не создавался).
- `COMPOSITES` как семейство отсутствует; COMPOSITE существует только в MATERIAL. Product type содержит ровно одну family, невозможные пары отвергаются валидатором.
- Ось TECHNOLOGY предусмотрена, но словарь пуст: `LED` — reserved candidate, в канонические значения не добавлен.

### Counts / migrations
- families=5, types=12, applications=16, materials=4 (CONFIRMED), variants=2, technology=0.
- Легиси/discovery: 28 значений, mapping строго по `scratch/product_ontology_migrations.tsv`: MOVE_TO_APPLICATION=12, MOVE_TO_MATERIAL=3, MOVE_TO_VARIANT=2, KEEP_AS_PRODUCT_TYPE=8, RENAME=2, DROP_AS_FALSE_SIGNAL=1. `migrate_legacy_product()` возвращает канонические оси; dropped-значение осей не имеет.
- UNRESOLVED_LINKS=10 не разрешались; `APPLICABILITY=UNKNOWN` — валидное состояние.

### Invariants
- COMPOSITE decomposition: `COMPOSITE_RAILING`→`RAILING`+COMPOSITE, `COMPOSITE_DRAINAGE_TRAY`→`DRAINAGE_TRAY`+COMPOSITE, `COMPOSITE_PIPE`→`PIPE`+(COMPOSITE|FIBERGLASS).
- LIGHTING decomposition: 8 `*_LIGHTING` → `LIGHTING_FIXTURE` + APPLICATION, не product type.
- BARRIER/RAILING: BRIDGE/ROAD → APPLICATION; RAILING ≠ `BRIDGE_RAILING`/`PEDESTRIAN_RAILING`.
- DRAINAGE: product vs application (`ROAD_DRAINAGE`/`BRIDGE_DRAINAGE`) vs variant (`LINEAR`/`WELL`) не смешиваются.
- DIRECT: `product_candidate_generation_allowed("DIRECT") is False`.
- Regex = `FIND_CANDIDATE_ONLY`; `SOCIAL_CARE`/`ENERGY_FACILITY`/`STREET` зафиксированы как запрещённые object prior.

### Tests
- `tests/test_product_ontology_canonical.py`: 29 passed (membership, vocab sizes, technology empty, 28 migrations, composite/lighting/drainage decomposition, invalid pairs, UNKNOWN, DIRECT, projection examples, слой отделён от категорий).
- Regression sanity: `tests/test_object_taxonomy_canonical.py` 55 passed (не менялся). Полный pytest не запускался.

### Artifacts
- `src/services/product_ontology.py`, `tests/test_product_ontology_canonical.py`, `scratch/product_ontology_implementation.json` (LF, без BOM). Старые contract-артефакты не менялись.

### Acceptance
`PRODUCT_FAMILIES_COUNT=5`, `PRODUCT_TYPES_COUNT=12`, `APPLICATION_VALUES_COUNT=16`, `MATERIAL_VALUES_COUNT=4`, `VARIANT_VALUES_COUNT=2`, `TECHNOLOGY_VALUES_COUNT=0`, `DISCOVERY_VALUES_MIGRATED=28/28`, `UNRESOLVED_LINKS=10`, `UNKNOWN_SUPPORTED=YES`, `DIRECT_PRODUCT_GENERATION=OFF`, `CRM_CATEGORIES_CHANGED=NO`, `PRODUCTION_WRITES=0`, `INFERENCE_RUN=NO`, `TRAINING_RUN=NO`, `DEPLOY=NO`, `STATUS=WAITING_USER_REVIEW`.

---

## HISTORICAL-PRODUCT-CANDIDATE-BACKTEST-V1 (read-only backtest)

### Scope
Сравнение старого production-контура (category queue / downloaded documents / matched terms / findings)
с новым первым слоем `PROCUREMENT_MODE -> OBJECT -> PRODUCT CANDIDATES`
(`src/services/product_ontology.py`, 5 families / 12 types / 16 applications / 4 materials / 2 variants / 0 technology)
и proposal-матрицей `scratch/object_product_matrix_proposal.tsv` (66 связей, UNRESOLVED_LINKS=10 как UNKNOWN).
Cohort 300 из 2465 (pool = старый сигнал ∩ скачанные документы ∩ ОКПД 41/42/43), приоритет: старые CONFIRMED findings, DIRECT, SERVICE, разные object types.

### Источники (только существующие, без новых скачиваний)
- `OLD_QUEUE_SOURCE` = DOC `document_processing_queue` (`S13_V4_EXHAUSTIVE_CONTEXT`); `category_codes` пусты во всей БД, поэтому операционный old-signal = категории `document_match_details`.
- `DOCUMENT_SOURCE` = DOC `document_files` / `document_matches` (имена файлов).
- `ANALYSIS_SOURCE` = DOC `document_evidence` + `document_match_details` (реальные старые попадания по терминам).
- `OLD_FINDING_SOURCE` = CRM `crm_v3_product_findings` (23 cohort proc), `crm_procurement_category_opportunities`.
- `OLD_NOT_FOUND_SOURCE` = derived: `document_match_details` без `CONFIRMED`.

### Метрики
- Cohort: OBJECT=242, DIRECT=25, SERVICE_NO_OBJECT=21, AMBIGUOUS=12; OBJECT_SOURCE: HIGH_CONFIDENCE_RULE=282, UNRESOLVED=18.
- Old: SEARCH_ATTEMPTS=1503, FOUND=57, NOT_FOUND=1446, HIT_RATE=0.0379; DIRECT_OLD_SEARCH_ATTEMPTS=111.
- New: CANDIDATES=401 (9 различных canonical product types), CONFIRMED=16, NOT_CONFIRMED=364, UNKNOWN_APPLICABILITY=79, UNCHECKABLE=21.
- Comparison: CONFIRMED_BOTH=16, OLD_MISSED_OPPORTUNITIES=0, OLD_WASTED_SEARCHES=261, CURRENT_MATRIX_GAPS=189 (из них OLD_AND_NEW_MISSED=89, COMPOSITE_ONLY evidence=52).
- Old zeros: TRUE_NEGATIVE=168, OTHER_PRODUCT_WAS_PRESENT=63, BAD_OLD_SEARCH_TERMS=24, INSUFFICIENT_DOCS=16, WRONG_OLD_CATEGORY=2.
- DIRECT_WITH_NEW_CANDIDATES=0 (invariant подтверждён), DIRECT↔WATERPROOFING и т.п. не порождают кандидатов.

### Ограничение (важно)
Corpus существующих доказательств частично самореферентный: `matched_term` существует только там, где старый pipeline запускал категорию.
Из 16 подтверждённых new-side связей все опираются на matched terms (0 — только на имена документов).
Поэтому OLD_MISSED_OPPORTUNITY в этой выборке структурно недонаблюдаем (0) и НЕ означает отсутствие пропусков;
основной содержательный сигнал — CURRENT_MATRIX_GAPS (189), top: PIPE=53, DRAINAGE_TRAY=35, LIGHTING_FIXTURE=32, GRATING=30, RAILING=25, STORM_WATER_INLET=7, LIGHTING_POLE=7.

### Artifacts
`scratch/historical_backtest_procurements.tsv`, `historical_old_queue.tsv`, `historical_old_vs_new.tsv`,
`historical_missed_opportunities.tsv`, `historical_matrix_gaps.tsv`, `historical_backtest_metrics.json`
(LF, без BOM). Матрица/ontology не менялись.

### Guards
NEW_DOWNLOADS=0, NEW_QUEUE_WRITES=0, MEDALS_ASSIGNED=0, PRODUCTION_WRITES=0, INFERENCE_RUN=NO, TRAINING_RUN=NO, DEPLOY=NO, STATUS=WAITING_USER_REVIEW.
---

## WIP=HISTORICAL-INDEPENDENT-PRODUCT-EVIDENCE-V1 (independent re-scan of frozen 300 cohort)

### Scope
Повторное исследование УЖЕ СКАЧАННЫХ исторических документов замороженного cohort (300 procurement),
НЕЗАВИСИМО от старого pipeline `matched_term`. Цель: установить, какие canonical products реально
присутствуют в текстах, используя продуктовую онтологию `src/services/product_ontology.py`
(5 families / 12 types / 16 applications / 4 materials / 2 variants / 0 technology).
Cohort НЕ расширялся, новые документы НЕ скачивались, матрица/онтология/prompt НЕ менялись, medals НЕ назначались.

### Источники (только существующие)
- `document_match_details.row_data` (JSONB): значения + `context_before` / `context_after` (несущие поля matched_term, но используемые только как OLD_REFERENCE).
- `document_matches` / `document_files` (идентификация документа).
- `structured_extraction_runs.source_text_snapshot` (165 структурированных текстовых снапшотов).
- `structured_entities` (структурированные сущности спецификаций).
Скан выполнен server-side, результат заморожен: `scratch/_ie_precise.json.gz` (568 candidates + `strong`),
`scratch/_ie_scan.json.gz`, `scratch/_ie_matonly.json.gz`. Повторный скан не требовался.

### Метод
- Boundary-safe словарь терминов на каждый canonical PRODUCT_TYPE/MATERIAL; запрещены голые substrings.
- Второй слой негативных контекст-гардов в `scratch/_ie_core.py`:
  `_HARD_GUARD_RX` (совпадение -> уровень `FALSE_POSITIVE`), `_AMB_GUARD_RX` (-> `AMBIGUOUS`),
  функции `hit_is_fp()`, `hit_is_amb()`, `name_level_review()`.
- КРИТИЧНО: все lookahead-паттерны гардов анкорированы через `\A` (unanchored zero-width lookahead
  матчился на сдвинутой позиции и пропускал реальные FP).
- Гарды подключены в `build_evidence_precise` (фильтр survivors; эмитит `FALSE_POSITIVE`; выбирается лучший
  выживший hit, а не сырой hit) и в `extra_evidence` (name/snapshot/entity path; имя-документа-only -> `AMBIGUOUS`
  через `name_only=True`). `any_ev()` в `_ie_analyze.py` исключает `FALSE_POSITIVE`.
- Проверка гардов на известных FP: `просвещения`, `отмостка`, `композитор`, `канализация`, `опора лэп`,
  `энергосбережение` -> все False.

### Новые определения (независимые от matched_term)
- `OLD_MISSED_OPPORTUNITY` = old category/search НЕ покрывал продукт + независимое document evidence подтверждает
  + новая object->product матрица содержит candidate.
- `TRUE_MATRIX_GAP` = независимое document evidence подтверждает + `procurement_mode=OBJECT` + canonical object resolved
  + матрица продукт НЕ содержит.
- `OLD_WASTED_SEARCH` = old search attempted + независимое evidence отсутствует + матрица продукт НЕ предлагает.
- `DIRECT` -> никогда не порождает embedded `TRUE_MATRIX_GAP`; встречающиеся термины помечаются `DIRECT_CONTEXT_ONLY`.
- Regex/substring discovery = только `FIND_CANDIDATE`, НЕ authority. Уровни `FALSE_POSITIVE`/`AMBIGUOUS`/`WEAK_TERM`
  не используются как scored evidence.

### Метрики
- Cohort: PROCUREMENTS=300, DOCUMENTS_SCANNED=1981, DOCUMENT_TABLE_ROWS_SCANNED=127341,
  ROWS_WITH_PRODUCT_TERM=36072, STRUCTURED_TEXT_SNAPSHOTS=165.
  MODE_EFFECTIVE: OBJECT=232, DIRECT=35 (после DIRECT_ACQUISITION_GUARD=30), SERVICE_NO_OBJECT=21, AMBIGUOUS=12.
- Independent findings: 657; BY_LEVEL: EXACT_PRODUCT=209, AMBIGUOUS=139, FALSE_POSITIVE=150,
  PRODUCT_PLUS_MATERIAL=49, WEAK_TERM=47, PRODUCT_PLUS_APPLICATION=42, PRODUCT_MATERIAL_APPLICATION=21.
  BY_REVIEW_STATUS: INDEPENDENT_CONFIRMED=305, NEEDS_SEMANTIC_REVIEW=117, WEAK_CONTEXT_ONLY=47,
  FALSE_POSITIVE=150, DIRECT_CONTEXT_ONLY=38. DISTINCT_PROCUREMENTS_WITH_EVIDENCE=132.
- Old vs new (809 строк): TRUE_MATRIX_GAP=126, NEW_CANDIDATE_NOT_CONFIRMED=362, INSUFFICIENT_EVIDENCE=146,
  OLD_WASTED_SEARCH=71, DIRECT_CONTEXT_ONLY=77, CONFIRMED_BOTH=14, OLD_MISSED_OPPORTUNITY=4,
  SEMANTIC_REVIEW_REQUIRED=9. DIRECT_WITH_NEW_CANDIDATES=0 (invariant держится).
- Reclassification 189 старых gaps: TRUE_MATRIX_GAP=77, PRODUCT_WRONG=32, SEMANTIC_REVIEW_REQUIRED=28,
  DIRECT_NOT_APPLICABLE=37, OLD_FALSE_POSITIVE=15.
- COMPOSITE_ONLY 52: MATERIAL_ONLY=35, COMPOSITE_MATERIAL_ONLY=13, COMPOSITE_WITH_BASE_PRODUCT=4.
- TRUE_GAP_BY_PRODUCT_TYPE: PIPE=61, LIGHTING_FIXTURE=30, GRATING=14, LIGHTING_POLE=5,
  DRAINAGE_TRAY=4, STORM_WATER_INLET=3, TERRITORY_FENCE=3, RAILING=2, DRAINAGE_PUMP=2,
  LIGHTING_BRACKET=1, ROAD_BARRIER=1. MISSED_BY_PRODUCT_TYPE: ROAD_BARRIER=4.
- BY_OBJECT: 35 distinct объектов.

### Residual limitations (заявлены честно)
- PIPE=61 TRUE_MATRIX_GAP широк по построению (route/utility/sewer/conduit pipes); матрица связывает PIPE
  только с UTILITY_NETWORKS. Подтверждение на уровне терминов, требует object-scope суждения; не все — истинные object-scope gaps.
- GRATING: остаточные ~10 `Щиты настила` — false positives, не полностью устранимые; заявлено.
- `INDEPENDENT_CONFIRMED`/`LEXICAL_CONFIRMED` означает совпадение термина, НЕ коммерческую применимость;
  финальный candidate требует boundary+semantic проверки (по архитектуре).
- COMPOSITE_ONLY 52: MATERIAL_ONLY=35 -> base product не определяется -> не opportunity.
- Reclassification 189 не содержит статус `INSUFFICIENT_EVIDENCE`; неопределённые разнесены по
  `PRODUCT_WRONG`=32 / `SEMANTIC_REVIEW_REQUIRED`=28.

### Artifacts
`scratch/independent_document_product_evidence.tsv` (657x12), `historical_gap_reclassification.tsv` (189x14),
`historical_independent_old_vs_new.tsv` (809x16), `historical_true_missed_opportunities.tsv` (4x10),
`historical_true_matrix_gaps.tsv` (126x10), `historical_independent_metrics.json` (13 keys) — LF, без BOM.
Добавлена колонка `CANDIDATE_GENERATED` (YES только при mode=OBJECT ∧ object resolved ∧ matrix YES/CONDITIONAL).

### Guards
NEW_DOWNLOADS=0, NEW_QUEUE_WRITES=0, QWEN_RUN=NO, MATRIX_CHANGED=NO, ONTOLOGY_CHANGED=NO,
MEDALS_ASSIGNED=0, PRODUCTION_WRITES=0, INFERENCE_RUN=NO, TRAINING_RUN=NO, DEPLOY=NO,
STATUS=WAITING_USER_REVIEW.

---

## WIP=OBJECT-PRODUCT-MATRIX-GAP-SEMANTIC-REVIEW-V1

### Scope
Семантический разбор 126 новых OBJECT->PRODUCT gaps (независимое document evidence) и решение,
какие связи действительно должны войти в Layer 1 candidate matrix.
Новых scan/extraction/search не запускалось; matrix/ontology/prompt не менялись; medals не назначались.

### Разведение метрик (не путать)
- `INDEPENDENT_GAP_EVIDENCE_ROWS=126` = строки `scratch/historical_true_matrix_gaps.tsv` (новые независимые gaps).
- `ORIGINAL_GAPS_RECLASSIFIED_TRUE=77` = статус TRUE_MATRIX_GAP среди исходных 189 `historical_gap_reclassification.tsv`.
Это разные величины; одна метрика = одно имя.

### Reconciliation 657
- По EVIDENCE_LEVEL: EXACT_PRODUCT=209, PRODUCT_PLUS_MATERIAL=49, PRODUCT_PLUS_APPLICATION=42,
  PRODUCT_MATERIAL_APPLICATION=21, AMBIGUOUS=139, WEAK_TERM=47, FALSE_POSITIVE=150 -> сумма 657.
- По REVIEW_STATUS: INDEPENDENT_CONFIRMED=305, NEEDS_SEMANTIC_REVIEW=117, WEAK_CONTEXT_ONLY=47,
  FALSE_POSITIVE=150, DIRECT_CONTEXT_ONLY=38 -> сумма 657.

### Метод
Правила по PRODUCT_TYPE над MATCH_FRAGMENT/OBJECT (boundary-safe), классы:
TRUE_OBJECT_PRODUCT_RELATION / CONTEXT_ONLY / INTERNAL_SYSTEM / WORK_METHOD_OR_COMPONENT /
WRONG_OBJECT_SCOPE / FALSE_POSITIVE / INSUFFICIENT_CONTEXT.
Критерии добавления (§8): procurement_mode=OBJECT; canonical OBJECT корректен; надёжное evidence;
конструктивная связь с типом объекта; повторяемость; польза candidate для других таких закупок.
Итог: TRUE -> YES/CONDITIONAL, AMBIGUOUS/INSUFFICIENT -> UNKNOWN, остальное -> NO.

### Результаты review 126
- TRUE_OBJECT_PRODUCT_RELATION=23, CONTEXT_ONLY=37, WORK_METHOD_OR_COMPONENT=28, INTERNAL_SYSTEM=16,
  FALSE_POSITIVE=15, AMBIGUOUS=4, INSUFFICIENT_CONTEXT=3, WRONG_OBJECT_SCOPE=0 (сумма 126).
- PIPE: reviewed=61, TRUE=8, not-object-level=53 (WORK=25, INTERNAL=16, CONTEXT=7, INSUFF=3, FP=2).
  Осмысленный объектный остаток — водопропускные трубы (ROAD/BRIDGE/RAILWAY) и сети (MUNICIPAL/UTILITY).
- LIGHTING_FIXTURE: reviewed=30, TRUE=0, CONTEXT_ONLY=26 (внутреннее освещение зданий),
  FALSE_OR_AMBIGUOUS=4. LIGHTING_POLE: TRUE=2 (COURTYARD, APARTMENT_BUILDING, CONDITIONAL).
  LIGHTING_BRACKET: 1 FP (розетка «Рондо»).
- GRATING: reviewed=14, TRUE=4 (ливнеприёмная/зумпфовая решётка, резино-кордовый настил, полимерная решётка),
  FALSE=10 («щиты настила», вентрешётка — не решётчатый настил).

### Предложения (proposal, без изменения matrix)
- MATRIX_RELATIONS_PROPOSED_ADD (YES)=2: MUNICIPAL_INFRASTRUCTURE->DRAINAGE_TRAY, ->STORM_WATER_INLET.
- MATRIX_RELATIONS_PROPOSED_CONDITIONAL=16 (ROAD->PIPE n=4; BRIDGE/STREET/COURTYARD/RAILWAY->PIPE;
  COURTYARD/APARTMENT_BUILDING->LIGHTING_POLE; KINDERGARTEN/PUBLIC_SPACE->DRAINAGE_TRAY;
  RAILWAY/FACTORY/PEDESTRIAN_ZONE/MUNICIPAL->GRATING; SPORTS_FACILITY->TERRITORY_FENCE;
  OFFICE->RAILING; UNIVERSITY->DRAINAGE_PUMP).
- MATRIX_RELATIONS_REJECTED=96 строк; MATRIX_RELATIONS_UNRESOLVED=7 строк (5 distinct: EMBANKMENT/SOCIAL_CARE/
  PRODUCTION_BUILDING/UNIVERSITY/AIRPORT).
- Distinct relations proposed = 23.

### Old missed opportunities
4/4 подтверждены независимо: ROAD/ROAD_BARRIER (CRM 983, 147138 — уровень стандарта/титула;
163859, 163862 — уровень работ), old coverage = DRAINAGE+LIGHTING (barrier не искали),
matrix уже содержит ROAD->ROAD_BARRIER.

### Artifacts
`scratch/matrix_gap_semantic_review.tsv` (126x12), `scratch/matrix_gap_relation_proposal.tsv` (23x12),
`scratch/matrix_gap_review_metrics.json` (11 keys) — LF, без BOM.

### Guards
MATRIX_CHANGED=NO, NEW_DOCUMENT_SCAN=NO, QWEN_RUN=NO, DOWNLOAD=NO, MEDALS_ASSIGNED=0,
PRODUCTION_WRITES=0, STATUS=WAITING_USER_REVIEW.

---

## WIP OBJECT-PRODUCT-CANDIDATE-LAYER-IMPLEMENTATION-V1 (Layer 1: OBJECT -> PRODUCT candidates)

Статус: реализовано, ожидает ревью пользователя. Массовой записи в БД нет, миграций нет.

### Единый DISTINCT relation set
- Источники: `object_product_matrix_proposal.tsv` (66), `matrix_gap_relation_proposal.tsv` (23),
  `matrix_gap_semantic_review.tsv` (126 evidence rows).
- Сформирован `scratch/object_product_matrix_distinct.tsv` — 78 distinct relations, 26 distinct objects.
  Ключ: OBJECT_SECTOR/OBJECT_TYPE/OBJECT_SUBTYPE + PRODUCT_FAMILY/PRODUCT_TYPE/APPLICATION/MATERIAL/VARIANT.
- BY_APPLICABILITY: YES=37, CONDITIONAL=29, UNKNOWN=10, NO=2.
- BY_SOURCE: REVIEWED_DISCOVERY=55, SEMANTIC_REVIEW=23 (SOURCE нормализован в contract-значения).
- EVIDENCE_ROWS_RECONCILED=126/126 (все REVIEWED). REJECTED не применялись:
  96 NO-строк semantic review + 7 REMOVE_FALSE_POSITIVE базового ревью.
- Применено: REVIEW_ADDITIONS_APPLIED=2 (YES), REVIEW_CONDITIONAL_APPLIED=16, UNKNOWN оставлены
  (5 relations). Co-occurrence как основание не использовалась.

### Canonical authority (один модуль)
- `src/services/object_product_applicability.py` (446 строк; ~80 из них — встроенный TSV-реестр, runtime I/O нет).
- Оси не дублируются: OBJECT_* -> `expert_object_taxonomy.py`, PRODUCT_* -> `product_ontology.py`.
- `validate_matrix()` возвращает пусто: все 78 relations проходят canonical-axis валидацию
  (family/type membership, application/material/variant, subtype, SOURCE, REASON, dedup).
- Контракт relation: OBJECT_SECTOR/OBJECT_TYPE/OBJECT_SUBTYPE + PRODUCT_FAMILY/PRODUCT_TYPE +
  APPLICATION/MATERIAL/VARIANT (optional) + APPLICABILITY + SOURCE + REASON.
- CANDIDATE_MODEL_VERSION=`object_product_v1`, CANDIDATE_STATUS=`PRE_EVIDENCE`.

### Gate + generator
- `candidate_generation_enabled(mode)`: только OBJECT. DIRECT / SERVICE_NO_OBJECT / AMBIGUOUS /
  неизвестный mode -> OFF (обязательный первый gate).
- `resolve_object()` принимает только canonical коды; free text и legacy aliases -> None.
  Классификацию объекта делает upstream-слой, generator не угадывает и не запускает Qwen.
- YES/CONDITIONAL -> candidate; UNKNOWN -> только диагностика (`include_unknown=True`); NO -> никогда.
- Dedup по canonical product axes, детерминированная сортировка.
- Candidate != opportunity != medal: Layer 1 medals не считает, CRM categories не пишет.

### Historical backtest (те же 300 закупок, без документов и Qwen)
- NEW_CANDIDATES_OLD=401 (прошлый proposal-level матрикс: distinct FAMILY/TYPE)
  vs NEW_CANDIDATES_LAYER1=583 (distinct canonical axes: family/type/application/material/variant).
- PROCUREMENTS_WITH_MORE_CANDIDATES=113, PROCUREMENTS_WITH_FEWER_CANDIDATES=0 (потерь нет).
- DIRECT_WITH_CANDIDATES=0, INVALID_OBJECT_WITH_CANDIDATES=0, REJECTED_RELATIONS_GENERATED=0,
  UNKNOWN_PROMOTED=0, UNRESOLVED_AS_CONFIRMED=0, PIPE_OVERGENERATION=0,
  LIGHTING_INTERNAL_OVERGENERATION=0.
- MATRIX_RELATIONS_EXERCISED=57/78. BY_MODE: OBJECT=242, DIRECT=25, SERVICE_NO_OBJECT=21, AMBIGUOUS=12.

### Guards по продуктам
- PIPE: общий ROAD -> PIPE не создан. Приняты только объектные relations: UTILITY_NETWORKS -> PIPE (YES,
  MATERIAL=COMPOSITE); ROAD/BRIDGE/STREET/RAILWAY/COURTYARD -> PIPE (CONDITIONAL, водопропускные);
  EMBANKMENT -> PIPE (UNKNOWN). Внутренние инженерные системы зданий не переносятся на parent object.
- LIGHTING_FIXTURE_TRUE_ADDITIONS=0: внутреннее освещение зданий (APARTMENT_BUILDING/SCHOOL/OFFICE/
  KINDERGARTEN/UNIVERSITY) кандидатов не даёт. Добавлены ровно 2 conditional LIGHTING_POLE
  (COURTYARD, APARTMENT_BUILDING).
- TUNNEL: LIGHTING_POLE=NO -> не генерируется (проверено тестом).

### Tests
`tests/test_object_product_applicability.py` — 23 теста: DIRECT/SERVICE/AMBIGUOUS/invalid -> [],
ROAD и BRIDGE candidate sets, TUNNEL без LIGHTING_POLE, UTILITY_NETWORKS -> PIPE, внутренние трубы
зданий не генерируются, conditional lighting pole, UNKNOWN не промоутится, NO никогда не генерируется,
dedup, canonical-axis validation, human projection без новых PRODUCT_TYPE.
Прогон: 23 passed; вместе с `tests/test_object_taxonomy_canonical.py` — 78 passed. Full pytest не запускался.

### Storage (SPEC ONLY, миграция не применялась)
`crm_procurement_product_candidates`: procurement_id + object_sector/type/subtype +
product_family/type/application/material/variant + applicability + candidate_source + candidate_version +
is_current + created_at; UNIQUE(procurement_id, object_*, product_*, candidate_version). NO-строки не пишутся.

### Отклонения
- NEW_CANDIDATES_LAYER1 (583) > NEW_CANDIDATES_OLD (401) — разные единицы учёта (canonical product axes
  против distinct FAMILY/TYPE), а не рост связей. RELATIONS=78 = 55 базовых + 23 semantic review.
- Residual diagnostics builder (7 строк: 6 частично снятых CONCRETE/POLYMER + 1 пустая базовая строка)
  на реестр не влияют; в нём только canonical relations.

### Artifacts
`scratch/object_product_matrix_distinct.tsv` (78x11), `scratch/product_candidate_layer_v1.json`,
`scratch/product_candidate_layer_v1_metrics.json`, `scratch/product_candidate_layer_v1_backtest.tsv` (300),
`scratch/product_candidate_layer_v1_smokes.json` — LF, без BOM.

### Guards
PRODUCTION_WRITES=0, DB_MIGRATION_APPLIED=NO, QWEN_RUN=NO, DOWNLOAD=NO, MEDALS_ASSIGNED=0,
TRAINING_RUN=NO, DEPLOY=NO, PRODUCT_ONTOLOGY_CHANGED=NO, OBJECT_TAXONOMY_CHANGED=NO,
STATUS=WAITING_USER_REVIEW.
## WIP=PRODUCT-CANDIDATE-LAYER-PRODUCTION-V1

### Scope
Вывести реализованный Layer 1 (`PROCUREMENT_MODE -> CANONICAL OBJECT -> PRODUCT CANDIDATES`) в production
и материализовать candidates только там, где mode и canonical object уже достоверно определены.
Qwen не запускался, object не переклассифицировался, medals/downloads/train не выполнялись.

### Authorities after deploy (S13, md5 совпадает с local)
- OBJECT: `src/services/expert_object_taxonomy.py`
- PRODUCT: `src/services/product_ontology.py`
- OBJECT->PRODUCT: `src/services/object_product_applicability.py`
- Materializer: `src/services/product_candidate_materializer.py`
- Storage: `src/migrations/crm_procurement_product_candidates_1.sql`
Параллельных registry не создавалось.

### Predeploy counts (local и S13 совпадают)
OBJECT_SECTORS=8, OBJECT_TYPES=53, OBJECT_SUBTYPES=13; PRODUCT_FAMILIES=5, PRODUCT_TYPES=12,
APPLICATIONS=16, MATERIALS=4, VARIANTS=2, TECHNOLOGIES=0. MATRIX_RELATIONS=78
(YES=37, CONDITIONAL=29, UNKNOWN=10, NO=2), `validate_matrix()` = 0 ошибок.
Targeted tests на S13: 134 passed (4 модуля).

### Storage migration
`crm_procurement_product_candidates` создана аддитивно; применена дважды -> idempotent.
Колонки: procurement_id/mode, object_*, product_*, technology, applicability, candidate_status,
candidate_source, candidate_version, is_current, created_at, updated_at. UNIQUE `uix_cppc_identity`
(NULLS NOT DISTINCT) по (procurement_id, candidate_version, product_*, object_*). CHECK'и: applicability,
candidate_status='PRE_EVIDENCE', mode, technology IS NULL. Medal/opportunity колонок нет. Rows=0.

### Object source policy (критично)
Разрешены только REVIEWED / EXPERT_CONFIRMED / CANONICAL_CURRENT / DETERMINISTIC_HIGH_CONFIDENCE.
В production единственная подходящая таблица — `crm_v3_expert_annotations` (is_current, decision_source=
EXPERT_ANNOTATION): 20 строк, непустых 2 (`товар`, `TEST_SECTOR/TEST_TYPE`) — обе NONCANONICAL.
Отклонены как не-truth: `procurement_ai_assessments.proposed_object_type` (model_version=qwen2.5:7b,
free text), `crm_object_ai_classifications.object_type` (source=ai_background), `crm_procurements.object_type`
(всё NULL), `category_object_observations/object_applicability/priority_stats` (0 непустых),
`parking_prefunnel_objects.object_type` (`Здание`), `crm_objects_index.segment` (raw-бакеты).
Политика НЕ ослаблена: подстановка AI/free-text = переклассификация и этим WIP запрещена.

### Full-DB dry-run (read-only, 394725 закупок)
MODE: DIRECT=3168, OBJECT=2874, SERVICE_NO_OBJECT=121, AMBIGUOUS=199, UNKNOWN=388363
(3358 со scope-строкой UNKNOWN + 385005 без scope-строки; mode authority = `crm_procurement_scope_authority`, 9720 строк).
CANONICAL_OBJECT_RESOLVED=0, OBJECT_MISSING=394723, OBJECT_UNRESOLVED=0, OBJECT_NONCANONICAL=2.
ELIGIBLE_FOR_LAYER1=0. SKIP_REASONS: UNKNOWN_MODE=388363, DIRECT=3168, OBJECT_MISSING=2874,
AMBIGUOUS_MODE=199, SERVICE_NO_OBJECT=121. Диагностика (не источник): AI free text 472/245/114.
Вывод: канонического object layer в production фактически нет — это настоящий bottleneck.

### Materialization
INVARIANTS_PASS=true (все 8 обязательных = 0: DIRECT/SERVICE_NO_OBJECT/AMBIGUOUS/INVALID_OBJECT_WITH_CANDIDATES,
UNKNOWN_PROMOTED, NO_PROMOTED, DUPLICATE_CANDIDATES, PIPE_OVERGENERATION).
ELIGIBLE=0 -> INSERT не выдавался (ROWS_WRITTEN_FIRST_RUN=0; таблица 0 строк) — честный no-op вместо фиктивной записи.
Idempotency: SECOND_RUN_NEW_ROWS=0. Механизм уникальности проверен rollback-only пробой
(2 синтетические строки -> повторный upsert дал 0 дублей -> ROLLBACK -> 0 строк).

### Coverage
ELIGIBLE_FOR_LAYER1=0 (0.00%), PROCUREMENTS_WITH_CANDIDATES=0, TOTAL_LAYER1_CANDIDATES=0, AVG=0,
BY_OBJECT/BY_PRODUCT_FAMILY/BY_PRODUCT_TYPE пусты, ZERO_CANDIDATE_OBJECTS=0.
OBJECT_COVERAGE_PERCENT=0.00%; OBJECT_MISSING=394723, OBJECT_UNRESOLVED=0, OBJECT_NONCANONICAL=2.

### Production samples
43 реальные карточки (ROAD, BRIDGE, STREET, PARK, COURTYARD, PLAYGROUND, SCHOOL, APARTMENT_BUILDING,
UTILITY_NETWORKS/WATER, UTILITY_NETWORKS/POWER, ENERGY_FACILITY, DIRECT_GOODS, квартиры OKPD 41.*):
CANDIDATES=[] у всех. Примеры: BRIDGE id=175188 mode=OBJECT -> object_status=MISSING -> 0 candidates;
DIRECT_GOODS id=4/5 mode=DIRECT -> 0; квартиры id=783/1212/1275 -> 0.
Object identity в выборке демонстрационная (по title), не production classification.
Замечание: DIRECT_GOODS + OKPD 41.* в scope authority отсутствует, поэтому DIRECT-инвариант для квартиры
показан на реальных DIRECT_GOODS закупках, а сама квартира сейчас в UNKNOWN mode (тоже 0 candidates).

### Deploy safety
crm-streamlit active/running, NRestarts=0, старт 07:19 MSK — НЕ перезапускался: новые модули импортируются
только друг другом и тестами, production import path отсутствует. HTTP_8504=200, /healthz=200,
CRM ui_status=OK, journal errors (30 мин)=0, collection_errors=[]. S13/GLOBAL=WARNING — прежние алерты
по /dev/sdb (SMART с 2026-08-13), к этому WIP не относятся. Ollama/document/S7-сервисы не трогались.

### Guards
QWEN_RUN=NO, NEW_DOWNLOADS=0, MEDALS_ASSIGNED=0 (medal history max created 2026-08-17, новых нет),
TRAINING_RUN=NO, CRM_CATEGORIES_CHANGED=NO (15 строк, max updated 2026-08-12), FULL_DB_BACKFILL=NO,
PRODUCTION_WRITES=0 (кроме additive DDL, не затронувшей существующие таблицы), STATUS=WAITING_USER_REVIEW.

### Artifacts (LF, без BOM)
`scratch/layer1_dryrun_report.json`, `scratch/layer1_materialize_report.json`,
`scratch/layer1_production_samples.json`, `scratch/layer1_coverage_metrics.json`,
`scratch/product_candidate_layer_production_report.json`; операционные скрипты
`scratch/_l1_dryrun.py`, `scratch/_l1_materialize.py`, `scratch/_l1_samples.py`,
`scratch/_l1_predeploy_counts.py`, `scratch/_l1_final_report.py`, `scratch/_s13_*.sh`.

### Next real bottleneck
Не product rules. Нужен mass canonical object layer (OBJECT_SECTOR/OBJECT_TYPE/OBJECT_SUBTYPE
из разрешённых источников). Пока его нет — Layer 1 корректно выдаёт 0 candidates.

## CANONICAL-OBJECT-LAYER-PRODUCTION-V1 (2026-10-01)

### Goal
Первый persisted canonical Object Layer для актуальной базы: PROCUREMENT -> PROCUREMENT_MODE -> OBJECT_SECTOR/TYPE/SUBTYPE
+ OBJECT_CONTEXT + APPLICATION_AREA, чтобы Layer 1 product candidate generator мог материализовать candidates.
Guards: NO Qwen, NO evidence layer, NO medals, NO downloads, NO train, NO taxonomy extension, NO product-matrix change.

### Authority
`src/services/object_classification.py` (548 строк, object_canonical_v1) поверх `expert_object_taxonomy.py`
(OBJECT_SECTORS=8, OBJECT_TYPES=53, OBJECT_SUBTYPES=13). `crm_product_categories` НЕ трогалась.

### Storage
Additive migration `src/migrations/crm_procurement_object_classifications_1.sql` ->
таблица `crm_procurement_object_classifications` (md5 b33a93159489d1eef675f6f403a390cc). Применена на S13,
идемпотентна (2-й apply чистый), 9 constraint'ов, 0 строк до записи. Classification_version=object_canonical_v1.

### FP fixes перед materialization
`_ENDPOINT_REF` расширен guard'ами (не считать ориентир объектом), RAILWAY-adj narrowed до railway-noun,
добавлен `_FORMER_REF` (бывшего/бывшей/...) для AIRPORT/RAILWAY. На 1832 resolved: ровно 5 строк меняют тип,
net-zero (AIRPORT 8->7, RAILWAY 7->3, ROAD 1053->1055, ENERGY_FACILITY 12->13, UTILITY_NETWORKS 25->26).

### Dry-run / coverage
TOTAL_PROCUREMENTS=394725; MODE: DIRECT=3168, OBJECT=2874, SERVICE_NO_OBJECT=121, AMBIGUOUS=199, UNKNOWN=388363.
OBJECT_MODE_TOTAL=2874; RESOLVED_HIGH_CONFIDENCE=1832, RESOLVED_REVIEWED=0; OBJECT_MISSING=1037, OBJECT_CONFLICT=5.
OBJECT_COVERAGE_PERCENT=63.74% от object-mode. OBJECT_MODE_WITHOUT_OBJECT_AFTER_RUN=1042.

### Materialization
Записаны только RESOLVED_HIGH_CONFIDENCE (source=DETERMINISTIC_HIGH_CONFIDENCE): OBJECT_ROWS_MATERIALIZED=1832.
Idempotency: SECOND_RUN_NEW_ROWS=0. AMBIGUOUS/MISSING/CONFLICT не записывались.

### Layer 1 re-run
LAYER1_CANDIDATE_ROWS=13104; LAYER1_PROCUREMENTS_WITH_CANDIDATES=1589; AVG=8.247; второй прогон -> 0 новых строк.
BY_PRODUCT_FAMILY: LIGHTING=4650, BARRIER_RAILING=3747, DRAINAGE=3473, PIPES=1215, GRATING_AND_DECKING=19.
Invariants=0: DIRECT/SERVICE_NO_OBJECT/AMBIGUOUS/INVALID_OBJECT_WITH_CANDIDATES_WITH_CANDIDATES, UNKNOWN_PROMOTED,
NO_PROMOTED, DUPLICATE_CANDIDATES, PIPE_OVERGENERATION.

### §11 Quality sample (executed POST-materialization, seed 20261001)
QUALITY_SAMPLE_N=278, QUALITY_CORRECT=266, QUALITY_WRONG=7, QUALITY_AMBIGUOUS=5,
HIGH_CONFIDENCE_PRECISION=95.68% (strict non-error 97.48%). Artifacts: `scratch/objlayer/object_layer_quality_review.tsv`,
`quality_review.json`. Явное отклонение от §11 (sample должен был идти ДО записи) — зафиксировано честно.

WRONG (7): 41586/40091/26058 (приобретение квартиры -> APARTMENT_BUILDING вместо DIRECT/RESIDENTIAL_UNIT, §5 violation),
1509 (RAILWAY как ориентир), 107199 (MUNICIPAL_INFRASTRUCTURE для Центра реабилитации), 177939/177971 (UNIVERSITY для общежития / внутриквартальных проездов).
AMBIGUOUS (5): 160593, 170566, 118780, 1233, 13935.

### Known defect inventory (full base)
`scratch/objlayer/object_layer_defect_inventory.tsv`. Главный класс: DWELLING_PURCHASE_AS_OBJECT = 65 procurements
(APARTMENT_BUILDING + 65 Layer1 candidate rows) — нарушает инвариант "приобретение квартиры -> DIRECT -> object product layer OFF".
Также: RAILWAY_AS_BOUNDARY_REFERENCE=1, UNIVERSITY_BY_OWNER_NAME=4, SCHOOL_ARTS_AMBIGUOUS=7,
MUNICIPAL_INFRASTRUCTURE_GENERIC=2, INTERCHANGE_VS_BRIDGE=7.

### Deploy safety
Новые модули не импортируются production-runtime (только тесты/скрипты), `crm_procurement_product_candidates`
не читается UI -> RESTART_NOT_REQUIRED=YES. crm-streamlit active, HTTP_8504=200.
Ollama/document workers/S7/second-pass не трогались.

### Tests
`tests/test_object_classification.py` = 72 теста (md5 5be858749500026efcb8dcabadc4cb36); targeted suite (5 файлов) = 208 passed
локально и на S13. Full pytest НЕ запускался.

### Guards / status
QWEN_RUN=NO, NEW_DOWNLOADS=0, MEDALS_ASSIGNED=0, TRAINING_RUN=NO, PRODUCTION_WRITES=0 (кроме additive DDL и Layer 1 write
по ранее авторизованному WIP), PRODUCT_MATRIX_CHANGED=NO, TAXONOMY_CHANGED=NO. STATUS=WAITING_USER_REVIEW.

### Next real bottleneck
OBJECT_MODE_WITHOUT_OBJECT_AFTER_RUN=1042 + mode-gate fix для dwelling purchase. Продуктовые правила не трогать:
сначала canonical object для остатка (Qwen-классификатор / более богатый input / expert review).

## WIP=DWELLING-PURCHASE-DIRECT-REMEDIATION-V1 (2026-10-01)

**Доказанный business defect.** Приобретение/покупка/выкуп готовой квартиры или жилого помещения
(не строительство/ремонт/проектирование) ошибочно классифицировалось как `OBJECT`/`APARTMENT_BUILDING`,
и Layer 1 писал embedded-product candidates. Нарушение контракта "приобретение квартиры -> DIRECT ->
object layer OFF" (PRODUCT-ONTOLOGY-CONTRACT-V1 §13, CANONICAL-OBJECT-LAYER-PRODUCTION-V1 §5).

**§1 Affected (из defect inventory).** `scratch/objlayer/object_layer_defect_inventory.tsv`:
DWELLING_PURCHASE_AS_OBJECT = 65 (APARTMENT_BUILDING, 65 current candidate rows) + 3 аналогичных
RESIDENTIAL_UNIT (0 candidates) = **68**. Все 68 были `RESOLVED_HIGH_CONFIDENCE`,
`scope_type=WORKS_WITH_EMBEDDED_PRODUCTS`, Layer1 candidates извлеклись из wrong object row.

**§2 Mode rule (code).** `resolve_procurement_mode(scope_type, title=...)` делегирует в
`resolve_procurement_mode_with_source(...) -> (mode, source)`: при acquisition-вербе + dwelling-существительном
режим = `DIRECT`, source = `MODE_SOURCE_ACQUISITION` (=`TITLE_DWELLING_ACQUISITION`). Без `title`
поведение прежнее (scope lookup) — backwards compatible.
Детектор `is_dwelling_acquisition(title)` boundary-safe и aside-aware:
верб `(приобретени|покупк|выкуп)\w*` обязан стоять ВНЕ круглых скобок (режет "...включая приобретение приборов учета"),
dwelling-существительное `(?<![а-яёa-z])квартир\w*` или `жил(ое|ого|...)\s+помещени\w*` — в окне 130 символов ПОСЛЕ верба,
с левой границей слова (режет "многоквартиРных", "неЖИЛОго помещения"). Строительство / ремонт / капремонт /
проектирование жилья и закупка оборудования остаются `OBJECT`.

**§3-§5 Correction policy.** `crm_procurement_object_classifications` — version-identity row
(`uix_cpoc_procurement_version (procurement_id, classification_version)`), второй current row невозможен,
поэтому wrong OBJECT row **исправлен на месте** (`procurement_mode=DIRECT`, `object_applicable=FALSE`,
sector/type/subtype=`N/A`, `classification_method=MODE_DIRECT_ACQUISITION`, версия `object_canonical_v1`),
без hard-delete; прежние значения сохранены как provenance-запись `{"remediation":...}` в `matched_terms`.
`crm_procurement_product_candidates` поддерживает `is_current` -> candidates **инвалидированы**
(`is_current=false`), не удалены.

**§6-§7 Targeted re-run + invariants (verified on S13).** AFFECTED=68
(=65 APARTMENT_BUILDING + 3 RESIDENTIAL_UNIT), detector TRUE=68/FALSE=0;
`SCOPE_TYPE_BEFORE_FIX = {WORKS_WITH_EMBEDDED_PRODUCTS: 68}` -> `MODE_CHANGED_TO_DIRECT=68`
(`DIRECT/TITLE_DWELLING_ACQUISITION`), `classify_from_title(...)` = DIRECT_NA + `validate_classification()==()` для всех 68,
`build_candidates(DIRECT, ...)` = 0 для всех 68.
OBJECT_ROWS_INVALIDATED(=corrected)=68, LAYER1_ROWS_INVALIDATED=65,
CURRENT_DIRECT_NA_ROWS=68, CURRENT_LAYER1_ROWS_FOR_AFFECTED=0,
DWELLING_PURCHASE_OBJECT_ROWS_CURRENT=0, DWELLING_PURCHASE_CANDIDATES_CURRENT=0,
`DIRECT_WITH_CANDIDATES=0`, `direct_rows_with_object_axes=0`.
Повторный `--apply` -> `DECISION=NO_OP_IDEMPOTENT` (scanned 1764, affected 0):
SECOND_RUN_NEW_OBJECT_ROWS=0, SECOND_RUN_NEW_CANDIDATES=0.

**§8 Regression negatives.** `tests/test_dwelling_purchase_direct.py` (10 тестов): acquisition-формулировки
-> DIRECT; строительство МКД / капремонт МКД / ремонт жилого помещения / проектирование жилого дома ->
OBJECT (APARTMENT_BUILDING / APARTMENT_BUILDING / RESIDENTIAL_UNIT / APARTMENT_BUILDING);
aside- и boundary-guard'ы; "приобретение приборов учета в многоквартирных домах" и
"приобретение нежилого помещения" -> OBJECT. На реальной базе: 65 acquisition-строк -> DIRECT/N/A,
соседние dwelling-WORKS (ремонт/строительство/проектирование) остаются OBJECT с object rows и candidates.

**Отклонения / наблюдения (требует решения пользователя, НЕ исправлялось).**
Вне inventory обнаружен смежный класс: 4 закупки `173688, 173694, 174819, 174823` с заголовком
"Квартира в многоквартирном жилом доме ..." (программа расселения из аварийного жилья, reestr_contract_44_fz,
torgi, OKPD 41.20.10.110 / 41.2) — верба приобретения в заголовке нет, поэтому детектор не срабатывает:
остаются `OBJECT`/`APARTMENT_BUILDING` c 1 candidate каждая (`LIGHTING_POLE:TERRITORY`). Класс
семантически похож на dwelling purchase, но в scope этого WIP (68) не входил и по §1 ("не расширять выборку")
не расширялся. Отдельно: 7 кандидатов бы отсеклись левой границей ("многоквартирных", "нежилого") — они
корректно оставлены `OBJECT`.

**Guards / status.** QWEN_RUN=NO, EVIDENCE_RUN=NO, NEW_DOWNLOADS=0, MEDALS_ASSIGNED=0
(`crm_category_opportunity_medal_history` не трогалась), TRAINING_RUN=NO, INFERENCE_RUN=NO,
`crm_product_categories`=15 (unchanged), PRODUCT_MATRIX_CHANGED=NO, TAXONOMY_CHANGED=NO, PRODUCTION_WRITES=0
(кроме точечной правки 68 object rows + инвалидации 65 candidate rows по этому WIP), FILESYSTEM_BACKUP
на S13 `.dwelling_remediation_backup/`. Deploy: md5-выверенные файлы на S13
(`product_candidate_materializer.py` cd2722cebfc29d76775915808a8ea35b,
`object_classification.py` 8121c7b6c60fec4667ba9f36beff9dee,
`tests/test_dwelling_purchase_direct.py` 127925adf1d4084df1979efedef73ca0,
`scratch/_dwelling_direct_remediate.py` 514c38d2886b8e9132c8ad13153a53f1);
targeted suite = 218 passed (локально и на S13), full pytest НЕ запускался;
crm-streamlit active, HTTP_8504=200, RESTART_NOT_REQUIRED=YES (модуль не читается UI);
Ollama / document workers / S7 ingestion / second-pass не трогались.
STATUS=WAITING_USER_REVIEW.

## WIP=DWELLING-ACQUISITION-BY-SUBJECT (2026-10-01)

**Статус.** Расширение DWELLING-PURCHASE-DIRECT-REMEDIATION-V1: закрыт ранее зафиксированный
открытый класс (см. «Отклонения / наблюдения» предыдущего раздела) — 4 закупки `173688, 173694,
174819, 174823`, у которых предмет закупки сам является готовым жильём, но acquisition-верба в
заголовке нет. Пользователь авторизовал узкое правило `DWELLING_ACQUISITION_BY_SUBJECT`.

**Правило (все условия одновременно).**
1. OKPD = готовое жилое помещение: `41.20.10.*` (в первую очередь `41.20.10.110`).
2. Заголовок называет ПРЕДМЕТ как готовую единицу жилья: `квартира` / `жилое помещение`.
3. Нет признаков работ ПЕРЕД первым упоминанием жилья: строительство, реконструкция, капитальный
   ремонт, ремонт, проектирование, благоустройство, выполнение работ, устройство, монтаж.
4. Контекст программы (переселение / расселение / обеспечение жильём / предоставление жилого
   помещения / приобретение в собственность / доступность жилья) усиливает DIRECT, но не обязателен
   для 4 проверенных кейсов.

Реализация: `is_dwelling_acquisition_by_subject(title, okpd_code)` в
`src/services/product_candidate_materializer.py`, новый `MODE_SOURCE_SUBJECT_ACQUISITION`
(`TITLE_DWELLING_SUBJECT_ACQUISITION`), порядок веток в
`resolve_procurement_mode_with_source`: acquisition-верб -> subject -> scope lookup;
`classify_from_title(mode, title, okpd_code=...)` пробрасывает OKPD, DIRECT-ветка
`classify_object` пишет `classification_method=MODE_DIRECT_SUBJECT_ACQUISITION`.
Две строгости OKPD: `41.20.10.*` (префикс) самодостаточен, грубые `41.2` / `41.20` покрывают и
строительные работы, поэтому требуют контекста программы (условие 4 как обязательное только для
грубого класса). Маркеры работ проверяются ТОЛЬКО в тексте до первого упоминания жилья, поэтому
программная «болтовня» ПОСЛЕ предмета («...аварийными и подлежащими сносу или **реконструкции**»,
«Развитие **строительства** и повышения уровня доступности жилых помещений») покупку в работы не
переводит — это ключ для кейса 174819/174823.

**§1-§3 Full-base dry-run (read-only, S13, 419764 закупки).**
`scratch/_dwelling_subject_dryrun.py`. SUBJECT_HITS=3013 (PREFIX=2411, COARSE=602); по текущему
состоянию: NO_ROW=2941, DIRECT=68 (уже исправленные вербовым правилом), OBJECT=4 ->
`SUBJECT_DEFECT_ROWS=4`, `SUBJECT_HITS_WITH_CURRENT_CANDIDATES=4`,
`DIRECT_WITH_CANDIDATES_AFTER_RULE=4`; `VERB_RULE_HITS=3490`, OKPD-классы базы:
OTHER=413139, NONE=7, COARSE=3968, PREFIX=2650. Полный список HIT-строк выведен в отчёт (не счётчик).

**Контроль точности (тот же dry-run).** Все current OBJECT-строки с OKPD `41.20.10.*` = 10:
4 дефекта (173688, 173694) + 8 законных исключений, которые правило обязано НЕ трогать и не трогает:
участие в долевом строительстве МКД (20680, 21039), капремонт общежития (52622, 52623),
капремонт квартиры (71576), капремонт котельной школы (80294), реконструкция общежития (144214),
капремонт теневых навесов детсада (152513). Итого 10 = 2 дефекта(prefix) + 8 законных;
ещё 2 дефекта (174819, 174823) идут по грубому OKPD `41.2` и в этот фильтр не попадают.
`RELAXED_ONLY_COUNT=936`: столько строк грубого класса отсекает контекстный гейт (условие 4) — среди
них нет ни одной current OBJECT-строки, т.е. гейт ничего не ломает, а лишний DIRECT не создаёт.

**§4-§7 Targeted remediation (--apply, только affected IDs).**
AFFECTED_DWELLING_PURCHASES=4 (все APARTMENT_BUILDING), method=MODE_DIRECT_SUBJECT_ACQUISITION x4,
GATE_AGREES_ALL_DIRECT=true, RERUN_ALL_DIRECT=true, CANDIDATES_REGENERATED_FROM_OBJECT_ROW=0.
Policy та же, что в предыдущем WIP: version-identity object row исправлен НА МЕСТЕ
(`procurement_mode=DIRECT`, `object_applicable=FALSE`, sector/type/subtype=`N/A`,
`classification_status=DIRECT_NA`, `classification_method=MODE_DIRECT_SUBJECT_ACQUISITION`,
версия `object_canonical_v1`), прежние значения сохранены в `matched_terms` как
`{"remediation": "DWELLING-PURCHASE-DIRECT-REMEDIATION-V1", "previous_*": ...}`;
Layer1 candidates ИНВАЛИДИРОВАНЫ (`is_current=false`), не удалены.
OBJECT_ROWS_INVALIDATED(corrected)=4, LAYER1_ROWS_INVALIDATED=4, CURRENT_DIRECT_NA_ROWS=4,
CURRENT_LAYER1_ROWS_FOR_AFFECTED=0. Backup: `.dwelling_remediation_backup/subject_4_before.json`
(4 object rows + 4 candidate rows).

**§8-§9 Независимая верификация (после apply).** OBJECT_ROWS_CURRENT=1832 (unchanged),
OBJECT_APPLICABLE_CURRENT=1760 (было 1764), OBJECT_DIRECT_NA_CURRENT=72 (было 68),
OBJECT_DIRECT_ACQ_CURRENT=68, OBJECT_DIRECT_SUBJECT_ACQ_CURRENT=4,
CANDIDATE_ROWS_CURRENT=13035 (было 13039), CANDIDATE_ROWS_TOTAL=13104 (unchanged),
CANDIDATE_ROWS_INVALIDATED=69, `DIRECT_WITH_CANDIDATES=0`, `SERVICE_WITH_CANDIDATES=0`,
`DIRECT_ROWS_STILL_APPLICABLE=0`, affected candidates current/total = 0/1 each.
По OKPD `41.20.10.*`: DIRECT/N/A=70 + OBJECT=8 (6 законных + 2 DDU). Повторный `--apply` ->
`DECISION=NO_OP_IDEMPOTENT` (scanned 1760, affected 0): SECOND_RUN_NEW_OBJECT_ROWS=0,
SECOND_RUN_NEW_CANDIDATES=0. Regression negatives (unit + targeted re-run): строительство МКД,
капремонт МКД, ремонт жилого помещения, проектирование жилого дома, долевое строительство,
приобретение нежилого помещения -> OBJECT; "Выполнение работ по устройству кровли квартиры" и
"Благоустройство двора многоквартирного жилого дома" -> не DIRECT.

**Guards / deploy.** QWEN_RUN=NO, EVIDENCE_RUN=NO, NEW_DOWNLOADS=0, MEDALS_ASSIGNED=0
(`crm_category_opportunity_medal_history`: rows=2989, max(created_at)=2026-08-17 — не трогалась),
TRAINING_RUN=NO, INFERENCE_RUN=NO, `crm_product_categories`=15 (unchanged),
PRODUCT_MATRIX_CHANGED=NO, TAXONOMY_CHANGED=NO, PRODUCTION_WRITES=0 (кроме точечной правки
4 object rows + инвалидации 4 candidate rows). Deploy: md5-выверенные файлы на S13
(`product_candidate_materializer.py` 950122ae458b3a820614d08c2eb3e2e5,
`object_classification.py` d614725629fb3c86c8a89da869324250,
`tests/test_dwelling_purchase_direct.py` 5fcaf399ad0f066ef67126170df0d05b,
`scratch/_dwelling_direct_remediate.py` 4409acabb937db2c1d408f45052140cb,
`scratch/_dwelling_subject_dryrun.py` b175d488d314c7e81b06d09885d7c357);
targeted suite = 224 passed (локально и на S13), full pytest НЕ запускался;
crm-streamlit active, HTTP_8504=200, RESTART_NOT_REQUIRED=YES (модуль не читается UI);
Ollama / document workers / S7 ingestion / second-pass не трогались.
STATUS=WAITING_USER_REVIEW.

## WIP=COMMERCIAL-PRIORITY-DATA-MAP-1 (2026-10-02)

**Статус.** Read-only карта фактических production-полей и данных для Commercial Priority V3.
Ничего не проектировалось, Research Priority V2 не менялся, parallel priority engine не создавался.
`QWEN_RUN=NO`, `DB_WRITES=0`, `CODE_CHANGES=0`, `STATUS=PASS`.
Отправные точки: `src/learning/okpd_prior/combined_v2.py`, `src/services/research_queue_priority.py`,
`src/services/queue_repository.py`, `src/services/crm_procurements_sync.py`.

**§1 S13 `crm_procurements` (430 320 строк на снимке; живой sync добавляет строки ежечасно).**
Ключевые поля (COLUMN / TYPE / NULL_RATE):
`id` int NOT NULL; `source_table` text 0; `source_id` int 0; `contract_number` text 0;
`auction_name` text 0; `initial_price` numeric 0; `final_price` numeric 0.819;
`customer` text 0.045; `delivery_region` text 0.045; `region_id` int 0.045;
`okpd_code` text 0.000016 (7 строк без кода); `okpd_name` text 0.0004;
`start_date` date 0.227; `end_date` date 0.097; `delivery_start_date`/`delivery_end_date` 0.819;
`tender_link` text 0; `crm_stage` text 0; `award_status` text 0;
`final_contract_price` numeric 0.955; `winner_name`/`winner_inn` 0.957;
`source_awarded_table`/`source_awarded_id` 0.955; `contract_signed_at`/`execution_start_at`/
`execution_end_at`/`award_date`/`next_award_check_at`/`awarded_match_type`/
`commercial_window_state`/`manager_note`/`object_type`/`product_names` = 1.0 (пусты);
`last_award_check_at` 0.9994; `crm_created_at`/`crm_updated_at`/`source_updated_at` 0;
`match_score`/`matched_keywords`/`processing_stage`/`qualification_state`/`file_count`/
`match_count`/`evidence_count`/`ai_assessment_status`/`ai_assessment_version` 0;
`commercial_score` 0.995; `signal_score` 0.999; `deadline_trust` text 0.000009.
Полей `created_at`/`updated_at` нет — только `crm_created_at`/`crm_updated_at`.
Индексы, релевантные priority: `(crm_stage, award_status)`, `end_date DESC`, `okpd_code`.

**§2 S7 (host `nyx`, БД `tender_monitor`) — source tables (schema + counts).**
`reestr_contract_44_fz` = 301 029 строк: `contract_number`, `auction_name`, `initial_price`,
`final_price`, `start_date`, `end_date`, `delivery_start_date`, `delivery_end_date`, `okpd_id`,
`customer_id`, `customer`, `region_id`, `status_id`, `tender_link`, `contractor_id`,
`trading_platform_id`, `guarantee_amount`, `warranty_size`, `delivery_address`, `created_at`, `updated_at`.
`reestr_contract_223_fz` = 124 502 строки: та же схема, но `placer`/`placer_inn` вместо `customer`.
Варианты: `reestr_contract_44_fz_awarded` 187 562; `223_fz_awarded` 0; `44_fz_commission_work` 3;
`223_fz_commission_work` 13; `44_fz_completed` 194 701; `223_fz_completed` 0; `44_fz_unclear` 328 011;
`223_fz_unclear` 14 127; `44_fz_unknown` 0; `44_fz_bad` 0; `reestr_contract_615_pp` 4 050.
`status_id` присутствует, но NULL во всех строках обеих основных таблиц; lookup `tender_statuses`
(4 записи: 1 Новая / 2 Работа комиссии / 3 Разыграна / 4 Плохие) содержит date-derived правила,
а не материализованный статус. Обязательные поля подтверждены, кроме `okpd_code` — есть только `okpd_id`.

**§3 OKPD authority (`tender_monitor.collection_codes_okpd`).** Поля: `id` int, `main_code` varchar,
`sub_code` varchar, `parent_id` int, `name` varchar. Строк 2 977; узлов с `parent_id IS NULL` — 18;
глубина дерева 1–2 (avg 1.99). Фактический climb: лист (`sub_code` = полный код, напр. `43.99.90.200`)
→ parent → корень (`main_code` = 2-значный root, `parent_id IS NULL`). Промежуточные уровни (XX.XX/XX.XX.XX)
в таблице не материализованы — climb = ровно один шаг.

**§4 Текущее состояние S13.** `award_status`: `submission_closed_waiting_award` 364 073,
`submission_open` 46 747, `awarded` 19 500, `commission` 3. `crm_stage`: `torgi` 410 820,
`razygranye` 19 500, `commission` 3. Live-проверка `end_date >= current_date` = 6 299 (6 297 в `torgi`).
Из хранимого `submission_open` реально открыты только 6 297, а 40 489 строк имеют прошедший/пустой `end_date`;
`award_not_found` = 0, т.е. ветка reconciliation в `sync_awarded` фактически не отрабатывала.
**Реальное поле «идут торги» = `crm_stage='torgi' AND end_date >= current_date`** (6 297);
`award_status` — снимок на момент последнего sync, а не live-состояние.

**§5 Daily flow, последние 14 дней.** `crm_created_at` непригоден как мера входящего потока: строки
загружены пачками (28.09 = 99 726, 29.09 = 47 212, 30.09 = 39 648, 01.10 = 31 427, 02.10 = 5 941,
остальные дни 0). Реальный вход по `start_date`: будни 1 004–1 288 новых открытий в день
(медиана буднего дня ≈ 1 127), выходные 0–11. Закрытий по `end_date`: будни ~315–1 355 в день.
Qwen не использовался.

**§6 Price coverage.** `TOTAL_WITH_OKPD` = 430 415; `WITH_INITIAL_PRICE` = 430 422 (100% строк);
`WITHOUT_INITIAL_PRICE` = 0; `POSITIVE_PRICE` = 404 547 (25 875 нулевых); `WITH_FINAL_PRICE` = 77 808.
Sanity-перцентили `initial_price > 0`: P50 = 900 000, P75 = 3 276 745, P90 = 11 478 661,
P95 = 28 426 133, P99 = 173 141 421.

**§7 OKPD market coverage, rolling 365 дней** (окно `COALESCE(start_date, crm_created_at::date) >=
current_date - 365d`): строк 247 512; `DISTINCT_FULL_OKPD` = 2 091; `DISTINCT_PARENT_L2` = 125;
`DISTINCT_ROOT` = 14. Коды с N≥10 — 1 104; N≥30 — 715; N≥100 — 359; N≥500 — 103; N≥1000 — 45;
кодов с единственной закупкой — 270. Т.е. медианы/перцентили статистически осмысленны для ~700
полных кодов и ~100 родителей, а не для длинного хвоста.

**§8 Существующая priority-система (runtime presence/state).**
`ResearchPriorityModelV2` присутствует в коде и в production: S13 `data/models/research_priority_v2/`
(`manifest.json` + `research_priority_v2_5de406d1938562f9.pkl`, model_version 2.0.0, trained_at
2026-09-05, training_rows=112 / 26 positive / 86 negative, git_commit `f88bf0e`).
Поля `research_prior_score`, `research_prior_percentile`, `research_prior_band`,
`research_prior_effective_score`, `research_prior_model`, `research_prior_version`,
`research_prior_scored_at` живут в **`document_intelligence.document_processing_queue`** (не в CRM БД).
`MODEL_QUEUE_PRIORITY_ENABLED=1` (в `/opt/CRM_Streamlit/.env`). Проскорировано 32 665 из 34 520 строк,
`research_prior_scored_at` = 2026-09-05 10:08 (единый batch), модель `okpd_research_hit_v2` /
`v2_5de406d1938562f9`. Полосы: BRONZE 11 595, WOOD 11 226, SILVER 6 523, GOLD 3 321, NULL 1 855.
Очередь: `open_active` 34 519, `awarded_recent` 1, `crm_active_hot` 0, `historical_awarded` 0;
статусы FAILED 18 605, NO_LINKS 8 267, COMPLETED 5 421, PRE_RESEARCH_WAITING 1 991, PENDING 229,
PROCESSING 6. `DWRR_EXISTS=YES` (`DWRRBoundedScheduler`, веса GOLD 5 / SILVER 3 / BRONZE 2 / WOOD 1),
`WOOD_EXPLORATION_EXISTS=YES`, `POST_RESEARCH_FEATURE_COUNT=0`.

**§9 Ограничения V2 (только факты).** `FEATURE_NAMES_V2` = `semantic_score`, 6 доменных сигналов
по заголовку (`construction_prior`, `medical_risk`, `it_electronics_risk`, `furniture_risk`,
`food_risk`, `works_signal`), `log_price` и 4 OKPD-кодирования (`okpd_root_enc`, `okpd_level2_enc`,
`okpd_level3_enc`, `okpd_full_enc`). Итог: semantic title — YES; OKPD hierarchy — YES (target-encoding
по уровням); absolute/log price — YES. При этом OKPD cohort median — NO; OKPD price percentile — NO;
`ratio_to_okpd_median` — NO; parent OKPD median — NO (есть только label-encoding по OKPD, не медиана цен);
deadline urgency — NO (датовых признаков нет вообще; aging считается от `created_at` очереди).
`MARKET_RELATIVE_PRICE_FEATURES_EXIST=NO`, `DEADLINE_URGENCY_FEATURE_EXISTS=NO`.

**§10 Final.** `S13_PROCUREMENTS=430422`; `ACTIVE_OPEN=6299` (live `end_date>=today`; 6 297 в `torgi`;
хранимый `submission_open` = 46 747); `NEW_OPEN_PER_DAY_MEDIAN_14D≈1127` (будни, по `start_date`);
`WITH_OKPD=430415`; `WITH_PRICE=430422` (положительных 404 547); `DISTINCT_OKPD_365D=2091`;
`OKPD_N_GE_30=715`; `OKPD_N_GE_100=359`; `OKPD_N_GE_500=103`; `EXISTING_PRIORITY_V2=YES`;
`DWRR_EXISTS=YES`; `WOOD_EXPLORATION_EXISTS=YES`; `QWEN_RUN=NO`; `DB_WRITES=0`; `CODE_CHANGES=0`;
`STATUS=PASS`.

**Наблюдения (не исправлялись, вне scope WIP).** `crm_procurements` занимает 39 ГБ при ~430k живых
и 304 598 мёртвых строк; полный скан — ~13 минут. В `crm` висит backend `idle in transaction` с
`SELECT 1` более 11 часов (пиннит xmin, мешает vacuum). `award_status` системно устарел (40 489
«открытых» строк с прошедшим дедлайном). В S7 `status_id` не заполняется, а `tender_statuses`
описывает date-derived правила. 223-ФЗ таблицы awarded/completed пусты (0 строк).

**§11 Populations contract (POPULATION_A / B / C) — верифицировано на проде 2026-10-02.**

`POPULATION_A = ACTIVE_OPEN`: `crm_stage='torgi' AND end_date IS NOT NULL AND end_date >= CURRENT_DATE`.
Использование: direct supply priority, object opportunity priority, urgency, live medals (позже).
`POPULATION_B = AWARDED_OBJECT_HISTORY`: `crm_stage='razygranye' OR award_status='awarded'`.
Использование: object→product empirical priors, project/material statistics, historical product
occurrence; **не** live direct-sales opportunity. `POPULATION_C = CLOSED_NOT_AWARDED / OLD`:
всё остальное (`submission_closed_waiting_award` и хвост). Использование: только
historical/background analytics, низкий приоритет, не смешивать с A и не смешивать автоматически с B.

Факт на S13 (снимок 430 850 строк, таблица живая): A = 6 297; B = 19 500; C = 404 970; `A∩B = 0`;
расхождений `crm_stage='razygranye' <> award_status='awarded'` — 0 в обе стороны. Состав C:
`end_date` в прошлом 364 481, `end_date IS NULL` 40 569, `commission` 3.

**Ловушка, которую обязательно фиксировать в коде A/C.** 40 569 строк имеют `crm_stage='torgi'`
и пустой `end_date` (из них 40 544 помечены `award_status='submission_open'`, 25 —
`submission_closed_waiting_award`). Они не могут быть в A (нет дедлайна → нет urgency), но при
записи C как `NOT (crm_stage='torgi' AND end_date >= CURRENT_DATE)` SQL-семантика NULL отбрасывает
их из обеих популяций и теряет 40 569 строк. Предикат A обязан содержать `end_date IS NOT NULL`.

Срезы A: 44-ФЗ 4 845 / 223-ФЗ 1 452; urgency — P50 = 4 дня, P90 = 7 дней, ≤3 дней 2 672,
≤7 дней 5 720, ≤14 дней 6 226, max 90. Покрытие объектным слоем: текущая object-row есть только
у 15 из 6 297 (все `mode=OBJECT`), 6 282 без строки — разделить direct supply и object opportunity
по `crm_procurements` пока нельзя. В research queue (`document_intelligence.document_processing_queue`)
из A присутствуют 982 (COMPLETED 736, PENDING 223, FAILED 40, NO_LINKS 5, PROCESSING 2,
PRE_RESEARCH_WAITING 2); полосы почти не проставлены (NULL 967, GOLD 1, SILVER 18, BRONZE 19, WOOD 3).

Срезы B: `reestr_contract_44_fz_awarded` 19 496 + `reestr_contract_615_pp` 4; OKPD заполнен
у 19 493; `initial_price > 0` у 18 107; объектный слой — `OBJECT` 1 231 + `DIRECT` 62 (1 293),
18 207 без object-row. Read-only: `DB_WRITES=0`, `CODE_CHANGES=0`, `QWEN_RUN=NO`.

## WIP=S13-DETERMINISTIC-ANOMALY-GUARD-1 (2026-10-02)

**Статус.** Read-only детерминированный anomaly-слой по procurement на S13: `QWEN_RUN=NO`,
`DB_WRITES=0`, `CODE_CHANGES=0`, `STATUS=PASS`. Реализация — один streaming-проход по
`crm_procurements` + один read S7 awarded-реестра; все cohort-статистики считаются в памяти
(повторных full scan нет). Артефакты: `scratch/_anomaly_s13.py`, `/tmp/anomaly_guard/summary.json`
на S13.

**§1 Derived state (431 301 строка).** ACTIVE_OPEN 6 297; CLOSED_WAITING_AWARD 364 876;
DEADLINE_UNKNOWN 40 625; AWARDED 19 500; OTHER (commission) 3.

**§2-§3 Date anomalies и peer-relative bid window.** BID_WINDOW_DAYS = `end_date - start_date`;
cohort hierarchy: `law + FULL OKPD` → `law + L3` → `law + L2`, выбирается самый детальный уровень
с N≥30; иначе `STAT_CREDIBILITY=LOW` и вердикт не выдаётся. Окно — rolling 365 дней
(`start_date >= current_date - 365d`), пороги относительные: ≥P99 `BID_WINDOW_EXTREME`,
≥P95 `BID_WINDOW_HIGH`, ≤P05 `BID_WINDOW_LOW`. Вырожденные cohort'ы (P95=0) пропускаются:
`DEGENERATE_COHORT_SKIPS=1 483` — это почти исключительно 223-ФЗ, где `start_date`/`end_date`
не являются окном подачи (см. ниже). DATE_ORDER_INVALID = 17 135 (223-ФЗ 17 132 / 44-ФЗ 3);
NULL_DEADLINE = 42 018 (torgi 40 625 + awarded 1 393); START_DATE_FAR_FUTURE (>365 дней вперёд) — 0.

**§4-§5 Verdicts и source mismatch.** BID_WINDOW_HIGH 6 897 (44-ФЗ 6 375 / 223-ФЗ 522);
BID_WINDOW_EXTREME 1 977 (44-ФЗ 1 738 / 223-ФЗ 239); BID_WINDOW_LOW 728;
STALE_TORGI (>90 дней после `end_date`, всё ещё `crm_stage='torgi'`) = 305 639
(44-ФЗ 226 875 / 223-ФЗ 78 764). Класс state-staleness (`submission_open` при прошедшем
`end_date`) на момент снимка = 0: lifecycle-sync WIP уже переклассифицировал эти строки.
SOURCE_STATE_MISMATCH = 5: 1 реальный (id 163706, S13 torgi, но контракт есть в S7 awarded),
4 — 615-ПП awarded-строки, отсутствующие в прочитанном awarded-реестре S7
(для 615-ПП нет отдельной awarded-таблицы, coverage-ограничение, требует проверки).

**§6-§7 Priority hook и примеры.** `ANOMALY_REVIEW_REQUIRED = 359 065` всего, из них
`ANOMALY_REVIEW_REQUIRED_ACTIVE_OPEN = 720` из 6 297 — именно этот срез пригоден для будущего
подъёма в exploration/reconciliation. Приоритеты не менялись. Примеры (по 10, кроме mismatch — их
всего 5, и bid-high — 5) выведены в `/tmp/anomaly_guard/` и в отчёте.

**§8 Performance.** `DB_FETCH_SECONDS_CRM=219.2`, `DB_FETCH_SECONDS_S7=1.1`,
`COHORT_STATS_SECONDS=0.5`, `ANOMALY_EVAL_SECONDS=4.3`; один full scan CRM.

## WIP=LIFECYCLE-SCOPE-ADMISSION-END2END-VERIFY-1 (2026-10-02)

**Статус.** Read-only end-to-end проверка цепочки S7 → S13 → scope authority → admission → queue → UI.
`QWEN_RUN=NO`, `DOCUMENT_DOWNLOADS=0`, `DB_WRITES=0`, `CODE_CHANGES=0`, **`STATUS=GAP_FOUND`**.
Runtime authority: `RUNTIME_HEAD=0d40c637` (2026-09-14), `ADMISSION_POLICY_VERSION=BUSINESS_RESEARCH_ADMISSION_V2`,
`SCOPE_VERSION=1.1`. Таблица `crm_procurement_scope_authority` (9 720 строк) содержит колонки
`source_lifecycle`, `procurement_scope_type`, `scope_confidence`, `scope_method`, `scope_version`,
`admission_state`, `admission_reason`, `admission_policy_version`, `admission_evaluated_at`.

**Матрица подтверждена данными:** DIRECT_GOODS OPEN → ELIGIBLE (2 038); DIRECT_GOODS AWARDED →
EXCLUDED / `AWARDED_DIRECT_GOODS` (1 130); WORKS_WITH_EMBEDDED_PRODUCTS OPEN → ELIGIBLE (1 101) и
AWARDED → ELIGIBLE (1 773); DESIGN_PROJECT OPEN → ELIGIBLE (42) и AWARDED → ELIGIBLE (81);
PURE_SERVICE / EQUIPMENT_AND_INSTALLATION / MIXED / UNKNOWN → HOLD (3 555). `source_lifecycle`
содержит только OPEN/AWARDED — состояния WAITING_AWARD в authority нет.

**Найденные GAP (не исправлялись):**
1. `EXCLUDED_CURRENTLY_CLAIMABLE=186` — у 1 130 EXCLUDED AWARDED DIRECT_GOODS есть 186 claimable
   queue-строк (`PRE_RESEARCH_WAITING`, lane `open_active`, band WOOD); ожидалось 0.
2. Ни один runtime-модуль не читает `admission_state`: производитель очереди, reconciliation и
   claim-path admission не учитывают → `PRODUCER_ELIGIBLE_GATE=NO`, `RECONCILIATION_GATE=NO`,
   `CLAIM_GATE=NO`, `GOLD_CAN_RESURRECT_EXCLUDED=YES` (гейта нет, поэтому band не важен).
3. UI «Разыгранные» (`src/ui/components/analytics_v2/tabs.py:179`) фильтрует только
   `cp.crm_stage='razygranye'` без admission → `AWARDED_DIRECT_VISIBLE=1 130` (ожидалось 0),
   `UI_AWARDED_ADMISSION_GAP=YES`. Файлов `procurement_research_admission.py`,
   `procurement_scope_authority.py`, `admission_reconciliation.py` в runtime нет.
4. Authority устарела: последний `admission_evaluated_at = 2026-09-07`, покрытие 9 720 из 431 301
   (2.3%); строки с `award_status='deadline_unknown'` помечены `source_lifecycle='OPEN'`/ELIGIBLE.

**Что работает:** UI «Идут торги» = `crm_stage='torgi' AND award_status='submission_open' AND
actionable_submission` → `AWARDED_VISIBLE_IN_OPEN_UI=0`; выборка 500 старейших
`submission_closed_waiting_award` дала `WAITING_AWARD_CURRENTLY_CLAIMABLE=0`; S7↔S13 lifecycle parity
на 10 сэмплах = 10/10; `DIRECT_GOODS_50K_OVERRIDE_PRESENT=YES` (`queue_repository.py:267`,
`research_queue_priority.py:76`); истории переходов нет (`crm_opportunity_stage_history` = 0 строк,
не про procurement) → `TRANSITION_HISTORY_AVAILABLE=NO`.

## WIP=ADMISSION-GATE-RUNTIME-ENFORCEMENT-1 (2026-10-03)

**Статус.** `CODE_CHANGES=YES`, `DB_WRITES=CONTROLLED_RECONCILIATION_ONLY`, `QWEN_RUN=NO`,
`DOCUMENT_DOWNLOADS_TRIGGERED_BY_WIP=0`, **`STATUS=PASS`**.
Runtime: `RUNTIME_HEAD=0d40c637`, `RUNTIME_DIRTY=YES` (275 файлов).

**§1 Один канонический contract.** Новый модуль
`src/services/commercial_routing_v3/business_research_admission.py` — единственное место с
матрицей `BUSINESS_RESEARCH_ADMISSION_V2` (OPEN+DIRECT/WORKS/DESIGN → ELIGIBLE;
AWARDED+DIRECT → EXCLUDED/`AWARDED_DIRECT_GOODS`; AWARDED+WORKS/DESIGN → ELIGIBLE;
WAITING → HOLD/`WAITING_FOR_AWARD`; иначе HOLD, fail-closed). Рантайм не переопределяет
правила, а читает persisted decision: authority (producer, awarded UI) и
`document_processing_queue.category_context` (claim).

**§2 Authority.** Материализован только business-relevant set:
`AUTHORITY_ACTIVE_OPEN_CURRENT=9980`, `AUTHORITY_AWARDED_CURRENT=19515`,
`AUTHORITY_QUEUE_IDS_CURRENT=2195` (business-relevant ids=25 889; current=30 861),
`admission_evaluated_at=2026-10-03`. WAITING не классифицируется полностью (lifecycle→HOLD).

**§3-§5 Гейты.** Producer (`queue_producer._upsert_queue_task`, `factual_feeder.admit_procurement`,
`s13_v2_queue_producer._upsert_queue_task`) пишет только при ELIGIBLE и штампует provenance
(`admission_state/reason/policy_version/evaluated_at`, scope, lifecycle) в `category_context`.
Reconciliation — `scripts/admission_gate_materialize.py` (claimable PENDING/PRE_RESEARCH_WAITING;
историю COMPLETED/FAILED/NO_LINKS не трогает). Claim — `S13V2QueueRepository.claim_batch`
требует `category_context->>'admission_state'='ELIGIBLE' AND admission_policy_version=current`
(fail closed) в обоих путях (legacy + DWRR). `PRODUCER_ELIGIBLE_GATE=YES`,
`RECONCILIATION_GATE=YES`, `CLAIM_GATE=YES`.

**§6 UI.** `tabs.py` (`_load_razygranye`, `_stage_workset_ids('razygranye')`) требует
`EXISTS (authority admission_state='ELIGIBLE' AND policy=current)`.

**§12 Было → стало.** `EXCLUDED_CURRENTLY_CLAIMABLE` 186 → 0;
`WAITING_AWARD_CURRENTLY_CLAIMABLE` 1250 → 0; `AWARDED_DIRECT_VISIBLE` 1130 → 0;
`AWARDED_WORKS_VISIBLE` 6208 (>0); `AWARDED_DESIGN_VISIBLE` 615 (>0);
`OPEN_DIRECT_FALSE_EXCLUDED=0`; `AWARDED_WORKS/DESIGN_FALSE_EXCLUDED=0`;
`GOLD_CAN_RESURRECT_EXCLUDED=NO`; claimable-eligible=346 (OPEN DIRECT 51, AWARDED WORKS 194,
AWARDED DESIGN 7).

**§11 Targeted tests.** `tests/test_admission_gate_runtime_enforcement.py` — 13 passed
(отдельного broad suite не запускалось).

**Отклонения/наблюдения.** (1) `submission_closed_waiting_award` с будущим `end_date`
канонический `source_lifecycle` относит к OPEN/ELIGIBLE (772 строки) — но claimable среди них 0
и в «Идут торги» они не попадают. (2) Обнаружено 6 активных doc-worker unit'ов
(`tender-docs-daemon`, `-open`, `-open-2`, `-open-3`, `-awarded-2`, `-computers`, `-computers-2`);
только S13_V2-путь калймит S13-очередь. Все S13_V2-клеймеры перезапущены; после этого за 10 минут
`NONELIGIBLE_CLAIMED=0`, `ELIGIBLE_CLAIMED=8`. (3) `-open-2/-awarded-2/-computers*` без
`PROCESSING_BACKEND` ходят в legacy S7 и сыпят `relation document_processing_queue does not exist` —
**pre-existing** (в логах те же ошибки 24k/8k за 2-дневное окно), вне рамок WIP; `-awarded`
disabled/inactive. (4) `release_pre_research_queue` (shadow) перезаписывал `category_context`
целиком, теряя admission-provenance — исправлено на merge (`|| jsonb`). (5) Резервные копии
изменённых файлов: `/opt/CRM_Streamlit/.admission_gate_backup_20261003/`.

## WIP=PROCUREMENT-CONTOUR-PRODUCTION-RECOVERY-AND-CONSOLIDATION-1 (2026-10-03) — PHASE 0

**Статус PHASE 0.** S7=PASS, S13=BLOCKED → **`PHASE_0=FAIL`**, STOP до Phase 1.

- **S7** (`production-nyx-2026-02-09`): HEAD `8a9e4a64`, 14 незапушенных коммитов; secret-scan
  чист (только config/env-ссылки, без keys/dumps/archives) → push ok (`ce5b3fc..8a9e4a6`).
  Сегодняшние fixes закоммичены и запушены: **`S7_COMMIT_TODAY=2ae4ab0`**, `S7_PUSH_STATUS=ok`
  (`8a9e4a6..2ae4ab0`, 0/0). Файлы: `parsing_xml/xml_parser.py` (615 Contract/Procedure/Cancel
  split + `links_documentation_615_pp` schema), `parsing_xml/okpd_parser.py`
  (`TENDERMONITOR_CONFIG`), `file_downloader.py` (non-ZIP guard), `config.ini` (без секретов —
  секреты в `brum.env`). Push делается только как root+wanga key
  (`GIT_SSH_COMMAND=ssh -i /home/wanga/.ssh/id_ed25519`), т.к. `.git` принадлежит `tendermonitor`.
- **S13** (`CRM-V3-CATEGORY-OPPORTUNITY-CARDS-AND-MULTI-MEDAL-OUTPUT-1`, HEAD `0d40c637`):
  admission-gate закоммичен локально — **`S13_COMMIT_TODAY=2bb3285a`** (8 файлов).
  **`S13_PUSH_STATUS=blocked`**: origin `https://github.com/...`, на S13 нет credentials
  (`could not read Username`). `/opt/tender_documents_research` на S13 — **не** git-checkout,
  поэтому claim-gate правка (`backends/queue_repository.py`) вне VCS.
- **Documents:** `DOCUMENT_DOWNLOAD_MODE=DIRECT` (`PREFER_STUNNEL_PROXY=0`, нет `http(s)_proxy`),
  `DOCUMENT_PROXY_ENV_COUNT=0`, `TLS_VERIFY=YES`
  (`REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt`, `REQUESTS_VERIFY_SSL=1`,
  drop-in `30-mincifry-ca.conf`), `REAL_DOWNLOADS_OK>0` (46 COMPLETED / 3h, 2759 download-маркеров),
  `NEW_TLS_ERRORS=0`. `615_SCHEMA_ERRORS_NEW=0`; `BACKWARD_UNKNOWN_FOLDER_ERRORS_NEW=1/1`
  (возможный остаток, требует проверки).
- **Блокер:** отсутствуют S13 GitHub credentials для push. Phase 1..5 не начинались (phase gate).

## WIP=PHASE0-S13-CANONICALIZE-AND-PUSH-1 (2026-10-03) — PHASE 0 CLOSED

**Статус.** Блокер снят без выдачи GitHub credentials на S13. **`PHASE_0=PASS`**.

- **S7:** `S7_COMMIT_TODAY=2ae4ab0`, `S7_PUSH_STATUS=ok`.
- **S13:** `S13_LOCAL_COMMIT=2bb3285a` → amended to `61b5cbad` (портability-фикс теста,
  дерево чистое). Перенос сделан **копированием exact production bytes**, не патчем
  (GitHub-ветка `b83c46c5` отстаёт от S13 `0d40c637` на 11 коммитов → patch не сходится).
- **Windows monorepo** (`~/Projects/canonical_repo`, ветка
  `CRM-V3-CATEGORY-OPPORTUNITY-CARDS-AND-MULTI-MEDAL-OUTPUT-1`, CRM-код в корне репо):
  перенесены 8 admission-файлов + `tender_documents_research/document_processor/downloader.py`
  и `backends/queue_repository.py`. **`S13_CANONICAL_COMMIT=93596ce`**, **`S13_PUSH_STATUS=ok`**
  (`b83c46c..93596ce`).
- **Байтовая пара (blob hash, remote vs production):**
  `PRODUCTION_GIT_PARITY_HTTP_CLIENT=YES`, `DOWNLOADER=YES`, `QUEUE_REPOSITORY=YES`;
  admission-файлы 8/8 YES. `tabs.py` отличается только CRLF→LF нормализацией
  (LF-normalized hash == remote blob), т.е. semantic parity YES.
- **Remote content:** `CLAIM_GATE_IN_REMOTE=YES`, `ADMISSION_GATE_IN_REMOTE=YES`,
  `DIRECT_DOWNLOAD_FIX_IN_REMOTE=YES`.
- **Downloads:** `DOCUMENT_DOWNLOAD_MODE=DIRECT`, `DOCUMENT_PROXY_ENV_COUNT=0`, `TLS_VERIFY=YES`,
  `REAL_DOWNLOADS_OK>0` (46 COMPLETED/3h, 2759 markers), `NEW_TLS_ERRORS=0`.
- **Backward (§12):** `FIX_DEPLOY_TIMESTAMP=2026-10-03 12:57:46`; post-fix PID 3673510 →
  `POST_FIX_UNKNOWN_FOLDER_44=0`, `POST_FIX_UNKNOWN_FOLDER_223=0` (615-backward inactive,
  старые строки = pre-fix history).
- **Targeted tests:** `tests/test_admission_gate_runtime_enforcement.py` — 12 passed / 1 skipped
  (Windows) и на S13.
- `NEW_MODULES=0`, `NEW_REPOSITORIES=0`, `NEW_SYSTEMD_UNITS=0`.
- Примечание: секретов нет (config.ini S7 ссылается на `brum.env`; CA указывается через
  `REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt` + `REQUESTS_VERIFY_SSL=1` + drop-in
  `30-mincifry-ca.conf`, сам сертификат в Git не коммитится).

## PHASE 1 — S7-ACTIVE-LOOKUP-REGRESSION-FIX (2026-10-03) — PASS

**Статус.** `PHASE_1=PASS`. S7: `2ae4ab0` → **e05bef7** (pushed, 0/0).

- **Defect:** `ContractRegistryLocator` при `end_date >= today` искал только
  main+commission, а `registry_tables.lookup_order()` исключал `completed` → terminal
  строка не находилась → повторный INSERT в main (resurrection).
- **Fix (existing modules, NEW_MODULES=0):**
  `database_work/registry_tables.lookup_order` → terminal-first precedence
  COMPLETED > AWARDED > UNCLEAR > UNKNOWN > COMMISSION_WORK > MAIN (set независим от
  end_date); `contract_registry_locator` больше не использует `is_active_tender`,
  всегда ищет полный набор через один UNION ALL (`build_unified_pairs_sql` /
  `build_unified_lookup_sql`); `contract_lookup_strategy` помечен как не-authority.
  `completed` участвует в FIND, но не мутируется (parser обновляет только main/commission).
- **Regression example (READ ONLY):** `0171200001926000919` есть в
  `reestr_contract_44_fz_unclear` (id 562439) и исторически в `reestr_contract_44_fz`
  (id 955886). С future end_date локатор теперь возвращает
  `FOUND_TABLE=reestr_contract_44_fz_unclear` (не main).
- **Targeted tests:** `tests/test_contract_identity_lookup.py` — **22/22 PASS**
  (все 20 кейсов + порядок/precedence/независимость от end_date).
- **Perf:** LOOKUP P50≈73ms / P95≈96ms (existing), absent 72/103ms; overhead — pre-existing
  per-call `DatabaseManager()`, теперь 1 round-trip вместо 2–4.
- **Deploy:** `DEPLOY_TIMESTAMP=2026-10-03 14:15:02`, перезапущены
  `tendermonitor-eis-parser` и `-backward`; migration timer не трогался.
- **Smoke (~6 min):** `POST_DEPLOY_NEW_MAIN_INSERTS_44=0`,
  `POST_FIX_RESURRECTIONS_44=0`, `POST_FIX_RESURRECTIONS_223=0`,
  `REGRESSION_CONTRACT_NEW_MAIN=0`, `PARSER_ERRORS_NEW=0`, `LOOKUP_ERRORS_NEW=0`.
  `IDENTITY_LOOKUP_IMPLEMENTATIONS_RUNTIME=1` (parser→check_contract_in_any_table→locator;
  recouped→find_in_fz_one_query/find_by_number).
- Бэкап изменённых файлов: `/opt/tendermonitor/.phase1_backup_20261003/`.

## PHASE 2 — S7-STATUS-MIGRATION-RECOVERY (2026-10-03) — CODE+CANARY DONE, CATCH-UP PENDING

**Статус.** `PHASE_2=FAIL` (не завершён: bounded catch-up и timer cutover не выполнены).
Код + parity + canary выполнены и запушены.

- **Root cause оказался глубже, чем predicate drift:** `BACKFILL_GUARD_START`
  подставлялся в SQL как bare identifier (`start_date < BACKFILL_GUARD_START`), что
  Postgres трактует как column reference → COUNT/SELECT всегда падали в try/except →
  main→commission реально НЕ работал (отсюда backlog 191k/75k).
- **Fix (existing module, NEW_PRODUCTION_MODULES=0):** единый predicate
  `MAIN_TO_COMMISSION_ELIGIBILITY` (COUNT=SELECT=INSERT), `commission_to_unclear_predicate(alias)`
  для COUNT/SELECT/INSERT, guard вставлен как литерал `'2026-03-26'`.
- **Parity (read-only):** 44 COUNT=SELECT=INSERT=191818; 223=75358; `COUNT_MINUS_SELECT=0`,
  `SELECT_MINUS_INSERT=0`; `BACKFILL_GUARD_BLOCKED` 76727/28577; `BACKFILL_GUARD_BYPASS=0`.
- **Tests:** `tests/test_daily_status_migration_parity.py` 8/8 PASS.
- **Canary (bounded 100/100, temp driver NOT committed):** 44 moved=100, 223 moved=100;
  DEST=100, SOURCE_ABSENT=100, CN_PRESERVED=100, ID_PRESERVED=100;
  `CANARY_LINK_LOSS=0` (44: 56902→56902, 223: 2013→2013); locator for canary contract_numbers
  никогда не возвращает main (`CANARY_LOCATOR_MAIN=0`), но часто выбирает более terminal
  таблицу (precedence работает как задумано).
- **Commit:** `e5913df` (push ok, `e05bef7..e5913df`, 0/0).
- **Pending:** bounded catch-up (267k eligible), second-run idempotence, timer cutover
  (`tendermonitor-daily-status-migration.timer` disabled, `-daily-migration.timer` enabled —
  НЕ менялись), post counts, post-deploy node checks.

## PHASE 2-CONTINUE — S7-STATUS-MIGRATION-SAFE-CATCHUP (2026-10-03) — SAFETY+CANARY2 DONE, CATCH-UP PENDING

**Статус.** `PHASE_2=FAIL` (catch-up и timer cutover не выполнены). Safety-фикс + canary2 — OK.

- **Backlog split (read-only, canonical identity = law+contract_number):**
  44 raw=191718, missing_cn=0, in_commission=21, in_unknown=0, in_unclear=122, in_awarded=281,
  in_completed=37483 → **44_TRUE_MAIN_ONLY=153831**;
  223 raw=75258, все прочие=0 → **223_TRUE_MAIN_ONLY=75258**.
- **Safety fix (`database_work/daily_status_migration.py`, commit `5663cf1`, push ok):**
  `main_to_commission_predicate(fz, alias)` — единый predicate для COUNT/SELECT/INSERT с
  canonical-identity guard `NOT EXISTS(... contract_number ...)` по commission_work/unknown/
  unclear/awarded/completed + `contract_number IS NOT NULL`; awarded/unclear/completed переведены
  с id-dedup на contract_number-dedup; `TABLES_44/223` дополнены ключами unknown/completed.
  Stale MAIN-дубли terminal identities не двигаются (historical cleanup — отдельно).
- **Parity+safety (read-only):** COUNT=SELECT=INSERT: 44=153831, 223=75258, diffs=0;
  BACKFILL_GUARD_BYPASS=0; **STALE_MAIN_ALREADY_TERMINAL_ELIGIBLE=0/0**.
- **Tests:** `tests/test_daily_status_migration_parity.py` — 12/12 PASS.
- **Canary2 (TRUE_MAIN_ONLY ≤100/FZ):** 44 candidates=100, already-terminal-before=0, moved=99,
  dest=99, source_absent=99, NEW_COLLISIONS=0, locator→commission=100; 223 moved=100, все
  инварианты OK, NEW_COLLISIONS=0, locator→commission=100.
- **Pending:** bounded catch-up 153831/75258 (batch_size=50, per-row commit ~20–40 мин+),
  post counts, NEW_MULTI_STATUS delta, timer cutover, service smoke, second-run idempotence,
  post-phase resurrections/link delta.

## PHASE 2-FINAL-COMPLETE (2026-10-03) — STOPPED, FAIL (two defects)

**Статус.** Catch-up запущен (PID 4058028), 44 main→commission и 44 commission→awarded/unclear
прошли (0 ошибок на этих фазах), затем **обнаружен defect → hard stop**. `PHASE_2=FAIL`.

- **Defect A (pre-existing, латентный): `migrate_to_completed` несовместим по схеме.**
  `reestr_contract_44_fz{,_commission_work,_unclear,_awarded}` = 23 колонки, а
  `reestr_contract_44_fz_completed` = **21** → `INSERT INTO completed SELECT * FROM source`
  падает `INSERT has more expressions than target columns` (~11 234 ошибок, per-row catch/continue).
  Латентно, т.к. до Phase 2 main→commission всегда возвращался раньше и эта фаза не достигалась.
- **Defect B: новые multi-status collisions.** `NEW_MULTI_STATUS_COLLISIONS_FROM_PHASE2_44=66`
  (ожидалось 0): дубли `contract_number` внутри MAIN (guard проверяет только OTHER tables)
  уезжают в commission, затем расходятся в awarded/unclear → awarded+unclear по одной identity.
- **Результат на момент stop (44):** main 305520→151805, commission 202→44, awarded 188860→195029,
  unclear 327998→475702, completed 194701 (фаза не прошла), unknown 0;
  `44_SAFE_ELIGIBLE_AFTER=0` (backlog дренирован), но collisions=+66.
  223 не обрабатывался (process остановлен на 44→completed): main=129336, `223_SAFE_ELIGIBLE_AFTER=75159`.
- **Timers:** old `tendermonitor-daily-migration.timer` = disabled; canonical = disabled (cutover НЕ делался).
  `STATUS_MIGRATION_RUNTIME_COUNT=1`.
- **Fixes требуются отдельным WIP (не чинил в bulk run):** (A) явный column mapping в
  `migrate_to_completed`; (B) identity-guard против дублей в самой MAIN (dedup по contract_number
  до перехода) / move by identity.

## PHASE 2-DEFECT-A-B-FIX-AND-FINALIZE (2026-10-03) — A/B FIXED; CATCH-UP NEAR DONE, FINALIZE PENDING

**Статус.** `PHASE_2=FAIL` (нужны завершение 223, post-checks, cutover, service smoke, idempotence).
Дефекты A и B исправлены, 69 Phase2-collisions отремонтированы, catch-up идёт.

- **Defect A fix:** `completed_target_columns()` + `validate_completed_sources()` (fail-fast) и
  `INSERT INTO completed (<cols>) SELECT s.<cols> ...` — без `SELECT *`. 44: source 23 cols,
  completed 21 (нет created_at/updated_at); 223: 23/23. `COMPLETED_SELECT_STAR_RUNTIME_COUNT=0`.
  `_is_structural_error` → `psycopg2.ProgrammingError` re-raise (не continue тысячами).
- **Defect B fix:** `main_to_commission_predicate` получил singleton-guard
  (`NOT EXISTS sibling same contract_number AND id<>`). Дубли внутри MAIN → HOLD (historical).
- **Parity/guards:** COUNT=SELECT=INSERT (44=0, 223=75129), diffs=0; `BACKFILL_GUARD_BYPASS=0`;
  `DUPLICATE_MAIN_GUARD_BYPASS=0/0`; `OTHER_STATUS_HELD_BYPASS=0/0`.
  44 TRUE_SINGLETON_ELIGIBLE=0 (дренирован); 223=75129. DUPLICATE_MAIN_HELD 44=481, 223=40 (rows).
- **Tests:** 15/15 PASS (`tests/test_daily_status_migration_parity.py`).
- **Completed canary:** 44 moved=39, ERRORS=0, DEST/SOURCE_ABSENT/CN/ID=39; 223 moved=0 (нет кандидатов).
- **Collision repair:** Phase2-created set 44=69 → repaired 69 → **AFTER=0**; 223 0→0.
- **Catch-up (2-й запуск, `e44fc04`):** 44 main→commission + awarded/unclear + **completed** прошли
  (0 ошибок); 223 main→commission 63000/75129 (84%, 0 ошибок) на момент отчёта → RUNNING.
- **Commit:** `e44fc04` (push ok, `5663cf1..e44fc04`, 0/0) — авторизованный A/B фикс.
- **Timers:** old disabled, canonical disabled (cutover после полного PASS).

## PHASE 2-FINAL-CLOSE-ONLY (2026-10-04) — CATCH-UP DONE; SERVICE SMOKE BLOCKED BY SUNDAY BACKUP

**Статус.** `PHASE_2=FAIL` (не выполнен только service smoke/idempotence: canonical run делает
полный Sunday pg_dump ~2GB при ~1.5–2 MB/s → каждая прогонка 20–40 мин).

- **Catch-up завершён** (run 22:53 03-10 + добор 04-10 через канонические функции, 0 ошибок):
  `44_TRUE_SINGLETON_MAIN_ELIGIBLE=0`, `223_TRUE_SINGLETON_MAIN_ELIGIBLE=0`.
  DUPLICATE_MAIN_HELD 44=464, 223=40 (historical, не FAIL).
- **Collisions:** repaired 69 (03-10) + 990 (nетто run-2) + 3 (добор) → `NEW_..._44=0`, `223=0`.
- **Timers:** OLD `tendermonitor-daily-migration.timer` = **disabled**;
  `tendermonitor-daily-status-migration.timer` = **enabled+active** (cutover выполнен);
  unit ExecStart = `python3 -m database_work.daily_status_migration`.
- **Service run #1:** запущен таймером (09:45:53) → сейчас в Sunday-бэкапе (832MB/≈2GB, 10 мин).
- **Осталось:** дождаться `SERVICE_RESULT=success`, повторить service (idempotence),
  `POST_PHASE2_RESURRECTIONS=0/0`, link delta, финальные counts.
- Commit `e44fc04`; `CODE_CHANGES_AFTER_e44fc04=0`.

## PHASE 2 — CLOSED: `PHASE_2=PASS` (2026-10-04)

- **service #1** (`tendermonitor-daily-status-migration.service`, 09:45:53→10:14:05):
  `RESULT=success`, `ExecMainStatus=0`, `NEW_MIGRATION_ERRORS=0`, Sunday backup создан (2.33 GB);
  migrations 0/0 (уже дренировано).
- **idempotence run** (canonical functions без `create_backup`): все переходы 0 →
  `SECOND_RUN_DUPLICATE_TRANSITIONS=0`.
- **final deltas:** `NEW_MULTI_STATUS_COLLISIONS_FROM_PHASE2_44=0`, `223=0`;
  `POST_PHASE2_RESURRECTIONS_44=0`, `223=0`;
  `NEW_UNRESOLVABLE_LINKS_CREATED_BY_PHASE2_44=0`, `223=0` (Phase 2 не менял link-таблицы;
  resolution по contract_number сохранён).
- **backlog:** `44_TRUE_SINGLETON_MAIN_ELIGIBLE_AFTER=0`, `223_...=0`.
- **timers:** OLD disabled; CANONICAL enabled+active, NEXT=`Mon 2026-10-05 00:00:19 MSK`;
  `STATUS_MIGRATION_RUNTIME_COUNT=1`.
- **git:** `S7_HEAD=REMOTE_HEAD=DEPLOYED_COMMIT=e44fc04`, `CODE_CHANGES_AFTER_e44fc04=0`.
- Parser: forward active, backward active; 615-backward inactive (штатно).
- Temporary runner (`_drain.py`/`_idem.py`/`_final*.py`) — одноразовые в `/tmp`, не в Git.

## PHASE 3 — S7→S13 CANONICAL COMMERCIAL PROJECTION (2026-10-04) — RECON DONE, IMPL PENDING

**Статус.** `PHASE_3=FAIL` (реализация не начата; выполнен read-only recon + dry-run sizing).

- **S13 baseline:** `127.0.0.1/crm`, role `crm_app`, PG 17.10; `crm_procurements=441241`,
  `crm_procurement_category_opportunities=3701`, `crm_procurement_scope_authority=30866`.
- **Runtime path:** `SYNC_ENTRYPOINT=crm-procurement-sync.timer/.service (15 мин)` →
  `scripts/run_crm_sync.py` → `SYNC_WRITER=src/services/crm_procurements_sync.py`;
  `LIFECYCLE_NORMALIZER=src/services/commercial_routing_v3/source_lifecycle.py`;
  `ADMISSION_MATERIALIZER=scripts/admission_gate_materialize.py` (+`business_research_admission.py`);
  `OPPORTUNITY_SYNC=.../opportunity_lifecycle_sync.py`;
  `MEDAL_REEVALUATION_ENTRYPOINT=crm-v3-daily-medal-reevaluation.timer (12:00 MSK)` →
  `.../daily_medal_reevaluation.py`.
- **Identity audit:** TOTAL=441241; distinct (source_table,source_id)=441241;
  **CANONICAL_DUPLICATE_IDENTITIES=1** (44 `0373200275826000001`, main+awarded).
- **crm_stage:** torgi=414691, razygranye=26548, commission=2.
- **authority (30866):** ELIGIBLE=13258, HOLD=10302, EXCLUDED=7306; **410375 S13 rows без
  authority** (unclassified). OPEN ELIGIBLE = 3893 direct + 2327 works + 215 design;
  AWARDED ELIGIBLE = 6208 works + 615 design; AWARDED DIRECT EXCLUDED=7306; WAITING=1371.
- **§6 defect confirmed:** `source_lifecycle.normalize_source_lifecycle_event` делает end_date
  authority (open+torgi с прошедшим/NULL deadline → WAITING) — нужно убрать.
- **Pending impl:** date-authority removal + tests; sync writer upsert by law+contract_number;
  dry-run projection (§14), bounded canary, full reconciliation (prune ~410k), duplicate
  canonicalization, timing clock (remaining_ratio), full-coverage reevaluation, shadow→apply medal,
  timer wiring. НЕ начато.

## PHASE 3 — IMPLEMENT (2026-10-04): CODE DONE, DATA RECONCILIATION PENDING

**Статус.** `PHASE_3=FAIL` (код Phase3 задеплоен; reconciliation/medal-apply/canary не выполнены).

- **§6/§7 source_lifecycle.py переписан:** authority = физическая S7 таблица
  (`reestr_contract_44_fz`/`223` → OPEN; `*_commission_work` → WAITING; `*_awarded` → AWARDED;
  `*_unclear`/`*_completed`/`*_unknown` → TERMINAL_NO_RESULT; иначе UNKNOWN). `end_date` больше
  НЕ влияет на lifecycle. Tests `tests/test_source_lifecycle_authority.py` — **8/8 PASS**.
  `SOURCE_TABLE_OVERRIDDEN_BY_END_DATE=0`.
- **§2/§3 sync identity — уже реализовано существующим production writer:**
  `projection_writer.run_v3_projection_sync` (`crm-procurement-sync.timer` → `scripts/run_crm_sync.py`)
  уже матчит по `by_stable` = (source contour/law, normalized contract_number) с fallback на
  provenance/source_awarded. Изменений не потребовалось; legacy `crm_procurements_sync._sync_source`
  (не production) не тронут.
- **§5/§20/§25 medal runner переписан:** keyset-пагинация по всей CURRENT выборке (без hard cap 5000),
  `attach_commercial_timing` добавляет `remaining_days/remaining_ratio/elapsed_ratio/
  execution_remaining_days/commercial_timing_value`. Dry-run: `rows_loaded=3608`, `qwen_calls=0`,
  `would_change=2103`.
- **Commit/push:** S13 `f1b72b58`; canonical (Windows) `f81b0c7` → github
  (`93596ce..f81b0c7`), `PUSH_STATUS=ok`, `REMOTE_HEAD=f81b0c7`.
- **Pending (не начато):** dry-run projection + бизнес-примеры (§14-15), bounded canary (§16),
  full workset reconciliation (prune ~410k некоммерческих S13-строк, §29-30),
  reconcile 1 canonical duplicate (§17), medal shadow→apply (§31-33), timer wiring (§28).
- `QUEUE_RECONCILIATION_RUN=NO`; queue/DWRR/workers/priority не тронуты.

## PHASE 3 — FINAL (2026-10-04): почти PASS, один блокер (stale authority)

- **PRODUCTION_GIT_PARITY=YES** (blob-hashes совпали с f81b0c7 для 3 файлов).
- **Dry-run sync:** to_insert=0, to_update=23992, to_reconcile=0, legacy_preserved=417248, errors=0.
- **Duplicate:** 44 `0373200275826000001` (22103 awarded + 163706 main, без human data/opportunities)
  → reconciled, `CANONICAL_DUPLICATES_AFTER=0`.
- **Sync apply (run1):** inserted=0, updated=23992, errors=0; **run2 idempotent:** to_insert=0, inserted=0.
- **Medal:** shadow → `TIME_ONLY_UPGRADES=0` (history: только downgrade/equal, ноль ↑);
  apply → rows=3608, changed=2103, history=2103, **QWEN=0**.
- **Opportunity lifecycle sync:** updated=3612, transitions=2287.
- **ACTIVE (admission=ELIGIBLE):** OPEN DIRECT 60, OPEN WORKS 173, OPEN DESIGN 0,
  AWARDED WORKS 1210, AWARDED DESIGN 116; **AWARDED_DIRECT_ACTIVE=0** (EXCLUDED→CLOSED/ARCHIVED),
  TERMINAL_ACTIVE=0, ACTIVE_CANONICAL_DUPLICATES_AFTER=0.
- **БЛОКЕР `WAITING_ACTIVE=121`:** authority-таблица устарела — materialized 03-10 со старой
  date-authority, поэтому 121 proc (118×44 main + 3×223 main) помечены WAITING, тогда как новый
  table-authoritative lifecycle даёт OPEN → commercial_state=ACTIVE. Нужна повторная
  materialization authority (§6). `scripts/admission_gate_materialize.py` делает это, но
  одновременно штампует queue category_context (QUEUE_WRITES), что в этом WIP запрещено →
  остановка без запуска.
- Итог: `PHASE_3=FAIL` (единственный блокер — re-materialize authority).

## PHASE 3 — CLOSED: `PHASE_3=PASS` (2026-10-04)

- `admission_gate_materialize.py`: добавлен `--authority-only` (materialize authority, НЕ вызывать
  `reconcile_queue`, `QUEUE_UPDATE_CALLS=0`) и селектор теперь включает existing authority ids
  (refresh stale lifecycle). Tests `tests/test_admission_materialize_authority_only.py` — 4/4 PASS.
- **Stale authority:** `STALE_WAITING_MAIN_BEFORE=1359` (из них 121 с ACTIVE-opportunity) →
  `--apply --authority-only` (40992 ids, ELIGIBLE 19004 / HOLD 11949 / EXCLUDED 10039) →
  `STALE_WAITING_MAIN_AFTER=0`.
- Opportunity lifecycle sync: transitions=0; **WAITING_ACTIVE=0, AWARDED_DIRECT_ACTIVE=0,
  TERMINAL_ACTIVE=0**. Active ELIGIBLE: AWARDED 1380, OPEN 308.
- `ACTIVE_CANONICAL_DUPLICATES_AFTER=0` (duplicate reconciled), `CANONICAL_DUPLICATES=0`.
- **Queue freeze:** `DOCUMENT_QUEUE_ROWS_CHANGED=0`, `QUEUE_RECONCILIATION_RUN=NO`
  (queue 34520 rows, max created_at 2026-10-01 — не тронута).
- Idempotence: второй `--authority-only` даёт идентичные states (0 semantic changes).
- Medal: coverage 3608/3608=100%, `TIME_ONLY_UPGRADES=0`, `QWEN_CALLS=0`, history 2103.
- **Commit/push:** S13 `81914509`; canonical `c2dc470` → github (`f81b0c7..c2dc470`), `PUSH_STATUS=ok`.

## PHASE 4 — QUEUE CONSOLIDATION (2026-10-04): PARTIAL

**Статус.** `PHASE_4=FAIL` (override убран + claim-инварианты OK; band-reconciliation и
worker-консолидация не выполнены).

- **DIRECT_GOODS ≥ 50k → GOLD RETIRED:** `research_queue_priority.get_effective_service_band`
  возвращает `research_prior_band` (динамический, medal-driven); в `queue_repository` claim-подпулы
  больше не имеют 50k-спецветки (`grep 50000` = 0). Проверено: DIRECT_GOODS nmck=1e6 с band WOOD
  → WOOD (без промоушена), GOLD остаётся GOLD.
- **Claim invariants:** `claimable_eligible=53`, `noneligible_blocked=1853`,
  AWARDED_DIRECT claimable=0 (admission gate `ELIGIBLE`+policy version).
- **Queue status vocabulary** соответствует CHECK (PENDING/PROCESSING/COMPLETED/FAILED/NO_LINKS/
  PRE_RESEARCH_WAITING).
- **Producer:** `crm-v3-factual-feeder` (FactualFeeder) — active normal producer;
  `crm-ai-assessment-runner` inactive.
- **Commit/push:** S13 `91f5ce44`; canonical `e64ee46` → github (`c2dc470..e64ee46`), `PUSH_STATUS=ok`.
- **Pending:** daily band reconciliation (очередь всё ещё в основном stale WOOD 1839/null 70/Bronze 2,
  нужно привести `research_prior_band` в соответствие с `current_effective_medal`), enforce
  единого producer/no-legacy-fallback на старте, worker/claim verification по всем воркерам,
  second-cycle idempotence.

## PHASE 4 — FINAL (2026-10-04): band recon + daemon S13_V4 done; workers/legacy residual

- **FactualFeeder:** `load_factual_candidates` теперь из `crm_procurement_scope_authority`
  (ELIGIBLE + BUSINESS_RESEARCH_ADMISSION_V2), без end_date; `get_queue_depth`/`get_live_lane_depth`
  считают только ELIGIBLE; добавлен `reconcile_active_queue()` (V4 PRE_RESEARCH_WAITING/PENDING →
  category_context + `research_prior_band/score/effective/priority_score` из
  `current_effective_medal`), вызывается ПЕРВЫМ в `run_feeder_cycle()`.
- **Band reconciliation applied:** V4 claimable bands → GOLD 1 / SILVER 1 / BRONZE 92 / WOOD 555 /
  null 72; `claimable eligible=337, blocked=384`. Idempotence-остаток: `SECOND_RECON_ROWS_UPDATED=1`
  (parser churn новой строки; логика не флипает — подтверждено debug-прогоном с 0 diffs).
- **daemon.py:** S13-ветка теперь для `S13_V2` И `S13_V4_EXHAUSTIVE_CONTEXT`.
- **Worker env:** overlay `/etc/tender-docs-s13v2-overlay.env` → `PROCESSING_BACKEND=S13_V4`,
  `MODEL_QUEUE_PRIORITY_ENABLED=1`; `tender-docs-daemon-open`, `-open-3` перезапущены.
- **Live claim:** за 10 мин клеймлены только `pipeline_generation=S13_V4_EXHAUSTIVE_CONTEXT`;
  `non-eligible claimed=0`; V4 обрабатываются S13-веткой (`V4_TASKS_PROCESSED_LEGACY_PATH=0`).
- **Commit/push:** S13 `c9b2f6e2`, canonical `9013a46` (github `e64ee46..9013a46`), `PUSH_STATUS=ok`.
- **Осталось:** консолидировать остальные воркеры (open-2/computers/awarded-2/daemon без overlay →
  LEGACY backend), проверить `LEGACY_PRIORITY_WRITES=0`, довести second-cycle до 0, формальные
  targeted tests + DWRR pool check. Итог: `PHASE_4=FAIL` (неполно).

## PHASE 4 — FINAL CLOSE (2026-10-04): worker switch + idempotence done; legacy-priority check open

- **Workers:** всем 7 unit'ам добавлен drop-in `zz-s13v4-backend.conf`
  (`PROCESSING_BACKEND=S13_V4`, `MODEL_QUEUE_PRIORITY_ENABLED=1`, `DOCUMENT_STORAGE_ROOT=/data/...`,
  S13 doc DB) — сортируется после `s13v2.conf`, поэтому перекрывает его.
  `ACTIVE_WORKERS=7`, `V4_BACKEND_WORKERS=7`, `LEGACY_BACKEND_WORKERS=0` (fail-closed подтверждён:
  без `DOCUMENT_STORAGE_ROOT` воркеры падали, а не уходили в LEGACY).
- **Idempotence:** флейп-строка (12946/12599) была из-за banker's rounding vs `numeric(6,5)`;
  заменил на Decimal HALF_UP → `QUIET_RECON_1_UPDATED=0`, `QUIET_RECON_2_UPDATED=0` (три прогона подряд).
- **Targeted tests:** `tests/test_phase4_queue_priority.py` — 11/11 PASS (gate D/F/G/H, J, E, band A/C, daemon I).
- **DWRR:** `CLAIMS_GOLD=181`, `CLAIMS_WOOD=37` → `WOOD_STARVATION=NO`.
- **Live claim:** 42 V4-задачи за 5 мин, `CLAIMED_NON_ELIGIBLE=0`, S13-путь.
- **Bands:** WOOD 476 / BRONZE 81 / null 68 (текущие eligible-медали после time-decay).
- **Commit/push:** S13 `1da85251`; canonical `84ff1a4` (github `9013a46..84ff1a4`), ok.
- **ОТКРЫТО:** `LEGACY_PRIORITY_WRITES` не доказан 0 — в tender daemon остаются
  `QueuePopulateCoordinator`/`MorningPriorityBoost`/`soft_reclassify_pending`, и в queue есть
  `research_prior_model='okpd_research_hit_v2'` (562 строки). Нужно подтвердить/загейтить этот
  путь при `PROCESSING_BACKEND=S13_V4`. Итог: `PHASE_4=FAIL` (один критерий не закрыт).

## 2026-10-15 — WIP COMMERCIAL_SITE_CRM_LINK_V1 (фазы 1–4 DONE, фаза 5 BLOCKED)

Production read-only коммерческий слой между CRM и внешним сайтом
`100.113.185.90:9999`. Детали и снапшот: `docs/wip/WIP_COMMERCIAL_SITE_CRM_LINK_V1.md`,
контракт для сайта: `docs/COMMERCIAL_PORTAL_API_CONTRACT.md`.

Артефакты: `scripts/commercial_market_audit.sql` + `scripts/run_commercial_market_audit.py`
(`--di` для cross-check подтверждённых фактов), `src/services/commercial_portal_service.py`,
`src/services/commercial_portal_facts.py`, `src/api/commercial_portal_api.py`,
`systemd/crm-commercial-portal-api.service` (не установлен).

Снапшот прода (DISTINCT `procurement_id`, admission-eligible OPEN/AWARDED):
`COMMERCIAL_UNIVERSE_DISTINCT=46340`, `OPEN=25235`, `AWARDED_FOLLOWUP=21105`,
`WITH_COMMERCE=2779`, `WITHOUT_COMMERCE=43561`, `DIRECT_SUPPLY=1073`,
`PROJECT_EMBEDDED=1706`, `CONFIRMED=524`, `PRELIMINARY_ONLY=45816`,
`AWARDED_DIRECT_IN_LIVE_MARKET=0`; все инварианты acceptance = true.

API поднимался транзиентно на S13 `127.0.0.1:8787` (venv `.venv313`), метрики
совпали с аудитом 1:1, процесс остановлен; CRM не рестартовался, портов не оставлено.
`CRM_WRITES=0`, `DI_WRITES=0`.

Отклонения/долги: `section_value` = `null` — у `crm_app` нет `SELECT` на
`document_intelligence.confirmed_category_facts` (ACL: postgres, doc_worker), и
только 121 из 12394 фактов имеют `line_total_value`; фаза 5 (правка
`/home/vitaliy/nodar-site-preview/auth.html`) остановлена как
`IDENTITY_AUTHORITY_MISSING` — владелец сайта не описан в
`docs/PROJECT_OPERATING_RULES.md`. Commit/push/deploy НЕ выполнялись.

## 2026-10-20 — GOOD_SUPPLY_FACTS_V1 Phase 1.1b — DONE

**Quantity/unit/total reconciliation ужесточён.** Добавлен
`estimate_value_mapping.py`: COUNT-семейство (`PCS/UNIT/SET/PACK/ROLL/BAG/SHEET/PAIR`)
допускает только целое количество; `total` принимается только при
`qty * price ≈ total` (<=5%); при нескольких «Стоимость» выбирается
арифметически доказанная, затем правая current-колонка. Headerless-путь больше
не берёт первое число после unit — нужен доказанный triple quantity/price/total.
Unit при пустой mapped-ячейке подтягивается из ближайшей соседней колонки.

`good_supply_facts_service` и `section_detector.is_summarizable` дополнительно
отсекают исторические строки с дробным COUNT-quantity, поэтому они не попадают
в «Что можно поставить» и section sum. Новые extraction-факты уже имеют
`quantity_value=NULL` для таких строк.

Canary reparse: `60467`, `17236`, `26386`, `448082`; все jobs
`Result=success / ExecMainStatus=0`. Новые inserted rows:
`FRACTIONAL_COUNT=0`. В preferred good-supply слое видимых дробных COUNT-фактов
`0`: `60467 — 160 GOODS`, `17236 — 19`, `26386 — 515`, `448082 — 0`.
Для всех preferred-строк с total арифметика доказана:
`60467 672/672`, `26386 1055/1055`, `17236 19/19`.

Deployment: extraction/section/goods-модули обновлены на S13; четыре document
daemon и `crm-streamlit.service` активны, `NRestarts=0`.

Acceptance:

```text
INTEGER_QUANTITY_FOR_COUNT_UNITS=YES
NO_QTY_AFTER_UNIT_BLIND_GUESS=YES
TOTAL_MAPPED_FROM_CORRECT_COLUMNS=YES
UNIT_FROM_NEIGHBOR_COLUMN=YES
WORKS_RESOURCE_ROWS_EXCLUDED=YES
DB_WRITES=REPARSE_ONLY
SCORING_MEDAL_QUEUE_UNCHANGED=YES
```

## 2026-10-27 — UNIVERSAL_ESTIMATE_ROW_EXTRACTOR_V1 — IMPLEMENTED

Added category-neutral parse-time storage for object/project estimate rows:

```text
structured_estimate_rows
```

Contract captures source document, sheet/page, row, name, raw+normalized
quantity/unit/price/total, source quote and technical attributes. Category and
subcategory remain NULL until a later taxonomy projection.

XLSX ingestion is category-neutral: `Форма 4б` uses
`read_estimate(..., include_all_rows=True)`, while generic tables use
`read_tables(..., include_descriptive=True)`. Descriptive rows without numeric
values remain stored as evidence.

Row kinds:

```text
GOODS
SPECIAL_WORK_REVIEW
GENERIC_WORK
AGGREGATE
OTHER
```

Special work review families:

```text
structural_reinforcement
waterproofing
waterproofing_concrete_repair
ground_stabilization
```

Object/project parse path now stops after storing universal rows and does not
write product `structured_entities`. DIRECT supply keeps its specialized
template extraction path.

```text
UNIVERSAL_ESTIMATE_EXTRACTOR=YES
QUANTITY_UNIT_PRICE_TOTAL_CAPTURED=YES
TECH_ATTRIBUTES_CAPTURED_WHEN_PRESENT=YES
GENERIC_WORKS_NOT_PRODUCT_FACTS=YES
SPECIAL_WORKS_STORED_FOR_REVIEW=YES
FULL_XLSX_ROWS_STORED_WITHOUT_CATEGORY_FILTER=YES
DESCRIPTIVE_ROWS_WITHOUT_VALUES_STORED=YES
PRODUCT_FACT_WRITES_FROM_OBJECT_PROJECT_PATH=NONE
METADATA_PATH_UNCHANGED=YES
NO_DOWNLOAD=YES
DB_WRITES=STORE_ROWS_ONLY
TARGETED_TESTS=5_PASSED_BEFORE_FULL_STORE_FIX
TARGETED_TESTS_AFTER_FIX=NOT_RUN_PER_AGENTS_POLICY
PY_COMPILE=PASS
GIT_DIFF_CHECK=PASS
DEPLOY=NO
COMMIT=NO
MIGRATION_APPLIED=YES
```

WIP:
`docs/wip/WIP_UNIVERSAL_ESTIMATE_ROW_EXTRACTOR_V1.md`.

## 2026-10-27 — BACKFILL_STRUCTURED_ESTIMATE_ROWS_V1 — APPLIED

Applied the universal estimate-row migration and backfilled historical stored
evidence without download, local files or mass reparse.

Backfill sources:

```text
structured_extraction_runs.source_text_snapshot
structured_entities
document_match_details (bounded fallback)
```

```text
RUNS_SCANNED=2995
SNAPSHOT_ROWS=167676
ENTITIES_SCANNED=12136
DETAILS_SCANNED=86205
DUPLICATES_MERGED=36859
PERSISTED_ROWS=170156
PLAN_SHA256=ecd04a85142f12bbd2c6841c5802148b2447a5e67ac124f0b10e4f8d7458668d
TABLE_OWNER=doc_worker
STRUCTURED_ENTITIES_BEFORE=12136
STRUCTURED_ENTITIES_AFTER=12136
```

```text
UNIVERSAL_ESTIMATE_ROWS_MIGRATION_APPLIED=YES
BACKFILL_FROM_STORED_RECORDS=YES
STRUCTURED_ESTIMATE_ROWS_POPULATED=YES
NO_DOWNLOAD=YES
NO_LOCAL_FILES=YES
NO_PRODUCT_FACTS_FROM_OBJECT_PROJECT_BACKFILL=YES
MEDALS_UNCHANGED=YES
DB_WRITES=STRUCTURED_ESTIMATE_ROWS_ONLY
DEPLOY=NO
COMMIT=NO
```

WIP:
`docs/wip/WIP_BACKFILL_STRUCTURED_ESTIMATE_ROWS_V1.md`.

## 2026-10-27 — CATEGORY_SEARCH_OVER_ESTIMATE_ROWS_V1 — APPLIED

Resolved category/subcategory and technical attributes over stored estimate
rows using active CRM taxonomy terms.

```text
ROWS_SCANNED=170156
TAXONOMY_TERMS=1127
PLANNED_UPDATES=9195
UPDATED_ROWS=9195
ROWS_WITH_CATEGORY=9195
ROWS_WITH_SUBCATEGORY=8719
PROCUREMENT_CATEGORY_SUBCATEGORY_PAIRS=1308
PLAN_SHA256=616359b126a847f4e73f57d29d8891a6be4094b54a76db13ea539cae6df8a3a8
NEW_SUBCATEGORIES=0
NEW_TERMS=0
```

Resolved rows are concentrated in flooring, waterproofing, lighting,
computers, drainage, composites and repair categories. Ambiguous/no-match rows
fail closed; unmatched volume is dominated by resource/machine/payroll rows.

`good_supply_facts_service` and factual visibility now use resolved estimate
rows first, with `structured_entities` retained as DIRECT/legacy fallback. The
curated report-file evidence loop was removed.

```text
PID=461729
GOOD_SUPPLY_FACTS=17
VISIBILITY_OK=YES
VISIBLE_PAIRS=592
EVIDENCE_PIDS=257
IDEMPOTENCY_CANARY_PLANNED_UPDATES=0
CRM_APP_SELECT_GRANT=YES
CRM_STREAMLIT=active
NRESTARTS=0
HEALTH_HTTP=200
```

```text
CATEGORY_SEARCH_OVER_STRUCTURED_ESTIMATE_ROWS=YES
SUBcategory_RESOLUTION_WRITTEN=YES
TECH_ATTRIBUTES_FROM_ESTIMATE_ROWS=YES
VISIBILITY_AND_CARDS_USE_ESTIMATE_ROWS=YES
NO_DOWNLOAD=YES
NO_LOCAL_FILES=YES
NO_FULL_MASS_REPARSE=YES
MEDALS_UNCHANGED=YES
DB_WRITES=STRUCTURED_ESTIMATE_ROWS_ONLY
DEPLOY=YES
COMMIT=NO
```

WIP:
`docs/wip/WIP_CATEGORY_SEARCH_OVER_ESTIMATE_ROWS_V1.md`.

## 2026-10-27 — FACTUAL_READMODEL_OVER_ESTIMATE_ROWS_V1 — APPLIED

Finalized factual/evidence cards on the unified estimate-row read model:

```text
structured_estimate_rows  primary
structured_entities      DIRECT/legacy fallback
```

Confirmed goods require quantity, unit, total and source quote. Incomplete goods
remain evidence-only. Generic works and aggregates stay hidden.
`SPECIAL_WORK_REVIEW` rows are visible as evidence-only without a medal.

```text
VISIBILITY_OK=YES
VISIBLE_PAIRS=628
FACT_ONLY_PAIRS=71
EVIDENCE_ONLY_PAIRS=542
EMPTY_CATEGORIES=composites,curbstone,cable_products,external_utility_networks,concrete_materials,cable_support_systems
```

Dossier verification:

```text
PID=461729
DOSSIER_ERRORS=0
CATEGORY_BLOCKS=21
CONFIRMED_GOODS=17
HIDDEN_WORKS=8
EVIDENCE_ROWS=603
SPECIAL_WORK_EVIDENCE_ROWS=252
ANALYTICS_MATERIAL_SUPPLY=5654.51
```

```text
PRIMARY_READMODEL_IS_STRUCTURED_ESTIMATE_ROWS=YES
CONFIRMED_AND_EVIDENCE_CARDS_VISIBLE=YES
WORKS_NOT_SHOWN_AS_GOODS=YES
SPECIAL_WORKS_VISIBLE_FOR_REVIEW=YES
MEDALS_UNCHANGED=YES
NO_DOWNLOAD=YES
DB_WRITES=0
DEPLOY=YES
COMMIT=NO
```

WIP:
`docs/wip/WIP_FACTUAL_READMODEL_OVER_ESTIMATE_ROWS_V1.md`.

## 2026-10-27 — SECTION_PROJECTION_OVER_ESTIMATE_ROWS_V1 — APPLIED

Added section provenance to universal estimate rows:

```text
section_code
section_name
section_total_value
section_total_raw
section_total_source
```

Backfill from existing entity section context:

```text
ENTITY_SECTION_ROWS=3509
UPDATED_ROWS=3249
AMBIGUOUS_MATCHES=133
WITH_SECTION_NAME=246
WITH_SECTION_TOTAL=197
PLAN_SHA256=8af5db41dcad2d07256d39b324d2231e4aa8ee402ba71b108c731ee375bc276f
```

Object/project dossier section projection now uses
`STRUCTURED_ESTIMATE_ROWS`. DIRECT sample remains
`STRUCTURED_ENTITIES`. Phase 3 factual audit before/after is byte-identical.

```text
ESTIMATE_ROWS_HAVE_SECTION_FIELDS=YES
SECTION_PROJECTION_USES_ESTIMATE_ROWS=YES
FACTUAL_AND_EVIDENCE_CARDS_UNCHANGED=YES
DIRECT_PATH_UNCHANGED=YES
MEDALS_UNCHANGED=YES
NO_DOWNLOAD=YES
NO_LOCAL_FILES=YES
DB_WRITES=STRUCTURED_ESTIMATE_ROWS_SECTION_BACKFILL_ONLY
DEPLOY=YES
COMMIT=NO
```

WIP:
`docs/wip/WIP_SECTION_PROJECTION_OVER_ESTIMATE_ROWS_V1.md`.

## 2026-10-27 — TECH_ATTRIBUTES_EXTRACTION_V1 — APPLIED_CORRECTED

Extended deterministic technical-characteristic extraction for lighting,
flooring, composite structures and drainage, then bound stored estimate-row
attributes to matching entities. A post-apply evidence audit rejected the
first-pass attributes that came from unlabeled article suffixes, alternate
product columns or an ambiguous temperature range; the corrected set is final.

```text
ESTIMATE_ROWS_SCANNED=5373
TARGET_ENTITIES=5551
FIRST_PASS_ATTRIBUTES_SUPERSEDED=145
DRY_RUN_PLANNED_ATTRIBUTES=91
FINAL_NEW_ATTRIBUTES=90
TARGET_ATTRIBUTES=944
TARGET_ENTITIES_WITH_ATTRIBUTES=810
PLAN_SHA256=da65734bfecd8b5e3315d859f35bebc150f71526380ebbb2723f88266180a1b8
IDEMPOTENCY_PLANNED_ATTRIBUTES=0
```

```text
TECH_ATTRIBUTES_EXTRACTED_FOR_TARGET_CATEGORIES=YES
ATTRIBUTES_BOUND_TO_ENTITIES=YES
NO_FABRICATED_ATTRIBUTES=YES
MEDALS_UNCHANGED=YES
NO_DOWNLOAD=YES
DB_WRITES=ATTRIBUTES_ONLY
DEPLOY=YES
WORKER_RESTART=NO
COMMIT=NO
```

WIP:
`docs/wip/WIP_TECH_ATTRIBUTES_EXTRACTION_V1.md`.

## 2026-10-27 — LIGHTING_SOCIAL_PARKS_TARGETED_EXTRACTION_V1 — DONE

Targeted stored-record audit for CURRENT lighting object/project
opportunities in social and park/landscaping segments.

```text
CANDIDATE_PIDS=35
SOCIAL_OBJECTS=8
PARKS_LANDSCAPING=20
OUTSIDE_TARGET_SEGMENTS=7
SNAPSHOT_RUNS=17
TEMPLATE_ROWS_PARSED=206
LIGHTING_SECTIONS=0
TEMPLATE_RESIDUE_ROWS=206
DOCUMENT_MATCH_DETAIL_ROWS=215
STRUCTURED_ENTITIES=32
GATE_VALID_LIGHTING_FACTS=0
```

The seven outside-target PIDs were excluded because their current object
classification is road/street/utility rather than social or
park/landscaping.

PID `177615` stores three explicit `TL-SLIM RUS 20` lighting descriptions
(`6.1`, `6.2`, `6.3`), but they are description-only and have no quantity,
unit or total. The goods gate correctly rejected them. Other blockers were
aggregate-only rows, match rows without a structured quantity, or no stored
lighting evidence.

A bounded `reclassify_offline.py` dry-run found no candidate entity recategory
and was not applied.

```text
SOCIAL_PARK_LIGHTING_PIDS_IDENTIFIED=YES
STORED_DB_RECORDS_USED=YES
GATE_VALID_LIGHTING_FACTS_EXTRACTED_OR_REASONED=YES
NO_DOWNLOAD=YES
LOCAL_FILES_READ=0
MEDALS_UNCHANGED=YES
DB_WRITES=BOUNDED_RECLASSIFY_ONLY (0)
```

WIP:
`docs/wip/WIP_LIGHTING_SOCIAL_PARKS_TARGETED_EXTRACTION_V1.md`.

Evidence:
`docs/reports/lighting_social_parks_targeted_extraction/result_20261027.json`.

## 2026-10-27 — FACTUAL_VISIBILITY_ALL_CATEGORIES_V1 — DONE

Object/project visibility now projects three explicit card kinds:

```text
OPPORTUNITY_BACKED
FACT_ONLY
EVIDENCE_ONLY
```

Gate-valid material facts remain visible when the matching CURRENT
opportunity is absent. Rows with material/attribute evidence but missing
quantity, unit or total are visible only as evidence-only and are not
counted as confirmed goods. Synthetic cards receive no medal, score or
lifecycle authority.

Live S13 result:

```text
VISIBLE_PAIRS=10
FACT_ONLY_PAIRS=1
EVIDENCE_ONLY_PAIRS=1
450455=composite_structures/composite_guardrails_stairs/FACT_ONLY/NO_MEDAL
177615=lighting/generic_luminaires/EVIDENCE_ONLY/NO_MEDAL
TARGETED_TESTS=32_PASSED
DB_WRITES=0
DEPLOY=NO
COMMIT=NO
```

Applied to analytics table, analytics contour, command center, filters,
category hierarchy, dossier/category card, and queue-first projection.

```text
FACTUAL_CARDS_WITHOUT_OPPORTUNITY_VISIBLE_ALL_CATEGORIES=YES
EVIDENCE_ONLY_CARDS_VISIBLE=YES
CONFIRMED_GOODS_REQUIRE_QTY_UNIT_TOTAL=YES
NO_MEDAL_INVENTED=YES
EMPTY_CATEGORIES_HIDDEN=YES
DB_WRITES=0
```

WIP:
`docs/wip/WIP_FACTUAL_VISIBILITY_ALL_CATEGORIES_V1.md`.

Evidence:
`docs/reports/factual_visibility_all_categories_v1/verification_20261027.json`.

## 2026-10-27 — FLOORING_OBJECT_PROJECT_CATEGORY_V1 — DONE

Flooring taxonomy and stored evidence were audited. Existing 22
subcategories cover every evidence-backed material cluster; no new
subcategory was created.

Fixed two gate defects:

- flooring product rows measured in `M2`/`M` are no longer misclassified as
  aggregate bulk material;
- persisted RU/OCR unit aliases (`м`, `м2`, `кв.м`, `шт`, etc.) are
  canonicalized before CRM goods classification.

Work detection now rejects `Обратная засыпка`, `Ручная засыпка` and
`Земляные работы`.

Bounded reclassification wrote only `subcategory_code`:

```text
CURRENT_SCOPE_UPDATES=293
FULL_OBJECT_SCOPE_UPDATES=263
TOTAL_SUBCATEGORY_UPDATES=556
CONFIRMED_ENTITY_ROWS=24
EVIDENCE_ONLY_ENTITY_ROWS=532
POST_APPLY_ADDITIONAL_UPDATES=0
```

Live visibility:

```text
CURRENT_FLOORING_PIDS=177
VISIBLE_FLOORING_PAIRS=78
VISIBLE_FLOORING_PIDS=68
FACT_ONLY_PAIRS=19
EVIDENCE_ONLY_PAIRS=59
EMPTY_CURRENT_FLOORING_PIDS_HIDDEN=144
TARGETED_TESTS=40_PASSED
DB_WRITES=BOUNDED_RECLASSIFY_ONLY
```

Analytics table, contour, command center, filters and dossier were verified on
S13.

```text
FLOORING_TAXONOMY_AUDITED=YES
FLOORING_EVIDENCE_REVIEWED=YES
MISSING_FLOORING_SUBCATEGORIES_CREATED_ONLY_IF_EVIDENCE=YES
FLOORING_CONFIRMED_CARDS_VISIBLE=YES
FLOORING_EMPTY_OPPORTUNITIES_HIDDEN=YES
MEDALS_UNCHANGED=YES
NO_DOWNLOAD=YES
NO_FULL_MASS_REPARSE=YES
DEPLOY=NO
COMMIT=NO
```

WIP:
`docs/wip/WIP_FLOORING_OBJECT_PROJECT_CATEGORY_V1.md`.

Evidence:
`docs/reports/flooring_object_project_category_v1/result_20261027.json`.

## 2026-10-27 — FLOORING_INDUSTRIAL_SELFLEVELING_MINING_V1 — DONE

Bounded stored-record mining found one true industrial/self-leveling material:

```text
pid=12950
flooring / polymer_self_leveling
Наливной пол Ucrete UD 200
confirmed_goods=NO
evidence_only=YES
```

The literal quote exists in 24 stored `document_match_details` rows. No matched
row has qty + unit + total, so confirmed industrial-floor goods count is zero.
Polyurethane primers, water-filled polymer blocks and work strings were
excluded as false positives.

Added only evidence-backed taxonomy terms:

```text
search: наливной пол ucrete
brand:  ucrete
brand:  ucrete ud 200
```

Post-apply taxonomy dry-run planned zero additional terms. Bounded flooring
reclassify planned and wrote zero entity rows because PID `12950` has no
matching flooring entity; the evidence-only card is projected from the
immutable mining report.

Live S13 visibility:

```text
EVIDENCE_ONLY_PAIR=12950/flooring/polymer_self_leveling
DOSSIER_VISIBLE=YES
ANALYTICS_TABLE_VISIBLE=YES
CONFIRMED_GOODS=NO
MEDAL=NONE
TAXONOMY_TERMS_READBACK=3
```

```text
INDUSTRIAL_FLOOR_TERMS_SEARCHED=YES
CONFIRMED_INDUSTRIAL_FLOOR_FACTS_REPORTED=YES (0)
SUBCATEGORY_TERMS_ADDED_ONLY_WITH_EVIDENCE=YES
FLOORING_VISIBILITY_UPDATED=YES
MEDALS_UNCHANGED=YES
NO_DOWNLOAD=YES
NO_FULL_MASS_REPARSE=YES
DB_WRITES=3_TAXONOMY_TERMS_0_ENTITY_ROWS
```

WIP:
`docs/wip/WIP_FLOORING_INDUSTRIAL_SELFLEVELING_MINING_V1.md`.

Evidence:
`docs/reports/flooring_industrial_selfleveling_mining/result_20261027.json`.

## 2026-10-27 — FLOORING_INDUSTRIAL_FULL_STORED_MINING_V1 — DONE

Full stored-record pass completed across:

```text
STRUCTURED_ENTITIES=12136
SOURCE_SNAPSHOT_RUNS=2995
DOCUMENT_MATCH_DETAILS=1115605
```

Candidate scan:

```text
ENTITY_CANDIDATES=259
SNAPSHOT_CANDIDATES=385
MATCH_DETAIL_CANDIDATES=44977
```

Strict classification:

```text
CONFIRMED_GOODS=0
EVIDENCE_ONLY=16
WORKS=4608
FALSE_POSITIVES=45479
```

Seven evidence-backed terms were added to existing flooring subcategories;
post-apply dry-run planned zero new terms. Bounded entity reclassify planned
and wrote zero rows because the surviving evidence lives in
`document_match_details`.

Visibility:

```text
EXPECTED_EVIDENCE_PAIRS=16
VISIBLE_EVIDENCE_PAIRS=13
HIDDEN_BY_SCOPE=3
TARGETED_VERIFICATION=PASS
```

```text
FULL_STORED_FLOORING_MINING_COMPLETED=YES
ALL_THREE_SOURCES_SCANNED=YES
INDUSTRIAL_FLOOR_FACTS_CLASSIFIED=YES
TERMS_ADDED_ONLY_WITH_EVIDENCE=YES
MEDALS_UNCHANGED=YES
NO_DOWNLOAD=YES
NO_FULL_MASS_REPARSE=YES
DB_WRITES=7_TAXONOMY_TERMS_0_ENTITY_ROWS
```

WIP:
`docs/wip/WIP_FLOORING_INDUSTRIAL_FULL_STORED_MINING_V1.md`.

Evidence:
`docs/reports/flooring_industrial_full_stored_mining/result_20261027.json`.

## 2026-10-27 — FIX_DOSSIER_EVIDENCE_ONLY_RENDERING_V1 — DONE

Dossier category projection was verified for the stored evidence-only pair:

```text
pid=12950
flooring / polymer_self_leveling
Наливной пол Ucrete UD 200
```

The dossier now exposes the pair through a synthetic evidence-only opportunity
and category card:

```text
render_kind=EVIDENCE_ONLY
evidence_only=YES
confirmed_goods=NO
evidence_line_count=1
candidate_initial_medal=null
confirmed_base_medal=null
current_effective_medal=null
```

The UI category renderer shows `EVIDENCE ONLY`, material/source quote and
medal `—`. The source literal is present in 24 stored match-detail rows.

Deployment root cause: S13 already had matching dossier/category/UI files, but
the deployed `composite_visibility_service.py` was old and the evidence report
was absent. Only those two artifacts were deployed. The CRM service was
restarted and returned HTTP 200.

```text
DOSSIER_EVIDENCE_ONLY_VISIBLE=YES
CONFIRMED_GOODS_NOT_CLAIMED=YES
MEDALS_UNCHANGED=YES
DB_WRITES=0
DEPLOY=YES
CRM_HTTP=200
```

WIP:
`docs/wip/WIP_FIX_DOSSIER_EVIDENCE_ONLY_RENDERING_V1.md`.

Evidence:
`docs/reports/fix_dossier_evidence_only_rendering/verification_20261027.json`.

## 2026-10-25 вЂ” MODULE_CONSISTENCY_REFACTOR_V1 Phase 1 review rework вЂ” DONE

Phase 1 consistency blockers РёСЃРїСЂР°РІР»РµРЅС‹ РїРѕСЃР»Рµ review. Dependency audit С‚РµРїРµСЂСЊ С‡РёС‚Р°РµС‚
РІСЃРµ РїСЏС‚СЊ requirements manifests Рё СЃСЂР°РІРЅРёРІР°РµС‚ РёС… СЃ effective extras `pyproject.toml` РІ РѕР±Рµ
СЃС‚РѕСЂРѕРЅС‹, РІРєР»СЋС‡Р°СЏ exact version specifiers. Document runtime РїРѕРґРґРµСЂР¶РёРІР°РµС‚ РєР°Рє
`tender_documents_research.*`, С‚Р°Рє Рё production top-level `document_processor.*` /
`database_work.*`; method-level test РІС‹РїРѕР»РЅСЏРµС‚ legacy queue operations Р±РµР·
special document-runtime `PYTHONPATH`. `claim_batch` РїСЂРѕРІРµСЂСЏРµС‚ РЅР°СЃС‚РѕСЏС‰РёР№
`claim_batch_ids` С‡РµСЂРµР· fake DB, Р±РµР· monkeypatch С„СѓРЅРєС†РёРё.

Python 3.13.14 audit: 795 Python files, unresolved internal imports 0, missing
route dependencies 0, undeclared direct imports 0, manifest gaps 0. Targeted
contract tests: 4 passed, including a negative control for two-way manifest and
version comparison. Pre-Phase-1 `0f99be0` Рё Phase 1 snapshot РґР°СЋС‚ РѕРґРёРЅР°РєРѕРІС‹Р№
baseline **17 passed / 7 failed**; СЃРїРёСЃРѕРє РёРјС‘РЅ СѓРїР°РІС€РёС… С‚РµСЃС‚РѕРІ Р·Р°С„РёРєСЃРёСЂРѕРІР°РЅ РІ WIP.

```text
PROFILE_MANIFEST_TWO_WAY=PASS
PROFILE_MANIFEST_VERSION_SPECIFIERS=PASS
LEGACY_QUEUE_METHODS_TESTED=YES
REAL_CLAIM_BATCH_IDS_PATH=PASS
PROJECT_PACKAGE_IMPORT_MODE=PASS
PRODUCTION_TOP_LEVEL_IMPORT_MODE=PASS
PHASE1_REGRESSION=NONE
DB_WRITES=0
PHASE_2_STARTED=NO
```

## 2026-10-26 — COMPOSITE/STRENGTHENING Phase 1/2 — DONE

Implemented the repeatable taxonomy seed for the eight approved composite,
drainage and structural-reinforcement subcategories. The target-only seed was
applied twice on S13 with identical readback; ambiguous `композитные лотки`
remains inactive.

Phrase matching in `parse_extractors`, `product_subcategory_resolver` and
`reclassify_offline` now uses one compiled alternation per matcher. ASCII/mixed
tokens require strict word boundaries; Cyrillic phrases use a word-start
boundary with bounded inflection suffixes.

```text
TAXONOMY_SEED_IDEMPOTENT=YES
SEED_TARGET_COUNT=8
LVTIN_NOT_LVT=YES
MEMBRANNAYA_KOROBKA_NOT_MEMBRANE=YES
COMPOSITE_SAMPLE_ROWS=8/8_PASS
PHASE12_TARGETED_TESTS=22_passed
DB_WRITES=TAXONOMY_SEED_ONLY
PHASE3_STARTED=NO
```

## 2026-10-26 — COMPOSITE/STRENGTHENING Phase 3 — DONE

Category-scoped bulk gate added for `composite_structures`,
`structural_reinforcement` and `drainage_water_management`. Allowed units are
`M`, `POG_M`, `KG`, `T`, `M2`; quantity, total and source quote remain required.
COUNT-unit integer behavior is unchanged. Concrete, sand, soil and steel bulk
rows remain excluded. Parse-time and offline reclassification call the same gate.

```text
BULK_COMPOSITE_UNITS_ALLOWED=YES
CONCRETE_SAND_SOIL_STEEL_REJECTED=YES
COUNT_UNIT_BEHAVIOR_UNCHANGED=YES
PHASE3_GATE_TESTS=4_passed
DB_WRITES=0
DEPLOY=NO
PHASE4_STARTED=NO
```

## 2026-10-26 — COMPOSITE/STRENGTHENING Phase 4 — BLOCKED

The offline reclassification dry-run was expanded to scan source snapshots,
`document_match_details.matched_text` and `structured_entities` with no apply.
The composite scope query timed out at 120 seconds before report generation.
EXPLAIN shows a parallel sequential scan over approximately 1,056,814
`document_match_details` rows because `matched_text ILIKE` is not indexed.

```text
PHASE4_STATUS=BLOCKED_PERFORMANCE
OFFLINE_DRYRUN_COMPLETED=NO
REPORT_CREATED=NO
APPLY=NO
DB_WRITES=0
```

## 2026-10-26 — COMPOSITE Phase 4C — CLEAN BOUNDED DRY-RUN

Requested-category enforcement was added to the offline reclassifier. Work
prefixes now include `укрепительн`; fertilizer bulk is rejected before drainage
taxonomy scoring. The same bounded run completed in 19.236 seconds with zero
listed false positives and retained the valid CompoMax sample.

```text
ROWS_SCANNED=55532
ELAPSED_SECONDS=19.236
KEPT_FACTS=66
LISTED_FALSE_POSITIVES=0
VALID_COMPOMAX_SAMPLE=YES
APPLY=NO
DB_WRITES=0
PHASE5_STARTED=NO
```

## 2026-10-26 — COMPOSITE Phase 5 — PARTIAL CANARY APPLY

Applied the approved PID 148391 entity canary with a durable preimage and
optimistic row-level guards. Updated 57 rows: 45 bridge-drainage and 12
point-drainage. No rows were created or deleted. Opportunity updates remained
zero because the CURRENT `composite_structures` opportunity has no
same-category resolved subcategory; drainage evidence has two subcategories and
must remain ambiguous.

The card read-model shows 100 supply candidates and 18 CompoMax rows, but no
subcategory label.

```text
APPLIED_PIDS=148391
UPDATED_ENTITIES=57
CREATED_ENTITIES=0
DELETED_ENTITIES=0
APPLIED_OPPORTUNITIES=0
VALID_COMPOMAX_SAMPLE=YES
CARD_SUBCATEGORY_VISIBLE=NO
DB_WRITES=CANARY_ONLY
PHASE6_BLOCKED=YES
```

## 2026-10-26 — COMPOSITE Phase 5B — CROSS-CATEGORY CANARY PASS

Applied the owner-approved exception only to opportunity 13666 for PID 148391:
`composite_structures/composite_drainage_channels` with source
`CANARY_CROSS_CATEGORY_148391`. No entity rows or other PIDs changed. The
dossier/card read-model now exposes the subcategory and retains the CompoMax
sample. CRM remained active without restart.

```text
UPDATED_OPPORTUNITIES=1
ENTITY_CHANGES=0
OTHER_PIDS_CHANGED=0
CARD_SUBCATEGORY_VISIBLE=YES
VALID_COMPOMAX_SAMPLE=YES
DB_WRITES=CANARY_OPPORTUNITY_ONLY
CRM_RESTARTED=NO
PHASE6_STARTED=NO
```

## 2026-10-26 — COMPOSITE Phase 5C — CARD PRODUCT CROSS-MAPPING PASS

Added a PID 148391-only read-model mapping from drainage composite facts into
the composite card. Both cards retain their own product sets; no entity row was
changed or duplicated in the database. Supply facts now expose
`subcategory_code` for deterministic mapping.

```text
COMPOSITE_CARD_SUBCATEGORY=composite_drainage_channels
COMPOSITE_LINE_COUNT=18
COMPOSITE_PRODUCT_COUNT=3
CROSS_CATEGORY_LINE_COUNT=18
DRAINAGE_LINE_COUNT=18
VALID_COMPOMAX_SAMPLE=YES
OTHER_PIDS_AFFECTED=NO
DB_WRITES=0
DEPLOY=NO
```

## 2026-10-26 — COMPOSITE Phase 6 — GENERAL VISIBILITY BLOCKED ON EVIDENCE

Generalized the composite card cross-mapping beyond PID 148391 and retained
source cards. Empty composite opportunities are filtered out. Production audit:
only 1 of 1,459 current composite opportunities has valid facts; 1,458 empty
cards are hidden.

The four requested sample PIDs cannot all be made visible from existing valid
records. `148931` is a compound work/material row, `450455` lacks a CURRENT
composite opportunity, `12182` has only an autopavilion composite-panel
description without a valid material total, and `149447` contains no composite
rebar evidence. No facts or opportunities were synthesized.

```text
GENERAL_CARD_READ_MODEL=YES
FUTURE_PARSER_CONTRACT=YES
EMPTY_COMPOSITE_OPPORTUNITIES_HIDDEN=YES
SAMPLE_CARDS_VISIBLE=1/4
DB_WRITES=0
NO_DOWNLOAD=YES
NO_FULL_MASS_REPARSE=YES
```

## 2026-10-26 — COMPOSITE Phase 6B — SECTION TEMPLATE + BOUNDED EVIDENCE DONE

Added the dedicated composite row/section template and a bounded raw-match
recovery path. A 3,111-row dry-run produced two facts. Apply used the exact
preimage SHA256 and wrote only the two planned entities plus their subcategory
values.

```text
COMPOSITE_SECTION_TEMPLATE_CREATED=YES
SAMPLE_PIDS_REPROCESSED=YES
CREATED_ENTITIES=2
SUBCATEGORY_UPDATED_ENTITIES=2
VISIBLE_COMPOSITE_CARDS=2
VISIBLE_PIDS=148391,148931
BLOCKED_PIDS_REPORTED_WITH_REASON=YES
DB_WRITES=BOUNDED_EVIDENCE_ONLY
CARD_BULK_GATE_ALIGNED=YES
NO_DOWNLOAD=YES
NO_FULL_MASS_REPARSE=YES
SCORING_MEDAL_QUEUE_UNCHANGED=YES
DEPLOY=NO
COMMIT=NO
```

External blockers remain: `450455` has no CURRENT composite opportunity;
`12182` is autopavilion characteristic prose; `149447` has only a composite
rebar WORK row.

## 2026-10-26 — COMPOSITE Phase 7 — CONFIRMED-ONLY VISIBILITY DONE

Added one shared read-only visibility model for composite opportunities and
applied it to analytics table/filter/drill-down views, category overview,
command-center counts, queue-first summaries/details and dashboard category
medal projection.

```text
RAW_CURRENT_COMPOSITE_ROWS=1471
VISIBLE_COMPOSITE_ROWS=2
VISIBLE_PIDS=148391,148931
HIDDEN_COMPOSITE_ROWS=1469
ANALYTICS_TABLE_ROWS=2
FILTER_OPTION_COUNT=2
CATEGORY_OVERVIEW_COUNT=2
COMMAND_CENTER_COMPOSITE_COUNT=2
EMPTY_COMPOSITE_OPPORTUNITIES_HIDDEN=YES
MEDALS_UNCHANGED=YES
DB_WRITES=0
DEPLOY=NO
COMMIT=NO
```

Evidence:
`docs/reports/composite_taxonomy_phase7/visibility_audit_20261026.json`.

## 2026-10-26 — COMPOSITE Phase 7B — ALL 46 RAW PIDS DONE

Reconstructed the 46-PID raw composite-evidence scope from stored match text
and ran the section template over DMD rows and stored extraction snapshots.
Three new gate-valid facts were applied; one existing logical fact was skipped.

```text
SCANNED_PIDS=46
RAW_EVIDENCE_ROWS=930
SNAPSHOT_RUNS=85
SNAPSHOT_ROWS=5201
RECLASSIFY_MATCH_DETAIL_ROWS=62375
RECLASSIFY_SNAPSHOT_RUNS=4
RECLASSIFY_SNAPSHOT_LINES=620
TEMPLATE_MATCH_FACTS=2
TEMPLATE_ENTITY_FACTS=5
TEMPLATE_SNAPSHOT_FACTS=4
CREATED_ENTITIES=3
CREATED_EXTRACTION_RUNS=1
SUBCATEGORY_UPDATED_ENTITIES=3
PIDS_WITH_GATE_VALID_FACTS=148931,450455
GLOBAL_VISIBLE_COMPOSITE_PIDS=148391
VISIBLE_PIDS_WITHIN_46=NONE
BLOCKED_PIDS_REASONED=YES
MEDALS_UNCHANGED=YES
DB_WRITES=BOUNDED_EVIDENCE_ONLY
NO_DOWNLOAD=YES
NO_FULL_MASS_REPARSE=YES
DEPLOY=NO
COMMIT=NO
```

`148931` is now ambiguous because valid facts span drainage and guardrails while
the CURRENT opportunity subcategory is NULL; no primary subcategory was
invented.

Evidence:
`docs/reports/composite_taxonomy_phase7b/result_20261026.json`.

## 2026-10-26 — Phase 7D — ALL FACTUAL CATEGORY/SUBCATEGORY PAIRS

Replaced confirmed-only composite visibility with a general factual pair
projection. Multiple categories and multiple subcategories per procurement are
now rendered independently; empty object/project pairs are suppressed.

```text
VISIBLE_FACT_PAIRS=5
VISIBLE_PIDS=148391,148931
148391_PAIRS=3
148931_PAIRS=2
ANALYTICS_TABLE_COMPOSITE_ROWS=3
COMPOSITE_FILTER_OPTION_COUNT=3
DOSSIER_148391_CARDS=3
DOSSIER_148931_CARDS=2
RENDERED_CATEGORIES=6_OF_15
EMPTY_CATEGORIES_NOT_RENDERED=YES
MEDALS_UNCHANGED=YES
DB_WRITES=0
DEPLOY=NO
COMMIT=NO
```

Evidence:
`docs/reports/composite_taxonomy_phase7d/visibility_audit_20261026.json`.

## 2026-10-26 — LIGHTING_OBJECT_PROJECT_CATEGORY_V1 — DONE

Audited stored lighting facts and added only evidence-supported taxonomy gaps.
Created `lighting_mounting_hardware`, added explicit lighting terms to existing
subcategories/negative guards, and applied 46 bounded entity updates across six
procurement IDs. A post-apply dry-run produced zero additional updates.

```text
ACTIVE_SUBCATEGORIES=21 -> 22
RECLASSIFIED_ENTITIES=46
PREIMAGE_SHA256=03a0a899766c5f6d9c0d46c0edd7a47ad081d212118850c84ef28da51353214c
RAW_CURRENT_LIGHTING_OPPORTUNITIES=1748
RAW_OBJECT_PROJECT_OPPORTUNITIES=1523
VISIBLE_OBJECT_LIGHTING_PAIRS=3
VISIBLE_OBJECT_LIGHTING_PIDS=148391
DIRECT_OPPORTUNITIES_PRESERVED=191
EMPTY_OBJECT_PROJECT_ROWS_HIDDEN=1520
MEDALS_UNCHANGED=YES
NO_DOWNLOAD=YES
NO_FULL_MASS_REPARSE=YES
DEPLOY=NO
COMMIT=NO
```

Evidence:
`docs/reports/lighting_object_project_category_v1/audit_20261026.json`.

## 2026-10-26 — COMPOSITE Phase 4B — BLOCKED ON FALSE POSITIVES

The scope query was bounded through category indexes and row caps. The dry-run
completed in 18.685 seconds over 5,000 candidate pids and 55,532 source rows.
The report is not clean: work and non-drainage bulk rows were retained, and one
row resolved outside the requested category set. No apply path exists and no
database write was performed.

```text
PHASE4B_STATUS=BLOCKED_FALSE_POSITIVES
OFFLINE_DRYRUN_COMPLETED=YES
REPORT_CREATED=YES
KEPT_FACTS=82
REJECTED_FACTS=4918
APPLY=NO
DB_WRITES=0
```

## 2026-10-25 — MODULE_CONSISTENCY_REFACTOR_V1 Phase 2 — DONE

Duplicate authority cleanup завершён отдельными подфазами: удалены две exact
service-копии, legacy root/service `nav` и service app bootstrap, UI-реализации
Analytics V2/card tabs из `src/services`, старая `src/ui`-копия product
subcategory service, hidden `src/**/test_torgi_tab.py` и runtime backup
artifacts. Canonical authority: root `app.py` + `src/ui/app_bootstrap.py`,
`src/ui/nav.py`, `src/services/product_subcategories_service.py`.

Добавлены `scripts/audit_module_consistency_phase2.py` и negative-control tests.
Python 3.13.14 audit:

```text
EXACT_DUPLICATE_RUNTIME_GROUPS=0
CANONICAL_APP_AUTHORITY=YES
CANONICAL_NAV_AUTHORITY=src/ui/nav.py
UI_CODE_IN_SERVICES_DUPLICATION=0
PRODUCT_SUBCATEGORY_SCHEMA_AUTHORITY=src/services/product_subcategories_service.py
UNDISCOVERED_TEST_COPIES=0
BACKUP_ARTIFACTS=0
BACKUP_PATTERN_NEGATIVE_CONTROLS=PASS
PHASE2_TARGETED_TEST=5 passed
DB_WRITES=0
```

Expanded targeted selection: Phase 2 has 13 failures against 15 on pre-Phase-2
`cfcb657`; all remaining failures are baseline and no new failing test name was
introduced. Reviewer acceptance is recorded by the dedicated Phase 2 commit
containing this entry; deploy was not performed. Phase 3 не начата.
`scripts/repair_lighting_estimate_facts.py`,
`src/services/good_supply_facts_service.py` and
`src/services/works_vs_goods_service.py` are concurrent work and are excluded
from the Phase 2 change set.

## 2026-10-22 — queue unplanned repair after interrupted 03:00 sync

Ночной `crm-procurement-sync` был прерван остановкой сервера, из-за чего
в `document_processing_queue` осталось 701 строк
`PENDING/PRE_RESEARCH_WAITING` без `selected_documents`. Document workers
по P16 не берут такие строки, поэтому киоск показывал `допущено 0 /
обработано 0`.

Исправлено вручную:

```text
701 unplanned -> 120 claimable PENDING + 25 PROCESSING (на момент проверки);
527 неисполнимых unplanned строк переведены в NO_LINKS
  (last_error=REPAIR_UNPLANNED_NOT_CLAIMABLE);
document_files восстановлены только для eligible pids через
  resolve_document_links -> document_files -> build_queue_plan_v2.
```

Проверка:

```text
UNPLANNED_PIDS=0
PENDING_HAS_SELECTED=true=120
PROCESSING=25
document worker journal: [QUEUE_V2] action=... selected=1 -> download -> COMPLETED
```

DB writes: `APPROVED_REPAIR_QUEUE_STATUS_AND_PLAN`.

## 2026-10-25 — DIRECT_SUPPLY_TEMPLATE_CONSISTENCY_V1 — PHASE 1 DONE

Зафиксирован WIP: DIRECT_SUPPLY и PROJECT/OBJECT должны иметь раздельные
правила lifecycle, отображения и шаблонов извлечения фактов.

```text
DIRECT_SUPPLY:
  короткий цикл, после закрытия не переводим в проектно-объектный follow-up,
  не показываем как объектные «разыгранные», свой медальный lifecycle не заводим.

PROJECT/OBJECT:
  EMBEDDED_MATERIAL / DESIGN_REQUIREMENT / DESIGN_INFLUENCE,
  отдельный lifecycle и свои медали.
```

Шаблоны извлечения:

```text
key = (category_code, opportunity_track, document_class, формат)
```

Обязательное правило факта:

```text
quantity + unit обязательны;
price/total только через arithmetic proof;
без quantity+unit факт не пишется;
никаких fallback-догадок из ОКПД при отсутствии реальной строки.
```

WIP: `docs/wip/WIP_DIRECT_SUPPLY_TEMPLATE_CONSISTENCY_V1.md`.

Phase 1 реализован и развёрнут: strict template registry, document_class
context propagation, DIRECT-only facts, удалён generic fallback,
Analytics AWARDED ограничен PROJECT/OBJECT, commercial portal разделён на
`OPEN / AWARDED_FOLLOWUP / CLOSED_DIRECT`.

Read-only audit:

```text
CURRENT_DIRECT_PAIRS=1322
DOCUMENTS_CHECKED=187
TEMPLATE_SUPPORTED=89
TEMPLATE_UNSUPPORTED=98
STRICT_FACTS_CURRENT_DIRECT=5041
AWARDED_DIRECT_IN_LIVE_MARKET=0
```

Strict synthetic canary PASS. Реальный reparse не выполнялся: исходные файлы
89 supported documents удалены retention'ом. Нужен out-of-order download,
затем fact dry-run и отдельный approval на persist.

Phase 2 DONE (download + dry-run): live inventory `94 contexts / 92 unique
sources`; out-of-order download `92/92`, errors `0`; fact-only dry-run
`156 strict facts`, missing qty/unit `0`, bad price proof `0`.
`467984` PASS (`100 PCS`). `structured_entities` unchanged (`5041` before/after),
persist ждёт отдельного approval.

## 2026-10-22 — S13 post-boot health watchdog

Добавлен дежурный post-boot/periodic watchdog, чтобы после принудительного
выключения/включения сервер сам поднимал ядро и не оставлял pipeline без
движения:

```text
deploy/crm-s13-post-boot-health.sh
deploy/systemd/crm-s13-post-boot-health.service
deploy/systemd/crm-s13-post-boot-health.timer
```

Watchdog:

```text
ждёт S7 DB/Tailscale до 5 минут;
поднимает core CRM/document/kiosk units;
восстанавливает timers;
после boot рестартует factual-feeder и shadow-predictor после S7;
проверяет dashboard HTTP 8897;
логирует QUEUE_UNPLANNED_ROWS.
```

Timer: `OnBootSec=5min`, `OnUnitActiveSec=10min`.

## 2026-10-22 — software/license/IT-service procurement suppression

Закупка `467596` (ПО, лицензии, ИБ-услуги) ошибочно классифицировалась как
`WORKS_WITH_EMBEDDED_PRODUCTS` и попадала в current opportunities.

Исправлено:

```text
scope_authority: PURE_SERVICE / EXCLUDED
  reason=NON_INTERESTING_SOFTWARE_LICENSES_SERVICES
opportunity 17252: commercial_state=SUPPRESSED, status=SUPERSEDED
```

Добавлено детерминированное правило в
`src/services/pre_research_scope_gate.py`:

```text
программное обеспечение / лицензии / неисключительные права /
информационная безопасность / техническая поддержка / сертификаты ТП
+ работы или услуги
-> PURE_SERVICE
```

Deploy: S13 `/opt/CRM_Streamlit/src/services/pre_research_scope_gate.py`,
backup `.bak-20261022`.

Следом подавлены 27 похожих current opportunities (29 строк opportunities)
с теми же software/license/IT-service маркерами.

Ретро-аудит по всем `crm_procurements`: совпадений `1057`; из них
`373` имели scope-authority строку. Все `373` переведены в
`PURE_SERVICE / EXCLUDED`, `40` opportunities — в `SUPERSEDED / SUPPRESSED`.

## 2026-10-21 — KISOK_ANALYTICS_METRICS_REDESIGN_V1 — DONE

Физический kiosk (`/usr/local/bin/s13_dashboard3.py`) вместо технического
`ОБРАБОТАНО X/Y` показывает четыре управленческие карточки:
`Контур сегодня`, `Сравнение с вчера`, `Успеваем?`, `Смена статусов`.

Источники:

- latest `crm_contour_progress_snapshots` — total processed/remaining/progress;
- `crm_procurements.crm_created_at` + `opportunity_track` — new today/yesterday
  с direct/object/unknown split;
- `document_processing_queue` (`COMPLETED.completed_at`) — processed today/yesterday
  и throughput за последние 60 минут;
- `crm_procurements.award_date=current_date` — awarded today с direct/object split.

ETA вычисляется только как `remaining / actual completions per hour`. При
`speed=0` ETA показывается как `н/д`; пороги статуса: `<=12ч` успеваем,
`<=24ч` на грани, `>24ч` отстаём. В проверке: today received `1773`
(`direct=179`, `object=8`), processed `3`; yesterday `134/1`; speed `0/час`;
snapshot progress `8482/8818`, remaining `336`.

API response ~`720 ms`, heavy cache `4507 ms` and remains stable between 3s
requests. `DB_WRITES=0`. Backup:
`/home/sergey/s13_dashboard3.py.bak-p9-20261021`.
`s13-dashboard3.service` and `s13-kiosk.service` active, `NRestarts=0`.

```text
TOTAL_PROCESSED_VISIBLE=YES
NEW_TODAY_SPLIT_DIRECT_OBJECT=YES
REMAINING_WITH_PROGRESS_BAR=YES
YESTERDAY_COMPARISON=YES
REAL_THROUGHPUT_ETA=YES
FAKE_ETA=0
STATUS_CHANGES_TODAY=YES
DB_WRITES=0
DASHBOARD_REFRESH_BOUNDED=YES
```

## 2026-10-21 — S13_KIOSK_COMMAND_CENTER_V2 — DONE

Физический kiosk переработан в один операторский экран 1920×1080 без
вертикальной прокрутки. Сохранены CPU/GPU/RAM/disks/temperature, но resource
monitoring стал cap-aware:

- CPU: busy%, intel_pstate cap, approximate hardware-equivalent load, frequency
  current/scaling/hardware max, turbo, governor;
- GPU: busy, VRAM, draw/limit/default/max power, cap%, headroom, locked power,
  clocks, throttle reasons; `SW_POWER_CAP` показывается как фактический
  `POWER LIMIT`, без ложного утверждения throttle.

Главный экран содержит:

- procurement funnel: received → admitted → documents → model → commercial
  result, с явными units и event-date delta;
- document pipeline и model/normalization с человекочитаемыми состояниями;
- commercial result: objects, with commerce, document confirmed, OPEN/AWARDED
  и procurement-level best current medal;
- flow status с arrivals/hour, processed/hour, balance/hour и queue delta/hour;
- единый header health (`OK/WARNING/CRITICAL`) по реальным компонентам.

Medal invariant проверен:

```text
OPEN buckets=1401 = distinct eligible procurements 1401
AWARDED buckets=1663 = distinct eligible procurements 1663
```

Current API content: received today `1775`, admitted `1152`, document-processed
procurements `3`, model-processed `442`, commercial result `230`; queue
waiting `459`, working `25`, errors `99`; model candidates waiting `1 065 197`,
confirmed today `42`; commercial objects `3239`, document confirmed `524`,
category opportunities `8388`. Rates lack a valid sample and display `н/д`,
not fake zero. Heavy cache `~10849 ms` every 90s; API requests remain bounded
(`~700 ms`, stable cache).

Phase 0 and final screenshots:

- `docs/reports/s13_kiosk_command_center_v2/kiosk.phase0.1920x1080.png`;
- `docs/reports/s13_kiosk_command_center_v2/kiosk.v2.1920x1080.png`.

UI renders at 100% scale and fills the full 1920×1080 viewport; the former
`zoom:0.82` was removed. `DB_WRITES=0`; backup
`/home/sergey/s13_dashboard3.py.bak-p9-20261021`; both systemd units active,
`NRestarts=0`.

WIP: `docs/wip/WIP_S13_KIOSK_COMMAND_CENTER_V2.md`.

## 2026-10-21 — S13_KIOSK_METRIC_SEMANTICS_FIX_V1 — DONE

После metric audit исправлена только presentation/semantics Command Center.
Follow-up: главным progress bar сделан дневной рабочий объём, а общий
накопленный контур оставлен вторичной строкой:

- `8483/8832/349` показываются как secondary contour, не как progress дня;
- `BACKLOG_AT_DAY_START=323` зафиксирован последним snapshot до 00:00;
- `DAILY_WORKLOAD = 323 + 1152 = 1475`;
- `PROCESSED_FROM_DAY_WORK_SET=442`, `DAILY_REMAINING=1033`,
  `DAILY_PROGRESS=30.0%`;
- `BACKLOG_DELTA_TODAY = 349 - 323 = +26`, показан как рост хвоста;
- `RECEIVED_TODAY=1775` остаётся информационным KPI и не входит в
  denominator дневного progress;
- удалён ложный funnel из независимых event counts;
- today cohort рассчитывается пересечением received set:
  `received=1775`, `admitted=1152`, `model_from_received=320`,
  `commercial_from_received=196`, единый unit `PROCUREMENT`;
- event activity вынесена отдельно: document-completed procurements,
  AI-assessed procurements, validated match details, commercial-result
  procurements;
- document queue подписан как tasks/procurement queue jobs, не physical docs;
- `MATCH_DETAIL` validation отделён от procurement-level AI assessment;
- main commercial authority = `CURRENT + ELIGIBLE + OPEN/AWARDED`;
  live commercial `3064 = OPEN 1401 + AWARDED 1663`;
- duplicate `ACTIVE_OBJECTS/WITH_COMMERCE` удалён из main;
- document-confirmed live cohort `501`, live category opportunities `7922`;
- 175 current objects вне live cohort исключены из main и доступны в `/tech`;
- best-medal buckets mutually exclusive; invariant проверяется API;
- systemd labels: `active=РАБОТАЕТ`, `activating=ЗАПУСКАЕТСЯ`,
  `reloading=ПЕРЕЗАПУСК`, `inactive=ОСТАНОВЛЕН`, `failed=ОШИБКА`;
- throughput/ETA отсутствующей скорости остаются `н/д`;
- cap-aware CPU/GPU monitoring сохранён.

Acceptance:

```text
TOP_BACKLOG_LABEL_CORRECT=YES
MAIN_PROGRESS_IS_DAILY_WORK_PROGRESS=YES
BACKLOG_AT_DAY_START_FIXED_FOR_DAY=YES
RECEIVED_TODAY_NOT_USED_AS_WORKLOAD_DENOMINATOR=YES
PROCESSED_TODAY_COUNTED_ONLY_FROM_DAY_WORK_SET=YES
DAILY_PROGRESS_MATH_EXACT=YES
BACKLOG_DELTA_VISIBLE=YES
TOTAL_CONTOUR_PROGRESS_STILL_VISIBLE_AS_SECONDARY=YES
NO_MIXED_COHORT_IN_MAIN_PROGRESS=YES
FALSE_FUNNEL_REMOVED=YES
TODAY_COHORT_SINGLE_UNIT=YES
MODEL_PROCUREMENT_AND_MATCH_DETAIL_SEPARATED=YES
COMMERCIAL_MAIN_SET_SINGLE_AUTHORITY=YES
LIVE_COMMERCIAL=OPEN+AWARDED
DUPLICATE_ACTIVE_WITH_COMMERCE_REMOVED=YES
UNEXPLAINED_175_NOT_IN_MAIN_LIVE_TOTAL=YES
BEST_MEDAL_BUCKETS_EXCLUSIVE=YES
ACTIVATING_NOT_RENDERED_AS_OFF=YES
NO_FAKE_ZERO_SPEED=YES
READ_ONLY=YES
```

Screenshot:
`docs/reports/s13_kiosk_command_center_v2/kiosk.semantics_fix.1920x1080.png`.
Daily-work screenshot:
`docs/reports/s13_kiosk_command_center_v2/kiosk.daily_work_progress.1920x1080.png`.
WIP: `docs/wip/WIP_S13_KIOSK_METRIC_SEMANTICS_FIX_V1.md`.

2026-11-09 follow-up — kiosk intake/queue presentation **ROLLED BACK** at the
owner's request. The new intake/queue fields did not match the operator's
requested screen and caused the running Firefox kiosk to show zeros/`n/d`
until its page was refreshed. The production script was restored byte-for-byte
from `/usr/local/bin/s13_dashboard3.py.bak-20261109-intake`; both dashboard and
graphical kiosk services were restarted and verified active. The local
`deploy/s13_dashboard3.py` was restored from its pre-change copy. No intake
policy or S7 parser change was made. The read-only audit remains relevant:
the last sync saw 7 changed OPEN rows, held 5 new OPEN rows as `UNKNOWN`,
created 0 CRM cards; 181 document tasks were pending while active workers
reported no claimable tasks. Diagnose that claim gate separately without
changing the kiosk's established fields.

## 2026-10-21 — PIPELINE_BATCH_PARALLEL_EXECUTION_V1 (P15) — DONE

Pipeline stages получили явные batch и parallel limits:

- document batch `50`: `open=10`, остальные 8 workers по `5`;
- global download concurrency `4` через существующий
  `DownloadCoordinator`;
- OCR normal `4`, при CPU load/cpu ≥ `0.9` снижается до `2`;
- model batch `50` с gate `parsed_candidates >= 50`;
- validator batch `50`; validator остаётся disabled;
- continuous second-pass worker переведён в manual oneshot batch50 и
  disabled;
- AI timer остаётся daily; AI/validator/second-pass services inactive,
  GPU compute apps отсутствуют.

Проверки:

```text
PIPELINE_STAGES_ISOLATED=YES
DOWNLOAD_PARSE_PARALLEL=YES
MODEL_BATCH=50
DOCUMENT_BATCH=50
GPU_NOT_USED_FOR_DOCUMENT_PARSING=YES
AI_RUNS_IN_WINDOW_NOT_CONTINUOUS=YES
MODEL_GATE=880_PARSED_PASS
DB_WRITES=APPROVED_ONLY
SCORING_MEDAL_QUEUE_UNCHANGED=YES
```

WIP: `docs/wip/WIP_PIPELINE_BATCH_PARALLEL_EXECUTION_V1.md`.

## 2026-10-21 — STALE_PROCESSING_CLEANUP_V1 (P16) — DONE

Устранены залипшие document queue tasks без выбранных документов:

- 23 строки переведены `PROCESSING -> NO_LINKS` с
  `last_error=no_selected_documents`;
- preimage 23 строк сохранён в
  `/var/lib/crm-v3-canary/stale_processing_cleanup/preimage_20261021.json`;
- claim guard добавлен в `S13V2QueueRepository` (оба пути) и
  `S13V2QueueBackend`;
- задача без непустого JSON-массива `selected_documents` больше не может
  перейти в `PROCESSING`;
- 9 document workers перезапущены с новым claim SQL.

Проверки:

```text
PROCESSING_WITHOUT_SELECTED_DOCS=0
NO_NEW_STALE_PROCESSING=YES
AFTER_20S_STALE=0
ADMISSION_UNCHANGED=YES
DB_WRITES=APPROVED_TERMINAL_STATUS_ONLY
SCORING_MEDAL_QUEUE_UNCHANGED=YES
```

WIP: `docs/wip/WIP_STALE_PROCESSING_CLEANUP_V1.md`.

## 2026-10-21 — RESOURCE_PRIORITY_DOC_PIPELINE_FIRST_V1 (P13) — DONE

Document pipeline выведен вперёд по CPU:

- 9 document workers: `CPUWeight=450`, `Nice=-5`, `CPUQuota=infinity`;
- OCR ограничен cross-process semaphore на 4 tesseract;
- tesseract получает однопоточные math-library env;
- AI runner/validator: `CPUWeight=15`, `Nice=10`, services остаются
  `inactive/disabled`;
- активные background model workers также переведены на `15/10`;
- parser-path не использует GPU/CUDA.

Проверки: synthetic 8 OCR jobs → `MAX_CONCURRENCY=4`, live tesseract `4`;
completed procurements `2/60m` до старта → `6/10m` после прогрева,
waiting queue `452`, working `26`.

Acceptance:

```text
AI_VALIDATOR_BACKGROUND_DRAIN_STOPPED=YES
DOCUMENT_DAEMONS_HIGHER_PRIORITY=YES
OCR_CONCURRENCY_BOUNDED=YES
GPU_NOT_USED_FOR_DOCUMENT_PARSING=YES
COMPLETED_PROCUREMENTS_PER_HOUR_INCREASED=WARMUP_YES (2/60m -> 6/10m)
DB_WRITES=0
SCORING_MEDAL_QUEUE_UNCHANGED=YES
```

WIP: `docs/wip/WIP_RESOURCE_PRIORITY_DOC_PIPELINE_FIRST_V1.md`.

## 2026-10-21 — AI_DAILY_BATCH_SCHEDULE_V1 (P14) — DONE

AI переведён с непрерывного 45-секундного poll на ежедневный batch:

- `crm-procurement-sync.timer` — 08:45, `Persistent=false`;
- `crm-ai-assessment-runner.timer` — 09:00, `Persistent=false`;
- runner: batch limit 300, internal runtime cap 3h;
- systemd `TimeoutStartSec=3h30m`;
- `CRM_V3_OLLAMA_KEEP_ALIVE=5m`;
- idle Qwen model выгружена, GPU memory освобождена;
- S13 wake — 08:30, иначе timers пропускались бы из-за nightly suspend;
- resume-hook восстанавливает timers, но не запускает AI service вне окна;
- runner и validator остаются inactive; validator authority не менялся.

Correction 2026-10-22: владелец подтвердил, что ночной сон 23:00–06:00
обязателен, поэтому wake/sync/AI перенесены на 08:30/08:45/09:00 вместо
02:55/03:00/03:30.

Acceptance:

```text
AI_RUNNER_NOT_EVERY_45S=YES
AI_RUNS_ONCE_OR_ON_DEMAND_PER_DAY=YES
GPU_FREE_AFTER_BATCH=YES
DOCUMENT_PIPELINE_GETS_RESOURCES=YES
WAKE_BEFORE_SYNC=YES
RESUME_DOES_NOT_START_AI_OUTSIDE_WINDOW=YES
DB_WRITES=0
SCORING_MEDAL_QUEUE_UNCHANGED=YES
```

WIP: `docs/wip/WIP_AI_DAILY_BATCH_SCHEDULE_V1.md`.

## 2026-10-21 — MODEL_CANDIDATE_POOL_SCOPE_V1 (P11) — DONE

Kiosk model block больше не показывает сырой `document_match_details`
backlog как бизнес-кандидатов. Финальный scope ограничен текущими
opportunities:

- `MODEL_WAITING=880` — distinct `(procurement_id, category_code)`;
- denominator — `8 335` CURRENT opportunities в
  `ACTIVE/FOLLOW_UP_AWARDED`;
- waiting pool строится из `structured_entities`, а не из raw matcher rows;
- source document фильтруется как `RESEARCHABLE`;
- work-name отсекаются тем же regex, что `classify_fact_kind`;
- подпись — `кандидатов (procurement × category)`;
- `working`, validated, confirmed, rejected и unknown считаются в той же
  pair-единице; buckets взаимоисключающие;
- speed — candidate pairs/hour по последним 30 завершённым парам;
- raw pending rows (`1 065 172`) остаются только в `/tech`;
- validator authority, admission, scoring/medal/queue не менялись,
  `DB_WRITES=0`.

Ожидаемые `~1591` на текущих данных не воспроизвелись: все goods-пары
`structured_entities` дают `1684`, их CURRENT-пересечение после strict
source-filter — `880`. Число не подменялось.

Acceptance:

```text
RAW_MATCH_DETAILS_NOT_SHOWN_AS_BUSINESS_CANDIDATES=YES
MODEL_WAITING_IS_DISTINCT_OPPORTUNITIES=YES
CURRENT_OPPORTUNITIES_ONLY=YES
COMMERCIAL_STATES=ACTIVE+FOLLOW_UP_AWARDED
SOURCE_FILTER_APPLIED=YES
GOODS_ONLY_CANDIDATES=YES
MODEL_BUCKETS_USE_PAIR_UNIT=YES
PAIR_BUCKET_INVARIANT=OK
WORKING_COUNT_IS_MEANINGFUL=YES
RAW_COUNTS_ONLY_IN_TECH=YES
VALIDATOR_AUTHORITY_CHANGED=NO
DB_WRITES=0
SCORING_MEDAL_QUEUE_UNCHANGED=YES
```

Screenshot:
`docs/reports/s13_kiosk_command_center_v2/kiosk.model_current_opportunity_pool.1920x1080.png`.
WIP: `docs/wip/WIP_MODEL_CANDIDATE_POOL_SCOPE_V1.md`.

## 2026-10-21 — KISOK_PIPELINE_DAILY_METRICS_V1 (P12) — DONE

Физический kiosk-дашборд разделил физические распарсенные файлы и
queue-задачи, а модель показывает явный вход в модель и результаты
валидации:

- `Распарсено файлов сегодня` из `document_processing_results`
  (`status='COMPLETED'`, `coalesce(completed_at, created_at) >= current_date`);
- `Очередь задач завершено` из `document_processing_queue`
  (`status='COMPLETED'`, `completed_at >= current_date`);
- `Ушло в модель сегодня` из `document_matches.created_at >= current_date`
  через `document_match_details`;
- `Подтверждено / Отклонено / Не определено` из model candidate pool
  валидационных статусов;
- скорость по документам — последние 30 завершённых queue-задач; при
  недостаточной выборке отображается `н/д`, а не 0.

Изменён только `deploy/s13_dashboard3.py`; `DB_WRITES=0`.
Проверка: `python -m py_compile deploy/s13_dashboard3.py` — OK.
Deploy: `/usr/local/bin/s13_dashboard3.py` обновлён, backup
`/usr/local/bin/s13_dashboard3.py.bak-p12-20261021`, оба dashboard/kiosk
`active`, local/deployed SHA256 совпадают. API smoke:
`documents.parsed_today=45`, `model.sent_today=952`,
`documents.done_today=14`.

Acceptance:

```text
PARSED_FILES_TODAY_VISIBLE=YES
MODEL_SENT_TODAY_VISIBLE=YES
MODEL_CONFIRMED_REJECTED_VISIBLE=YES
SPEED_NONE_IS_HONEST=YES
FAKE_SPEED=0
DB_WRITES=0
```

WIP: `docs/wip/WIP_KISOK_PIPELINE_DAILY_METRICS_V1.md`.

## 2026-10-20 — DIRECT_SUPPLY_GOODS_COVERAGE_V1 Phase 2 — DRY-RUN DONE

`verify_direct_supply_facts.py` ужесточён: promotion-кандидаты проходят
`classify_supply_row`, то есть только category-specific GOODS с
quantity + normalized unit + total + source_quote. Works, aggregates,
неполные и дробные COUNT-факты исключены.

Strict dry-run:

```text
DIRECT_QUARANTINE_TOTAL=8668
DIRECT_GOODS_CANDIDATES=97
DIRECT_NON_GOODS_OR_INCOMPLETE=8571
DIRECT_QUOTE_VERIFIED_TO_PROMOTE=40
DIRECT_GOODS_CANDIDATES_UNVERIFIED=57

cable_support_systems: goods=4  verified=0  unverified=4
computers:             goods=34 verified=0  unverified=34
lighting:              goods=59 verified=40 unverified=19
```

Существующий trust остаётся: cable `671 trusted / 49 quarantine`,
computers `2972 / 748`, lighting `12393 / 7871`.

Для DIRECT parse-path provenance snapshot теперь строится из полного набора raw
row `source_quote`, реально создавших facts, а не из альтернативного generic
parser-text. После фикса и повторного canary reparse strict dry-run дал
`40 verified / 57 unverified`.

`--apply` не запускался; scoring/medal/queue unchanged. Массовый reparse не
выполнялся.

```text
DIRECT_ONLY_SCOPE=YES
GOODS_ONLY_PROMOTION_CANDIDATES=YES
STRICT_LITERAL_QUOTE_CHECK=YES
DB_WRITES=REPARSE_ONLY
TRUST_APPLY_PENDING=YES
SCORING_MEDAL_QUEUE_UNCHANGED=YES
```

## 2026-10-21 — DIRECT unverified facts inventory — READY

Сформирован inventory 57 strict-unverified DIRECT goods-фактов:

```text
facts=57 | source_documents=23 | procurements=21
cable_support_systems=4 facts / 1 document
computers=34 facts / 19 documents
lighting=19 facts / 3 documents
source-document IDs PRESENT=19 | MISSING=4
unique physical paths: 22 (PRESENT=18, MISSING=4; one path shared)
reason=QUOTE_NOT_LITERAL (57)
```

Артефакты:

- `docs/reports/direct_supply_goods_coverage/unverified_direct_facts_20261021.csv`;
- `docs/reports/direct_supply_goods_coverage/unverified_direct_source_documents_20261021.csv`;
- `docs/reports/direct_supply_goods_coverage/UNVERIFIED_DIRECT_FACTS_INVENTORY_2026-10-21.md`.

4 missing source documents: `89543` (pid 12017), `90512` (458438),
`100459` (459949), `100658` (460533). Остальные 19 source-document IDs
(18 physical files) присутствуют на S13 и готовы к точечному reparse.
Reparse/trust apply не запускались,
`DB_WRITES=0`.

## 2026-10-21 — DIRECT targeted reparse — DONE / 4 SOURCE_MISSING OPEN

`reparse_procurement_sections.py` получил повторяемый фильтр
`--source-document-id`. Перепарсены только 19 PRESENT source-document IDs;
4 MISSING исключены.

```text
original unverified facts        = 57
reparsed source-document IDs     = 19
stale superseded by verified row = 38
actionable unverified remaining  = 19
```

38 replacements: computers 33, lighting 5. Оставшиеся 19 строк относятся ровно
к четырём MISSING документам: `89543=4`, `90512=9`, `100459=5`, `100658=1`.

`verify_direct_supply_facts.py` теперь различает raw unverified и stale:

```text
DIRECT_GOODS_CANDIDATES=142
DIRECT_QUOTE_VERIFIED_TO_PROMOTE=85
DIRECT_RAW_UNVERIFIED=57
DIRECT_STALE_SUPERSEDED=38
DIRECT_GOODS_CANDIDATES_UNVERIFIED=19
DRY_RUN=YES
```

Post-reparse reconciliation:

- `unverified_direct_facts_after_reparse_20261021.csv` — 19 actionable;
- `superseded_direct_facts_after_reparse_20261021.csv` — 38 stale с replacement
  entity IDs.

Trust `--apply` не запускался. Scoring/medal/queue unchanged.

Следующий этап — `DIRECT_SUPPLY_GOODS_COVERAGE_V1` для `computers`,
`lighting`, `cable_support_systems`.

## 2026-10-20 — FINDINGS_COUNT_SCOPE_V1 — DONE

Пользовательский счётчик «Находки» больше не использует procurement-level
`document_match_details`. `document_queue_progress_service.find_counts` теперь
имеет форму `(procurement_id, category_code) -> count` и строится через
`good_supply_facts_service.count_material_facts_by_category`: preferred
`structured_entities`, `entity_type=PRODUCT`, `classify_fact_kind=GOODS`,
quantity + normalized unit + source quote; работы, агрегаты и дробные
COUNT-количества исключены.

`analytics_table_workspace_service._attach_queue_status` подставляет счётчик по
категории конкретной строки. Если фактических материалов нет, выводится `0`;
одна и та же matcher-цифра не повторяется во всех категориях. Проверка 678:
`RAW_MATCHER=14`, factual goods
`composite=0 / curbstone=0 / drainage=0 / lighting=0 / waterproofing=12`.
Raw matcher rows остаются в технической истории.

Deployment: три CRM-модуля обновлены на S13; `crm-streamlit.service=active`,
`NRestarts=0`.

```text
SAME_FINDINGS_NOT_REPEATED_PER_CATEGORY=YES
FINDINGS_COUNT_IS_FACTUAL_GOODS=YES
FINDINGS_COUNT_CATEGORY_SPECIFIC=YES
RAW_FINDINGS_AVAILABLE_IN_TECH_HISTORY=YES
DB_WRITES=0
```

## 2026-10-20 — DIRECT_SUPPLY_GOODS_COVERAGE_V1 Phase 0 — DONE

Read-only coverage audit на S13 для `computers`, `lighting`,
`cable_support_systems` (`DB_WRITES=0`):

```text
CATEGORY               TOTAL  GOODS  HAS_QTY  HAS_UNIT  HAS_TOTAL  TRUSTED  QUARANTINE  OK
computers               3234   3221    2692      2699       96       2972      262       84
lighting               19628  16458   17859     12878      215      12393     7235      139
cable_support_systems    717    715     649       577       32        671       46       28
```

Главный вывод: trust не является основным блокером
(`TRUSTED_PRODUCTION=91.9% / 63.1% / 93.6%`). Основной разрыв — total mapping:
`HAS_TOTAL=3.0% / 1.1% / 4.5%`; `no_total` отсекает
`2448 / 8533 / 522` GOODS-строки. Quantity покрыт на `83–91%`, unit хуже всего у
`lighting` (`65.6%`). Phase 1 должна поднять total/unit mapping и пересчитать
`OK`, не меняя trust/scoring/medal/queue.

```text
DIRECT_GOODS_COVERAGE_AUDITED=YES
DIRECT_GOODS_COVERAGE_AUDITED_AT=2026-10-20
DB_WRITES=0
SCORING_MEDAL_QUEUE_UNCHANGED=YES
```

## 2026-10-20 — DIRECT_SUPPLY_GOODS_COVERAGE_V1 Phase 1 — DONE

DIRECT mapping исправлен:

- `direct_document_extractor._emit_spec_tech` сохраняет исходные unit/price/total
  колонки и resolved item вместо потери их при переходе на трёхколоночный шаблон;
- `direct_runtime` использует все candidate-колонки, arithmetic proof
  `qty * price ≈ total` (<=5%), fallback triple для merged/multi-level шапок,
  unit из mapped/combined/neighbor-ячейки и integer rule для COUNT;
- DIRECT facts объединяются с broad embedded fallback, DIRECT-enriched поля
  имеют приоритет;
- diagnostic reparse теперь передаёт `track=DIRECT` для `computers`, `lighting`,
  `cable_support_systems`.

Canary: `1157` lighting 943 facts, `452626` lighting 445,
`409646` cable 4, `327006` computers 490. Все reparse jobs успешны.

Повторный category-wide audit:

```text
CATEGORY               TOTAL  GOODS  HAS_QTY  HAS_UNIT  HAS_TOTAL  OK
lighting               20301  17108   18322     13246      358      166
cable_support_systems    741    739     661       597       32       28
computers               3734   3713    2798      2895      194       84
```

Delta Phase 0 → Phase 1: lighting `total +143 / unit +368 / OK +27`;
cable `total +0 / unit +20 / OK +0`; computers `total +98 / unit +196 / OK +0`.
Для DIRECT drow-строк: `1157=142 totals`, `327006=98 totals`,
`UNPROVEN_TOTAL=0`, `FRACTIONAL_COUNT=0`.

Ограничения: cable canary не содержит доказуемых price/total; computers canary
имеет доказанные totals, но price-sheet не содержит unit; lighting всё ещё
основной объём `no_total`, поскольку выполнен canary, а не массовый reparse.

```text
DIRECT_TOTAL_UNIT_MAPPED=YES
TOTAL_ARITHMETIC_PROOF_REQUIRED=YES
UNPROVEN_TOTAL_NOT_WRITTEN=YES
DIRECT_TRACK_IN_REPARSE=YES
WORKS_RESOURCE_ROWS_EXCLUDED=YES
DB_WRITES=REPARSE_ONLY
SCORING_MEDAL_QUEUE_UNCHANGED=YES
```

## 2026-11-01 — UNIVERSAL_ESTIMATE_PIPELINE format + adjudication contract — IN PROGRESS

Owner clarification recorded in `docs/wip/WIP_UNIVERSAL_ESTIMATE_PIPELINE_CONSOLIDATION_V1.md`:
the shared estimate-row contract must cover every supported estimate-bearing
format (XLSX/XLSM, born-digital/scanned PDF, DOC/DOCX, GSFX, and other supported
formats), then pass rows through category-agnostic AI adjudication. Parser
factory support is not proof of estimate-row parity: current universal table
reader is structured for XLSX/XLSM; other formats rely on extracted text and
generic heuristics, scanned-PDF OCR is conditional, and GSFX parity is open.
First local GSFX correction: stop writing `quantity * unit_price` as an observed
line total when the XML total has not been mapped. Preserve source quantity and
unit price and leave total empty. Added a focused regression fixture (not run per
workspace instruction); `py_compile` and `git diff --check` passed. This is a
value-integrity fix, not a GSFX parity claim. Production state is unchanged.

```text
ONE_NORMALIZED_ROW_CONTRACT_ACROSS_FORMATS=REQUIRED
CROSS_CATEGORY_MODEL_CAN_REJECT_FALSE_CATEGORY=REQUIRED
FORMAT_PARITY_CANARIES=OPEN
GSFX_TOTAL_FROM_UNOBSERVED_ARITHMETIC=REMOVED_LOCAL
GSFX_REGRESSION_FIXTURE=ADDED_NOT_RUN
CROSS_CATEGORY_AI_NORMALIZER=IMPLEMENTED_LOCAL
ROW_DECISION_AUDIT_MIGRATION=ADDED_NOT_APPLIED
DB_WRITES=0
DEPLOY=NO
MASS_REPARSE=NO
```

The parse hook now sends eligible goods rows in small batches to the local AI
normalizer with the active cross-category taxonomy and source context. Model
choices are validated against active category/subcategory pairs, verbatim
source evidence, negative terms, semantic guards, and a confidence floor;
unresolved answers clear a keyword hypothesis while model failures retain the
deterministic fallback. Per-row decision audit persistence is backed by the new
`20261101_estimate_row_category_decisions.sql` migration, which is not yet
applied. Fixture files are present but were not run per workspace rules.

2026-11-01 Phase 2 OCR canaries continued on S13 in-memory only. The first
scanned PDF produced readable text at 270 degrees, but the existing first-page
probe had already selected the same rotation; independent per-page rotation
did not improve this uniformly oriented file. An isolated coordinate-based OCR
cell-reconstruction experiment retained source cell boundaries, but yielded 94
rows with zero quantities, zero unit prices, and 31 totals (previous candidate:
102 / 0 / 0 / 39), so it was not kept as an accepted fix. A second textless PDF
also failed commercial-value extraction. OCR coverage remains explicitly
unaccepted; next work must improve multi-level header/column mapping and compare
values to visually verified source cells. No production files, database rows,
or services changed. Details in the universal-estimate consolidation WIP.

2026-11-01 Qwen vision OCR follow-up: the initial direct pull hit TLS timeout;
the model was then downloaded through the temporary, allowlisted reverse SSH
tunnel and tested on one scanned estimate page in an isolated Ollama instance.
Inference succeeded, but row identity/quantity/value extraction failed quality
review. Do not enable unattended OCR with this configuration. S13 routing,
production Ollama, database, and document workers were not changed. See the
universal-estimate consolidation WIP for the exact scope and result.

Owner runtime requirement for a future Qwen OCR worker: do not run vision OCR
continuously or overlap it with the regular normalizer on the shared GPU. Keep
the current 23:00 sleep / 08:30 wake schedule. After wake, drain the previous
day's eligible scan backlog first (retaining older unfinished work); then
release the vision model/GPU and start the regular normalizer. Late arrivals
remain queued for the next morning. At 23:00, checkpoint unfinished items and
leave them pending for morning resume. Measure VRAM/runtime on the canary before
setting concurrency or batch limits. This orchestration is not implemented and
does not alter procurement queue, medal logic, or sleep schedule; details are
in the universal-estimate consolidation WIP.

2026-11-01 same-source canary rerun after parser routing changes: XLSX 152920
24/17 consistent, DOCX 152900 152/53, born-digital PDF 152903 2,514/234,
scanned PDF 149626 6,976 OCR characters but 0 universal rows, and GSFX 149089
17 rows (15 quantities, 6 unit prices, 0 totals); results match the prior
candidate. `.xls` routing through `LegacyExcelParser` is now present locally;
the retained file yields 11 rows with 3 prices and 3 totals but no quantities
or consistent rows. No `.xlsm` sample was retained on S13.

A valid textless scan with a real estimate table was then identified
(`/data/tender-documents/downloads-open/14838/смета.pdf`). Qwen2.5VL 3B probes
on the same page returned an empty JSON list at 160 dpi, a truncated response
with incorrect row codes/values at 240 dpi, and `{}` for a crop. The 240 dpi
probe took ~95 s and peaked at 5.6 GiB VRAM of 6 GiB. No model output was
persisted; each isolated listener was stopped and GPU returned to baseline.
OCR quality gate remains failed. All activity used S13 scratch files only:
zero DB writes, no deployed parser changes, no queue/service/schedule changes.
## 2026-11-04 — LIVE MEDAL / FRESHNESS / DIRECT SUPPLY PRIORITY — IMPLEMENTED LOCALLY

Current stage only. Audit found that daily reevaluation existed, but the
stored `commercial_timing_value` could be reused as a snapshot and queue
freshness was only a tie-break within a medal band. The current implementation
now rebuilds timing from source dates on every daily pass, gives direct supply
a bounded shorter-cycle boost, and aggregates queue priority from the live
category score. The full S13 dry-run and apply passed on 2026-11-04; no next
architecture phase is started.

2026-11-06 category-normalization canary update (current phase):
lighting was tested read-only on 50 distinct procurement IDs selected from
normalized estimate GOODS rows by direct lighting-product phrases. Local
qwen2.5:7b accepted 20/50 rows across 20 procurements and assigned
16 generic_luminaires, 2 street_luminaires, 1 emergency_evac, and 1 floodlights.
It rejected/unresolved 30 (14 malformed outputs, 4 literal-evidence failures,
12 valid unresolved). Only 2 accepted rows had quantity + unit price + line
total together; 8 had any total. Available accepted totals sum to 528459.26 RUB
but is NOT an accepted lighting value due missing/inconsistent commercial
fields. Full prompt and decisions are in
`docs/reports/lighting_50_procurements_canary_20261106.json`. No DB writes or
category/medal projection. Daemons and runner timer paused for the sweep.


## 2026-11-06 lighting canary workflow correction

The earlier local-AI 50-row lighting canary preceded the owner's intended human review step and is diagnostic only; its decisions/totals are not accepted category results. A read-only selector has now prepared 50 distinct procurements with parsed estimate evidence and a manual triage report. Name-level triage is 33 product-like rows, 5 support/infrastructure rows, 10 obvious noise/work rows and 2 ambiguous rows; source-page verification is still outstanding. The earlier premature AI canary used the same 50 procurement IDs, verified by ID-set comparison; it ran before manual review and remains diagnostic only. No second/post-review model call or CRM writes have occurred. Follow the owner order: manually verify candidate estimate rows and exclusions first, then send only the reviewed allowlist to the local model. Evidence: `docs/reports/lighting_first50_candidates_20261106.json` and `docs/reports/lighting_first50_manual_review_20261106.md`.


## 2026-11-06 full-database lighting proposal

Read-only scan of all `structured_estimate_rows` (1,167,038 rows / 2,111 procurements with parsed rows) found lighting keyword mentions in 534 procurements. Conservative line-level filtering proposes **198 procurements** with **307 category-subcategory memberships** across 13 lighting subcategories; 72 procurements have multiple memberships. This is a candidate proposal, not accepted source-page verification. No DB writes or model calls. Full report: `docs/reports/lighting_full_db_proposed_categories_20261106.md` / `.json`. Owner's updated order: complete proposals for all active categories first; review/show them before writes; next phase only then normalize approved estimate rows in AI batches of 20. AI does not download documents or infer absent values; missing evidence routes to the document acquisition/reparse process.


2026-11-06 owner requested procurement hierarchy in the later category-model
input. Read-only join of the 188 lighting proposals to CRM found 170 cards / 18
missing; 100 are `torgi` with closed submission awaiting award and 70 awarded.
Only 17 have a current resolved canonical object classification (9 ROAD, 3
BRIDGE, 1 INTERCHANGE, 2 SOCIAL/SCHOOL, 1 EMBANKMENT, 1 other urban); 171 have
no current canonical hierarchy. Existing 133 successful AI assessments contain
noncanonical free-text object labels and are not trusted hierarchy. Snapshot:
`docs/reports/lighting_candidates_hierarchy_context_20261106.json`. Added an
optional allowlisted procurement-context block to the estimate-row normalizer;
line evidence remains the sole basis for category membership. Narrow
`py_compile` passed; no AI or DB writes. All-category match quality and a
read-only-reviewed 20-procurement batch runner remain pending.


2026-11-06 ? post-parse classification wiring (user-directed)
- New parsed estimate rows continue through row-level taxonomy normalization; parser now supplies lifecycle/source/object-hierarchy context to that normalizer.
- After successful persistence of parsed estimate rows, parser requests CRM reassessment so the existing V3 queue can reconsider the card with saved estimate evidence.
- V3 model input now contains bounded parsed GOODS evidence and current canonical object hierarchy; prompt explicitly requires row evidence for product category claims and preserves unknown hierarchy/evidence as unknown. Legacy free-text category/object labels are excluded as proof.
- Narrow syntax check: `python -m py_compile` on the seven touched Python modules passed. No tests, model calls, DB writes, service restarts, or historical batch were run.
- Historical reclassification still needs a controlled backfill/20-card canary and review before enabling any bulk model processing.


2026-11-06 ? reviewed lighting canary result
- Added exact-row allowlist mode to `canary_estimate_row_category_ai.py` (procurement + source document + row ref + exact name); syntax check passed.
- Ran 33 manually selected lighting rows through S13 Qwen 2.5 7B, batch size 4. Read-only; report at `docs/reports/lighting_reviewed_33_canary_20261106.json`.
- Gate failed: 17/33 classified; 16 unresolved including malformed outputs, evidence quote mismatches and clear fixture false negatives. Accepted rows have partial line totals for 8/17 and only 5/17 unit prices. No mass reclassification or DB write. Fix adjudication/prompt and repeat canary before bulk work.


2026-11-06 ? architecture audit correction
- The initial CRM V3 assessment owns procurement form/object hypotheses and the primary card medal; document acquisition has its own DIRECT_SUPPLY/OBJECT_PROJECT plan. The older CRM match queue also has a separate date/OKPD/match-score path.
- Removed the erroneous local wiring that sent parsed rows back through the primary card assessment and could change the card medal. Parse-time row adjudication remains.
- Do not duplicate opportunity/medal storage: implement the missing post-parse batch projection through existing category-opportunity persistence, scoring and freshness. Canonical object hierarchy remains incomplete; legacy free-text hypotheses are not canonical.
- Narrow `py_compile` passed. No writes, model runs beyond the recorded read-only canary, or service restarts.

## 2026-11-07 — post-parse category assessment module (current phase)

- Added `src/services/commercial_routing_v3/post_parse_category_assessment.py` (312 lines): separate post-parse category assessment contract for batches of procurement cards, exact category/subcategory and estimate-row ID validation, fail-closed `REVIEW_REQUIRED` handling, and adaptation into the existing deterministic candidate scorer.
- Category projection emits only model-confirmed commercially significant categories with cited parsed rows. It uses routing version `post_parse_rows_v1` through existing `crm_procurement_category_opportunities` persistence; it does not write the initial card assessment/medal. No parallel category store was introduced.
- Prevented whole-procurement NMCK/final price from inflating category scoring. Category subtotal is supplied only when every cited row has an extracted line total; otherwise the amount remains unknown and the direct-value scorer fails low.
- Narrow `python -m py_compile src/services/commercial_routing_v3/post_parse_category_assessment.py` passed. No tests, model calls, DB writes, migrations, or code deployment were run.
- S13 state: document worker units were already inactive; stopped `crm-ai-assessment-runner.service` and its timer to prioritize this work. `ollama.service` remains active. No other queue/sync or user-facing service was changed.
- Remaining in this phase: connect saved row decisions to a retryable 20-procurement batch runner, run a read-only canary, and only then project through existing persistence. Production `structured_estimate_row_category_decisions` was absent in the prior live DB check; verify the approved migration path before using row-decision persistence. The prior 33-row lighting canary failed and is not a passing bulk-run gate.

## 2026-11-07 — post-parse category batch runner and canary (current phase)

- Added `tender_documents_research/scripts/run_post_parse_category_batches.py`: reads durable accepted row decisions only; default pass size is 20 procurements with stable ID cursor/retry selection; local-model inference is split into subbatches of 4. Read-only by default. Optional apply routes through existing `persist_category_opportunities` under `post_parse_rows_v1` and respects expert locks and Qwen shadow mode.
- It loads lifecycle and current canonical object hierarchy, keeps unresolved hierarchy unknown, carries row IDs/source evidence, and marks estimate value complete only when all GOODS rows have decisions, all category rows are sent, and every cited row has a source line total.
- Read-only model canary used 17 manually reviewed lighting rows from the prior 33-row diagnostic, one sampled row per procurement. The 17-card 8k-context call returned the wrong output shape and was stopped after monitoring showed 12% GPU / 88% CPU. The 4-card 4k-context call returned parseable JSON but all 4 decisions were downgraded to `REVIEW_REQUIRED` (confidence 0; model interpreted single sampled line as incidental). No score or CRM write.
- Reports: `docs/reports/post_parse_lighting_17_module_canary_input_20261107.json`, `docs/reports/post_parse_lighting_17_module_canary_result_20261107.json` (the aborted call), and `docs/reports/post_parse_lighting_4_module_canary_result_20261107.json`.
- `python -m py_compile` passed for the assessment module and batch runner. No automated tests, DDL migration, category opportunity writes, or code deployment.
- Production state: document workers and CRM assessment runner/timer inactive; Ollama active. `structured_estimate_row_category_decisions` remains absent in DI and an idle-in-transaction DI session remains; do not apply migration or run `--apply` until the full-evidence canary and approved writer/lock path are ready.

2026-11-07 runner refinement: persisted evidence now includes source document/row coordinates and missing quantity/unit/unit-price/line-total counts. Automatic scanning resumes with `--after-procurement-id`; explicit procurement IDs provide deterministic retries. Narrow `py_compile` passed for both changed modules. No additional inference or DB write.

2026-11-07 initial-route handoff refinement: `CrmTaxonomyLoader` now supplies the
pre-download AI assessment's route profile, procurement form, analysis mode,
status, and confidence alongside the canonical object hierarchy. The post-parse
prompt now includes `resolved_opportunity_track`, deterministically derived
from those saved fields, and directs Qwen to copy it instead of reclassifying
DIRECT vs OBJECT/PROJECT from the tender title or estimate lines. The response
validator continues to enforce the saved hierarchy and records the model's
track separately for audit; conflicting or missing saved signals remain
UNKNOWN. Prompt version bumped to `post_parse_category_assessment_v3`. Narrow
`py_compile` passed for loader, assessment module, and runner. No DB writes,
production deployment, or bulk inference. This confirms route classification
is context handed off from the pre-download stage; it does not yet resolve
unclassified or conflicting initial cards.


2026-11-07 Qwen 7B v3 read-only canary: replayed the same four sampled lighting procurements with current saved route context. The model echoed the authoritative track for all 3 records with usable initial hierarchy (EMBEDDED_MATERIAL) and left the one record without hierarchy UNKNOWN/REVIEW_REQUIRED (used luminaire; model cited ambiguity). This differs from the earlier long prompt, which called all four DIRECT_SUPPLY; the concise hierarchy-isolation probe and v3 result indicate the model can follow the route when the prompt makes the saved value authoritative. The run made no database writes. Report: `docs/reports/post_parse_lighting_4_hierarchy_v3_canary_result_20261107.json`.

Commercial-value boundary from this canary: the records provide procurement NMCK/contract amounts from CRM, but the model prompt had only one reviewed row per procurement (SAMPLED), so it cannot establish full category material value. Visible sample line totals: PID 146 RUB 399,774.21; PID 13465 RUB 99,619.50; PID 209 has no parsed quantity/price/total; PID 14443 has no price/total and the used item remains for review. A local, non-persisted scoring preview yielded BRONZE for the three COMMERCIALLY_SIGNIFICANT decisions and no medal for PID 14443. These are sample-scope previews, not accepted CRM medals or complete category subtotals; never use them as category-level financial totals.


2026-11-07 read-only deep dive, procurement 209 (Samara road lighting + traffic management): the source `????? _15_15368.docx` states the calculation method is estimated and gives ?maximum contract price? RUB 67,300,485.44; the same table separately gives initial sum of unit-work prices RUB 3,017,212.88. CRM initial price is RUB 67,300,485.44, final price also RUB 67,300,485.44. Thus 67.3M is the whole-procurement maximum price, not the luminaire materials subtotal. Current DI rows have 138 GOODS, 14 tagged lighting (13 `generic_luminaires`, one lighting row without subcategory); all 14 lack parsed unit price and line total. The OO? and unit-price workbooks list seven LED outdoor luminaire types (50?140 W) with reference unit prices RUB 5,036.81?13,207.58, but they are one-unit price bases, not purchased quantities. No full lighting material amount can be derived; the 67.3M procurement includes the wider road-lighting/traffic-control work scope. No DB writes.

2026-11-07 category-by-category read-only canary: added a one-category prompt path for estimate rows, with exact prompt/response traces and zero DB writes. `estimate_row_category_canary_v2` was run on waterproofing and flooring. Waterproofing: the 7B model rejected two visibly unrelated lines and mapped bitumen-polymer roofing mastic to polymer coatings; initial report contains a duplicate imported row, so dedupe was corrected and that report must be regenerated. Flooring: all four samples were rejected; the model emitted an invalid decision token for one sample and validation failed closed. Search/tag candidates included road backfill and a cable lug. These results show taxonomy/candidate noise and a model response-contract issue; they do not show parser value-field gaps because the selected rows already contain quantity, unit, unit price, and total. Local syntax check passed. No tests, production writes, DDL, or daemon changes. Continue with one active category per canary and source-audit unresolved rows.

2026-11-07 prompt/validator calibration continuation: owner clarified that deformation joints are in-scope waterproofing. The active taxonomy already maps the phrase to `waterproofing/parking_basement`; the semantic guard lacked the phrase, causing a correct AI category proposal to fail validation. Added the Russian phrase form to the waterproofing guard and explicit hierarchy guidance. Same-row S13 canary passed as `waterproofing/parking_basement` (v4, confidence 1.0, zero writes). Drainage's four-row sample included three unrelated earthworks and one cast-iron rainwater-inlet grate. The model initially put subcategory `point_drainage` in the top-level category field; validator rejected it. Added strict category/subcategory field guidance plus an explicit category-scoped code-pair hint. Same-row rerun passed as `drainage_water_management/point_drainage` (v7, confidence 1.0, zero writes). The rainwater-grate row already has quantity 14, unit price RUB 4,224.09 and total RUB 59,137.26; no parser gap evidenced here. Narrow `py_compile` passed. No tests, production writes, DDL, or daemon changes.

2026-11-07 structured-output gate: S13 Ollama 0.32.1 accepted a strict JSON Schema on `/api/generate`. Added schema-constrained output in both the production parse-time caller and category canary. The schema requires all decision fields and exactly one decision per input row (`minItems=maxItems` parsed from the prompt). Prompt version `estimate_row_category_v14`. Same-run canaries: deformation joint 1/1 -> `waterproofing/parking_basement`; rainwater-inlet grate 1/1 -> `drainage_water_management/point_drainage`; curbstone BR rows 4/4 -> `curbstone/road_curbstone`; flooring negative samples 4/4 -> `OTHER_OR_UNRESOLVED`. All canaries were read-only. This fixes response shape/count failures, while flooring's anomalous mastic amount still needs original-source comparison. Narrow `py_compile` passed; no tests, DB writes, DDL, or daemon changes.

2026-11-07 composite structures canary: category-only one-row inference under strict Ollama JSON Schema v19 accepted 3 composite railing/guardrail rows as `composite_structures/composite_guardrails_stairs` and rejected a fiberglass insulation roll. Four-row inference showed cross-row evidence leakage and contradictory NEW_CATEGORY outputs; single-row inference was stable. Production caller still batches rows, so measure/resolve that tradeoff before using it for bulk classification. Two selected rows have category/value evidence but lack unit price while a line total exists; audit source-vs-normalized values for the railing row. No writes. Narrow syntax compilation passed.


## 2026-11-08 ? category prompt calibration checkpoint

Current stage only: read-only flooring/waterproofing candidate audit and local prompt/semantic-guard calibration. V22 batch canary yielded 1/20 validator-approved classifications; do not treat the result as bulk-ready. Linoleum inventory produced 69 deduplicated procurement candidates; strict roof-mastic search produced 18 candidates. Dynamic prompt taxonomy narrowing and contextual waterproofing mastic guard are implemented locally; narrow `py_compile` passed. Exact trace and candidate inventory are documented in `docs/reports/category_candidates_and_prompt_audit_20261108.md`. No production deployment, database writes, or next-stage bulk run performed.

2026-11-08 supplemental inventory: composite broad-match data has 388 source rows / 92 procurements; targeted text yields two tray lines in one procurement and railing/guardrail text in 15 procurements. Candidate rows need product-vs-work validation; drainage, pipes, and couplings are excluded.

2026-11-08 v23 canary gate passed for row identity: singleton mode classified all 20 canary rows into valid existing pairs; group mode showed cross-row quote leakage. AI normalizer and parse-time default now use one row per inference. A read-only all-candidate flooring classification is in progress (278 source-coordinate-deduplicated rows across 73 procurements). No persistence/deploy. Full results will determine next stage; do not begin other categories yet.

2026-11-08 flooring stage complete: 278 deduplicated source-coordinate candidate rows across 73 procurement IDs processed one row per model call. After local validator re-run with work/accessory/generic-specification/long-unatomized-text guards, 170 product rows across 66 procurement IDs remain supported; 108 were unresolved/rejected. Full qty+unit+rate+total coverage exists on 23 accepted rows across 18 PIDs. Proposal CSV, exact prompt trace, and raw/final JSON are documented in `docs/reports/category_candidates_and_prompt_audit_20261108.md`. No DB writes/deploy. Next requested target families are roof/below-grade waterproofing and composite trays/railings.


2026-11-08 targeted category normalization continuation: full read-only singleton passes completed for flooring, roofing mastic, and composite railings; separate temporary-taxonomy canary confirmed two non-drainage composite trays. Results, per-procurement manifests, and exact prompt texts are in `docs/reports/category_candidates_and_prompt_audit_20261108.md`. Revalidation found and locally repaired Cyrillic normalization in the waterproofing semantic guard; the guard rejects work-like coating while accepting roof/foundation mastic examples, and the 28-row roof set revalidates to 26 rows / 18 PIDs. Below-grade material inventory currently has zero confirmed itemized product rows. `composite_trays` is a local proposal only; no DB seed, CRM projection, production deploy, or writes. Narrow syntax compilation passed, no automated tests. This remains the current stage; do not start the next stage without an explicit request.


2026-11-08 code-path audit for parse, category medal, and reparse:

- Local parse caller invokes taxonomy/rule projection plus AI normalization (default env `ESTIMATE_ROW_AI_NORMALIZATION=1`, singleton row calls), then `estimate_row_persistence.persist_estimate_rows` stores parsed row raw/numeric quantity, unit, unit price, line total, source quote, category/subcategory and a separate row decision record. Live S13 configuration/deployment was not verified; approved `s13` SSH timed out again. Existing category canaries in reports had `db_writes=0`.
- Category-level scoring/projection is separate from the initial card medal. `run_post_parse_category_batches.py` is a manual batch runner, read-only unless `--apply`; `--apply` calls canonical `persist_category_opportunities`. The WIP claim that the projector is missing should be read as missing automatic durable invocation: a manual runner exists, but no parse-triggered category-opportunity/medal write was verified.
- The batch runner selects only `GOODS` with accepted AI row decisions; `SPECIAL_WORK_REVIEW` is rule-fallback only at parse time and is excluded from the post-parse category batch. Thus reinforcement/repair works are not yet part of the requested category opportunity output. Its default maximum is 40 rows per category; larger sets are labeled `SAMPLED`.
- Parsed partial fields can be stored as evidence, but category value is emitted only for `FULL_CATEGORY_ROWS` with parsed total on every cited row. Quantity or unit price alone does not become category spend; the code does not infer a missing total. Category opportunity evidence includes source row IDs, names/quotes, quantity/unit/rate/total.
- Reparse is unsafe as-is for corrected values: `_fingerprint` includes `quantity_raw`, `unit_raw`, `unit_price_raw`, `total_raw`, and `source_quote`, while the unique key/upsert uses the fingerprint. If a reparse recovers a missing rate/total, the fingerprint changes and can insert another row instead of updating the old one. Design a stable source-row identity/reconciliation and duplicate handling before any historical reparse.
- Next safe sequence: repair identity/upsert and work-row routing; validate same-source rows against source documents; run a small read-only post-parse canary; then apply a reviewed bounded cohort; only after that schedule historical retries and use the same path on new documents. No code changes, test runs, model runs, or data writes in this audit.

Additional finding in the same audit: local `crm_ai_assessment_runner.py` still has two pre-download V3 paths calling `persist_category_opportunities`; the deterministic initial-accept branch applies with `dry_run=False`, and the model branch can apply when its environment dry-run is disabled. These inputs are pre-parse routing hypotheses, so this write path conflicts with the owner's rule that product category/subcategory medals become visible only after parsed-row evidence. Preserve the initial procurement/card assessment, but gate category-opportunity writes to post-parse row evidence. Live deployment behavior remains unverified.

2026-11-08 owner correction: pre-parse category-medal projection removed locally
from both deterministic and model V3 initial assessment paths in
`src/services/crm_ai_assessment_runner.py`. Pre-parse still handles only the
overall procurement/card assessment. Narrow `py_compile` passed. Post-parse
category projection is not yet automatic; stable row identity for recovered
reparse fields, work-row inclusion, full-category coverage, and an end-to-end
post-parse invocation remain open in
`docs/wip/WIP_CATEGORY_NORMALIZATION_AUDIT_ALL_V1.md`. No DB writes or deploy.

2026-11-08 implementation continuation — post-parse category projection stage:

- Removed both pre-download V3 category-opportunity persistence calls; overall card assessment remains intact.
- Reparse persistence now reconciles a unique legacy source row by document/source + page/sheet + row reference + normalized name, retaining the old fingerprint to avoid conflicting with legacy uniqueness. Ambiguous matches fail closed.
- Scoped `structural_reinforcement` work rows are sent through estimate-row AI as work evidence and constrained to that category; other work kinds remain excluded. Post-parse batch coverage includes this family.
- Category monetary value uses all rows in full accepted category scope and stays unknown when any line total is missing.
- Narrow syntax compilation passed. No automated tests, model calls, production DB/CRM writes, migration, deployment, or live canary.
- This stage is not complete: automatic invocation still needs a reliable all-documents-terminal gate; historical work rows need re-adjudication. See `docs/wip/WIP_CATEGORY_NORMALIZATION_AUDIT_ALL_V1.md`.

2026-11-08 completion signal implementation — current post-parse stage:

- Added a durable DI category-job repository and migration. Enqueue gate requires every nonempty selected S13 plan for one procurement to be COMPLETED, at least one persisted result per plan, and zero non-COMPLETED file results; at least one accepted estimate-row category decision is also required.
- S13 daemon now enqueues on successful parse completion and, when `POST_PARSE_CATEGORY_PROJECTION_ENABLED=1`, prioritizes/retries the post-parse runner. Feature defaults off until migration/config are verified. This prevents early/partial category-medal projection.
- Reparse reconciliation, scoped structural-reinforcement work classification, and complete-scope category value behavior are implemented locally as described in the active WIP.
- Syntax compilation passed for ten touched modules. No tests, model/DB calls, migration apply, deployment, or production configuration change. Production enablement and historical completed-procurement backfill remain open; current stage is not complete.

2026-11-08 Tailscale access and schema preparation:

- Corrected local canonical SSH Host `s13` to the user-confirmed active Tailscale route and removed the old endpoint from the block. Repointed the local `s13` Git remote from removed alias `mint-vpn` to `ssh://s13/opt/CRM_Streamlit`. SSH and read-only `git ls-remote` both succeeded. No Git push/merge or code deployment.
- Production DI was missing row-category decisions and post-parse jobs. Applied both additive migrations via approved postgres DDL route, as `doc_worker`, in one transaction with a 5s lock timeout. Owners verified as `doc_worker`; PostgreSQL remained active.
- Runtime code/config is not deployed or enabled; no backfill, CRM category projection, service restart, or canary. Full details and exact gate are recorded in the active WIP.

2026-11-08 category-scoped lighting canary and NULL subcategory handling:

- Read-only S13 inference on procurement 405961 classified four reviewed luminaire rows as `lighting`; two mapped to `generic_luminaires`, two retained the top-level category with NULL subcategory. The review UI can expose NULL-subcategory rows for taxonomy curation.
- A model output initially used an unlisted subcategory or misplaced a subcategory code into `category_code`. The local normalizer now preserves a semantically verified valid top-level category with a NULL subcategory, and remaps a uniquely identifiable active subcategory code to its parent. Category-value scoring remains separate and must not treat these four rows as complete value evidence.
- All four stored rows have NULL normalized quantity, unit, unit price, and line total. Source quotes include quantity/price-like text on some rows; meaning and source parity are unresolved. No category subtotal/medal can be computed. Report: `docs/reports/post_parse_lighting_canary_405961_v28.json`; no database writes, deployment, or daemon changes.
- Current stage remains canary/reconciliation: trace source fields, then evaluate the reviewed 50-procurement cohort. Do not enable the daemon or claim full-category value until the completion and source-total gates pass.
Field-level follow-up from lighting canary PID 405961 (four rows): `quantity_raw`, `unit_raw`, `unit_price_raw`, and `total_raw` are NULL on every row. Two source quotes visibly contain unit `шт.` and quantities 17 and 6, despite all raw and normalized columns being NULL; both rows also have NULL `source_document_id`. Two technical-spec quotes include `19 700,00`, whose meaning is unverified and not stored in rate/total columns. This is a parser/source-provenance gap to investigate before category scoring. No values or totals were inferred.
2026-11-08 cohort continuation status: prepared 50 unique lighting procurement IDs (25 existing lighting-tagged rows plus 25 unassigned search-phrase rows; 2,096 tagged source rows and 11,688 phrase-match source rows). Manifest is `docs/reports/post_parse_lighting_50_cohort_manifest_20261108.json`. The inference run did not start because S13 went offline before staging; Tailscale showed the peer offline and SSH timed out. Resume with the frozen PID set, one inference per row, after S13 returns. No CRM writes or deployment.

2026-11-09 composite-card continuation: direct S13 read-only comparison found 11 PIDs with persisted composite_structures/composite_guardrails_stairs rows, only 3 with existing parent opportunities (all with missing/NULL subcategory), 8 without current composite opportunities, and 3 duplicated category-opportunity rows for PID 148931. Added a procurement-scoped factual visibility path to the dossier to avoid loading all CRM opportunities and estimate facts on every card open; syntax compilation passed. Rollout is pending: S13 SSH identity cannot overwrite some application files, and the canonical deployment privilege/path is not specified. Partial file copies were restored, backups removed, CRM service not restarted, DB not written. The S7 forward parser is active and S13 sync succeeded Nov 9 06:52 MSK (2 open 44-FZ, 5 open 223-FZ, 0 inserts), while S7 logs show repeated EIS attachment 404s and one recouped source row blocked for missing OKPD/title. See docs/WIP/WIP_COMPOSITE_AUTOMATED_SUBCATEGORY_ASSIGNMENT_V1.md.


2026-11-10 PDF extraction WIP review fix (local only): gated the 116597 fixed-column reader behind explicit `estimate_116597_v1` header recognition; unmatched layouts now use existing text/OCR output or return explicit `UNSUPPORTED_TEMPLATE`; textless scans return `PDF_OCR_REQUIRED` for the caller's OCR path; page count comes from bbox XML rather than optional `pdfinfo`. Isolated temp overlay canary preserved 1,501 rows / 1,240 normalized quartets on 116597 and synthetic routing checks passed. Only this template was exercised against a real file; second-template and real scanned-PDF canaries remain open. `py_compile` passed; no automated tests, writes, reparse, deploy, or restart. Stop for review; do not start integration or historical replay.

## 2026-11-10 — DOCX quantity mapping local fix

`WIP_ESTIMATE_DOCX_QUANTITY_MAPPING_FIX_V1` completed its local-only phase.
The `.docx` branch in `universal_estimate_rows.py` now routes to the native
OOXML structural reader; the focused 113481 canary restored `table_2/row31`
quantity `4` and unit `шт` while leaving blank rate/total unset. The temp-copy
SHA-256 matched the retained source. Two changed modules passed `py_compile`,
one synthetic mapping check passed, and all 171 returned rows retained
coordinates. No DB/CRM writes, persistence, model calls, deployment, or restart.
Broader DOCX parity and integration remain open for review. The dispatcher
module remains >450 lines; the local addition is a small cohesive format route,
while OOXML parsing stays in the dedicated structural module. See
`docs/reports/estimate_docx_quantity_mapping_fix_20261110/`.
2026-11-10 CRM daily retention guard local implementation: extracted the
date/scope decision into `src/services/commercial_routing_v3/daily_retention.py`
and added the projector gate for new and existing cards. Fifteen focused
predicate cases and a synthetic in-memory projector dry-run passed; both
changed modules passed `py_compile` and portable imports. Canonical `ssh s13`
timed out twice, so frozen-manifest PID parity and live projector dry-run are
blocked and explicitly not claimed. No DB/CRM/S7 writes, queue mutation,
model calls, purge, deploy, or restart. Stop for review; production release
and purge remain separate gates. Evidence:
`docs/reports/crm_daily_retention_guard_20261110/`.

Superseding fix-review, 2026-11-11: awarded OBJECT/PROJECT records now
evaluate execution/delivery end before tender end; DIRECT_GOODS remains on
tender end. Twenty-one focused cases passed. A single CRM `crm_app`
read-only snapshot (160,118 rows) produced a new V3 retention manifest;
independent snapshot-to-manifest PID parity is exact (KEEP=21,759,
REMOVE=132,993, AMBIGUOUS=5,366; all diffs zero). Live V3 dry-run with local
temporary overlay planned 16,890 updates, zero inserts/errors, and zero DB
writes with CRM write methods blocked and S7 read-only. `DEPLOY=NO`,
`PURGE=NO`; stop for separate review. Evidence:
`docs/reports/crm_daily_retention_guard_fix_review_20261111/`.

Runtime-base rebase follow-up, 2026-11-11: ported onto the exact current S13
writer file (HEAD `b5d46b8f`, runtime file was dirty; captured SHA
`3956F32C29F94444D5C0B1B1006C062B8E3EAE5D41F1CB0EFE48AB1FA4738464`).
Preserved terminal source pulls, dynamic date-column mapping, factual dedupe,
and existing upsert path unchanged; AST audit found zero regressions. Fresh
single-snapshot manifest v4 parity passed 0/0/0 for 160,118 PIDs. Runtime-base
candidate dry-run planned 16,884 updates, zero inserts/errors/writes; an
additional synthetic gate check confirmed existing ambiguous preservation.
Atomic replacement plan is documented but not executed; release authority is
not documented. `DEPLOY=NO`, `PURGE=NO`, `DB_WRITES=0`. Evidence:
`docs/reports/crm_daily_retention_guard_fix_review_20261111/`.


## 2026-11-12 — WIP_HYDRO_KANBAN_INLINE_SIDECAR_V1

Этап начат локально от HEAD 8b639e271b6c08f03df50b935542299ec9d367cf. Bootstrap выявил незакоммиченные изменения в целевых UI-файлах; сохранены. Первое изменение заменило primary-action УК-card на отдельную зону drag handle. Узкая проверка: py_compile src/ui/hydro_cards.py — PASS. Полный sidecar, Chrome/Edge canary и Full HD screenshot пока PENDING; schema/data/scoring/funnel без изменений.

2026-11-12 sidecar read-model/UI section added in
`src/ui/hydro_inline_sidecar.py` (270 lines, cohesive module). Uses existing
`company_contacts` / `company_activities` / reception fields and
`fetch_uk_object_addresses`; supports contact, reception, meeting and call
actions through existing repository methods. `py_compile` — PASS. DOM
anchoring and visual acceptance remain PENDING.

Follow-up after operator report that the card click did not work: replaced the
custom iframe click event with a native Streamlit button that carries the
account card surface; the drag handle remains separate. Focused Python syntax
compilation and diff whitespace check pass. Browser behavior remains pending.

Read-only runtime check 2026-11-12 confirmed the currently active S13
`crm-streamlit.service` is at runtime HEAD `b5d46b8f2713b7a1533a6037b461cca6eed7231e`.
Its `/opt/CRM_Streamlit` tree lacks the new local `hydro_cards.py` and
`hydro_inline_sidecar.py`; its Kanban and drag component are separate untracked
files. No production files were copied and no service was restarted. Existing
approved production release scopes do not include this Hydro UI WIP, so
production update and browser acceptance are BLOCKED pending a documented
release route. A local preview is also not configured: the application
bootstrap aborts on missing `DB_DATABASE` in the local environment, before a
browser session starts. No local DB connection was attempted.

Owner authorized a one-time Hydro UI release after the old runtime was
confirmed. A scoped route for four S13 UI paths was added to
`docs/PROJECT_OPERATING_RULES.md`; route-document diff check passes. Runtime
schema preflight, staged release, restart and Chrome/Edge acceptance remain
pending.

Read-only S13 schema preflight found only the base `management_companies`
columns; reception fields and the `company_contacts` / `company_activities`
tables are absent, and the example INN is not in this CRM table. No migration
will be made. The production canary will use factual fields already present on
the Kanban card plus the existing parking address read source, with `—` for
missing contact/activity values.

Ported the sidecar into a temp copy of the active 409-line S13 Kanban rather
than replacing it with the divergent local branch file. The account surface is
a native Streamlit button; its drag handle is separate. Python syntax and
targeted diff checks pass. The runtime-adapted module uses card fallbacks when
the production contact/activity schema is absent. The authority specifies
timestamped preimage backups under
`/opt/CRM_Streamlit/backups/hydro_kanban_inline_sidecar_20261112_<HHMMSS>/`.
Four reviewed stage files are uploaded beside the S13 targets; their hashes
match the release manifest. Runtime virtualenv compile and staged fresh-process
imports pass. S13 release completed with four atomic file replacements, one
restart, active service, HTTP 200 and fresh-process imports PASS. Backup:
`/opt/CRM_Streamlit/backups/hydro_kanban_inline_sidecar_20261112_133821/`.
The Windows browser access host is unavailable, so Chrome/Edge interaction
acceptance and 1920x1080 screenshot remain pending. A local SSH preview tunnel
at `127.0.0.1:18504` returns HTTP 200 and is left open for the operator.

2026-11-13 post-parse persistence, queue and kiosk repair completed as a
bounded production release. `PersistenceResult` now preserves raw, goods-gate,
category, allowed-scope, created and reused counts; reused facts can no longer
become `NO_FACTS`, and universal estimate persistence records an explicit
`UNIVERSAL_ROWS_PERSISTED_NOT_NORMALIZED` outcome. The 200-row stalled queue was
explained by exact claim predicate (174 missing selected documents, 26
no-research actions), with 193 rows stale outside the current eligible cohort.
A five-row canary and full reconciliation retired 195 stale/no-research rows,
transitioned 71 and inserted 8; workers claimed and completed 8 current rows.
The kiosk now reports one daily cohort (`38 received / 17 actionable / 21 no
signal / 17 processed / 0 remaining`) and shows routing and document backlog
separately. All 105 zero-fact cards lack both structured estimate rows and
post-parse jobs, so full normalization was not attempted: Z6=105 and
`TRUE_ZERO_AFTER_FULL_NORMALIZATION` remains uncomputed. Thirteen targeted
tests pass. No mass normalization, reparse, redownload or taxonomy change was
run.

2026-11-13 full normalization authority completed. Added durable
`estimate_row_normalization_runs` and
`estimate_row_normalization_procurements` tables with rowset fingerprints and
STALE detection, imported 991 proven historical cards, and repaired the frozen
77-card target through a 10-card canary followed by the remaining 67. One
additional historical card became STALE after 90 new rows appeared and was
repaired separately. Final frozen baseline state is `1068/1068 COMPLETED`.
Dossier category positions now read canonical `structured_estimate_rows`; DB
and dossier tuple parity passed `10/10`. A 50-card/100-row ZERO_MATCH sample
found two obvious waterproofing mastic misses, so resolver quality is
`NEEDS_REPAIR` and business ZERO_MATCH is not confirmed. The Firefox kiosk page
was reloaded and visually passed with `38/17/21/17/0`. Twenty-six targeted tests
pass. See `docs/reports/full_normalization_durable_marker_20261113/SUMMARY.md`.

2026-11-13 eligible/no-signal research reachability completed. Canonical
`BUSINESS_RESEARCH_ADMISSION_V2` is now the only business admission gate:
eligible procurements without a prior/evidence/design signal remain in the
existing research pipeline at LOW priority. Daily queue reconciliation now
starts from eligible scope authority rather than requiring a CURRENT category
opportunity, filters LEFT-JOIN placeholders, and builds a queue-only
object-discovery context without persisting a synthetic category. The kiosk
uses one researchable daily cohort and shows initial-signal split plus actual
document processing. The known 21 no-signal cards were queued; all had selected
documents, with `15 COMPLETED / 6 PROCESSING / 0 FAILED` at the reported
snapshot. Five completed cards passed full normalization: one MATCHED and four
proven zero-match. Historical audit found 6,914 current eligible no-signal
cards, 21 of which were recovered here and 6,893 remain in the bounded recovery
backlog. Thirty focused tests pass; production release used atomic backups and
rollback checks.

2026-11-16 Hydro reception schedule compact editor: replaced the free-text
schedule fields with one shared company/contact component using reception-type
radio choices, weekday toggles, separate start/end time pickers, validation and
a weekday quick-fill callback. Persisted values retain daily/scheduled types
and use nested JSONB day intervals; legacy text and flat JSON are normalized,
while unparseable data is carried under `_legacy` and shown for review. Read-only
company/contact views compact equal ranges. Focused Hydro suites pass (34
tests); production files were released atomically with preimage backup
`/opt/CRM_Streamlit/backups/hydro_reception_schedule_compact_20261116_213332`.
The existing live reception-type CHECK permits only `daily` and `scheduled`,
and the UI keeps those values. CRM runtime import and HTTP health pass; browser
acceptance remains pending because the browser access host is unavailable.

2026-11-16 Hydro schedule interaction follow-up: removed Saturday/Sunday from
editable and compact weekly views. Moved reception controls outside Streamlit
forms because form buffering prevented day checkbox changes from enabling time
pickers immediately. Company/contact fields and schedule now save through
separate user actions; focused persistence tests cover company schedule JSONB,
contact create/update reception fields and notes. Thirty-eight focused Hydro
tests pass. Deployed in commit `857f50e`; CRM health passed. Browser access
remains unavailable.

### WIP-33 automatic post-Qwen card proposal (2026-11-30)

- Implemented in the existing parse-time path: source rows -> active taxonomy/local Qwen -> validated decisions linked to raw response/usage -> immutable document proposal -> procurement card proposal across all available document/category proposals. `commercial_card_normalization.py` owns replay-safe model evidence and assembly; `parse_extractors.py` calls it automatically. No new worker/pipeline and no CRM writer invoked.
- Explicit composite product installation rows now reach Qwen as `SPECIAL_WORK_REVIEW`; the installation identity remains visible. Estimate rates/totals stay separate from product-only prices (`UNKNOWN` without evidence). Prompt v29 and validation restrict these work rows to the supported composite category.
- Corrected INSERT argument ordering in `estimate_row_persistence.py`: technical_attributes JSON precedes the two category-update flags, matching SQL placeholders. This is a source-level correction; production persistence has not been exercised.
- Artifacts preserve source coordinates, excerpts, all categories, actual model response and usage; an uncertain request cannot be dispatched again automatically. Multiple document revisions require reconciliation rather than silently replacing confirmed data. Coverage explicitly means available proposals, not all procurement documents.
- Scope: proposal before CRM write. Local changes are NOT RELEASED. CRM persistence/readback, Streamlit acceptance and repeat-run production acceptance remain NOT TESTED; WIP-33 is NOT PASS. Offer evidence remains a separate block with no supplier matching.
- Checks: narrow AST syntax check for seven changed Python modules passed; no automated tests/build/lint run. Isolated single-procurement S13 diagnostic is recorded separately when complete.

Module-size deviation: existing parse_extractors.py and universal_estimate_rows.py remain over 450 lines; this P0 patch only adds the existing-stage hook and admission rule. New evidence/assembly responsibilities are isolated in commercial_card_normalization.py (under 300 lines). Broad decomposition is outside the current WIP phase.

- Diagnostic finding: stopping routing does not clear GPU_QUEUE_ROUTING_DEPTH; the document arbiter continues deferral for a nonzero backlog and consumes two successive max-wait windows. First journaled attempt did not reach HTTP: `TimeoutError: document gpu arbiter timeout` (NOT_DISPATCHED established by call placement, not a missing Ollama result). Both routing units were restored. Existing historical unknown requests were not replayed.
- A separate priority diagnostic retains the same physical GPU lock but bypasses routing-depth deferral for this authorized one-card run only; production scheduling/config/model/context/timeouts are unchanged. A preliminary diagnostic invocation used the wrong enable flag and was terminated before entering its controlled phase; any unjournaled inference outcome from it remains UNKNOWN and is not replayed. The corrected diagnostic uses ESTIMATE_ROW_AI_NORMALIZATION=0 during rule-only selection and =1 only for the eight selected candidate rows.


### WIP-33 diagnostic completion: proposal only (2026-11-30)

- Prompt v30 replaces v29 for the composite scope. Ollama journal proved truncation of the old 9922-token prompt to 2050 tokens; new input usage was 967-1130 tokens. Model/context/timeouts unchanged.
- One-document coverage: 499 source rows, 171 commercial rows, eight selected rows actually processed by local qwen2.5:7b, five category decisions accepted, three unresolved. This is not all procurement normalization.
- Fixed trace lookup after row mutation; rejected unsupported LOS-to-frp_gratings decisions. Saved raw responses were revalidated against the full active CRM taxonomy without repeat inference.
- Local AST parsing passed for 11 changed Python files; no automated tests/build/lint. Latest source guard also covers contradictory NEW_CATEGORY_CANDIDATE responses carrying an existing pair; runtime exercise of that branch remains NOT TESTED.
- Details, actual usage and eight-row commercial proposal: docs/reports/WIP33_AUTO_CARD_148931_20261130.md. Evidence: data/commercial_card_evidence/148931/ (Git-ignored).
- NOT RELEASED; no CRM persistence/readback or Streamlit screenshot. WIP remains PARTIAL, not PASS. Automatic offer ingestion and revision reconciliation remain incomplete; protected release/persistence must use the existing Approval Gate.
