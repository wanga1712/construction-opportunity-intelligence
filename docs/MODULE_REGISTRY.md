# Module Registry — Construction Opportunity Intelligence

Checked 2026-12-21. This index uses the approved stage boundaries in `PIPELINE_CONTRACT.md` and the component boundaries in `ARCHITECTURE_RULES.md`. It does not assert source/runtime handoffs where those contracts mark them UNVERIFIED. `src/` is the canonical code root. Existing approved business contracts remain authoritative; this index does not replace them.

| Module boundary | Authority / detailed documentation | Code navigation | Current documentation state |
|---|---|---|---|
| S7 → S13 source/history transfer | `docs/PIPELINE_CONTRACT.md` stage 1; `docs/PROJECT_OPERATING_RULES.md` | Cross-project interface; exact owning source files not established | Handoff and payload UNVERIFIED |
| Business admission | `docs/BUSINESS_RULES.md`, pipeline stage 2 | `src/domain/`, `src/services/` (owner not established) | Canonical admission implementation mapping UNVERIFIED |
| PRIMARY qualification | `docs/PIPELINE_CONTRACT.md` stage 3; `docs/PROJECT_OPERATING_RULES.md` runtime authority | `src/services/primary_qualification_v2/` | Full entrypoints and evidence contract not indexed |
| S13 kiosk monitoring | deploy/s13/kiosk/s13_kiosk_wip92_metrics.py, s13_kiosk_monitoring.py, s13_kiosk_runtime.py, s13_kiosk_main.html | Read-only analytics snapshot; stage queue polling and kiosk rendering | Moscow-local cohort date, daily download counts, generation-aware stage status; production deployment remains separate |
| Document download | `docs/PIPELINE_CONTRACT.md` stage 4 | `tender_documents_research/document_processor/downloader.py`; `backends/state_repository.py`; `backends/queue_repository.py`; `daemon.py` | DOWNLOAD_ONLY claim fence; source-identity storage/extraction; download metrics; WIP-9.4.1 tests verified |
| Document parsing | pipeline stage 5; existing document/analytic contracts in `docs/` | `tender_documents_research/`, `src/services/document_learning/` | Exact owner and outputs UNVERIFIED |
| Category search/assignment | `docs/BUSINESS_RULES.md`, `docs/ANALYTIC_CONTOUR_V2_SUBCATEGORY_MODULE.md`, pipeline stage 6 | `src/services/` and `src/domain/`; exact files require targeted verification | Transition and writer mapping UNVERIFIED |
| Normalization | pipeline stage 7 | `src/services/`, `src/domain/` | Owner/completion contract UNVERIFIED |
| CRM commercial projection | pipeline stage 8; approved commercial docs indexed from `BUSINESS_RULES.md` | `src/services/commercial_routing_v3/` | Canonical projection completion contract UNVERIFIED |

Only one existing module-named document was confirmed in the docs root: `ANALYTIC_CONTOUR_V2_SUBCATEGORY_MODULE.md`. No individual module docs were created here because their required code-level details (entrypoints, tables, errors, retries and tests) have not been verified. This is a coverage index, not a completed module audit.


## Verified code-level module documents

- [Primary Qualification v2](modules/primary-qualification-v2.md) — PARTIAL; worker, assessment store, projection and focused test inspected.
- [Document Learning Observation](modules/document-learning-observation.md) — PARTIAL; observation contract, provenance policy, persistence/export helpers and baseline test inspected.

Both documents cite code and Git HEAD; neither establishes complete live DB mappings or service/runtime ownership.
