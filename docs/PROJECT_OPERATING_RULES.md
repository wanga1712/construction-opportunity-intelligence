# Project operating rules: identities and access

## Active development branch / Актуальная ветка

The canonical working branch is `wip-8.4-live-cohort-pipeline`. `main` is a historical snapshot with a navigation notice, not the current implementation or operating authority. Before auditing or preparing a WIP, resolve the current remote HEAD of the working branch and explicitly read files with that ref or the verified SHA. Do not rely on default-branch search results for current project facts. Development checkout and publication follow the S13 operating rules; production deployment remains separately authorized. Never merge or switch branches on the server merely to satisfy this navigation rule. If the user changes the working branch, update the navigation notice on `main` and this authority together.

Статус: **единственный authoritative source** для project hosts, human
operators, SSH identities, DB roles, service identities и deployment access.
`AGENTS.md` требует прочитать применимые блоки этого файла до инфраструктурных операций (см. порядок доступа ниже). Другие
документы могут описывать сервисы, но не переопределяют эти правила.

## Термины и запрет смешения identities

- **HUMAN OPERATOR** — человек, управляющий инфраструктурой.
- **OS USER** — Linux account для SSH или процесса.
- **DB ROLE** — PostgreSQL authentication/permission role.
- **SERVICE USER** — OS identity процесса systemd.
- **CRM BUSINESS USER** — отдельная будущая application-level identity; она
  не выводится из OS/DB names. В текущем проекте product end-users нельзя
  определять по Linux или PostgreSQL usernames.
- SSH private key — identity file, а не пользователь или роль.

Никогда не изобретать SSH username, DB username/owner, sudo account, service
account, host, credential или key path. Запрещено пробовать произвольные
`admin`, `root`, `xander`, `ubuntu`, `postgres` и другие identities, если они
не разрешены ниже или существующей approved configuration. Если identity не
удалось подтвердить в этом файле и referenced configuration, остановиться:
`IDENTITY_AUTHORITY_MISSING`.

## Canonical hosts and SSH

| Host | Authority and purpose | Approved human/SSH access |
|---|---|---|
| S13 | Verified host `sergey-System-Product-Name`; CRM, Candidate routing, Qwen/Ollama, document intelligence runtime, canonical CRM DB | Use the already-configured SSH alias `s13`; its Ed25519 host fingerprint was verified with strict host-key checking. Canonical checkout: `/opt/construction-opportunity-intelligence`. |
| S7 | Logical name `S7`; source/history authority, source procurement data and source lifecycle/status | approved OS user `<S7_SSH_USER>`; connect via the existing Host block in the same local SSH config for this source host. |

Не вводить дополнительные canonical hosts без отдельного project decision.


# Mandatory S13 development workflow (WIP-GIT-01)

- S13 under Linux is the canonical development and execution environment. A user-authorized GitHub-connected agent may prepare scoped documentation, code, SQL and test candidates directly in the canonical repository; publish on an explicitly authorized branch or separate review branch, with verified remote SHA. Never overwrite an in-flight S13 diff. Such publication is not server-side validation, WIP acceptance or deployment.
- Windows is exclusively a connection client. Creating project checkouts, worktrees or working copies on Windows is prohibited. Existing Windows copies are recovery archives only.
- Canonical development checkout: `/opt/construction-opportunity-intelligence`.
- Production `/opt/CRM_Streamlit` is separate from development. Build WIP-specific isolated validation environments from the reviewed canonical revision; do not reuse retired staging copies. Explicitly verify separate test DB, queue, storage and credentials before execution.
- Canonical GitHub: `https://github.com/wanga1712/construction-opportunity-intelligence.git`.
- Runtime WIP acceptance requires S13 validation of the exact reviewed revision and publication of any S13 changes. For a user-authorized GitHub-prepared candidate, synchronize/reconcile it safely and verify local and remote SHA; do not recreate its implementation just to produce a new S13 commit. After any S13 push, verify full remote SHA with `git ls-remote` against local SHA.
- A local commit without a verified push is not a completed WIP.
- Never silently switch repository or working directory: announce the target path, branch and reason before switching.
- If write access is unavailable, report the WIP as incomplete; do not publish to another repository.

## Agent responsibility split (WIP-AGENT-ECONOMY-01)

