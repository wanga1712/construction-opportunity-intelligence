# WIP-9.5 — isolated Stage5 parse queue

Status: implementation prepared; production schema/deployment pending the approved DDL route.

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

Read-only snapshot: 614 distinct procurements meet the exact readiness predicate; 21,629 completed V5 file rows are attached to them. The separately reported 618 candidates is not reproduced by this predicate (difference: 4); the exact reconciliation is unresolved. No production Stage5 queue/result tables exist yet, so production parsing/results have not started. Archive-parent/member provenance is not exposed by the current document_files producer query; Stage5 records available source table/id, canonical source identity, V5 key and file ID, and leaves member provenance nullable.

S7 read-only inventory identifies /opt/tendermonitor as a dirty production runtime on branch production-nyx-2026-02-09, not a canonical development checkout. Windows project-checkout inventory was not performed because the canonical S13 development checkout is authoritative and global instructions prohibit scanning local Windows copies.

**Release gate:** code is prepared and targeted checks passed. Production migration, dependency installation, worker deployment and queue start remain blocked because the documented route establishes read-only DB access only, not an authorized administrative DDL/deployment route. Stage4 workers were not changed. WIP-RECOVERY-01 remains deferred.

### Final bounded production-file pilot

Twelve unique ready procurements were selected by an explicit read-only query and parsed sequentially without queue or result writes. Outcomes: 9 TARGET_READY, 2 CONTAINER_ONLY (archives remain Stage4-owned), 1 NEEDS_OCR, 0 PARSE_ERROR. The sample covered GSFX, XLS, XLSX, ODS, DOCX, DOC, PDF, ZIP and RAR. The scan-dependent optional packages xlrd and odfpy were installed only under /var/tmp/stage5-extra-deps-20261231 for this pilot; the Stage4 virtual environment was not modified.
