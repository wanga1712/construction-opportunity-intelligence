# Construction Opportunity Intelligence — Agent Rules

## Active development branch / Актуальная ветка

The canonical working branch is `wip-8.4-live-cohort-pipeline`. `main` is a historical snapshot with a navigation notice, not the current implementation or operating authority. Before auditing or preparing a WIP, resolve the current remote HEAD of the working branch and explicitly read files with that ref or the verified SHA. Do not rely on default-branch search results for current project facts. Development checkout and publication follow the S13 operating rules; production deployment remains separately authorized. Never merge or switch branches on the server merely to satisfy this navigation rule. If the user changes the working branch, update the navigation notice on `main` and this authority together.

## Scope and authority
- Work only on the task the user authorized. Do not resume stopped work without explicit authorization.
- Before implementation, read `docs/CURRENT_WIP.md` and task-required documents. Do not start another WIP without user authorization.
- Read `docs/PROJECT_OPERATING_RULES.md` before infrastructure operations and use only its approved access routes.
- If authorities conflict, preserve evidence and resolve the conflict before dependent changes; do not guess.

## Canonical sources
- `docs/PROJECT_OPERATING_RULES.md`: infrastructure, identities, access and source-control authority.
- `docs/ARCHITECTURE_RULES.md`: technical boundaries and component ownership.
- Existing approved business contracts: business semantics. `docs/BUSINESS_RULES.md` is an index, not a replacement authority.
- `docs/PIPELINE_CONTRACT.md`: stage contracts and ownership, where established.
- `docs/PROJECT_STATE.md`: dated verified implementation facts and gaps.
- `docs/CURRENT_WIP.md`: active task and acceptance authority.
- `docs/REFACTORING_PLAN.md`: historical implementation record and backlog navigation; historical CURRENT headings do not authorize work.
- Archived records are evidence, not automatically active instructions.

## Development and implementation
- Use the development checkout defined in the current operating rules. Windows is a connection client; production and staging are separate runtimes.
- Do not edit production source unless explicitly authorized by the active WIP. Preserve unrelated and stopped changes.
- Inspect existing code and contracts before architecture changes. Reuse canonical services and read models; do not add parallel business logic or invent schema, states or transitions.
- Distinguish approved requirements from verified implementation. Record gaps rather than asserting unverified behavior.
- Follow component boundaries in `docs/ARCHITECTURE_RULES.md`. Prefer cohesive modules; size guidance is advisory unless a task-specific constraint says otherwise.

## Production and data safety
- Production changes require explicit authorization in the active WIP and approved access route. Access availability alone is not authorization.
- Do not change business data, queues, workers, lifecycle, medals, processing results or commercial rules unless explicitly in scope.
- Preserve data and prepare rollback for authorized production changes.

## Execution, validation and publication
- Complete independent authorized work when one operation is blocked; record exact blockers and do not repeat unchanged diagnostics.
- Run validations required by the active WIP. Do not substitute documentation for requested implementation.
- Commit only explicitly scoped files, inspect staged diff, and publish only through the approved repository route. Verify full local and remote SHA. Deployment and production acceptance are separate gates.
- Maintain `docs/CURRENT_WIP.md` with factual progress and unmet gates. Report implementation, validation, publication and deployment separately.
- Obey STOP immediately. Finish at the agreed acceptance point and do not initiate another WIP.

## Documentation-first navigation
- `docs/DATABASE_CONTRACT.md` and the machine `DATABASE_REGISTRY.md` are the primary navigation sources for DB structure; `docs/MODULE_REGISTRY.md` for source modules; machine `SERVICE_REGISTRY.md` for services; `docs/DATA_FLOW.md` for component interactions.
- A WIP investigates only directly affected modules and tables. Do not repeat full audits without a specific documented reason.
- Use targeted queries for current quantitative values. Update affected documentation in the same WIP when source, database structure, services or architecture change.
- Use registries as indexes; do not load all infrastructure documentation into context at once.