- GitHub-connected assistant: repository inspection, scoped patch/SQL/test preparation, review and documentation, when authorized by the user. No claims of live DB or runtime access without evidence.
- S13 execution agent (Codex): synchronize the exact approved candidate, preserve dirty work, run targeted tests and live read-only queries, perform only explicitly authorized server operations, publish exact validation evidence. Implement only missing code or corrections exposed by tests; do not duplicate remote preparation.
- Local Codex configuration (`CODEX_HOME` / user `AGENTS.md` / overrides) is not tracked here. Keep it short and generic; verify actual local instructions once when diagnosing duplicated context, without copying secrets or replacing approved SSH configuration. Do not assume a remote S13 filesystem instruction was auto-loaded by a Codex client launched elsewhere. If local and project rules conflict, identify the exact conflict and resolve it before affected changes.
- `docs/CURRENT_WIP.md` is the current task gate, not a mandate to re-execute all historical steps. A supplied reviewed SHA, command and accepted evidence are sufficient starting points for a narrow execution task, subject to the relevant safety rules above.

## Source control authority

Historical Windows checkout statements below are superseded by WIP-GIT-01 above.
The approved existing SSH alias was re-confirmed as `s13` on 2026-12-14;
older claims that it is absent are stale. The previous GitHub key is read-only and remains untouched. Persistent write access is provided by the repository-specific S13 Deploy Key documented below; its fingerprint and write capability were verified on 2026-12-15.


Canonical GitHub repository:
`https://github.com/wanga1712/construction-opportunity-intelligence`.
Это монорепозиторий: CRM-модули находятся непосредственно в tracked-пути
`src/services/commercial_routing_v3/`; production runtime S13 — `/opt/CRM_Streamlit`.
Префикс `crm_streamlit/` не является каноническим путём для этих модулей
в текущем monorepo. Document runtime — в `tender_documents_research/`.
Нельзя считать отдельную историю
S13 `/opt/CRM_Streamlit` той же Git history или напрямую merge/push её в
GitHub `main`: histories фактически не связаны. Сначала работать через
monorepo checkout и явно сопоставлять нужный subtree.

> **HISTORICAL / SUPERSEDED (WIP-GIT-01):** The following Windows checkout, remote layout, and explicit Windows SSH form describe an earlier workflow. Windows is now a connection client; development edits belong in the canonical S13 checkout above. Retained below as historical evidence only. They do not authorize creating or using a Windows development checkout.

Локальный monorepo checkout на текущей Windows-машине:
`<HOME>\Projects\canonical_repo`. Remote `github` указывает на
canonical GitHub URL; existing remote `origin` указывает на S13 monorepo.
Не угадывать GitHub organization/repository и не создавать второй remote
repository, если этот URL доступен.

Windows SSH identity file для S13:
`<HOME>\.ssh\<SSH_IDENTITY>`. Это **private key identity
file**, не Linux username, DB user, application user или service user. Не
печатать и не документировать содержимое ключа. Approved explicit form:

```text
ssh -i <HOME>\.ssh\<SSH_IDENTITY> <S13_SSH_USER>@<S13_SSH_HOST>
```

Proven local SSH config (inspected, not modified):

- Approved S13 development access is the already-configured alias `s13`.
- The SSH host key is verified using strict known-host checking; the confirmed
  Ed25519 fingerprint is `SHA256:t3hfo1mUGjgHoZTwQkizYwU8nXGM0yFWUcIIFGnzHyg`.
- Do not create another alias, change SSH keys, disable host-key checking, or
  publish private identity material. Keep using the canonical checkout above.

OPERATING_RULES_MATCH_REAL_SSH_CONFIG=YES

## Canonical databases and technical roles

| Database | Endpoint | Runtime DB role | Meaning |
|---|---|---|---|
| CRM canonical DB | `127.0.0.1:5432/crm` on S13 | `crm_app` | application database role, не project user |
| Document intelligence | `127.0.0.1:5432/document_intelligence` on S13 | `doc_worker` | document pipeline database role, не project user |

`.env` — runtime configuration, не authority человеческой identity.
`CRM_DB_USER=crm_app` означает только PostgreSQL runtime identity. Никогда не
публиковать passwords/secrets из env-файлов.

### Ownership and DDL authority

