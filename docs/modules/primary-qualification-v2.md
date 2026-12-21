# Primary Qualification v2

Status: PARTIAL; code inspected 2026-12-21 at repository HEAD `af95f1b7839117c84b4ac855fe7ad6684dffa6df`. This document describes implementation, not business authority.

## Navigation and execution
- Runtime/entry: [`src/services/primary_qualification_v2/worker.py`](../../src/services/primary_qualification_v2/worker.py), `run_primary_batch(connection, limit=100, procurement_id=None, requalification_cycle_id=None, recovery_procurement_ids=None)`; per-row flow is `process_candidate`.
- Input: [`input_loader.py`](../../src/services/primary_qualification_v2/input_loader.py) supplies candidate rows and qualification input; [`qualification_v2.py`](../../src/services/primary_qualification_v2/qualification_v2.py) validates/builds the v2 request; [`runtime.py`](../../src/services/primary_qualification_v2/runtime.py) and provider client own inference transport.
- Projection: [`projection.py`](../../src/services/primary_qualification_v2/projection.py) computes canonical fingerprint and projects the result.
- Persistence: [`store.py`](../../src/services/primary_qualification_v2/store.py), `AssessmentStore`.
- Focused test present: [`tests/test_primary_qualification_v2_sse_transport.py`](../../tests/test_primary_qualification_v2_sse_transport.py); related contract tests also include `test_s13_v2_queue_producer_v3_discovery.py` and `test_s13_db_canonicalization_readiness.py`.

## Flow and failure behavior
The batch fails closed if `GONKA_OPENAI_COMPATIBLE_ENDPOINT`, `GONKA_API_KEY`, or `PRIMARY_QUALIFICATION_RESULT_DIR` is absent, rejects `limit < 1`, then iterates candidates until the requested terminal count. A PostgreSQL advisory lock `(821, procurement_id)` prevents concurrent work. Existing pending/success rows or duplicate history are cached; retry is allowed only for a provider 404 with no usage and matching fingerprint. Before external inference the store records a `PENDING` assessment with input/source and prompt hash; unexpected provider exceptions become `RUNTIME_ERROR`, then a terminal projection is persisted. Preparation errors rollback and are counted. There is no automatic retry loop in this worker; a persisted pending row after crash needs reconciliation.

## Data and dependencies
The directly confirmed table is `procurement_ai_assessments` (read and append/update through `AssessmentStore`). Candidate source tables/columns are selected in `input_loader.py`; full exact table mapping is pending database catalog extraction. Uses Python, psycopg2 connection, provider/SSE client, environment variables above. No secrets recorded.

## WIP-9.4 cycle extension (development only)
process_candidate and run_primary_batch accept optional requalification_cycle_id. When supplied, AssessmentStore checks all PRIMARY v2 history for that procurement: an existing row tagged with the same cycle blocks another paid call even if the source fingerprint changed; any unresolved PENDING reservation also blocks a call. A new cycle can append a new assessment while prior assessments remain untouched. The cycle identifier is written into normalized_result; it is not a synthetic fingerprint. The caller must only supply an identifier from an explicitly authorized cycle manifest. Recovery selection is a separate exact ID allowlist supplied to `run_primary_batch` or `run_live`; it bypasses only the normal OPEN/deadline filter while retaining ELIGIBLE admission, approved admission policy, source-table allowlist and manual-override exclusion. An allowlist requires a cycle ID. This is only a bounded selector: the caller remains responsible for supplying an approved, commercially checked manifest; no manifest is wired into production scheduling.

Validation on 2026-12-21: py_compile passed and 16/16 focused unittest cases passed under staging Python (with psycopg2 available). No Gonka request was made. Development Git HEAD before these edits was af95f1b7839117c84b4ac855fe7ad6684dffa6df; working tree contains unrelated paused kiosk changes which must remain uncommitted.

## Limits and remaining evidence
Runtime service/command mapping, exact candidate source tables, all validator branches and provider retry semantics outside this worker remain to be verified. No defect was changed. Git evidence before WIP edits: `af95f1b7839117c84b4ac855fe7ad6684dffa6df`.


### WIP-9.4 recovery selector and awarded timing

The exact allowlist and cycle path is published at `0b631c1c2fcf6cacc5e24d517c24c5eec8325048`. The separate AWARDED object-project timing change is published at `0082fbdc20750fbe068ba59b0b9a3b78eacca103`: a known execution end on/after the as-of date remains CURRENT, expired end is NOT_CURRENT, and missing dates yield UNKNOWN. WOOD remains unchanged. Focused 16/16 worker tests, two direct awarded timing assertions, and py_compile passed. Full pytest could not be run because pytest is absent from accessible environments.
