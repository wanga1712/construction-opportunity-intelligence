# S13 Runtime Recovery Audit — WIP-S13-RECOVERY-1

Observation date: 2026-12-14 (MSK). READ-ONLY DIAGNOSTICS.

## Findings

S7-to-CRM synchronization works. The primary AI runner and document workers are stopped. End-to-end processing through normalization, categories, category medals and CRM persistence is not demonstrated. No production changes, model requests, service starts, cleanup or requeue were performed.

This audit follows the existing 2026-11-23 P0 registration in docs/REFACTORING_PLAN.md: restore workers, diagnose repeated AI work, prove end-to-end processing, expose progress on the existing kiosk. ACCEPTANCE BLOCKED remains applicable. The full attachment CRM_V3_P0_PRODUCTION_RECOVERY_PLAN_2026-11-23.md was not found in checked locations; the existing plan already documents its absence. This audit does not introduce a replacement architecture.

## Actual runtime

CRM runtime: /opt/CRM_Streamlit, HEAD b5d46b8f2713b7a1533a6037b461cca6eed7231e, with substantial dirty/untracked changes. Git HEAD alone does not describe executed code. Document runtime: /opt/tender_documents_research, not the nested copy under CRM_Streamlit. A full comparison of these copies was not performed.

| Component | State | Entrypoint / evidence |
|---|---|---|
| CRM UI | active/running, PID 3354007 | .venv313/bin/python -m streamlit run app.py |
| Procurement sync | oneshot inactive/dead, Result=success | scripts/run_crm_sync.py; Dec14 06:50-06:51, exit 0; timer active |
| Admission reconciliation | last exit 0 | ExecStartPost scripts/admission_gate_materialize.py --apply |
| Primary AI runner | failed, Result=signal, PID 0 | scripts/run_model_batch_with_gate.py -> src/services/crm_ai_assessment_runner.py; SIGTERM Dec4 08:59 |
| Autonomous V3 worker | failed, Result=timeout, PID 0 | -m src.services.commercial_routing_v3.autonomous_worker; available journal empty |
| Document workers | inactive/dead | -m document_processor.daemon, working directory /opt/tender_documents_research |
| Health collector / learning observer | active | Does not establish document-processing health |

Stopped document units: tender-docs-daemon-open, open-2, open-3, awarded; tender-docs-band-gold-1, gold-2, silver, bronze, wood. Checked open/awarded MainPID=0; no matching live processing processes found. Interpreter: /opt/tender_documents_research/.venv/bin/python. Batch size 10 for open, 5 for awarded/band; document batch 50; download concurrency 4; OCR backpressure enabled.

The AI runner was intentionally stopped according to task context. A failed state after SIGTERM is not sufficient evidence of a crash. Intent behind stopping document workers was not established. The V3 worker timeout cause remains unknown.

Worker EnvironmentFiles include project .env, /etc/tender-docs-db.env, worker-specific env and S13 overlays. The base DB env targets legacy source; an overlay names document_intelligence. /etc/tender-docs-s13-local-db.env is unreadable to the current SSH identity. Effective credentials were not established. A connection failure using base configuration is not proof that the effective production worker configuration is broken. Resolve effective overlays through the approved access path before any restart; never expose secrets.

## Queue state

Queries used read-only autocommit sessions and statement_timeout=15s against existing S13 databases.

| document_processing_queue status | Count |
|---|---:|
| SKIPPED_NOT_TARGET | 45989 |
| COMPLETED | 10715 |
| NO_LINKS | 5353 |
| FAILED | 732 |
| SKIPPED_NOISE | 18 |
| PROCESSING | 17 |
| PRE_RESEARCH_WAITING | 6 |
| PENDING | 3 |
| Total | 62833 |

All 17 PROCESSING have expired or absent leases. Their started_at values span Nov15-Nov30. Example queue_id -> procurement_id: 8503 -> 1499; 40958 -> 45841; 40963 -> 45846; 41638 -> 46563. Historical worker IDs do not identify live processes.

Latest queue created_at: Dec5 09:30:59. Latest completed_at across all statuses: Dec13 09:30:58. Latest actual COMPLETED task: Nov30 12:32:56. Later skipped-task updates must not be interpreted as successful document processing. Processing rate was not measured through repeated snapshots.

