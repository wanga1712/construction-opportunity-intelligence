# WIP-8.2 implementation — 2026-12-14

Status: primary-only integration implemented in branch `wip/wip-8.2-primary-clusters`, based on `91d215cf522d214ba16a350cc7152abb8f1d789b`. Primary clustering and medal persistence implementation is complete. User acceptance explicitly excludes numeric priority and medal recalculation from primary qualification. Production is unchanged and the runner was not started.

## Runtime and changed functions

- `crm_ai_assessment_runner.run_live`: `PRIMARY_QUALIFICATION_BACKEND=deepseek_v2` dispatches directly to the primary worker before legacy Qwen and category processing. Default remains `legacy`. `main` rejects legacy `--drain` in the new mode; forced reassessment and document/category dispatch options are rejected.
- `primary_qualification_v2.input_loader.candidates/build_input`: select canonical CRM rows admitted by persisted `BUSINESS_RESEARCH_ADMISSION_V2`; use the WIP-8.1 input builder with current UTC assessment date and exact-OKPD positive-price temporal comparisons, self/duplicate/future-observation exclusion. No category opportunities or document outputs are required.
- `worker.run_primary_batch/process_candidate`: bounded automatic processing, per-procurement locking, persistence before inference and per-record error isolation. Calls the existing `qualify_primary_v2` unchanged.
- `projection.canonical_fingerprint/project_result`: source-fact fingerprint, separate procurement cluster, raw and final medals, explanation, Gate, versions and complete original runtime result. Synchronization timestamps do not invalidate the fingerprint.
- `store.AssessmentStore`: durable reservation and completion in the existing journal. No new table or migration.

The tested model, prompt, SSE client, parser, validator, Quality Gate and WIP-8.1 runtime were not modified or retested. Commercial V3 implementation is unchanged and is bypassed in the primary-only mode. The existing large runner receives only a 12-line dispatch/argument guard; restructuring it would exceed this WIP.

## Storage and idempotency

Use `procurement_ai_assessments.normalized_result`, with `scope=primary_qualification.v2`. Each new source fingerprint reserves a new assessment version, always `is_current=false`, preserving legacy current/category decisions. Raw response/result, exact input, source identity, CRM ID, model/prompt hash, date, usage, technical status, cluster and original/final medals are retained. Technical statuses remain inside JSON; existing SQL status constraints are respected.

An existing reservation/result for the same source fingerprint prevents another paid call, including after an error or interrupted PENDING reservation. PENDING requires explicit reconciliation. Changed source facts allow a new history entry. Session advisory locks prevent concurrent primary workers from qualifying the same procurement. There is no automatic retry/fallback. No old history, procurement title or category medal is overwritten.

Primary history must be read by namespace, not legacy `is_current`; for example:

```sql
SELECT * FROM procurement_ai_assessments
WHERE procurement_id = :procurement_id
  AND normalized_result->>'scope' = 'primary_qualification.v2'
ORDER BY assessment_version DESC;
```

## Verification

Ten focused worker/storage/dispatch tests passed on Windows and S13. S13 replay used saved WIP-7.13 qualifications with network calls prohibited, in isolated SQLite persistence implementing the storage interface. This is not a PostgreSQL write acceptance test.

| Check | Result |
|---|---:|
| Saved qualifications persisted | 484/484 |
| Repeat pass cached, no model/input rebuild | 484/484 |
| Cluster differences / medal differences | 0 / 0 |
| GOLD / SILVER / BRONZE / WOOD | 10 / 156 / 41 / 277 |
| OBJECT_PROJECT / DIRECT_SUPPLY / DESIGN / OTHER | 229 / 175 / 31 / 49 |
| Original Gate PASS / REVIEW / INVALID | 384 / 98 / 2 |
| Accepted PASS/REVIEW / retained Gate INVALID | 482 / 2 |
| New API requests / CRM writes | 0 / 0 |

All 484 v2-valid qualifications, including WOOD, are retained. WIP-7.13 analyst handling classified the two Gate INVALID as false positives (final 386 PASS / 98 REVIEW); this implementation preserves original Gate evidence without silently overriding it. These two records are stored but not marked accepted by the automatic rule.

Replay input SHA-256: `2f3baf91c7121d3169f1a4f3cc27b94438f9f9d04ec495cbdc5b35fef5ebcb14`. Saved qualification date remains 2026-12-09. Current input assembly against read-only CRM on S13 passed with assessment and both comparison dates 2026-12-14.

Private replay inputs and per-procurement outputs remain on S13 under `/opt/CRM_Streamlit_wip34_s2/primary_qualification_staging/diagnostics/wip8_2/`; isolated code is in `code/`, replay results in `replay_s13_1/`. They are not committed. `scripts/replay_wip82_primary.py INPUT_JSON NEW_OUTPUT_DIR` reproduces the worker replay without a provider call.

## Accepted medal policy and separate production cutover

The deployed `commercial_routing_v3/candidate_scoring.py` contains a DIRECT_SUPPLY bonus of **+4.0**, reason `direct_supply_shorter_commercial_cycle`. It applies to category opportunity scoring. The approved v2 response contains a medal enum, without a numeric base score. No approved procurement-level score/medal conversion was established from the checked sources. Applying this category bonus to procurement medals would invent a new rule.

Consequently `commercial_priority=null`, `adjustments=[]`, `priority_status=NOT_APPLICABLE_PRIMARY_QUALIFICATION`; original and final medals stay identical. User decision on 2026-12-14 confirms this is the intended completed behavior: original_medal equals the DeepSeek preliminary_medal, final_preliminary_medal equals original_medal, and no numeric priority is calculated. Direct-supply advantage belongs to separate commercial ranking and never changes the primary medal. The V3 +4 bonus is not applied. The missing conversion rule is not a WIP-8.2 blocker.

Primary implementation is accepted as complete; production cutover remains a separate stage. Before production acceptance: resolve the two analyst Gate exceptions explicitly; verify PostgreSQL persistence in an authorized isolated database; review consumers of the namespaced assessment history; deploy matching modules with configured endpoint/key/durable result directory; select `PRIMARY_QUALIFICATION_BACKEND=deepseek_v2` and a bounded `--limit` invocation in a separately authorized cutover. The existing production wrapper must not be started unchanged with legacy drain/category options. Rollback selects `legacy` without deleting primary history.

No production deployment, DB writes, schema changes, checkpoint modifications, service activation, document queue changes, S7 changes or paid canary were performed in WIP-8.2.

Decision record: original replay artifacts and assessment history are preserved unchanged. The replay script now emits the accepted non-applicable priority status for future runs; no replay, model request, queue, normalizer, category or S7 change is needed for this decision.
