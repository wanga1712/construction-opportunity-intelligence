# Document Learning Observation

Status: PARTIAL; implementation inspected 2026-12-21 at repository HEAD `27b213b`.

## Navigation
- Contract and factual labels: [`src/services/document_learning/contract.py`](../../src/services/document_learning/contract.py), `DocumentObservation`, `outcome_from_extraction`, normalization helpers.
- Provenance/eligibility: [`policy.py`](../../src/services/document_learning/policy.py), `assign_provenance`, `training_eligibility`.
- Persistence: [`store.py`](../../src/services/document_learning/store.py), `insert_observation`.
- Export: [`export.py`](../../src/services/document_learning/export.py), `export_records`, `export_jsonl`.
- Focused existing test: [`tests/test_document_learning_baseline.py`](../../tests/test_document_learning_baseline.py).

## Behavior
Observation records hold procurement and document identity, source/acquisition provenance, download/parse outcome, evidence signals and extractor/matcher/taxonomy/model versions. Construction rejects provenance and usefulness labels outside fixed enums and derives calibration truth from provenance. Outcome labels distinguish useful evidence, parsed with none, download/parse failures, unsupported/empty/duplicate and unobserved. Selector score is deliberately ignored by factual outcome classification. Policy and export helpers provide provenance eligibility and JSON/JSONL output.

## Data boundary
`insert_observation` writes through the supplied CRM DB adapter. The source writes `public.crm_v3_document_observations` via `_INSERT_SQL` in `store.py` with `ON CONFLICT (observation_key) DO UPDATE`; live schema constraints and writer/reader call-site mapping are pending catalog verification. This document does not infer a table name without the SQL text. Runtime producer/consumer call sites and retry behavior remain unverified. No user rows or credentials were read.

## Limits
No claim is made that this package is the complete document acquisition/parser runtime; the external document daemon lives in the separately registered runtime. Git evidence: `27b213b`.