Runtime DB role не обязана быть schema/table owner. Она может иметь DML
(`SELECT/INSERT/UPDATE/DELETE`), но не `ALTER TABLE`, `CREATE INDEX` или
`ALTER OWNER`. При `must be owner` запрещено слепо менять owner, выдавать
SUPERUSER, выбирать случайный `postgres/root` login или менять runtime role.

Обязательный порядок:

1. определить фактического owner из DB metadata;
2. найти canonical migration/admin route;
3. сообщить owner и route;
4. использовать только уже approved механизм; если он не документирован —
   остановиться с `IDENTITY_AUTHORITY_MISSING`.

Проверенные факты на 2026-08-16:

- `crm_v3_expert_annotations` существует; owner = PostgreSQL role `postgres`;
- `crm_app` не может создавать на ней индекс, потому что не owner; это не
  означает, что runtime role выбрана неверно;
- canonical CRM DDL admin route: approved SSH `<S13_SSH_USER>@S13`/S13, затем
  уже настроенный `sudo -n -u postgres psql -d crm`; этот route применяется
  только для явно разрешённого DDL, не для смены ownership;
- owner менять в рамках documentation WIP запрещено.

### Document intelligence — approved read-only preflight route (2026-12-23)

Operator decision: for explicitly authorized read-only diagnostics on S13, use the existing PostgreSQL administrative access mechanism with the document database as the target. This is a narrowly scoped access route, not permission to change production. S13 operator report on 2026-12-23: this read-only probe succeeded through `sudo -n -u postgres psql`, and `public.document_files` is owned by PostgreSQL role `doc_worker`. The route is confirmed for read-only diagnostics; no DDL was performed or authorized. Reuse it without rediscovering credentials or repeating the unchanged probe.

From the approved `ssh s13` session, use the following probe only for initial verification or a material access change; the 2026-12-23 verification is already recorded:

```bash
sudo -n -u postgres psql -X -v ON_ERROR_STOP=1 -d document_intelligence <<'SQL'
BEGIN READ ONLY;
SET LOCAL statement_timeout = '30s';
SELECT current_database(), current_user, current_setting('transaction_read_only');
SELECT n.nspname, c.relname, pg_get_userbyid(c.relowner) AS table_owner
FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname = 'public' AND c.relname = 'document_files';
ROLLBACK;
SQL
```

Use this same approved route for scoped catalog queries and read-only aggregate checks required by the active WIP. Every diagnostic session uses an explicit read-only transaction and rollback, no database mutations. Use only SELECT/catalog queries and transaction-local safety settings; do not invoke mutating functions, execute DDL/DML, or inspect credentials. No need to open the root-only runtime environment file. Do not copy credentials, grant privileges, change sudoers/pg_hba.conf/ownership, try other users, or circumvent a denied command. If the probe fails, report its actual error (without secrets) and stop only the affected operation. Do not repeat unchanged probes.

**DDL remains a separate gate.** The actual owner `doc_worker` is recorded above; confirm separately that the existing approved PostgreSQL admin mechanism supports the exact migration operation. No document DB DDL route is asserted as runtime-verified by this documentation change. Before any production migration, obtain explicit user authorization for the reviewed SQL/revision, verify the permitted execution route, writer-stop/drain readiness, backup and rollback. Do not treat read-only route approval as permission to migrate or stop services. If an administrative route is not confirmed, use `IDENTITY_AUTHORITY_MISSING` for DDL only; continue independent authorized read-only work.

### S7 TenderMonitor — source resolver read-only route (2026-12-23)

The infrastructure registry `hosts/s7/AGENTS.md`, `hosts/s7/DATABASE_REGISTRY.md` and `hosts/s7/docs/databases/S7_POSTGRESQL_CATALOG_INDEX.md` record the existing `ssh s7` alias and peer-authenticated catalog access on 2026-12-21. The earlier SYSTEM_INVENTORY statement that the PostgreSQL client was not usable is not evidence of current access. Operator report, 2026-12-23: local peer-authenticated connection to tender_monitor succeeded in a READ ONLY transaction; the current role has no table-level SELECT on any of the four active/archive link tables listed below. Application-row access was BLOCKED at that check. On 2026-12-23 the project operator explicitly approved the narrowly scoped persistent SELECT grant described below; this is permission to use an already authorized S7 database administrator, not evidence that such an administrator route is available or that the grant has been applied.

