## WIP-RECOVERY-01 — DEFERRED

[Исторический recovery-контур](WIP_RECOVERY_01.md) и [сверка 2026-12-28](WIP_RECOVERY_01_RECONCILIATION_2026-12-28.md) зарегистрированы как отложенная задача. Запрещено начинать реализацию, актуализацию выборки, повторный PRIMARY, постановку заданий или скачивание до полной документированной эксплуатационной приёмки основного конвейера. После приёмки понадобятся отдельное решение о запуске и актуальный manifest.
# Current WIP authority

## WIP-9.4.5 — финальная эксплуатационная приёмка этапов 1–4 (2026-12-28)

**Status: BLOCKED — kiosk read-model обновлён и проверен на физическом экране; основной конвейер пока не PRODUCTION_READY.**

Снимок read-model БД на 2026-12-28 13:15 MSK:

- Этап 1: 31 852 уникальных CRM ID в источнике синхронизации, завершено 31 852; активных/ожидающих/ошибочных задач в снимке нет.
- Этап 2: 31 852 ID в области учёта, 31 095 завершили материализацию допуска, 757 ожидают. В прежней сверке все CRM ID имели ELIGIBLE, в том числе объекты с завершёнными торгами и иными ограничивающими состояниями; корректность коммерческого допуска остаётся блокером, правила и матрица здесь не изменялись.
- Этап 3: 552 актуальных кандидата штатного PRIMARY-селектора, 552 принятых оценки; GOLD 29, SILVER 256, BRONZE 74, WOOD 193. Новые AI-вызовы этим снимком не инициировались.
- Этап 4: рабочее множество S13_V2_DOWNLOAD_ONLY — 511 закупок: 395 завершили скачивание и имеют documents_ready_for_parsing, 4 выполняются с действующим lease, 79 ожидают, 9 в ошибке, 24 исключены селектором. Медали: GOLD 29, SILVER 250, BRONZE 63, WOOD 169. Очередь V2 и физическая идентичность V5 не смешиваются.

Две новые закупки 489709 и 489710 автоматически прошли синхронизацию, получили ELIGIBLE, были квалифицированы PRIMARY (WOOD и BRONZE) и автоматически получили задания DOWNLOAD_ONLY V2. Это подтверждает переход до dispatch, но не завершённое скачивание этих двух закупок. Постоянный автоматический V5 consumer не подтверждён: обычные download units ранее обнаружены остановленными, а оставшийся canary unit ограничен историческим allowlist и не запускался. Поэтому 79 ожидающих и 9 ошибочных заданий остаются без подтверждённого непрерывного потребителя.

395 закупок подтверждённо готовы к этапу 5. Парсер не запускался. Этапы 5, 7 и 8 в основной таблице отмечены неактивными с отдельной исторической статистикой; этап 6 отмечен отключённым. Общая численность CRM отображается только как справочный показатель.

Физическая визуальная приёмка выполнена на экране S13, Firefox, 1920×1080; screenshot: [wip945-kiosk-final-20261228.png](evidence/wip945-kiosk-final-20261228.png), SHA-256 `7c3136624502d10d2fc444e3900885ab419dede04b99a4af5a20184311f3066a`. Сохранены восемь этапов, семь колонок, аппаратная панель, итог CRM и буфер комиссии. Целевые тесты киоска: 12/12; `py_compile` и `git diff --check` прошли. Перезапускались только `s13-dashboard3.service` и `s13-kiosk.service`; pipeline workers не запускались и не останавливались.

WIP-RECOVERY-01 остаётся DEFERRED. Следующий этап парсинга не запускать, пока не устранены блокеры автоматического DOWNLOAD_ONLY и не принята коммерческая область допуска.


## WIP-9.4.5 — kiosk live queue read-model correction (2026-12-24)

**Status: deployed to the kiosk backend; pipeline services were not changed.** The existing read-model owner `deploy/s13/kiosk/s13_kiosk_monitoring.py` now supplies the stage cards from authoritative queue/status sources. The existing page, HTML/CSS and layout are unchanged.

