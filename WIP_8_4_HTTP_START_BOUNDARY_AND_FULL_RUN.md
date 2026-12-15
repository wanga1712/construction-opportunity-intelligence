# WIP-8.4 shared HTTP start boundary and cohort resume

Status: RUNNING. Base bc8ea8899048b5914cf8202515346c6493de510f.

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

The full run is in progress; this document does not declare 484 completed. Final counts, timings, errors and claim sequence follow when terminal states are reached.
