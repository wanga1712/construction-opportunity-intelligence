# Primary Qualification v2

Status: PARTIAL; code inspected 2026-12-21 at repository HEAD `27b213b`. This document describes implementation, not business authority.

## Navigation and execution
- Runtime/entry: [`src/services/primary_qualification_v2/worker.py`](../../src/services/primary_qualification_v2/worker.py), `run_primary_batch(connection, limit=100, procurement_id=None)`; per-row flow is `process_candidate`.
- Input: [`input_loader.py`](../../src/services/primary_qualification_v2/input_loader.py) supplies candidate rows and qualification input; [`qualification_v2.py`](../../src/services/primary_qualification_v2/qualification_v2.py) validates/builds the v2 request; [`runtime.py`](../../src/services/primary_qualification_v2/runtime.py) and provider client own inference transport.
- Projection: [`projection.py`](../../src/services/primary_qualification_v2/projection.py) computes canonical fingerprint and projects the result.
- Persistence: [`store.py`](../../src/services/primary_qualification_v2/store.py), `AssessmentStore`.
- Focused test present: [`tests/test_primary_qualification_v2_sse_transport.py`](../../tests/test_primary_qualification_v2_sse_transport.py); related contract tests also include `test_s13_v2_queue_producer_v3_discovery.py` and `test_s13_db_canonicalization_readiness.py`.

## Flow and failure behavior
The batch fails closed if `GONKA_OPENAI_COMPATIBLE_ENDPOINT`, `GONKA_API_KEY`, or `PRIMARY_QUALIFICATION_RESULT_DIR` is absent, rejects `limit < 1`, then iterates candidates until the requested terminal count. A PostgreSQL advisory lock `(821, procurement_id)` prevents concurrent work. Existing pending/success rows or duplicate history are cached; retry is allowed only for a provider 404 with no usage and matching fingerprint. Before external inference the store records a `PENDING` assessment with input/source and prompt hash; unexpected provider exceptions become `RUNTIME_ERROR`, then a terminal projection is persisted. Preparation errors rollback and are counted. There is no automatic retry loop in this worker; a persisted pending row after crash needs reconciliation.

## Data and dependencies
The directly confirmed table is `procurement_ai_assessments` (read and append/update through `AssessmentStore`). Candidate source tables/columns are selected in `input_loader.py`; full exact table mapping is pending database catalog extraction. Uses Python, psycopg2 connection, provider/SSE client, environment variables above. No secrets recorded.

## Limits and remaining evidence
Runtime service/command mapping, exact candidate source tables, all validator branches and provider retry semantics outside this worker remain to be verified. No defect was changed. Git evidence: `27b213b`.