- Stage 4 is scoped to `document_processing_queue` rows with `pipeline_generation='S13_V2_DOWNLOAD_ONLY'` and `research_action='DOWNLOAD_ONLY'`. Queue generation and V5 physical artifact identity remain separate. “Working” requires both unexpired lease and heartbeat newer than five minutes; NULL/expired lease rows are counted as unleased. Ready, delayed retry, unleased processing and awaiting queue placement are separate fields in the read-model.
- At 2026-12-24 15:02:08 MSK, stage 4 had 2 jobs with valid leases, 323 ready, 0 delayed retries, 0 awaiting placement, 0 unleased processing and 2 failed. Medal split (ready / valid-lease working / failed / completed jobs): SILVER 135/2/1/47; BRONZE 44/0/0/9; WOOD 144/0/0/11; GOLD 0/0/1/20. V2 completed totals were 87 jobs / 82 procurements. No older-generation PROCESSING rows enter these stage-4 counts.
- Stage 1 source `crm_sync_jobs`: working 0, ready 0, unleased/running 2, errors 7. Stage 2 source `crm_procurement_scope_authority`: working 0, ready 0, errors 0. Stage 3 source `procurement_ai_assessments`: working 0, ready 0, errors 1; latest primary medal cohort is GOLD 1, SILVER 4, WOOD 2. These first three sources expose no valid lease/heartbeat contract, so their running-like rows are not presented as actively leased work. No due-time retry or separate queue-placement signal is exposed by those sources.
- The kiosk was previously reusing a stale cohort snapshot and all-generation document queue diagnostics; this showed empty stage cards and 17 old V4 rows as “without lease.” The existing template’s diagnostic inputs are now projected from V2 DOWNLOAD_ONLY only, without layout changes. Live counters are refreshed on the existing 15-minute monitoring schedule; the browser polls the current snapshot every five seconds.
- Transition evidence: the V2 queue moved from 3 working / 324 ready and 80 completed procurements at 14:54 to 2 working / 323 ready and 82 completed procurements at 15:02. The kiosk showed 2 / 323 at 15:02:19. No pipeline worker was stopped; no parsing or category search was started.
- `s13-dashboard3.service` was restarted to load the updated read-model. Physical screen capture: `C:\Users\Lenovo\Projects\CRM_Streamlit\s13-kiosk-wip945-queues.png` (2026-12-24 15:02 MSK). Targeted `py_compile` passed. No broader test suite was rerun.

## WIP-9.4.4 — autonomous DOWNLOAD_ONLY acceptance (2026-12-24)

**Status: PRODUCTION_READY; five of five bounded jobs completed and the canary worker is stopped.** Base canonical HEAD: `223fe94a6e82e36384d20aabc30c15b7d2059358`. The selected canonical changes, tests and this acceptance record are published together.

- Fixed `mark_download_terminal` parameter ordering: the first CTE argument is now the queue ID, so the queue key is no longer compared with the retryable boolean. The observed PostgreSQL error was SQLSTATE `42883`, `bigint = boolean`. Loguru now emits the original exception, SQLSTATE and traceback. Queue rollback handling preserves the primary write exception if rollback itself fails.
- Targeted `tests.test_download_only_stage4`: 22/22 passed. Existing worker and queue modules were retained; no alternate downloader or recovery path was added.
- The exact manifest `/home/sergey/wip944_download_only_manifest_20261224.json` matched SHA-256 `285f28ee8712e5737d305bdb90af484bbb8cb61c5897d090d7d51046fff927f9`. Queue IDs 379884–379888 completed for procurements 489558 GOLD (2), 489565 SILVER (7), 489190 BRONZE (62), 489564 WOOD (8), and 489387 WOOD (1): 80/80 selected source documents. All 32 deferred links had zero download attempts and zero file rows.
- All 80 selected source files are present, marked COMPLETED, and match their stored sizes. The run produced 834 V5 physical file rows including extracted archive members; zero duplicate physical keys were found. Sixteen selected archives completed through the existing extractor.
- The two jobs whose earlier terminal write had failed were reclaimed through expired-lease recovery and completed. Attempt history contains 89 rows: 80 SUCCESS and 9 SKIPPED reuse results; no failed HTTP attempts or additional retries. Task metrics retain queue wait, network and stage times, bytes and telemetry; 53 telemetry samples were persisted. Total reported network bytes: 3,004,420,921. Previously downloaded files were reused without another HTTP request.
- Runtime files match canonical SHA-256: `queue_repository.py` `09a2430164b9da04f99a66e5be044ef28ccb5ca6a5ba40a3ec9dff39e63dd3a0`; `daemon.py` `2f85b8c67a883c37cfe564aa0527185af3595810f4b7f32d7bda2e170d0f97b3`. Existing limits were retained (`MAX_ACTIVE_DOWNLOADS=4`, start parallelism 1, 5-second start stagger); no parser or category-search call ran. The transient control worker is inactive.

## WIP-9.4.3 - automatic DOWNLOAD_ONLY recovery and telemetry (2026-12-24)

**Status: ACCEPTED; published and synchronized to the inactive runtime.** Base: a94c7011059bc96fbfd74ac3f779c50468cfc396. Published code SHA: d4cf8c5eb8360a538260590f1dfd73fc2149f31c. Scope is the existing stage-4 worker/queue; no mass downloads or parsing were run.

