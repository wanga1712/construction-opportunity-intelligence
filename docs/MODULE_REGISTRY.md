# Module Registry — Construction Opportunity Intelligence

Checked 2027-01-02. This index uses the approved stage boundaries in `PIPELINE_CONTRACT.md` and the component boundaries in `ARCHITECTURE_RULES.md`. It does not assert source/runtime handoffs where those contracts mark them UNVERIFIED. `src/` is the canonical code root. Existing approved business contracts remain authoritative; this index does not replace them.

| Module boundary | Authority / detailed documentation | Code navigation | Current documentation state |
|---|---|---|---|
| S7 → S13 source/history transfer | `docs/PIPELINE_CONTRACT.md` stage 1; `docs/PROJECT_OPERATING_RULES.md` | Cross-project interface; exact owning source files not established | Handoff and payload UNVERIFIED |
| Business admission | `docs/BUSINESS_RULES.md`, pipeline stage 2 | `src/domain/`, `src/services/` (owner not established) | Canonical admission implementation mapping UNVERIFIED |
| PRIMARY qualification | `docs/PIPELINE_CONTRACT.md` stage 3; `docs/PROJECT_OPERATING_RULES.md` runtime authority | `src/services/primary_qualification_v2/` | Full entrypoints and evidence contract not indexed |
| S13 kiosk monitoring | deploy/s13/kiosk/s13_kiosk_wip92_metrics.py, s13_kiosk_monitoring.py, s13_kiosk_runtime.py, s13_kiosk_main.html | Read-only daily operations read-model and existing kiosk rendering | Daily counts use source operation timestamps with Europe/Moscow boundaries and refresh on every scheduled discovery poll; CRM IDs, queue jobs and AI results remain distinct; stage 4 is S13_V2_DOWNLOAD_ONLY/DOWNLOAD_ONLY with valid-lease work and V5 physical identity kept separate; missing evidence is UNKNOWN. Current WIP-9.4.5 snapshot and acceptance gate are in CURRENT_WIP.md |
| Document download | `docs/PIPELINE_CONTRACT.md` stage 4 | `tender_documents_research/document_processor/downloader.py`; `backends/state_repository.py`; `backends/queue_repository.py`; `daemon.py` | DOWNLOAD_ONLY claim fence; source-identity storage/extraction; download metrics; WIP-9.4.1 tests verified |
| Stage 4 source resolver and document selection | pipeline stage 4; `PROJECT_OPERATING_RULES.md` S7 source route | `tender_documents_research/document_processor/documentation_links_loader.py` (SourceLinksRepository); `document_routing.py` (DocumentRouter); `file_skip_list.py` | Existing DocumentRouter, file_skip_list and downloader now preserve per-document selection/skip reasons and retain estimate/quantity/specification/GSFX/archive candidates; WIP-9.6.1 runtime comparison and deployment acceptance tracked in CURRENT_WIP.md |
| Stage 4 download-only producer and claim | pipeline stage 4 | `src/services/s13_v2_queue_producer.py` (enqueue_accepted_primary_download); `tender_documents_research/document_processor/backends/queue_repository.py`; `task_pipeline.py` (prefetch_task) | Existing producer and queue contract accepted; five address-limited RUN_ONCE jobs completed |
| Stage 4 physical storage and validation | pipeline stage 4 | `tender_documents_research/document_processor/backends/physical_state_repository.py`; `downloader.py`; `archive_extractor.py`; `file_validator.py`; `backends/factory.py` | V5 identity retained; HTML/format validation runs before SUCCESS and saved-file reuse; multipart sets are validated together; existing archive extractor and retry/backoff remain authoritative; overlong extracted ZIP path components are shortened only for filesystem storage while original member names and V5 child identity remain stable |
| Document parsing | pipeline stage 5 | tender_documents_research/document_processor/stage5/{producer,queue_repository,parser_service,prefilter,format_parsers,worker}.py; existing parser_factory.py, pdf_processor.py, and parsers/ | Isolated Stage5 queue with lease/retry/history; only completed ready DOWNLOAD_ONLY + V5 artifacts admitted; writes Stage5 results only; Stage6 is a separate downstream worker; XLS/ODS/TSV adapters are Stage5-only; xlrd/odfpy are loaded from the isolated Stage5-only package directory via the Stage5 unit PYTHONPATH (shared venv and Stage4 unchanged); parser v3 requires real structured table evidence; whole-file low-cost prefilter probes text-bearing formats before name-only exclusion, retaining scans/errors/unsupported formats; producer filters by physical identity, parser version, and local-deletion state; kiosk Stage5 read model reads stage5_parse_jobs/results through existing read-only polling |
| Category search/assignment | `docs/PIPELINE_CONTRACT.md` stage 6; `docs/ANALYTIC_CONTOUR_V2_SUBCATEGORY_MODULE.md` | `tender_documents_research/document_processor/stage6/worker.py`; `match_engine.py`; `crm_taxonomy_loader.py`; `backends/s13_results.py` persistence schema | Stage6 V2 consumes saved Stage5 rows, reuses MatchEngine and CRM taxonomy, applies source-row evidence gates, writes per-source-result headers/details and confirmed no-match outcomes; idempotent backfill and automatic intake deployment plus 20-procurement quality gate tracked in CURRENT_WIP.md |
| Normalization | pipeline stage 7 | `src/services/`, `src/domain/` | Owner/completion contract UNVERIFIED |
| CRM commercial projection | pipeline stage 8; approved commercial docs indexed from `BUSINESS_RULES.md` | `src/services/commercial_routing_v3/` | Canonical projection completion contract UNVERIFIED |