For the authorized source-resolver reconciliation, use the existing S7 SSH client configuration and local peer authentication. Do not attempt to read root-only runtime environment files on S13 or S7. No new account, password, SSH key, sudo rule or network route is authorized. The only authorized privilege addition is the exact SELECT grant below.

From the existing client, connect with `ssh s7`. On S7, use the previously observed current_user from the successful probe, or query current_user alone if it was not recorded. After the authorized privilege change, verify once using the same approved OS identity (no guessed PostgreSQL username):

```bash
psql -X -w -v ON_ERROR_STOP=1 -d tender_monitor <<'SQL'
BEGIN READ ONLY;
SET LOCAL statement_timeout = '30s';
SELECT current_database(), current_user, current_setting('transaction_read_only');
SELECT rel, has_table_privilege(current_user, rel, 'SELECT') AS can_select
FROM (VALUES ('public.links_documentation_44_fz'),
             ('public.links_documentation_223_fz'),
             ('public.links_documentation_44_fz_archive'),
             ('public.links_documentation_223_fz_archive')) AS t(rel);
ROLLBACK;
SQL
```

If the relevant table SELECT privilege is confirmed, use the same route with explicit READ ONLY transactions, bounded predicates and the resolver's source family and contract number. The 2026-12-21 S7 tender_monitor catalog records the active link-table columns `id`, `contract_id`, `contract_number`, `document_links`, `file_name`; corresponding archive tables also have `archived_at` and `archived_reason`. No physical_download_key column exists in these source tables; V5 keys are calculated in the reviewed application code. Archive metadata may be checked only for the exact unresolved IDs if access permits. Never infer identity by filename or bare source ID alone.

For WIP-9.4.1, use only the 21 recovery items from the restricted manifest and the accepted V5 resolver code; process exact source rows programmatically, keep raw URLs in restricted machine-readable evidence only, and report counts/hashes and blockers under ECONOMY-02. Retain all old key evidence. Do not fetch source URLs over HTTP, change S7 data or services, or rerun the full catalog audit. If peer authentication or needed SELECT permissions fail, report the actual sanitized error and stop the affected operation; do not bypass permissions. No S7 schema DDL or changes to sudo configuration are authorized. The one-time capability check below is restricted to the known owner, and the specified SELECT grant is the sole privilege-change exception.

#### Operator-approved persistent S7 source SELECT (2026-12-23)

Scope: grant only SELECT on `public.links_documentation_44_fz`, `public.links_documentation_223_fz`, `public.links_documentation_44_fz_archive`, and `public.links_documentation_223_fz_archive` in database `tender_monitor` to the **existing exact PostgreSQL role returned by current_user in the successful peer session**. Do not infer the role from the SSH username. No grant option, new role, role membership, ownership change, schema-wide/default privileges, DML, schema DDL or service changes. Do not grant to PUBLIC. Operator report (2026-12-23): peer reader current_user = `wanga`; all four tables are owned by PostgreSQL role `postgres`. The grant is authorized, not yet performed. For this exact operation, the following one-time, noninteractive capability check of the existing local administrator permission is permitted. This is a check of existing access, not a grant of OS privilege.

#### One-time S7 administrator capability verification and grant

On S7, via the existing `ssh s7` identity, run exactly:

```bash
sudo -n -u postgres psql -X -w -v ON_ERROR_STOP=1 -d tender_monitor <<'SQL'
BEGIN READ ONLY;
SELECT current_database(), current_user;
SELECT count(*) AS owned_tables
FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
WHERE n.nspname='public'
  AND c.relname IN ('links_documentation_44_fz','links_documentation_223_fz',
                    'links_documentation_44_fz_archive','links_documentation_223_fz_archive')
  AND pg_get_userbyid(c.relowner)=current_user;
ROLLBACK;
SQL
```

The expected output is `tender_monitor`, `postgres`, and 4 owned tables. If the command succeeds with these values, execute the already operator-approved grant in the same task, using the verified route. Do not require another WIP or another user confirmation for this exact grant. Stream the prepared SQL from the canonical S13 checkout through the existing client (or use its verified local copy); no runtime S7 checkout modifications are needed. The target command on S7 is:

```bash
sudo -n -u postgres psql -X -w -v ON_ERROR_STOP=1 -v reader_role=wanga -d tender_monitor
```

Feed only the contents of the prepared grant SQL below to this command. Verify once from the original peer reader session. Do not send a password, use interactive sudo, modify sudoers, create an account or try additional admin identities. If the one-time capability check is denied or the ownership result differs, stop the grant and report the actual reason. The existing authorized S7 administrator must then execute the same grant file manually; do not retry unchanged access checks.

Prepared command file: `tender_documents_research/database_work/20261223_s7_source_links_select_grant.sql`. Execute only on S7 in `tender_monitor`, via that existing authorized administrator, passing the verified role as psql variable `reader_role`. Verify all four SELECT permissions from the original peer session once after commit. Record the actual role and confirmed route in this section and in the minimal local project instructions by reference; do not store credentials. If verification fails, report exact error, do not broaden grants automatically. Subsequent authorized read-only resolver diagnostics reuse the confirmed route without repeated access discovery.

Confirmed 2026-12-23: the one-time capability check succeeded on S7 through the existing `ssh s7` route (`tender_monitor`, administrator `postgres`, four owned resolver tables). The prepared grant was executed as `sudo -n -u postgres psql` for the existing role `wanga`; one verification from the original reader session confirmed SELECT on all four resolver tables. Reuse this verified route for authorized read-only resolver queries; do not repeat capability discovery.

## Production service identity inventory

Read-only inventory получен через `systemctl show` 2026-08-16. Пустой
`User=` означает default/root systemd context; это факт, не догадка.

| Host / unit | OS_USER | Purpose | Working directory | Environment source |
|---|---|---|---|---|
| S13 `crm-streamlit.service` | `<S13_SSH_USER>` | CRM web UI | `/opt/CRM_Streamlit` | `/opt/CRM_Streamlit/.env` |
| S13 `crm-ai-assessment-runner.service` | `<S13_SSH_USER>` | V3 Candidate routing/backlog drain | `/opt/CRM_Streamlit` | `/opt/CRM_Streamlit/.env` |
| S13 `crm-v3-daily-medal-reevaluation.service` | `<S13_SSH_USER>` | deterministic medal reevaluation | `/opt/CRM_Streamlit` | `/opt/CRM_Streamlit/.env` |
| S13 `tender-docs-daemon-open.service` | `<S13_SSH_USER>` | open/new document worker | `/opt/tender_documents_research` | project `.env`, `/etc/tender-docs-db.env`, open-worker env, S13 overlays |
| S13 `tender-docs-daemon-awarded.service` | `<S13_SSH_USER>` | awarded document worker | `/opt/tender_documents_research` | project `.env`, `/etc/tender-docs-db.env`, awarded-worker env |
| S13 `ollama.service` | `<S13_SSH_USER>` | local model runtime | systemd default | no EnvironmentFile reported |
| S13 `postgresql@17-main.service` | default/root systemd context (wrapper unit) | canonical local PostgreSQL cluster | systemd default | no EnvironmentFile reported |
| S7 `postgresql@17-main.service` | default/root systemd context (wrapper unit) | source/history PostgreSQL cluster | systemd default | no EnvironmentFile reported |
| S7 `tendermonitor-eis-parser.service` | `tendermonitor` | forward EIS source parser | `/opt/tendermonitor` | no EnvironmentFile reported |
| S7 `tendermonitor-eis-parser-backward.service` | `tendermonitor` | backward source catch-up | `/opt/tendermonitor` | no EnvironmentFile reported |
| S7 `eis-stunnel.service` | `root` | CryptoPro EIS tunnel | systemd default | no EnvironmentFile reported |

Для не перечисленного unit сначала inspect actual configuration; service user
не переносится по аналогии с соседним unit.

## PRIMARY Gonka runtime configuration

The production PRIMARY runner reads its durable provider configuration from
`/etc/CRM_Streamlit/primary-qualification.env`. The file is owned by
`sergey:sergey` with mode `0600`, persists across reboot under `/etc`, and is
loaded by the `EnvironmentFile=` entry in the
`crm-ai-assessment-runner.service` systemd drop-in. The file contains
`GONKA_OPENAI_COMPATIBLE_ENDPOINT`, `GONKA_API_KEY`, and
`PRIMARY_QUALIFICATION_RESULT_DIR`; never place their values in Git, command
arguments, shell history, reports, or logs. The endpoint must be the full
OpenAI-compatible chat-completions route. Result artifacts are stored under
`/var/lib/crm/primary-qualification-v2/results` with directory mode `0700`.