- Existing QueueRepository now caps task attempts (default 3, hard maximum 5), applies exponential retry delay (60 seconds base, capped at one hour), retains task-attempt history and reclaims only expired, admitted DOWNLOAD_ONLY leases inside the same generation/allowlist/manifest/lane fence. A transient per-procurement failure does not block other claims; systemic, queue-write, heartbeat or telemetry-persistence failures stop further claims.
- The existing selector and DocumentRouter remain the source of manifest/runtime selection; SOFT_SKIP remains enabled. Preserve the historical batch manifest unchanged. Reconciliation is 132 downloaded and 3 excluded by current policy: 489418/62580679, 489440/62583184, 489443/62583236.
- The existing daemon sampler now persists each task-scoped sample independently of task and manifest outcome: CPU, RAM, disk I/O rates/free space, network rates, HTTP concurrency, and CRM SELECT 1 latency/error. Task completion metrics keep HTTP attempts/retries/reuse/network time separate from queue wait and full stage duration.
- The three extra task starts in the accepted 25 batch were two retries of 489345 after the RAR grouping defect and one retry of 488920 after same-name, checksum-identical multipart sets were initially isolated by physical source. Both defects were fixed and the batch completed 25/25, 132/132 downloads, 41/41 archive groups; 1,396 physical rows had no duplicate keys. The historical accepted batch was not rerun.
- Validation on S13 as sergey: targeted suites passed 49/49 across test_download_only_stage4, test_stage4_physical_identity, test_stage4_target_selection and test_stage4_supplemental_recovery. Runtime py_compile and exact service import paths passed. Runtime hashes: queue_repository.py 97e6cb51502ab18e09eee0a5416ccbf4d8c4e79f99f310503b829fb7f078a453; daemon.py 035e36f691580e75cc7edf5a741ad26246bc736553d75c3da1f3d95bfd3da7c7; http_client.py 995739667fe43f1b145b965af75974a94289bb87efa473d4d856368211ab6e85. Rollback originals: /home/sergey/wip943-runtime-backup-20261224-cm_2_36z. Unit tender-docs-daemon-open.service remained inactive; no worker was started.

## WIP-9.4.2 - 25-procurement DOWNLOAD_ONLY control batch (2026-12-24)

**Status: ACCEPTED - 25/25 completed; 132/132 selected documents downloaded; 3 excluded by current SOFT_SKIP policy.**
- One standard V5 DOWNLOAD_ONLY worker at a time; RUN_ONCE=1, BATCH_SIZE=1 and the accepted existing parallelism, throttling, backpressure, storage and systemd slice settings are unchanged. No parser, category search, legacy worker, or procurement outside this manifest has run.
- Queue row 379867 / procurement 489345 was retried after the published RAR grouping fix and completed; it reused the saved volumes and extracted 310 members. The batch advanced to 13 completed jobs.
- Pass 14 stopped safely on queue row 379872 / procurement 488920: two physical source records each provided a same-named two-volume RAR set. Every corresponding volume pair has matching SHA-256, but separate V5 source directories prevented the extractor from seeing companions. All eight HTTP transfers succeeded; no other task was claimed after this failure.
- Added a narrowly scoped extraction view for duplicate multipart sets only when every corresponding volume SHA-256 matches and the volume sequence is complete. It copies checksum-proven volumes to a temporary directory per entry point; source records, physical keys and source files remain separate. The updated physical-identity suite passed 9/9 and py_compile passed. Publication, runtime sync, and address-only retry of queue row 379872 are still required before continuing.
- Queue history at checkpoint: 13 COMPLETED, 1 FAILED (379872; attempt_count 1), 11 PENDING, none PROCESSING. No active batch worker.
- Historical checkpoint statement retained in the original run record; final acceptance is recorded in WIP-9.4.3 above. The former 13/25 checkpoint was superseded after the addressable RAR issue was fixed; the historical manifest was not modified.

## WIP-9.4.1 — final DOWNLOAD_ONLY recovery acceptance (2026-12-24)

**Status: accepted, 29/29 source documents available.** This record supersedes the earlier WIP entries that said production dispatch/download was not authorized; those entries remain historical snapshots.

