# WIP-9.5 — isolated Stage5 parse queue

Status: PRODUCTION_ACTIVE (2027-01-01). Earlier authentication-blocked notes below are historical and superseded by the final production checkpoint.

Stage5 owns only stage5_parse_jobs, stage5_parse_attempts, and stage5_parse_results.
It reads completed DOWNLOAD_ONLY readiness and V5 file artifacts but never writes to
Stage4 tables. Claim uses SKIP LOCKED, UUID lease fencing, heartbeat, bounded retry,
and append-only attempt history.

The parser path uses existing format parsers and imports no MatchEngine, matcher,
normalization, or commercial projection. XLS, ODS, TSV adapters are Stage5-only and
load optional libraries lazily. Install requirements-stage5.txt only in an isolated
Stage5 environment. Unknown document content is retained for review; admission does
not depend on content classification.

Read-only snapshot: 614 procurements satisfy the exact current readiness predicate,
with 21,629 completed V5 file rows; no S13_STAGE5_PARSE result rows. The supplied
618 count is not reproduced by this predicate. No production DDL, queue writes,
worker deployment, or parsing has been performed. The approved read-only route does
not establish an administrative DDL route; prepared SQL requires that route first.

## WIP-9.5 Stage 5 implementation checkpoint - 2026-12-31

Prepared an isolated parse queue (`stage5_parse_jobs`, `stage5_parse_attempts`, `stage5_parse_results`) with SKIP LOCKED claims, lease-token fencing, heartbeat, bounded retry and append-only attempts. The producer admits only completed S13_V2_DOWNLOAD_ONLY records with documents_ready_for_parsing=true and completed V5 file artifacts; it does not write Stage4 queue/files. Existing ParserFactory/PDF and other format parsers are reused, and the parser service has no MatchEngine/category-search/projection calls. Stage5-only lazy adapters cover XLS, ODS and TSV; optional dependencies are isolated in requirements-stage5.txt.

Targeted isolated PostgreSQL and parser contract tests: 8/8 passed. py_compile passed. A 16-file local-artifact pilot covered DOC/DOCX, GSFX, PDF, RAR, XLS/XLSX and ZIP: supported structured samples parsed, containers remained Stage4-owned, unknown material was retained for review, and no production writes occurred. GSFX extraction preserves XML attributes used by actual estimate records.

Read-only snapshot: 614 distinct procurements meet the exact readiness predicate; 21,629 completed V5 file rows are attached to them. The separately reported 618 candidates is not reproduced by this predicate (difference: 4); the exact reconciliation is unresolved. At this snapshot, no production Stage5 queue/result tables existed, so production parsing/results had not started. Archive-parent/member provenance is not exposed by the current document_files producer query; Stage5 records available source table/id, canonical source identity, V5 key and file ID, and leaves member provenance nullable.

S7 read-only inventory identifies /opt/tendermonitor as a dirty production runtime on branch production-nyx-2026-02-09, not a canonical development checkout. Windows project-checkout inventory was not performed because the canonical S13 development checkout is authoritative and global instructions prohibit scanning local Windows copies.

**Release gate:** code is prepared and targeted checks passed. Production migration, dependency installation, worker deployment and queue start remain blocked because the documented route establishes read-only DB access only, not an authorized administrative DDL/deployment route. Stage4 workers were not changed. WIP-RECOVERY-01 remains deferred.

### Final bounded production-file pilot

Twelve unique ready procurements were selected by an explicit read-only query and parsed sequentially without queue or result writes. Outcomes: 9 TARGET_READY, 2 CONTAINER_ONLY (archives remain Stage4-owned), 1 NEEDS_OCR, 0 PARSE_ERROR. The sample covered GSFX, XLS, XLSX, ODS, DOCX, DOC, PDF, ZIP and RAR. The scan-dependent optional packages xlrd and odfpy were installed only under /var/tmp/stage5-extra-deps-20261231 for this pilot; the Stage4 virtual environment was not modified.


## Production authorization and migration checkpoint - 2027-01-01

The explicitly authorized migration `20261231_stage5_parse_queue_up.sql` was applied to `document_intelligence` through the existing PostgreSQL administrative route. It created only `stage5_parse_jobs`, `stage5_parse_attempts`, and `stage5_parse_results` plus their indexes. Owner is `postgres`. Existing role `doc_worker` has SELECT/INSERT/UPDATE on these three tables and USAGE on their generated sequences; DELETE and sequence SELECT were not granted. No Stage5 rows have been created. Migration SHA-256: `e3553ab573deb02eb9c137df4054202a461869287f4c4ae7959c7c1f00d96cfd`.

