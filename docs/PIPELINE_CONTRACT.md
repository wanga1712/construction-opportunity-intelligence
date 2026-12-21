# Analytical pipeline contract — evidence-indexed draft

The project describes an eight-stage analytical pipeline. This document fixes stage names and separation only; it does not invent transitions or assert unverified implementation details. For each stage, service owner, input/output schema, queue, completion evidence, failure handling and transition predicate must be filled from code and runtime evidence before operational use.

| # | Stage | Current contract boundary | Evidence/status |
|---:|---|---|---|
| 1 | S7 → S13 | Source/history transfer; S7 is source authority, S13 analytical runtime | Ownership stated in operating rules; detailed handoff UNVERIFIED |
| 2 | Business admission | Determine eligible procurement/business scope | Rules require canonical admission contract; exact owner/status UNVERIFIED |
| 3 | Gonka PRIMARY | Primary qualification assessment | Runtime configuration documented; handoff and completion evidence UNVERIFIED |
| 4 | Document download | Acquire procurement documents | Existing document workers; exact queue contract UNVERIFIED |
| 5 | Parsing | Extract document facts and preserve evidence | Existing document runtime; status contract UNVERIFIED |
| 6 | Category search and assignment | Match evidence to categories and assign facts | Existing category rules; transition contract UNVERIFIED |
| 7 | Normalization | Normalize extracted/assigned facts | Existing pipeline stage; owner and completion contract UNVERIFIED |
| 8 | CRM commercial projection | Project accepted facts into CRM commercial read model | Existing projection mechanisms; canonical completion evidence UNVERIFIED |

The technical pipeline is distinct from commercial lifecycle, medal lineage and user-facing availability. Kiosk display/monitoring is observational and must not become an independent business-state authority. Known WIP-9.3.2 monitoring and accounting gaps remain in CURRENT_WIP.md and PROJECT_STATE.md. No workers, queues, databases, schedules or transitions are changed by this document.