- Exact scope: procurement IDs 329187 (SILVER), 473936 (SILVER), 486451 (GOLD), 486664 (BRONZE), 486242 (WOOD). Manifest: /home/sergey/wip941_exact_supplemental_recovery_normalized_20261223.json; SHA-256 fae0f3ac231cbcd32da3a3e994efe2f70e87be9d801055e1e00c06678783a4ea; internal fence fe9e03d2be36a07dae69308e0e6957a9d82c6f90741b492224d5ac696dc68369.
- Five supplemental V5 DOWNLOAD_ONLY one-shot jobs (queue IDs 379854, 379855, 379857, 379858, 379856 respectively by procurement order above) all completed. All five original jobs remain COMPLETED. Per ID acquired + retained: 329187 7+1; 473936 4+0; 486451 5+2; 486664 3+3; 486242 2+2. No extra source documents selected.
- Exact manifest verification: 21/21 acquisition files are on disk with expected size and V5 physical identity; 8/8 retained records match their approved physical identity. Result 29/29; missing or ambiguous 0. Archive inventory: 18 source archives (11 RAR volumes and 7 ZIP); two multipart RAR sets are complete. Across extraction: 197 unique nested files, 16 repeated members; V5 physical keys and paths are unique across 234 V5 rows, no path collisions. Existing retained files were reused; they were not downloaded again.
- Network metrics for this canary window: 20 successful HTTP transfers, 463,001,296 newly transferred bytes, 372.939 seconds summed network duration, 1.24 MB/s average (about 9.93 Mbps), 0 retries and 0 failed attempts. One saved RAR volume was reused (47,185,920 bytes, no network transfer). Total source-file size including that reused volume: 510,187,216 bytes.
- Queue age from task creation to first start: 35,039.642–35,589.857 seconds; workers claimed immediately when each one-shot began. Per-job elapsed: 486451 71.335s; 329187 92.213s; 473936 20.806s; 486664 20.213s; 486242 10.954s. Active processing total 215.521s, mean 43.104s, median 20.806s, max 92.213s, equivalent to 83.5 jobs/hour of worker time. Wall interval from first start to final completion was 561.100s, equivalent to 32.1 jobs/hour including gaps between one-shots.
- systemd accounted 23.055s CPU total and 3.9 MiB maximum per-job memory peak. Peak disk use, peak network throughput and CRM response latency were not captured by existing canary telemetry and cannot be inferred from aggregate bytes or current state.
- All five supplemental tasks have zero new parser, matcher or category-search results. No parser, category search, legacy worker or next-25 batch was started. Canary units exited; active canary count is 0 and tender-docs-daemon-open.service is inactive.
- Targeted acceptance after syncing existing production network modules: py_compile passed; tests.test_download_only_stage4 passed 11/11.

Canonical/runtime file hashes at acceptance:
`downloader.py` 7b26c857c9d6c34129210a33cfb68ece7a6e7758336491974e6df416798df6eb
`backends/state_repository.py` a9c1a301f0bef5c90eb91f5fe72daea38b0445173dfa4ba633ef489d5bc36bbd
`documentation_links_loader.py` 720fc9cbca0e8268e6981f95756c6ebb503cb27d24123b00fa15fcd0b7a9706b
`http_client.py` 218f26c8b416809fe99e1541c3e1f496192e8a3edd67048bb1f9972dcfa8967a
`concurrency_manager.py` b67a9318995d5f6778938b5cd65ca1dbd31a6688e1088d2d47937476577d01d5
`eis_rate_limit_guard.py` e2414082a53db7c94fcab46dcaf0039bc40835a15caafa9a142fe8149fb7f611
`eis_rate_limit_store.py` 10db45d6d81ebbb0f4e744a3840770fbb33a19e07f9e873fd25d35b8bf31a53d
`http_start_boundary.py` 596d458054d75fa16e330f895f9ca68f40a470cb92de9095e3a7e93b8489113f

The accepted deployment is a coherent set of runtime modules under /opt/tender_documents_research, user sergey. The canonical source now matches these runtime hashes. The 25-procurement control batch remains a separate stage and was not started.


## WIP-9.4.1 — Stage 4 document download recovery

**Status: IN_PROGRESS — sole active WIP.** User-directed scope correction, 2026-12-21/22. The user requires sequential recovery: restore and accept download first, then parsing in a separate authorized WIP. Mandatory category search is removed from the target pipeline. See [PIPELINE_CONTRACT.md](PIPELINE_CONTRACT.md). This supersedes conflicting gates in the parent WIP and historical plans. No production operation is authorized by this documentation commit.

### Inputs and evidence (dated, not live)

- Reuse the existing private S13 manifest `/home/sergey/wip94_recovery_manifest_20261221T1738MSK.jsonl`, SHA-256 `831e8ee96c3f8586e668201a41c1932d36a18cb8fee98ab2d09d6e14535ca148`: 2,857 unique CRM IDs; 2,478 CURRENT opportunity IDs, 387 accepted PRIMARY IDs, intersection 8. Initial dispositions: 1,205 REQUALIFY, 253 REUSE_PRIMARY, 1,018 EXCLUDED, 381 REVIEW_REQUIRED. These are preliminary dispositions, not approved dispatch counts. Verify checksum; recheck only affected IDs and current eligibility.
- Initial download recovery pool: 253 REUSE_PRIMARY IDs. Determine exact subset with current accepted PRIMARY, approved admission, commercial availability and missing/invalid required documents. Retain explicit hold/unknown/no-links dispositions. No new broad inventory or reconstruction of the historical 2,196 cohort.
- Manifest-wide latest queue states: COMPLETED 1,446; SKIPPED_NOT_TARGET 544; NO_QUEUE_RECORD 459; FAILED 305; NO_LINKS 84; PROCESSING 17; SKIPPED_NOISE 2. These are historical task states, not a new queue.
- Previously observed 17 PROCESSING jobs lacked a valid lease; verify current worker activity before retirement. The all-queue FAILED total of 732 jobs / 729 IDs is not the target queue size.
- Published PRIMARY cycle and allowlist: `0b631c1c2fcf6cacc5e24d517c24c5eec8325048` (16/16 focused tests reported). AWARDED timing: `0082fbdc20750fbe068ba59b0b9a3b78eacca103`. Parent checkpoint: `556715810ede80cb4675431c17334db031b713df`. Published recovery selector still restricts source_table to the two OPEN tables; correction for awarded requalification remains deferred to the separately authorized PRIMARY work. Do not start paid requalification in this WIP.