For a configuration update, use a no-echo interactive writer on S13, preserve
owner and permissions, then reload systemd and restart only the PRIMARY runner
when no batch is active. Validate variable presence and file mode without
printing values. The systemd EnvironmentFile mechanism makes this configuration
available after reboot; no shell profile or transient environment is required.

## Mandatory access discovery order and block loading

Read `AGENTS.md` once per task. Before infrastructure access read the common identity/access blocks (identity terms, canonical hosts and SSH, S13 development workflow, source control authority, and this access order). Add only the authority blocks relevant to the operation:

| Operation | Additional mandatory block |
|---|---|
| Database read/write | Canonical databases and technical roles; S13 document DB: approved read-only preflight route; S7 source resolver: S7 TenderMonitor — source resolver read-only route |
| DDL or ownership | Ownership and DDL authority; relevant live schema and rollback |
| Service/deployment | Production service identity inventory; affected service configuration and explicit WIP authorization |
| PRIMARY inference/configuration | PRIMARY Gonka runtime configuration; explicit inference authorization |
| S13 Git publication | Persistent GitHub write access from S13 |

Use the approved existing identity and SSH configuration; inspect only the necessary service/environment settings without printing secrets. Then connect. Do not reread unchanged authority or rediscover verified identities within the same task. Revalidate on changed host, role, scope, configuration, revision affecting authority, or contradictory evidence. For a new task or uncertain authority, read all applicable blocks before acting. Historical consolidation records are not mandatory startup context. These economy rules never bypass access, security, production approval, isolation, rollback or validation requirements.

Нельзя начинать с перебора usernames. `docs/HOSTS.md` и service documentation
являются навигационными/операционными справками и обязаны ссылаться сюда.

## Documentation consolidation record

На 2026-08-16 conflicting/stale access statements были найдены в
`docs/HOSTS.md`, `docs/DAEMONS_AND_MODELS.md`, корневом `README.md` и
pre-cutover readiness report. `HOSTS.md` превращён в stable pointer,
операционные документы явно подчинены этой authority, а historical report
помечен как superseded snapshot. Credentials, DB ownership и production
services в documentation WIP не изменялись.


## Persistent GitHub write access from S13

The canonical checkout `/opt/construction-opportunity-intelligence` uses a dedicated
repository-scoped GitHub Deploy Key. Its private key stays on S13 at
`/home/sergey/.ssh/github_construction_opportunity_deploy` with mode `0600`; never
copy, print, commit, or place it in an environment file. The public half may be
provided to the repository operator for registration as a Deploy Key on
`wanga1712/construction-opportunity-intelligence` with **Allow write access** enabled.
Do not register it as an account-wide SSH key. Do not remove or alter existing SSH
keys or server access.

The canonical checkout's local `.git/config` scopes `core.sshCommand` to this key
with `IdentitiesOnly=yes`; do not add it to global SSH configuration or use it for
other repositories. The GitHub Deploy Key itself limits authorization to this one
repository. Verify access from S13 using `git ls-remote origin` and a non-forced
`git push --dry-run`; then publish normally and compare full local and remote SHA.
If repository authorization is pending, keep commits on S13, maintain a verified
`git bundle`, and record `PUBLICATION_STATUS=PENDING_AUTHORIZATION`. Temporary
GitHub CLI/OAuth authorization is not an approved persistent substitute.


## WIP-9.4.1 accepted DOWNLOAD_ONLY runtime controls (2026-12-24)

For the accepted five-ID recovery canary, the runtime authority was /opt/tender_documents_research, OS user sergey, WorkingDirectory /opt/tender_documents_research, and the installed .venv interpreter. Use the existing document runtime and modules listed in docs/MODULE_REGISTRY.md; do not substitute a client or parallel queue.