Research actions: DEEP_RESEARCH 30447; FACTUAL_FEEDER_ADMITTED 25932; NO_DOCUMENT_RESEARCH 5168; DOCUMENT_RESEARCH_REQUIRED 1286. Actions alone do not prove which process inserted a row; per-insert producer provenance was not established.

Document files: PENDING 153309, COMPLETED 103104, SKIPPED 41285, FAILED 4149. Pending files are not equivalent to eligible procurement backlog; parent state and admission must be checked.

Repeated jobs: procurement IDs 485164, 485733, 485737 each have nine queue rows with one distinct research_generation_hash, across COMPLETED/SKIPPED_NOT_TARGET. Repeated generation identity is confirmed; duplicate downloads/model calls are not independently established. Inspect physical keys and history before deciding remediation.

Main FAILED groups: 415 All downloads failed permanently; 125 DOWNLOAD_FAILED with resolved_links=1/downloaded=0/failed=0; 64 exhaustive completion requires at least one processed document; 20 transaction aborted; 12 DOWNLOAD_FAILED with resolved_links=2. Remaining failures require individual classification. A blanket retry is not justified.

## Actual call chain and breaks

| Transition | Runtime caller / source / destination | Admission and observed break |
|---|---|---|
| S7 -> CRM | run_crm_sync.py -> commercial_routing_v3/projection_writer.py:run_v3_projection_sync; canonical source -> crm_procurements | Last sync inserted=1, updated=15422, reconciled=41, duplicate suppressed=1656, errors=0; pending routing=8772 |
| Preliminary admission | admission_gate_materialize.py, business_research_admission, pre_research_scope_gate -> scope authority / queue category_context | Last reconciliation: 9 claimable ELIGIBLE; this is not AI qualification |
| CRM -> old AI | wrapper -> crm_ai_assessment_runner:process_item -> procurement_ai_assessments and CRM assessment fields | Last journal uses qwen2.5:7b; runner stopped; new rows remain UNASSESSED |
| AI -> queue | after success, produce_s13_queue -> s13_v2_queue_producer:S13V2QueueProducer.run | Selects SUCCESS + normalized_result; reads category_opportunities/overall_research_action. Not directly compatible with v2 |
| Other queue producer | commercial_routing_v3/queue_producer.py: populate_all_eligible, populate_active_project_documents, upsert, produce_for_procurements | Overlapping queue-production responsibility; some paths require categories. Active periodic invocation of every path not established |
| Claim -> download | document_processor.daemon, S13V2 queue_repository -> document_files | Requires FACTUAL_FEEDER_ADMITTED or AI_QUEUE_ADMISSION_GATE=YES; excludes legacy hold. No workers running |
| Download -> parsing | pipelines/s13_v2_pipeline.py -> parser_factory / parse_file_with_meta -> parse_extractors.extract_and_persist | PdfParser, WordParser, ExcelParser, GsfxParser registered; registration is not runtime success evidence |
| Parsing -> facts / normalization | parse_extractors, estimate-row persistence, normalization authority -> structured_extraction_runs, document_extraction_outcomes, estimate_row_normalization_runs | Persisted-but-not-normalized outcomes exist; current automatic structural AI normalizer invocation not proven |
| Facts -> categories -> CRM | Old path partly assigns categories before documents; fresh post-document writer not established | No verified recent end-to-end result through normalization and category medals into CRM |

### Existing procurement traces

- CRM489388, source reestr_contract_44_fz / 1128889; CRM489390, source reestr_contract_223_fz / 312265: UNASSESSED, ai_assessed_at NULL, no corresponding queue tasks found. Break after import, before primary qualification/producer.
- CRM1499, source reestr_contract_44_fz_awarded / 475006: SUCCESS qwen2.5:7b, two historical assessments. Queue8503 remains PROCESSING since November. Files: 58 COMPLETED, 11 PENDING, 1 FAILED. Outcomes FACTS_FOUND and NO_FACTS. Existing facts do not prove completed processing.
- CRM487505, source reestr_contract_223_fz_commission_work / 310258: queue contour reestr_contract_223_fz / 310258. CRM assessment field COMPLETED Nov29, but no assessment row for this ID found in the checked assessment table. Queue379625 COMPLETED Nov30; files 1 COMPLETED/1 SKIPPED; outcome NO_RAW_FACTS. Not proof of normalization success. Source-table difference requires canonical-lineage verification, not manual renaming.

