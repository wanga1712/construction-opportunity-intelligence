# Data Flow — Construction Opportunity Intelligence

Checked 2026-12-21. Stage labels below are approved boundaries from `docs/PIPELINE_CONTRACT.md`, not verified end-to-end transfers.

| Stage | Source → destination | Transport / data | Owner and trigger | Status |
|---|---|---|---|---|
| 1 | S7 source/history → S13 analytical runtime | Exact API, table or transport not established here | S7 source authority; S13 analytical runtime | Ownership documented; handoff UNVERIFIED |
| 2 | Business input → admission decision | Schema and exact component not established | Business contract owner not mapped | UNVERIFIED |
| 3 | Admission → PRIMARY qualification | Runtime endpoint/config is documented in project operating rules; exact durable input/output handoff not mapped here | PRIMARY runtime | Partial configuration authority; handoff UNVERIFIED |
| 4–5 | Procurement → downloaded documents → parsed evidence | Document worker/queue and exact tables not enumerated here | Document runtime | UNVERIFIED |
| 6–7 | Evidence → category assignment → normalization | Exact table/API edges not mapped | Service ownership unresolved per pipeline contract | UNVERIFIED |
| 8 | Accepted facts → CRM commercial read model | Exact writer and completion evidence not fully established | CRM projection | UNVERIFIED |

Commercial lifecycle, medal lineage and kiosk display remain distinct authorities per project rules. See `PIPELINE_CONTRACT.md`, `BUSINESS_RULES.md`, and `PROJECT_OPERATING_RULES.md`; do not derive unverified routes from this index.
