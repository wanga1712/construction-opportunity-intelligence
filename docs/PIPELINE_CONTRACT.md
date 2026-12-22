# Analytical pipeline contract — evidence-indexed draft

This evidence-indexed contract describes the analytical stages and their boundaries without inventing transitions. Category search is not a mandatory prerequisite for document download or other stages. Historical category data and results remain preserved; this WIP does not restore post_parse_category_jobs. For each remaining stage, owner, input/output, queue, completion evidence, failure handling and transition predicate must be established from code/runtime before operational use.

| # | Stage | Current contract boundary | Evidence/status |
|---:|---|---|---|
| 1 | S7 → S13 | Source/history transfer; S7 is source authority, S13 analytical runtime | Ownership stated in operating rules; detailed handoff UNVERIFIED |
| 2 | Business admission | Determine eligible procurement/business scope | Rules require canonical admission contract; exact owner/status UNVERIFIED |
| 3 | Gonka PRIMARY | Primary qualification assessment | Runtime configuration documented; handoff and completion evidence UNVERIFIED |
| 4 | Document download | Acquire procurement documents after accepted PRIMARY and applicable recovery/admission checks; category search is not a prerequisite | Existing downloader and document workers; exact queue contract UNVERIFIED |
| 5 | Parsing | Extract document facts and preserve evidence | Existing document runtime; status contract UNVERIFIED |
| 6 | Category search and assignment | Optional downstream enrichment; not required to authorize download | Historical category data is preserved; no post_parse_category_jobs recovery is part of the target architecture |
| 7 | Normalization | Normalize extracted/assigned facts | Existing pipeline stage; owner and completion contract UNVERIFIED |
| 8 | CRM commercial projection | Project accepted facts into CRM commercial read model | Existing projection mechanisms; canonical completion evidence UNVERIFIED |

The technical pipeline is distinct from commercial lifecycle, medal lineage and user-facing availability. Kiosk display/monitoring is observational and must not become an independent business-state authority. Known WIP-9.3.2 monitoring and accounting gaps remain in CURRENT_WIP.md and PROJECT_STATE.md. No workers, queues, databases, schedules or transitions are changed by this document.


## WIP-9.4.1 scope ruling — 2026-12-22

Document download is independently eligible after accepted PRIMARY subject to the applicable commercial/admission checks and the exact recovery allowlist. Category search is not a prerequisite. Existing category facts and historical results remain stored; no category job producer/queue is to be restored in this WIP. DOWNLOAD_ONLY ends after the existing downloader has persisted its outcome and does not invoke parsing, category search, normalization or CRM projection.
