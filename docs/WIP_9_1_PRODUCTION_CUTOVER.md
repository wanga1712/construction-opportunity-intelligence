# WIP-9.1 ? production cutover assessment

Status: `[~] IMPLEMENTATION CONTINUES; PRODUCTION CANARY BLOCKED`; PUBLICATION_STATUS=PUBLISHED. No production service, timer, database record, source data, queue, or provider call was changed. WIP-8.4 experiment remains stopped.

## Actual installed path

S13 production units: `crm-procurement-sync.service` ran successfully at 12:00?12:01 MSK; its timer is active. `crm-ai-assessment-runner.service` and its timer are inactive. `crm-v3-daily-medal-reevaluation.timer` is active. The installed assessment wrapper executes legacy `--drain`. `/opt/CRM_Streamlit` has no installed `primary_qualification_v2` package/backend.

The sync module documents `S7 tender_monitor READ ONLY ? V3 projection/admission ? S13 crm_procurements WRITE`. It enumerates 44-FZ and 223-FZ tables, awarded partitions and 223-FZ commission, but `_sync_body` selects IDs from `tender_document_matches`, `processed_documents`, and current 223-FZ commission. This is not proof of a complete current procurement feed. Per-source upsert is keyed by `(source_table, source_id)` and the canonical table stores a mutable physical source identity. The loader selection requires ELIGIBLE + `BUSINESS_RESEARCH_ADMISSION_V2` + no manual override, but no check establishes that admission is recomputed whenever source facts change.

## Read-only CRM counts

Connection used the approved production `.env` and production venv; transaction reported read-only. Current counts:

- `crm_procurements`: 10,848 44-FZ open; 2,252 223-FZ open; 8,569 44-FZ awarded; 8,987 223-FZ awarded; 886 223-FZ commission.
- `crm_procurement_scope_authority`: 31,542 ELIGIBLE under BUSINESS_RESEARCH_ADMISSION_V2; no duplicate authority join rows. All admission evaluations occurred at 2026-12-15 12:01:36 MSK.
- 31,480 of 31,542 eligible rows have source_updated_at older than one day or NULL. 17,556 are in awarded partitions. The eligible count is not a fresh callable workset.
- No PRIMARY history records currently exist.
- Duplicate non-empty contract_number values: 0 in the inspected canonical snapshot.

## Input parity and changes

WIP-7.13 canonical card/model input includes publication and deadline provenance, procedure timing, customer INN, all available OKPD code/name/hierarchy, lifecycle, delivery/execution facts, historical/current exact-OKPD comparative sample statistics and source provenance. The installed CRM table currently has no official_description, customer INN, multi-OKPD fields, or publication date. The canonical PRIMARY loader now passes through factual `official_description`, `publication_at`, `customer_inn`, and OKPD arrays/hierarchy when those exact canonical fields exist. Missing optional fields remain null/empty per contract; no completeness requirement is imposed per procurement and no facts are invented. The current CRM schema does not expose those optional facts.

Canonical-only changes in this assessment: `projection.canonical_fingerprint` now excludes transient `source_table/source_id` while retaining CRM procurement id and commercial facts; `store.effective_primary_result()` reads the latest accepted `primary_qualification.v2` result by namespace without relying on `is_current`. CATEGORY line remains authoritative for its own current marker. Two regression cases were added. S13 focused unit run: 12 tests passed.

## S7 read-only schema verification (2026-12-15)

Using the existing WIP-8.4 effective document-runtime environment, a read-only transaction inspected S7 `information_schema`; no row data was changed or exposed. The 44-FZ/223-FZ `reestr_contract_*` source partitions expose contract number, start/end and delivery dates, title, initial/final price, customer ID, one OKPD ID, status ID and (where present) `updated_at`. These source partitions do not expose an official description, publication timestamp, or multi-OKPD list. The S7 `customer` lookup has full name and INN. A separate `tenders` table has description, published time, customer INN and one OKPD code/name, but no verified join tying its records to the canonical 44-FZ/223-FZ source identity was established. Therefore these fields cannot be safely joined into primary model input yet. The evidence narrows the blocker to a canonical identity-preserving source projection for missing fields and a multi-code/hierarchy source; it does not justify deriving or fabricating them.

## Gate decision

No production deployment or canary is safe yet. The installed sync path does not prove a complete fresh source workset; the required WIP-7.13 fields are absent from canonical CRM rows; and PRIMARY runner code/entrypoint is absent in production. Do not start the existing legacy `--drain` wrapper in PRIMARY mode. Continue only after a factual source enrichment/sync path and complete prepared-input example can be verified without changing S7 or loosening admission rules, then deploy matching code with backup and rollback, perform a bounded real new-record canary, and verify Gonka SSE, persisted result and no repeat call before enabling the existing schedule.

No new AI requests, document processing, estimate normalization, category scoring, S7 writes, production writes, service/timer changes, or queue activation were performed.


## WIP-9.1 continuation ? optional field preservation (2026-12-15)

Applied the user's clarification: optional source facts are sent whenever present; absence is represented as unknown/null and does not disqualify an otherwise admissible procurement. The v2 builder now preserves direct canonical description/publication/customer-INN fields and supplied OKPD arrays/hierarchy, falling back only to the existing WIP-7.13 description/hierarchy values. Added focused regression coverage for available and absent optional values. Targeted S13 checks: 21 passed, 7 subtests passed.

Production remains gated. The established production sync does not prove a complete fresh workset or timely admission recomputation; installed CRM has no PRIMARY backend/runtime and its inactive runner points to legacy V3 drain. No eligible fresh canary identity has been confirmed through an installed PRIMARY path. Therefore no production files, records, services, timers, or provider calls were changed, and automatic qualification was not started. Next required gate is production integration of the PRIMARY worker and proof of a newly synced, admitted, deduplicated record; then the authorized bounded canary and schedule enablement can proceed.