### Implementation scope

1. Reuse canonical S13 development, documented DB/service routes and the existing downloader, link resolver, throttling and persistence. No parallel downloader. Inspect only stage-4 owners and constraints; no monitoring API for read-only data queries.
2. Build the exact stage-4 plan by procurement ID using accepted PRIMARY independently of category opportunities or is_current. No mandatory category_code, category feeder or post_parse_category_jobs. Reuse valid existing documents and do not redownload solely because a local file has been intentionally retired after valid downstream processing. Determine missing work from existing verified document identity, retention, file validity and current document set; ambiguous cases remain REVIEW_REQUIRED.
3. Restore PRIMARY-to-download handoff with bounded idempotent admission. Create an explicit DOWNLOAD_ONLY execution boundary using existing components. The published legacy daemon currently combines download, parsing, matching and evidence; it must not be launched unmodified for this stage. Stop after successful download and durable stage-4 metadata or a recorded error. Do not mark full research completed solely because download completed.
4. Prepare safe queue retirement/switch and rollback for exact target IDs. Verify actual claim/lease contract, constraints, links and producer/worker ownership. Preserve original queue history, assessment history, downloaded files, parse results and evidence. No DELETE/TRUNCATE, blanket FAILED/PROCESSING-to-PENDING reset, or assumed retirement status.
5. Implement and validate in canonical development and isolated staging. Use targeted tests to prove download success, persisted files/metadata, missing links, explicit failure reason, lease release, retry/idempotency, preservation of prior valid artifacts and zero calls to parser, matching/category search, normalization or projection. Do not require full-pipeline E2E.
   Stage-4 timing uses the existing queue `created_at` and append-only `download_attempts.started_at` / `finished_at`, `duration_ms`, result, file and byte fields. Each network attempt remains an individual row; successful DOWNLOAD_ONLY completion snapshots queue wait, wall-clock stage elapsed, network duration, retries, successful/reused/failed attempt counts, file count and downloaded bytes into that queue task's `category_context.download_metrics`. This metadata means download completion only and carries `documents_ready_for_parsing=true`; it does not mark downstream research complete. Summary statistics (mean, median, P95, maximum, procurement throughput and total bytes) require an actual authorized run and are not available from mocked tests.
6. Report exact pool reconciliation: reusable artifacts / needs download / not eligible / review / no links, unique procurement IDs and job/file counts, staging outcomes and proposed bounded production canary with rollback. Publish scoped code and tests, verify full remote SHA. Prepare, but do not execute, production canary until separate user approval. Continue independent work on local blockers.
7. Provide stage-4 counters/evidence for later kiosk integration. Do not modify unrelated paused kiosk work.

### Explicit exclusions and acceptance

Do not restore or investigate category search as a prerequisite. No producer/consumer for post_parse_category_jobs is required. Parsing completeness, normalization and CRM projection are not acceptance gates for stage 4. Stages 5 onward, mass Gonka calls, deployment, production queue/DB/service mutations and unrelated infrastructure documentation are outside scope.

Acceptance requires exact stage-4 dry-run, staging DOWNLOAD_ONLY evidence, safe switch/rollback and published code; then user review of bounded production canary. WIP stays IN_PROGRESS until its own acceptance gates pass. Stop after stage-4 acceptance; stage 5 requires separate authorization.
Construct a fresh, isolated stage-4 validation environment directly from the current reviewed commit of the canonical repository. Use an explicitly separate test database/queue and storage directory, read-only source access and test credentials; verify isolation before starting the runtime. Do not search for, reuse or audit retired staging checkouts. Missing pre-existing staging is not a blocker to constructing this test target. Mocked tests are not runtime acceptance.

### Independent source review — 2026-12-22

