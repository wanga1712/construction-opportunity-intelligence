# Data Flow — Construction Opportunity Intelligence

Checked 2027-01-02. Stage labels below are approved boundaries from `docs/PIPELINE_CONTRACT.md`, not verified end-to-end transfers.

| Stage | Source → destination | Transport / data | Owner and trigger | Status |
|---|---|---|---|---|
| 1 | S7 source/history → S13 analytical runtime | Exact API, table or transport not established here | S7 source authority; S13 analytical runtime | Ownership documented; handoff UNVERIFIED |
| 2 | Business input → admission decision | Schema and exact component not established | Business contract owner not mapped | UNVERIFIED |
| 3 | Admission → PRIMARY qualification | Runtime endpoint/config is documented in project operating rules; exact durable input/output handoff not mapped here | PRIMARY runtime | Partial configuration authority; handoff UNVERIFIED |
| 4 | Procurement → downloaded documents | Existing document download queue and durable file identity | Stage4 workers | Runs independently of Stage6 |
| 5 | Downloaded documents → saved parse results | `stage5_parse_jobs` → `stage5_parse_results` with text and structured rows | Stage5 worker | Continues independently; Stage6 reads persisted results |
| 6 | Saved Stage5 results → category matches/search completion | `post_parse_category_jobs`; MatchEngine + active CRM taxonomy; `document_matches` and `document_match_details` | Stage6 worker | Downstream queue; per-source-result idempotency; no-match is completed; deployment/quality gates tracked in CURRENT_WIP.md |
| 7 | Category evidence → normalized facts | No execution or owner established | Deferred | Not launched by WIP-9.6 |
| 8 | Accepted facts → CRM commercial read model | Exact writer and completion evidence not fully established | CRM projection | UNVERIFIED |

Commercial lifecycle, medal lineage and kiosk display remain distinct authorities per project rules. See `PIPELINE_CONTRACT.md`, `BUSINESS_RULES.md`, and `PROJECT_OPERATING_RULES.md`; do not derive unverified routes from this index.
