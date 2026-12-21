# Database Contract — Construction Opportunity Intelligence

Checked 2026-12-21. This page is an index and status statement; it does not create schema semantics.

## Documented database authorities

`docs/PROJECT_OPERATING_RULES.md` identifies the canonical CRM database on S13 as local PostgreSQL database `crm`, runtime DB role `crm_app`, and document intelligence database `document_intelligence`, runtime role `doc_worker`. These are identities and endpoints stated by project authority, not newly tested connectivity. The same document states the approved DDL authority route for explicitly authorized DDL; this documentation WIP did not use it.

Existing SQL and acceptance artifacts in this directory are evidence for their specific scopes, including `DB_PROFILED_SEARCH_SCHEMA.sql`, `DB_PROFILED_SEARCH_PROFILES_20260723.sql`, `WIP_8_3_POSTGRESQL_ACCEPTANCE.md`, and migration/verification SQL. They are not a complete current schema registry.

## Coverage status

A complete live catalog snapshot has not been produced. Table names, columns/types/nullability/defaults, keys, constraints, indexes, triggers, partitions, related views/functions/sequences, approximate sizes, and module read/write mappings must be documented per table from a read-only catalog route and reconciled with canonical migrations. No application table content is included here. Do not infer the current production schema from historical acceptance records alone.

See machine-level `/home/sergey/DATABASE_REGISTRY.md` for the cross-project coverage status.