The first published implementation used the wrong runtime queue repository and an unclaimed generation, and nested the admission context below the actual claim-gate keys. The reviewed correction routes DOWNLOAD_ONLY to the existing S13V2QueueRepository with an isolated generation, preserves selected backend artifact identity, fences terminal writes by a claim token and records success/failure/no-links timing. The isolated mode disables automatic stale reset and queue-wide retry; it deliberately has no time-based reclaim (NULL lease expiry, explicit reconciliation required before any abandoned claim is retried). This is NOT verified live lease/rollback acceptance. Keep legacy workers paused for stage-4 canary. New tests require execution on S13; no runtime test or production mutation was performed remotely. Verify artifact validity/reuse, all source-link failures, schema and isolated test credentials before canary. Recovery allowlist dispatch and future automatic scheduling remain gated; no inference is authorized. Follow-up source hardening: verify persisted latest accepted PRIMARY before enqueue; preserve errors from individual future/empty archive extraction instead of false partial success; reject capped links or forced reprocessing in DOWNLOAD_ONLY; report actual inserted queue count. These changes still require execution of focused tests and fresh isolated runtime validation on S13.

### User correction — selective acquisition before production canary

Stage 4 is targeted document acquisition, not exhaustive download. The prior resolver count (108 links across the five proposed canary procurements) is not a target-file count. Reuse DocumentRouter, the existing resolver and skip list. Select all identifiable estimates/quantity statements/specifications for construction; technical assignments when needed, and relevant project/supply documents by the existing routing mode. All supported ZIP/RAR archives surviving the existing baseline skip-list are selected for every eligible procurement independently of other selected documents, routing mode and medal. Keep multipart archives together; missing entry volumes require review. GSFX is always selected by extension and its ZIP/XML-container integrity is checked during direct download or reuse, but it is not unpacked as a general archive. Unsupported archive formats (including 7z) remain explicit review items pending implementation; do not claim support. Other opaque files remain deferred. These are initial filename-based acquisition rules, not claims about contents or commercial evidence; no unselected document is labeled useless. Save per-link selection and reasons under category_context.download_selection before HTTP; distinguish SKIPPED_NOT_TARGET from NO_LINKS. Completion covers only selected files. No full-packet fallback or generic top-N cutoff.

2026-12-23 correction after four production canary completions: the new archive policy expands selection and is not retroactive proof of completed coverage. Preserve all prior queue rows and artifacts. Recalculate read-only plans for the five candidates, identify additional archive documents and native estimates; do not reset or redownload completed jobs. Resolve the previously reported archive output/DB identity discrepancy for procurement 486664 before authorizing supplemental acquisition, and verify GSFX inside archives as part of that focused check. Existing GSFX parser extracts XML text only; semantic extraction belongs to stage 5. Before continuing canary, report names/counts selected/deferred and reasons. Validate only changed selector/claim paths in the existing isolated environment; previous HTTP evidence remains historical. Set DOWNLOAD_ONLY_PROCUREMENT_IDS to the exact approved IDs for the canary; every claim is constrained by this parameter. RUN_ONCE processes one claim; a five-ID run requires a bounded sequence of one-shot invocations or an explicit drain wrapper with the same allowlist. Do not expand scope or repeat full staging. Separate user approval still required for production.

### WIP-9.4.1 latest update — 2026-12-23

- Synchronized canonical source to published `2d5364ac0caa515eb045410e8ae89ae3bceedf05`; kiosk-only corrections were then published separately as `656ce0f`.
- Implemented physical-source storage directories and per-archive extraction directories. Multipart RAR volumes with an identifiable entry share one source directory. Nested file identity includes its source archive and relative member path. Content checksums are calculated for nested files and used only for repeat counts; equal hashes do not collapse source attachments. An ambiguous legacy path shared by distinct physical identities fails closed for reconciliation without an HTTP retry.
- Reuse accepts the exact canonical source ID when a legacy physical-key format differs, provided the artifact is valid and its path is not shared across distinct physical identities. Otherwise a saved source remains review/missing; completed queue rows are not reset.
- Current S7-resolver plans for the five accepted canary IDs: 329187 selected 8/19 (7 archive volumes missing); 473936 selected 4/26 (the two same-named pairs have separate source IDs but share one local path per pair; the retained hashes match, but per-source content cannot be reconstructed, so both pairs are held without HTTP); 486451 selected 7/14 (the project ZIP and four RAR volumes missing); 486664 selected 6/45 (three same-named ZIP rows still share one physical path; the retained artifact hash is known but cannot prove three source checksums, so this collision stays held without HTTP); 486242 selected 4/7 (two newly required ZIPs missing; the other two selected files saved). All five existing queue rows remain COMPLETED and no work was enqueued.
- Targeted suite passed 36/36, including distinct-content same-name ZIPs, identical archives, shared multipart RAR volumes, nested GSFX, and saved-file reuse across key-format change. No full staging, parser, category search, legacy worker, or subsequent 25 procurement run occurred.
- Kiosk correction commit `656ce0f` keeps the existing page geometry and separates Moscow-local daily arrivals/completions, accumulated stages, and DOWNLOAD_ONLY generation metrics. The kiosk changes are published; no service restart/deployment was performed as part of this publication.
- Supplemental archive downloads remain unstarted. The next 25 procurements remain held until the 486664 legacy path collision is resolved and the physical-identity correction is accepted.