The run used PROCESSING_BACKEND=S13_V4, DOCUMENT_PROCESSING_MODE=DOWNLOAD_ONLY, RUN_ONCE=1, and the strict DOWNLOAD_ONLY_PROCUREMENT_IDS=329187,473936,486451,486664,486242 fence bound to manifest SHA-256 fe9e03d2be36a07dae69308e0e6957a9d82c6f90741b492224d5ac696dc68369. One worker was started for each sequential pass. No legacy worker, parser, matcher, category search or broader batch was started.

Observed HTTP and load controls: MAX_ACTIVE_DOWNLOADS=4 for the canary (shared PostgreSQL advisory slots in concurrency_manager.py); DOWNLOAD_START_PARALLEL=1; DOWNLOAD_STAGGER_INTERVAL_MS=5000. The HTTP client retains its shared request gate and transport boundary, EIS guard, TLS/session setup, retry/backoff, and explicit direct/EIS timeouts. With no timeout overrides in the loaded runtime configuration, defaults are EIS connect/read 75/300 seconds and direct connect/read 20/120 seconds. Existing queue lease/heartbeat and download retry policy remain in queue_repository.py and daemon.py. Do not raise limits or bypass the gate for a recovery retry.

These values document the accepted run, not a generic authorization for other IDs. The 25-procurement control batch is a separate stage and requires its own approved manifest and WIP. Historical log and telemetry gaps (peak disk, peak network throughput and CRM response latency) must be reported as unavailable; they must not be estimated from aggregate transfer totals.
### S13 V5 production operation route (WIP-9.4.1)

See `docs/WIP_9_4_1_S13_PRODUCTION_RUNBOOK.md` for exact proposed commands, existing mechanism reuse and scope. The existing S13 read-only psql route is confirmed; only the specific read-only role/backup-tool capability and affected runtime checks are needed. No production grant, backup, service stop, file deployment, DDL or enqueue authority is added by this documentation. Following explicit operator authorization, execute A–E as a single gated operation; no repeated confirmation of already authorized steps. Dispatch is separately authorized. No credential access, sudo configuration change or alternative identity guessing.

#### Explicit operator approval — WIP-9.4.1

Operator explicit approval received 2026-12-23 for WIP-9.4.1 production transition A–E in this runbook, at documentation revision 47bcf3591911060a60c512db7a9bc5f3b91ad174 and accepted application revision 19b4e0b4cba1f1e935edc8de76dc76563bc4b353. Scope includes one-time administrative capability checks, relevant admission/timer pause, writer drain/stop, verified database backup and isolated restore rehearsal, exact hash-pinned accepted-file deployment, reviewed V5 up migration and post-migration integrity verification (matching down rollback only if needed and compatible). No extra approval between passed gates. If a prerequisite fails, stop dependent operations and report concrete evidence; preserve unrelated work and data. No schema changes outside reviewed migration, new roles or grants, credentials changes, sudo configuration, queue insertion, HTTP downloads, parser, ordinary worker restart, or unrelated service changes. F remains explicitly unauthorized. Finish with all affected writers safely stopped and report actual service state, backup/restore evidence, deployed hashes and schema verification. Permission is not evidence of successful execution.


### Stage4/Stage5 document DB runtime configuration (2027-01-01)

Verified Stage4 `tender-docs-band-*` units run as `sergey` from `/opt/tender_documents_research` (the runtime symlink to `/opt/CRM_Streamlit/tender_documents_research`). Their systemd environment chain is the project `.env`, root-protected `/etc/tender-docs-db.env`, and the per-band `/etc/tender-docs-band-<band>.env` overlay. Stage4 Python also calls `load_dotenv()` for the project `.env` and `database_work/db_credintials.env`; the latter file is absent in the deployed runtime. Stage5 must use this same systemd environment chain and the shared `document_processor.backends.factory._load_s13_dsn()` loader; do not add another credential source.

The shared protected runtime configuration was verified and refreshed on 2027-01-01 after the operator authorized rotation of the existing PostgreSQL role password. A new connection as doc_worker succeeded before any Stage4 restart. The value is stored only in root-owned mode-0600 /etc/tender-docs-db.env; it is not present in project files, documentation, command output, or logs. Stage4 units load the project .env, this protected file, and their band overlay. Stage5 loads the same common chain and uses document_processor.backends.factory._load_s13_dsn(). Stage4 consumers were restarted sequentially and all five reconnected successfully. Do not copy or print the password, create roles, or broaden grants.