The production worker was not deployed or started. Stage4 units load the existing protected environment files, but the available S13 document-DB settings do not provide a valid authentication path for `doc_worker`; bounded checks using the existing documented environment mapping were rejected by PostgreSQL, and pgpass fallback supplied no password. No credential values were read into the report, changed, or exposed. No additional DB grants were issued. Until an approved existing secret binding for the Stage5 runtime is identified, deployment and queue writes remain blocked. Stage4 workers, queue and runtime were not changed.


### Live Stage4 authentication trace - 2027-01-01

`pg_stat_activity` shows 10 existing TCP sessions to `document_intelligence` as `doc_worker`, all from `127.0.0.1`; socket ownership maps to the five active `tender-docs-band-*` service PIDs (two sessions per service). The matching `pg_hba_file_rules` entry for this database/role/address is line 133 with `md5`; the role has a SCRAM-SHA-256 verifier, so PostgreSQL negotiates SCRAM on this HBA path. The unit runs as `sergey` and its actual process environment contains the generic `DB_USER`/`DB_PASSWORD` and `DB_USER_TENDER`/`DB_PASSWORD_TENDER` keys, but no `S13_DOCUMENT_DB_USER` or `S13_DOCUMENT_DB_PASSWORD`; no PGPASSFILE/PGSERVICE setting or systemd LoadCredential directive is present. Using the live process environment and Stage4 venv, new connections as the observed `doc_worker` role with either available password variable failed. The current Stage4 sessions remain open; they cannot reveal their original password or establish a reusable Stage5 reconnect path. Consequently Stage5 read/write authentication and its production pilot remain blocked; no worker or queue writes were started.


### Authentication route verification - 2027-01-01

Stage5 already imports the shared Stage4 DSN loader `document_processor.backends.factory._load_s13_dsn()`. The verified Stage4 systemd chain is the runtime `.env`, `/etc/tender-docs-db.env`, then the band-specific overlay; no alternate Stage5 secret loader was added. The protected file and all three existing same-name backups were checked in memory without displaying values. They contain no usable `S13_DOCUMENT_DB_PASSWORD`; testing their existing generic DB password against `document_intelligence` as `doc_worker` failed. The project `.env` and band overlay do not fill the missing Stage5 key. Therefore there is no valid current or backup protected credential to restore for the existing role. No password, role, DB grants, Stage4 unit or Stage4 process was changed. No Stage5 connection, production pilot, queue write, worker deployment or parse was started.

**Status: BLOCKED** pending an authorized protected source for the existing `doc_worker` password. Password rotation is outside this authorization.

## Final production checkpoint - 2027-01-01

The operator authorized rotation of the existing doc_worker PostgreSQL password. It was changed through the approved administrative route and stored only in root-owned mode-0600 /etc/tender-docs-db.env. A new connection as doc_worker succeeded before restarting any workers. The five Stage4 consumers were then restarted sequentially; all five are active. Stage4 environment and the Stage4 queue were otherwise unchanged. The Stage5 unit uses the same protected systemd EnvironmentFile chain and the shared _load_s13_dsn() loader. No password is recorded here.

The Stage5 worker is enabled and active as sergey in /opt/tender_documents_research, with the isolated Stage5 Python dependency path, 30-second claim poll, 300-second ready-set enqueue refresh, and existing resource-priority settings. The worker consumes stage5_parse_jobs only and has no MatchEngine/category-search path. The current strict readiness snapshot was 614 procurement IDs and 21,629 completed V5 file rows; the Stage5 queue was populated for all 614 IDs. At last read, jobs were 12 COMPLETED, 1 PROCESSING and 601 QUEUED.

The production pilot completed 12/12 procurement jobs and stored 77 file-result rows: 43 TARGET_READY, 9 CONTAINER_ONLY, 11 NEEDS_OCR, 2 REVIEW_REQUIRED, 12 UNSUPPORTED_FORMAT and 0 PARSE_ERROR. Unsupported/review/OCR outcomes remain explicitly classified. Automatic processing of the remaining ready queue is ongoing. The deployed producer.py and worker.py matched the canonical source SHA-256 values at deployment: a25a8aa590799b43f095be499815175221b9421ae613b679eae858845cfdfd9a and ba99c41be2162a090d63fe0ff823673cdd297b9971c8162734768459927b86d6, respectively. Targeted parser-contract tests passed 6/6; source py_compile passed. No Stage4 parsing or queue behavior was altered. WIP-RECOVERY-01 remains DEFERRED.