### Physical identity migration integration — 2026-12-23

- Reviewed and integrated candidate `f15677a41a3785a13172776b54c5cbc349accf51` into the canonical working branch. Preserved the pre-existing uncommitted kiosk, state-repository and downloader changes; the downloader overlap uses the tested conditional call (registered `file_id` for the strict adapter, physical key and source ID for the compatibility adapter).
- The up/down SQL is prepared and passed isolated PostgreSQL tests reproducing the catalogued `document_files` uniqueness and dependent references. The test verifies unchanged historical IDs, file data, FK-linked results/matches and attempt references, and a fail-closed rollback. Direct legacy-key result writers have been changed to physical-key writes.
- The 21-document recovery list is published. This is a migration-preparation state only: production migration was prepared pending live preflight; the later BLOCKED result below supersedes this readiness statement. Production DDL, service changes, downloads and parsing remain unauthorized and unperformed.
- Final integrated revision validation: 12 targeted isolated PostgreSQL/write-fence tests, plus `py_compile` for the affected downloader and state adapters; production readiness remained gated by live preflight and separate authorization; see the later BLOCKED result below.

### Production preflight — BLOCKED (2026-12-23)

- S13 read-only PostgreSQL access succeeded via the approved local administrative route; `public.document_files` owner is `doc_worker`. Both legacy uniqueness constraints remain present. This confirms read-only access, not DDL authority.
- Operator reports 6,228 groups of duplicate physical keys. Confirm the exact grouping used by the up migration, not a global key count. Do not apply the current up SQL, remove constraints, reset queue rows, merge file rows or rewrite historical keys blindly.
- Code evidence at `2d5364ac0caa515eb045410e8ae89ae3bceedf05`, downloader archive member registration: `canonical_source_document_id=None, physical_download_key=phys_key`. Distinct archive members could share the parent physical key by design. This is a plausible source of historical collisions, not proof of the composition of all 6,228 groups.
- Run only `tender_documents_research/database_work/20261223_document_files_physical_collision_readonly.sql` to classify the exact migration-key groups by artifact generation, canonical ID presence and paths. Preserve all historical document_files IDs, results, matches and attempts. The output is evidence for choosing a safe scope; a group with one canonical ID and other NULL canonical IDs is only archive-lineage compatible, not proof of parent/member lineage or duplicate bytes.
- If the collisions are historical, prefer a versioned strict artifact identity namespace and explicit verified reuse/mapping rather than globally rewriting historic keys; alternatively prepare a lossless proven key migration. No schema or artifact-generation change is authorized by this record. Existing tests 12/12 remain accepted for their tested scope, not proof that the real dirty dataset satisfies the proposed global unique index. Seven reported running workers, backup readiness and DDL authorization remain unresolved.
- No production changes, supplementary downloads or next 25. The independent commercial classification must not be blocked by this issue.

### V5 scoped identity candidate — isolated acceptance (2026-12-23)

- Live collision classification: all 6,228 groups (82,434 file rows) in S13_V4_EXHAUSTIVE_CONTEXT, 5,495 one canonical with NULLs, 708 multiple canonical, 25 no canonical. The global physical uniqueness migration is superseded; preserve every historical row.
- Review revision 2f7004aa019497279982771964e22300be5e0d66: S13 reports 13/13 physical-write-fence and 11/11 download-only tests passed. V5 migration preserves legacy uniqueness by partial indexes and requires physical keys for the V5 namespace. The queue generation remains S13_V2_DOWNLOAD_ONLY. No production change.
- Acceptance update 2026-12-23: branch fix/wip941-exact-supplemental-recovery at 05917da89dcc16bab2252c6a5614a7da664febd2 passed targeted selector tests 10/10. Read-only live acceptance confirmed all 21 exact acquisition identities (including all four previously deferred documents for 473936), eight retained document_files records and five original COMPLETED tasks. Normalized private plan: /home/sergey/wip941_exact_supplemental_recovery_normalized_20261223.json; SHA-256 fae0f3ac231cbcd32da3a3e994efe2f70e87be9d801055e1e00c06678783a4ea. No production changes.

### Source identity review — S7 privilege blocker (2026-12-23)

- Source resolver review branch `fix/wip941-v5-source-identity`, SHA `0efe422f2d247ac4cd19ffe06604f60ed993f99f`, passed the reported 6/6 targeted tests and is included in the accepted supplemental recovery integration.
- The finalized source identity manifest contains 21 exact V5 acquisition identities and eight retained artifacts with prior SHA evidence. The accepted normalized recovery plan preserves historical physical keys for the retained files.
- S7 resolver access is confirmed and documented in docs/PROJECT_OPERATING_RULES.md; the approved existing reader has SELECT on the four resolver tables. Do not repeat access discovery.
- The authorized narrow S7 grant and verification are complete. The exact supplemental recovery acceptance used the existing V5 resolver and router; no alternate resolver or access route was created.
- The S7 access blocker is resolved. The accepted supplemental recovery code is integrated and published; production DDL, dispatch, downloads and parsing remain unauthorized.