Normalization evidence: estimate_row_normalization_runs has 35 COMPLETED (latest Nov26), 1 PARTIAL, 1 FAILED. structured_extraction_runs has 2838 COMPLETED (latest Nov4), 5 COMPLETE, 5 SUCCESS, 61 ERROR, 101 EMPTY. Historical status names differ. Outcomes include 1289 UNIVERSAL_ROWS_PERSISTED_NOT_NORMALIZED (latest Nov30), 88 PERSISTENCE_FAILED, 1734 FACTS_FOUND. These are different entities and cannot be summed as completed procurements.

## DeepSeek WIP-8.1 minimum connection

Inspected runtime from published commit 91d215cf522d214ba16a350cc7152abb8f1d789b in the local worktree. /opt/CRM_Streamlit/src/services/primary_qualification_v2/runtime.py is absent. A published commit is not an installed production handler.

Interface: qualify_canonical_procurement(row, cohort_row, ...) -> build_primary_input_from_wip713 -> qualify_primary_v2 -> Gonka client / SSE reader -> parse_validate_and_gate -> local JSON/SSE persistence. DeepSeek-V4-Flash-0731, contract v2, prompt hash and input fingerprint are preserved. Qualification does not require categories.

Minimum replacement point: primary inference inside existing crm_ai_assessment_runner:process_item after admission, before old category routing. A v2 branch must finish by preserving preliminary qualification and creating a compatible document task without requiring category_opportunities or assigning categories before documents. Do not start unchanged process_item expecting this behavior.

Required targeted checks before cutover:

1. Builder expects already calculated historical/current blocks and cohort_source_* fields; it does not execute comparison SQL. Connect a live provider using exact OKPD, target/duplicate exclusions and no future information. Runtime dates are current UTC; Dec9 applies only to historical replay.
2. Idempotency uses fingerprint-file existence; no cross-process lock is visible. Concurrent calls may duplicate generation. Cached errors also return unchanged: define an explicit controlled reprocessing policy, not automatic retry.
3. Keep preliminary_medal separate from proposed_level/category medals. Establish durable CRM identity linkage, full response and history. No production DDL or decision that migration is necessary was made here.
4. Use one existing queue-write path with v2-compatible admission. Existing producers are not contract-equivalent. Categories must not be a prerequisite.
5. Existing effective-band SQL can derive GOLD from directgoods/NMCK. Queue priority must not overwrite the original DeepSeek medal.

## Minimal recovery order under existing P0 gates

These are proposed subsequent authorized actions, not actions performed by this audit.

1. Establish worker stop reasons and effective S13 DB overlays through approved access. Compare only affected runtime files with dirty production. Do not start the AI runner.
2. Resolve repeated-generation provenance, physical keys and 17 stale leases individually. No blanket cleanup or retry of 732 failures.
3. Prepare the minimum v2 branch, live price-input provider and one queue producer without a category barrier. Preserve canonical procurement on provider error, technical status, Gate and original preliminary medal.
4. Offline verification using saved WIP-7.13 responses/SSE: persistence, error path, no duplicate call or extra CRM card. No replay or tests ran in this diagnostic stage.
5. Following separate authorization, restore one existing worker on a limited eligible existing task. Prove download -> parsing -> persisted rows -> normalization -> categories -> category medals -> CRM. Do not assign categories before documents or enable mass processing.
6. Establish the structural normalizer production entrypoint, invocation, completion semantics and CRM writer. If an automatic transition is absent, address only the verified break through a separately authorized change.
7. On the existing kiosk expose last successful document/normalization, live workers, stale leases, failures and repeated generations. Keep P0 acceptance blocked until actual end-to-end evidence and duplicate-work checks pass.

## Evidence and limits

Read-only tools: systemctl show/list-units/list-timers, bounded journalctl, ps, targeted find/grep/sed, Git show, Python dotenv/psycopg2. SQL used status/action aggregates, timestamps, lease checks, targeted IDs and schema metadata. Sessions readonly=True, statement_timeout=15s. No credentials or infrastructure addresses are published.

Not established: creator of each historical queue row; stop intent for every document worker; full effective unreadable overlay; a fresh complete normalizer/category/CRM trace; queue rate through repeated snapshots. These gaps are not replaced with assumptions of health.

No service/model starts, tests, replay, DB writes/DDL, cleanup/reset/requeue, S7/checkpoint/routing changes or production deployment were performed. Only this local report was created. Diagnostic work ended; operational recovery has not started.
