# Construction Opportunity Intelligence — Agent Rules

## Active development branch / Актуальная ветка

The canonical working branch is `wip-8.4-live-cohort-pipeline`. `main` is a historical snapshot with a navigation notice, not the current implementation or operating authority. Before auditing or preparing a WIP, resolve the current remote HEAD of the working branch and explicitly read files with that ref or the verified SHA. Do not rely on default-branch search results for current project facts. Development checkout and publication follow the S13 operating rules; production deployment remains separately authorized. Never merge or switch branches on the server merely to satisfy this navigation rule. If the user changes the working branch, update the navigation notice on `main` and this authority together.

## Scope and authority
- Work only on the task the user authorized. Do not resume stopped work without explicit authorization.
- Before implementation, read the active section of `docs/CURRENT_WIP.md` and only task-required contracts. Do not start another WIP without user authorization.
- Before infrastructure operations, read the applicable authority blocks specified in `docs/PROJECT_OPERATING_RULES.md`; use only approved access routes.
- For S7 TenderMonitor source resolver access and the exact SELECT grant boundary, follow the canonical `S7 TenderMonitor — source resolver read-only route` block in `docs/PROJECT_OPERATING_RULES.md`; use only its verified administrator route.
- If authorities conflict, preserve evidence and resolve the conflict before dependent changes; do not guess.

## Mandatory execution economy (WIP-AGENT-ECONOMY-01)
- Keep global/local agent rules limited to host-independent safety and client/access conventions. Project authority lives here and in the linked contracts. Do not copy the project rules or WIP history into global instructions. Report conflicting or stale local instructions; do not silently override security rules.
- Start from the exact task, target branch/SHA, latest accepted evidence and unresolved gate. Check Git/worktree state once when needed, not before every command. Reuse already-read unchanged instructions within the same task; re-read affected sections if the revision, scope, access route or evidence changes.
- Load documentation by block: code changes → relevant architecture/module/stage contract; business logic → relevant approved business rule; SQL → relevant table/catalog; SSH, DDL or deployment → applicable operating-authority blocks; test execution → exact test command/fixture. Registries are indexes, not mandatory full reads. Historical reports/refactoring history are on-demand evidence only.
- Do not repeat accepted tests, inventory, access discovery or audits unless a changed dependency or specific contradictory evidence invalidates them; record the reason. Use targeted file ranges, SQL aggregates and bounded output rather than dumping repositories, logs or raw rows into context. Never omit a required safety or acceptance gate to save tokens.
- For a prepared GitHub patch, verify the specified ref/diff, run the supplied acceptance commands and fix actual failures; do not redesign or recreate working code. Execute independent authorized tasks despite unrelated blockers. Missing test infrastructure: construct the documented isolated fixture rather than repeatedly searching for retired environments.
- Routine work: no separate planning pass, repeated preparation narration or historical recap. Report changed files/result, validation counts, SHA, deployment status and exact remaining blockers. For risky operations, state scope and safety checks concisely before execution. Do not claim completion without evidence.

## Mandatory data/output budget (WIP-AGENT-ECONOMY-02)
- PostgreSQL and local scripts perform bulk filtering, joins, deduplication, counting, hashing and reconciliation. The model receives compact results, not the raw dataset. Default SQL output: aggregate counts, relevant distributions and at most 10 representative anomaly rows per issue. Aggregate queries must cover the full authorized population; apply LIMIT only to diagnostic samples, not to the population being measured.
- Never print full ID/key lists, file manifests, document contents, unbounded query results, or entire logs into the agent context merely to process them. This includes intermediate tool/terminal output, not just the final report. Select only needed columns; bound query samples and log excerpts before executing commands. Avoid SELECT * for diagnostics.
- When an authorized task requires a complete machine-readable list, write it directly to a scoped server-side file with appropriate access controls. Process it programmatically; report only path, row count, checksum if needed, aggregate statistics and a bounded sample. Do not reopen the whole file or commit raw production data or secrets. Follow existing artifact/publication rules for specifically approved manifests.
- For normal diagnostics, keep tool output within approximately 100 lines per operation; prefer summaries. Expand only the affected portion when a concrete investigation or acceptance requirement needs more evidence. Explain exceptions briefly. Do not truncate test execution, source population, required safety checks or evidence capture to meet a display limit.
- Do not re-query or re-read unchanged evidence simply to restate it. If a command unexpectedly produces a large result, stop further dumps and switch to server-side aggregation or a bounded sample. Never treat a display cap as proof of completeness.

## Mandatory reuse-first engineering (WIP-AGENT-REUSE-01)
- Before adding a function, class, SQL writer, resolver, service, worker, API, UI component or test harness, consult the relevant row of `docs/MODULE_REGISTRY.md` and perform a targeted search for existing definitions, callers and tests. Do not scan the entire repository or re-audit unrelated modules. Reuse an existing canonical module/function when it satisfies the contract; extend or correct it at its owning boundary when needed. Create new code only for a demonstrated gap or an explicitly necessary isolated compatibility boundary.
- For each new or changed implementation, record briefly: existing owner/entrypoint, REUSE / EXTEND / NEW, and the concrete reason if not reused. Prefer shared functions to copied logic, existing repositories to parallel SQL paths, existing worker/queue contracts to duplicate services, existing validators to ad-hoc validation, and existing test fixtures to new harnesses. Never introduce a second business authority or duplicate persistence path merely because an import, runtime configuration, permission or test environment is unavailable.
- If existing functionality is blocked, diagnose the exact missing dependency/access/configuration, use its approved route or fix that prerequisite within the authorized scope. Record confirmed access routes in the authoritative operating rules and the relevant module entrypoint in the registry when changed. Continue independent authorized work; do not bypass permissions or assume unavailable functionality does not exist.
- A new module requires a short justification and ownership/entrypoint/test mapping in the same WIP. A registry gap is not evidence that code is absent. Do not rename, consolidate or delete unrelated modules without separate authorization. Preserve compatibility and historical evidence; tests and production approval remain mandatory.
- Local project agent instructions must point to the current canonical branch and these rules. Keep local-only additions minimal (approved client/host invocation and pointer); do not overwrite existing local safety instructions, duplicate project history or store credentials.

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