### Accepted integration — production readiness only (2026-12-23)

- Canonical integration SHA 19b4e0b4cba1f1e935edc8de76dc76563bc4b353 verified in GitHub. The exact supplemental plan passed live read-only acceptance (21 acquisition + 8 retained, five original completed tasks, no extras). No production writes or deployment.
- Next action: targeted production readiness preflight only, per the final section of docs/WIP_9_4_1_PHYSICAL_IDENTITY_MIGRATION.md. Do not repeat accepted source reconciliation, S7 access discovery or isolated tests. Production backup execution, writer stop/drain, deployment, migration, dispatch and parsing are separate authorization gates.

### Production operation routes — missing capability checks (2026-12-23)

- Latest operator preflight supplied stop candidates only; no backup, deployment, enqueue or DDL performed. Existing admin read-only psql connection remains confirmed; backup tool permission, actual writer inventory, deployment file mapping and trusted producer invocation remain unverified. Do not declare READY without evidence.
- Use [S13 production operation runbook](WIP_9_4_1_S13_PRODUCTION_RUNBOOK.md). It specifies exact proposed backup/DDL commands, bounded capability checks, reuse of existing hash-pinned deploy helper and existing producer. The user must explicitly authorize production execution A–E; F dispatch remains separate. Do not repeat generic preflight or accepted source work.

### Production transition A–E — AUTHORIZED (2026-12-23)

Operator explicit approval received 2026-12-23 for WIP-9.4.1 production transition A–E in this runbook, at documentation revision 47bcf3591911060a60c512db7a9bc5f3b91ad174 and accepted application revision 19b4e0b4cba1f1e935edc8de76dc76563bc4b353. Scope includes one-time administrative capability checks, relevant admission/timer pause, writer drain/stop, verified database backup and isolated restore rehearsal, exact hash-pinned accepted-file deployment, reviewed V5 up migration and post-migration integrity verification (matching down rollback only if needed and compatible). No extra approval between passed gates. If a prerequisite fails, stop dependent operations and report concrete evidence; preserve unrelated work and data. No schema changes outside reviewed migration, new roles or grants, credentials changes, sudo configuration, queue insertion, HTTP downloads, parser, ordinary worker restart, or unrelated service changes. F remains explicitly unauthorized. Finish with all affected writers safely stopped and report actual service state, backup/restore evidence, deployed hashes and schema verification. Permission is not evidence of successful execution.

Use docs/WIP_9_4_1_S13_PRODUCTION_RUNBOOK.md. This supersedes earlier preparation-only/no-production language solely for the exact approved transition. Production execution not yet reported.

### Production transition partial — targeted continuation (2026-12-23)

A/B accepted; backup exists and four restored table data fingerprints/counts/ranges match. C schema catalog mismatch details missing; D four dirty resolved runtime files blocked exact deployment; E not run. The seven workers and three timers remain stopped per operator report. See the final continuation block of docs/WIP_9_4_1_S13_PRODUCTION_RUNBOOK.md. Resolve only those two blockers, then finish the existing A–E authorization if all gates pass. No full data restore repetition without new evidence, no destructive runtime sync, no enqueue/download/parse or unauthorized restart. Production downtime is active, prioritize bounded resolution.

## Paused work

- **WIP-9.4 — PAUSED / PARTIAL.** Parent restart plan and published components remain preserved. [Historical plan](WIP_9_4_CONTROLLED_RESTART_PLAN.md). The missing category-search implementation and whole-pipeline acceptance gates in that plan are superseded for WIP-9.4.1. Historical 2,196 mismatch, review cases, awarded selector fix and later-stage reconciliation are backlog, not stage-4 blockers.
- **WIP-GOVERNANCE-04 — PAUSED / PARTIAL.** Preserve infrastructure documentation progress; do not resume without explicit authorization.
- **WIP-9.3.2-KIOSK — PAUSED_BY_USER / PARTIAL / NOT_ACCEPTED.** Preserve historical kiosk evidence. The separately requested monitoring correction was published in `656ce0f`; this does not accept or deploy the paused WIP.

## Closed work

- **WIP-GOVERNANCE-02 — CLOSED.** Published governance commit `3f9390e618aca7a2c048d7f53349bbb2f9cb8ecb`; prior verified documentation. Production-installed kiosk SHA remains unverified.

## Later recovery order (not authorized now)

Stage 4 download → stage 5 parsing/content extraction → structuring/normalization → commercial object/card projection. Mandatory category search is excluded. Preserve historical category data. No subsequent stage is authorized by this WIP.