Only one existing module-named document was confirmed in the docs root: `ANALYTIC_CONTOUR_V2_SUBCATEGORY_MODULE.md`. No individual module docs were created here because their required code-level details (entrypoints, tables, errors, retries and tests) have not been verified. This is a coverage index, not a completed module audit.


## Verified code-level module documents

- [Primary Qualification v2](modules/primary-qualification-v2.md) — PARTIAL; worker, assessment store, projection and focused test inspected.
- [Document Learning Observation](modules/document-learning-observation.md) — PARTIAL; observation contract, provenance policy, persistence/export helpers and baseline test inspected.

Both documents cite code and Git HEAD; neither establishes complete live DB mappings or service/runtime ownership.



## Accepted WIP-9.4.1 DOWNLOAD_ONLY runtime map — 2026-12-24

The canonical files below now match the deployed files used by the accepted 29/29 recovery. Runtime remains under /opt/tender_documents_research as user sergey.

| Runtime control | Existing responsible modules | Accepted setting or evidence |
|---|---|---|
| Physical source identity, safe storage, file status and completion | document_processor/downloader.py; backends/state_repository.py; backends/physical_state_repository.py | V5 identity; exact manifest fence; one physical key per source file; archive members have isolated paths |
| Source resolution and selection | document_processor/documentation_links_loader.py; document_routing.py; file_skip_list.py | Existing SourceLinksRepository and DocumentRouter; exact 21 acquisition + 8 retain plan |
| Queue admission, claim, lease, retry and telemetry | src/services/s13_v2_queue_producer.py; document_processor/backends/queue_repository.py; daemon.py | Existing producer and S13_V2_DOWNLOAD_ONLY; lease-fenced heartbeat/recovery; task retries capped at 3 by default (hard max 5), exponential backoff from 60s to 3600s; per-task system/CRM samples and claim-fenced persistence; systemic persistence/queue failures stop further claims |
| HTTP request boundary and TLS/session transport | document_processor/http_client.py; http_start_boundary.py | All EIS hops pass through shared request gate and transport boundary; the original source URL is sent unchanged; TLS/session handling retained |
| EIS rate protection and shared state | document_processor/eis_rate_limit_guard.py; eis_rate_limit_store.py | Existing DB-backed guard, Retry-After/cooldown and block cascade; no bypass |
| Global concurrency, request start and throttling | document_processor/concurrency_manager.py; http_client.py | Canary MAX_ACTIVE_DOWNLOADS=4, DOWNLOAD_START_PARALLEL=1, DOWNLOAD_STAGGER_INTERVAL_MS=5000; measured maximum overlapping transfer attempts=2 |
| Backpressure and parser boundary | daemon.py; task_pipeline.py | OCR_BACKPRESSURE_ENABLED=1, OCR_CPU_HIGH_WATERMARK=0.9, OCR_BACKPRESSURE_MIN_CONCURRENCY=2; parser and category search were not invoked |

Measured canary: 20 successful HTTP transfers, 463,001,296 new bytes, 372.939s summed network time, 0 retries or failed attempts; 1 saved RAR volume was reused. No peak disk, peak network throughput or CRM response-latency telemetry was recorded. The next 25 procurements were not started.


## WIP-9.4.3 DOWNLOAD_ONLY automatic recovery  2026-12-24

The existing DocumentProcessorDaemon is the recovery/telemetry owner; QueueRepository owns claim leases, attempt caps/backoff, task history, and persisted samples. No recovery daemon, queue, schema or alternate selector was added. Existing DocumentRouter selection and SOFT_SKIP remain unchanged. Published at d4cf8c5eb8360a538260590f1dfd73fc2149f31c and synchronized into the inactive service import tree. Runtime hashes and rollback copies are recorded in CURRENT_WIP.md.


## WIP-9.4.4 terminal queue-write fix — 2026-12-24

`document_processor/backends/queue_repository.py` owns DOWNLOAD_ONLY terminal persistence and rollback exception preservation. The queue-ID value is the first SQL argument to `mark_download_terminal`; retry/status/metrics values follow the CTE placeholder order. `document_processor/daemon.py` reports the original terminal write exception through Loguru exception context, including SQLSTATE, and halts claims on a systemic terminal-write failure. Regression coverage is in `tests/test_download_only_stage4.py`. The existing runtime files are hash-identical to canonical and the bounded five-job run completed 80/80 selected source documents; no parser or category search was invoked.

Stage5 implementation checkpoint (2027-01-01): stage5/queue_repository.py now persists per-document results under the lease, validates complete manifest coverage before completion, and performs guarded post-success cleanup; stage5/parser_service.py reports per-document progress and retains unresolved files; existing parsers/ adapters preserve table cells/provenance for the covered formats. Kiosk Stage5 read-model changes are in deploy/s13/kiosk/s13_kiosk_wip92_metrics.py, s13_kiosk_monitoring.py, and s13_kiosk_main.html. Targeted tests are recorded in docs/WIP_9_5_STAGE5_PARSE_QUEUE.md. Deployment verification (2027-01-02): the Stage5 worker/parser modules in the production runtime path match canonical source files by SHA-256; the active Stage5 process started after these files were installed. Kiosk startup/resume refresh and persistent daily opening balances are deployed through s13-dashboard3.service.
