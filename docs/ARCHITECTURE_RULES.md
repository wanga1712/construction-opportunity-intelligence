# Architecture rules — construction-opportunity-intelligence

## Authority and change scope

This file records technical boundaries. Approved business meaning belongs to the existing contracts indexed by `BUSINESS_RULES.md`; pipeline handoffs belong to `PIPELINE_CONTRACT.md`. Existing code is evidence of implementation, not proof that a business requirement is satisfied. Do not introduce a second owner when ownership is unclear: record the ambiguity and verify it in the relevant WIP.

## Environments

- Development source edits: `/opt/construction-opportunity-intelligence` on S13.
- Production CRM runtime: `/opt/CRM_Streamlit` on S13.
- Staging checkouts are isolated validation targets, not development authorities.
- Windows is a connection client. Production synchronization/restart is not a routine development step; deployment requires explicit scope and gates in the active WIP.

## Layer boundaries

- UI modules render and collect user input; avoid direct persistence/driver work where a service boundary exists.
- Services own integrations, persistence and domain operations within their declared component boundary.
- Shared contracts and state transitions must have an identified owner; do not infer lifecycle or commercial availability in presentation/monitoring code.
- Preserve provenance and historical evidence for document facts and medal lineage.

## Verified legacy ownership notes

The following mappings are inherited from the earlier CRM Streamlit architecture note and require re-verification before changes in the monorepo: `object_lifecycle.py` (awarded/sales-window/date helpers), `tender_registry_query.py` (registry queries), `src/ui/session_deps.py` (session DB helpers), `geo_coords.py`, `ai_client.py`, `waterproofing_scoring.py`, and `map_hydro_classify.py` / `map_export`. They are not asserted as owners of the wider V3 commercial and document pipeline.

## Module size

Prefer cohesive modules. Line counts are review signals, not hard architectural limits. Decompose only when ownership and behavior can remain clear and the active WIP includes the work.

## Production safety

No universal "sync after each wave" or automatic restart rule applies. A deployment WIP must identify target, artifact/revision, backup or rollback, service scope, validation and acceptance. Keep production, database, queues, workers and scheduled monitoring unchanged outside that authorization.