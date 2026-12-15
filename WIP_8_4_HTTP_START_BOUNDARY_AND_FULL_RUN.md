# WIP-8.4 shared HTTP start boundary and cohort resume

Status: PARTIALLY_COMPLETED_AT_REQUESTED_BOUNDARY. Base bc8ea8899048b5914cf8202515346c6493de510f.

## Shared runtime correction

The installed S13 runtime contains newer EIS Guard integration than the canonical historical subtree. No old Git module replaced an installed module. The canonical change consists of a small transport helper, a hash-pinned minimal runtime patch, candidate preparation, deployment and rollback tools. Exact installed diff and SHA-256 are in docs/diagnostics/wip8_4/http_boundary_runtime.patch and http_boundary_manifest.json. Backups: /data/tender-documents/wip84-20261215/http-boundary-backup.

The existing PostgreSQL download_throttle row is locked immediately around each HTTPAdapter transport hop, including proxy, HEAD and redirects. A full existing stagger is observed after obtaining its row lock; the lock lasts through response headers and is released before streamed bodies. This also protects against rollback after process death. Existing advisory concurrency slots, Guard state and telemetry remain shared. Both clock_timestamp() calls are retained. No schema changes or independent limiter were introduced.

## Validation and deployment

Targeted PostgreSQL tests passed with no EIS network requests and no production writes. Tests cover separate processes, a six-second post-admission delay, advisory/row/occupied-slot waits, direct/proxy/HEAD/redirect/fallback/retry exceptions, process termination, unavailable PostgreSQL/limiter and zero transport calls on failure. Real loopback HTTP arrivals were 5.096535556 seconds apart while seven-second bodies overlapped. All interval assertions use >=5 seconds with no downward tolerance. Evidence: transport_boundary_tests.json.

All nine previously active document workers and the active probe timer were stopped; shared advisory locks were confirmed absent. Only the prepared three file changes were applied. A cached native claim produced no HTTP and was not counted as network validation. The explicit two-URL canary then returned HTTP 200 twice, 562298 bytes, with a 5.440601118-second interval at plaintext HTTP header send into TLS sockets, independently of admission timestamps. Proxy/fallback/retry/redirect branches were covered by no-EIS tests, not falsely claimed as exercised by this live direct-only canary. An initial canary script import failed before any network call and was corrected.

Original active/inactive consumer states were restored exactly, including leaving the probe service inactive. Limits remain 4 active downloads, 5000ms stagger, download parallelism 2, start parallelism 1, two-second delay, three retries and the existing 5-CPU background slice. No limiter counters/state/incidents were reset. Deployment and canary evidence: http_boundary_deployment_canary.json.

Rollback: stop the same current consumers, verify no experiment worker or native consumers remain and shared slots are released, then run sudo -n python3 scripts/wip84/deploy_http_boundary.py rollback on S13. It verifies installed hashes and restores original backed-up bytes/ownership/modes, removing only the newly added helper. Restore only previously active units from consumers-before.json. Keep consumers stopped if rollback is partial; never run mixed versions.

## Existing cohort

The same isolated database and 484 queue records are resumed; previous files and original 275 rows are retained. No cohort creation, DeepSeek qualification, acceptance replay, normalizer or category scoring was run. Missing source lifecycle evidence remains UNKNOWN in experiment metadata; production classification is unchanged. The production weighted claim algorithm is preserved; final evidence will report actual ordering and any DIRECT_SUPPLY priority discrepancy.

The 484-item run remains partial; see the graceful-boundary record below. This document does not declare 484 completed. Final counts, timings, errors and claim sequence follow when terminal states are reached.

## Resume checkpoint (not final acceptance)

The published fix commit is 5717fe193b3861f2f3ccb0dd167371502d1b9cac; S13 and GitHub full SHAs matched. The subsequent native worker is still running. All original 275 rows match field by field and all seven original file SHA-256 values match (preservation_after_resume.json).

A native resume discrepancy is exposed rather than hidden: the previously unpacked procurement 312 returned no newly extracted archive members and became FAILED/DOWNLOAD_FAILED after native retries, despite retained files. No global requeue or cleanup was performed. The weighted scheduler uses medal weights 5:3:2:1, so it interleaves bands rather than draining GOLD first. Its selection code contains no DIRECT_SUPPLY tie-break; all 484 cohort priority_score values are 10, with the actual claim evidence retained. No medal bonus was added.

Downloaded volume is reported separately from retained file metadata, which also includes extracted archive members. Native production file telemetry is attributed using experiment time and cohort URL hashes; identical URLs requested concurrently by other consumers cannot be uniquely attributed. Historical spans between worker invocations include pauses and must not be presented as active benchmark duration.

## Commercial admission and reuse limitations

This fixed historical experiment is not a screen for commercial relevance today. All 484 queue lifecycle values are UNKNOWN. The preparation adapter supplied planning_context_only opportunities with commercial_state=OPEN to exercise native document admission; that value is not evidence that these procurements were open on the historical date. Missing lifecycle facts must not be interpreted as confirmed commercial eligibility. OTHER exclusions and no-link outcomes are distinct from lifecycle acceptance. This limitation prevents claiming equivalent commercial filtering to production.

The preparation reused 18 original files from production by procurement ID, URL hash and filename; it did not import all completed production parser outputs. Native resume redownloaded the seven preserved originals in task312. Thus zero duplicate downloading/parsing is not established, although original bytes and rows remain intact. No deduplication or commercial-classifier changes are authorized by the shared limiter fix.

At approximately 22 minutes after resume, 11 tasks had terminated and 401 remained active/waiting. Linear remaining ETA was about 13 hours; excluding the observed 938-second heavy task gives about 4 hours. This is a small-sample range, not a completion commitment or experiment time limit.

## Graceful boundary for WIP-8.4.1

The active native worker completed queue task 249 for procurement 488299 (parse/extract and result persistence both succeeded; estimate rows were persisted) before the existing ROOT/WIP STOP sentinel prevented the next cycle from claiming work. No queue reset or artifact cleanup occurred. The transient unit exited after STOP with status 1; it is inactive. The temporary STOP file was removed after exit.

WIP-8.4.1 handoff: current task completed at safe boundary on 2026-12-15. All accumulated queue, files, extraction rows, parser results and telemetry remain in the isolated run.
