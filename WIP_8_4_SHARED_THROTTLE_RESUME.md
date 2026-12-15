# WIP-8.4 - shared throttle fix and resume

Status 2026-12-15: **BLOCKED / INCOMPLETE**. Base `1e837f71fed23a3ca27055efb0bf649d5242dc7c`. All development and operations ran on S13, canonical checkout `/opt/construction-opportunity-intelligence`, branch `wip-8.4-live-cohort-pipeline`.

## Installed patch and rollback

With operator approval, only two SQL NOW() calls changed to clock_timestamp() in `/opt/tender_documents_research/document_processor/concurrency_manager.py`. The module was not replaced from Git. Exact [diff](docs/diagnostics/wip8_4/installed_throttle.patch).

Before SHA-256: `e0c9a56aee219509843ac0e8720d43384ec51de4bddd06a66e91c6ef4af78534`.

After SHA-256: `ab6083040b8dcbb6a86a86d2d99890e5d154fa724f9ed570554cdcf9b4bf5f46`.

Backup, manifest and original service states: `/data/tender-documents/wip84-20261215/throttle-backup`. Nine previously active consumers and the probe timer were stopped. No old daemon processes or occupied download advisory slots remained before atomic patch application. Only those previously active units were restored. The inactive probe service was not explicitly started. See [deployment evidence](docs/diagnostics/wip8_4/throttle_deployment.json).

Rollback is available and has NOT been executed. First stop the saved consumers and timer, verify no daemon processes or occupied slots, then run:

```sh
sudo -n /opt/tender_documents_research/.venv/bin/python /opt/construction-opportunity-intelligence/scripts/wip84/throttle_deployment.py rollback --operator-approved --consumers-drained
```

Verify the original SHA, then restore only previously active units from services-before.json. The script checks SHA, preserves ownership/mode and performs atomic replacement; it does not manage services.

## PostgreSQL checks and blocking defect

Targeted tests used real isolated PostgreSQL and the native coordinator without EIS requests: six concurrent executors, advisory-lock wait, throttle-row wait, four occupied slots, release after exceptions. PostgreSQL timestamp gaps exceeded 5 seconds. Unavailable limiter prevented direct/proxy mock transport calls.

Extended native HttpFileClient direct/proxy/repeated-direct testing FAILED: mock HTTP starts included a **4.989710-second** gap. [Final test result](docs/diagnostics/wip8_4/throttle_tests.json) is FAIL; [failure log](docs/diagnostics/wip8_4/throttle_transport_failure.log) is retained. An earlier fake-guard fixture error was corrected before this rerun; the final failure concerns HTTP spacing.

A deterministic reproduction with synthetic latency after throttle admission produced a **0.067222-second** mock HTTP gap, with zero network calls: [boundary evidence](docs/diagnostics/wip8_4/http_start_boundary.json). Synthetic latency exists only in this test fixture and changes no runtime limit.

The throttle commit precedes telemetry and local waits before HTTP. clock_timestamp() fixes the stale transaction timestamp but does not reserve the eventual HTTP start. Post-admission latency can compress consecutive HTTP intervals. No further installed code changes were made: the authorized two SQL substitutions cannot establish the required guarantee for all paths.

## Limited real canary

Native claim 442 / procurement 488540, GOLD, native prefetch of two documents. Two real GET requests returned HTTP 200: 15,789 and 546,509 bytes, **562,298 bytes total**. The archive yielded two extracted files. Actual Session.request start interval: **5.002117282 seconds**. The task was returned to PENDING through the native repository. See [canary evidence](docs/diagnostics/wip8_4/canary.json).

This confirms the exercised direct path only. Live proxy/fallback/retry coverage remains unproven. Overall safety acceptance FAILED because the subsequent regression exposed unsafe spacing. The observer was then moved to HTTPAdapter.send, covering redirects and failing closed before an unsafe request; this revised observer has not been exercised live. It adds no limiter, slots or delay. No further live canary was run after the regression failure.

## Cohort, historical lifecycle and preservation

The existing isolated database `crm_wip84_documents_20261215` retains all **484** original identities. Medals: GOLD 10, SILVER 156, BRONZE 41, WOOD 277. Clusters: OBJECT_PROJECT 229, DIRECT_SUPPLY 175, DESIGN 31, OTHER 49. Original Quality Gates: PASS 384, REVIEW 98, INVALID 2; INVALID was not automatically accepted. No new cohort or acceptance records were added.

The historical adapter returns UNKNOWN where award_status/source_status evidence is missing. Only source_lifecycle was repaired for all 484 isolated queue records; other execution fields were identical during that repair. The production classifier was not modified. Six targeted adapter cases passed: [evidence](docs/diagnostics/wip8_4/historical_priority_tests.json).

Expired unfinished task 312 was recovered with its original claim token through native repository mark_pending, without global reset/requeue. The worker was NOT launched afterwards. Final queue: PRE_RESEARCH_WAITING 410, PENDING 2, SKIPPED_NOT_TARGET 49, NO_LINKS 23, total 484.

The original **7 downloaded files** retain their SHA-256 hashes. All **275 raw structured rows** match the private complete snapshot. Completed stages were not processed again. Evidence: [resume](docs/diagnostics/wip8_4/resume.json), [file hashes](docs/diagnostics/wip8_4/preserved_files.json), [final preservation](docs/diagnostics/wip8_4/final_preservation.json).

## Limits and remaining work

Unchanged: MAX_ACTIVE_DOWNLOADS=4, DOWNLOAD_STAGGER_INTERVAL_MS=5000, DOWNLOAD_PARALLEL=2, DOWNLOAD_START_PARALLEL=1, delay=2 seconds, retries=3, background slice=5 CPU. Timeouts, proxy/stunnel, parser configurations and resource settings were not changed. Shared limiter state/history was not reset. Production deployment was restricted to the approved two SQL substitutions and coordinated consumer restart. Other production writes used only authorized native coordination/telemetry. Experiment jobs/documents/results stayed isolated. No S7, schema, production lifecycle classifier, medal or category changes; no DeepSeek, normalizer, category scoring or acceptance replay.

The original network-blocker remains; http-start-boundary-blocker.json additionally records the failure. Experiment worker remains inactive. Full 484 processing and final performance measurements are NOT complete. Full weighted claim ordering and DIRECT_SUPPLY advantage remain unconfirmed. Continuing requires a separately approved correction at the actual HTTP-start boundary and validation of every path. The current two-SQL authorization is insufficient for that change. Original partial-run measurements remain in [the initial report](WIP_8_4_LIVE_COHORT_PIPELINE.md).
