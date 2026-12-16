# WIP-9.2 ? production acceptance and S13 kiosk audit

Snapshot window: 2026-12-16 08:18?08:25 MSK; physical screenshot captured 08:23:48 on the S13 1920?1080 display. PRIMARY was not stopped. The kiosk/dashboard were updated in place; the existing fullscreen launcher and display settings were retained. No document units or jobs were started/stopped, no lifecycle rules changed, and no new AI calls were made.

## PRIMARY Gonka

Baseline workset at cutover: 236. First runner start: 2026-12-15 20:37:34 MSK. The database has 238 distinct successful procurement IDs, with 238 latest successful outcomes: PASS 207, REVIEW 31, INVALID 0. Original medal distribution: GOLD 13, SILVER 115, BRONZE 33, WOOD 77. Procurement character: OBJECT_PROJECT 147, DIRECT_SUPPLY 42, DESIGN 28, OTHER 21, UNKNOWN 0. Recorded successful model time totals 3,741.548 seconds; mean 15.655 seconds; successful-result span about 10.1 hours, or approximately 23.5 unique records/hour. Recorded total tokens: 445,491. Last successful model response: 2026-12-16 06:53:15.938 MSK.

CRM creation time gives 236 records created before runner start and 2 after it. This separates initial versus later records only by creation timestamp: no immutable launch manifest exists, so it cannot prove exact admission membership at launch. Production assessment storage contains 239 SUCCESS rows and 1 FAILED row across 238 unique IDs. One ID (37222) had a first HTTP 404 with no usage and later succeeded. Another ID (489391) had two successful assessments, one additional billable repeat. Thus 2 IDs have repeat assessments, transport failures=1, duplicate successful requests=1. The earlier WIP-9.1 zero-duplicate statement is corrected here.

At snapshot: current admitted workset 163; completed in current eligible set 163; remaining 0; pending/in-flight 0; timer active. There are 75 assessed IDs outside the current eligible set. They fail current actionability/minimum remaining-window query; this alone does not mean that they were awarded, closed, or commercially lost. The 236 baseline is not inferred from assessment row count.

## Former kiosk values 9 / 2 / 0

The former `9 handlers` was a static/installation-style service count, not a live process count. The live snapshot confirms 9 active of 9 document workers. The former `received 2` came from CRM rows created today (1 44-FZ and 1 223-FZ in the old flow card), not distinct S7 source insertions. The former `commercial selection 0` was V3/category today activity, not the PRIMARY Gonka workset. The updated S7 block therefore reports the latest successful sync and its row counters, while explicitly showing daily unique new/updated as UNKNOWN because no durable S7 event journal exists. Latest successful sync: 2026-12-16 06:52:22.528 MSK; job row counts processed=17,531, updated=17,526; reported job errors=0; current admitted count=163. These cumulative/job counters are not daily arrival counts.

## Physical kiosk and matched snapshot

The physical monitor runs the existing `s13-kiosk.service` launcher, which starts Firefox fullscreen at `http://127.0.0.1:8897`; `s13-dashboard3.service` serves the page and `/api/metrics`. It reads the live dashboard runtime and PRIMARY assessment data. The doc status now derives active units from live systemd service state, distinguishes active/waiting/stopped/error, and displays queue counts separately. At screenshot time: 9 active/9 workers, pending=0, processing=17, failed=732. Other database queue states at the same audit: completed=10,723; no links=5,353; skipped noise=18; skipped not target=45,990. These 17 in-progress tasks pre-existed the kiosk change. The screen does not trigger document processing.

The 1920?1080 screen has six fixed panels and no scrolling. It reports CPU/RAM/GPU/temperature/disk/load and top processes, with the current snapshot label. Evidence: `docs/evidence/wip92-physical-kiosk.png`.

S7 panel: latest successful sync and job counters; daily unique inserted and updated procurement counts are UNKNOWN. PRIMARY panel: active timer, eligible workset, successful unique result counts, remaining, status breakdown, error/repeat indicators, original medals, procurement character, mean model time, tokens, last successful response. Lifecycle panel separately shows open submission=358, commission=890, waiting outcome=7,357, awarded=17,573, closed/cancelled=0, unknown=5,366. These are current CRM lifecycle totals, not daily transition counts.

## Resources and CPU

S13 CPU is an 8-core Intel i7-2600K with an existing 84% cap (42% minimum, turbo disabled). Paired API snapshots at 08:25:26 and 08:25:30 reported CPU 1.8% and 5.4%. Top processes included Immich (~9.9% of one core), `crm-v3-learning-observer.service` (~5%), Firefox kiosk (~5%), and the dashboard process (~1.5% at the sample). CPU/GPU utilization, RAM, temperatures and disks are shown live on the kiosk; no process was terminated.

Transient screenshots during dashboard and browser reload showed CPU up to 83% in the dashboard/Firefox and a PostgreSQL worker. These are point samples around an expensive full metrics collection/refresh and Firefox repaint, not evidence of Gonka local inference. Gonka inference is external. Kiosk query collection took 422?879 ms in paired samples; the PRIMARY helper's own SQL is cached for 30 seconds. Nine document workers are active and 17 tasks were processing; this workload is also present. The paired later sample returned to 1.8?5.4% total CPU.

## Lifecycle audit and follow-ups

`projection_writer.py` maps both 44-FZ and 223-FZ source tables for OPEN (`reestr_contract_*`), WAITING_SOURCE_OUTCOME (`*_commission_work`), AWARDED (`*_awarded`), and terminal outcomes (`*_completed`, `*_unclear`, and 44-FZ `*_unknown`). CRM stages are `torgi/submission_open`, `commission/commission`, `razygranye/awarded`, and `commission/terminal_no_result`. Source identity includes source IDs/table and contract number; lifecycle merge preserves the highest stage. 44-FZ and 223-FZ commission and award mappings exist.

Known coverage gap: `FULL_AWARDED_HISTORY_IMPORTED=False`; award/terminal history is not guaranteed as a complete backfill. Physical table changes can lose identity when source IDs change and a stable contract number is absent or not reconciled. This can prevent a complete lifecycle transition audit. WIP-9.3 should establish deterministic identity reconciliation and verify the commission buffer for both laws against S7 history.

Objects after the submission deadline are not equivalent to direct supply losing all commercial potential. Current retention rules distinguish direct-after-end and object-without-award grace expiry (`REMOVE_OBJECT_NO_AWARD_AFTER_35D`). However, the document/research queue still relies on V3 current authority/research eligibility; an explicit guarantee that an object whose pre-award document work was not completed re-enters after award was not found. Existing document identity, downloads, parse generations/results, and estimates must survive any re-entry. WIP-9.4 should define that route and post-award PRIMARY policy. No post-award AI qualification or paid calls were performed in WIP-9.2.

## Units and changes

Verified active after kiosk deployment: `s13-dashboard3.service`, `s13-kiosk.service`, `crm-ai-assessment-runner.timer`. The existing PRIMARY timer remained untouched. Nine `tender-docs-*` workers remained active; this WIP neither activated nor stopped them. Legacy PRIMARY was not started.

Changed repository files: `deploy/s13/kiosk/install_wip92.py`, `deploy/s13/kiosk/s13_kiosk_main.html`, `deploy/s13/kiosk/s13_kiosk_wip92_metrics.py`, this report, and `docs/REFACTORING_PLAN.md`. Production kiosk backups are under `/var/backups/s13-kiosk/`.
