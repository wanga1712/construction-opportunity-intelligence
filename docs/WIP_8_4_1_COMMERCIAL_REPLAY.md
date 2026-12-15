# WIP-8.4.1 ? PRIMARY commercial replay (2026-12-15)

This is a retrospective controlled experiment using the existing 484-record `primary_qualification.v2` cohort (manifest SHA-256 `2f3baf91c7121d3169f1a4f3cc27b94438f9f9d04ec495cbdc5b35fef5ebcb14`). The existing `crm-v3-daily-medal-reevaluation` logic ran at controlled UTC 06:00 for each replay date. No production rows were changed and no AI calls were made.

## Daily distribution

Historical lifecycle state is UNKNOWN for all 484 records from Dec 3 through Dec 14 because S7 has current source partitions but no dated lifecycle transition/deadline-change journal. Dec 15 is a read-only current snapshot. The medal counts below remain the immutable initial DeepSeek medals on every date.

| Date | GOLD | SILVER | BRONZE | WOOD | Current relevance | Not current | UNKNOWN lifecycle |
|---|---:|---:|---:|---:|---:|---:|---:|
| Dec 3?14 (each date) | 10 | 156 | 41 | 277 | UNKNOWN | UNKNOWN | 484 |
| Dec 15 | 10 | 156 | 41 | 277 | 79 | 342 | 63 |

Dec 15 detailed commercial state: 79 OPEN_WINDOW, 336 SUBMISSION_CLOSED, 63 WAITING_SOURCE_OUTCOME, 6 AWARDED. Relevance is a separate dimension: CURRENT 79, NOT_CURRENT 342, UNKNOWN 63. Of the 342 NOT_CURRENT, 336 are still physically in an OPEN source partition but their current submission deadline is past; that does not prove trade completion, cancellation or award.

## Replay results and limits

- Evaluations: 6,292 total; 5,808 historical UNKNOWN events and 484 current snapshot events.
- Medal changes: 0. Original medal immutable; PRIMARY current medal remained equal to initial medal.
- Relevance lost: 342 current snapshot rows. Historical dates cannot be counted reliably.
- Contour transitions: 0 demonstrated. S7 status partitions do not provide dated transitions and no PRIMARY contour-transition policy was identified.
- Object-project potential: retained for post-submission lifecycle states; WOOD is not a permanent exclusion.
- Document priority changes: 0 because the medal did not change. Queue was not reset or resumed.
- Documents still needing processing: not yet reconciled against the isolated document DB in this stage.
- Existing approved PRIMARY medal-decay rule and numeric minimum-window threshold: absent. No V3 category numeric score was transferred to PRIMARY.
- Repeat work or economics: no downloads or parsing were run, so no additional files, parsed results, estimate rows or worker time were consumed. Quantified savings are unavailable until queue/reuse reconciliation.

Full row-level experiment output and S7 facts are retained outside the source checkout under `/data/tender-documents/wip84-20261215/commercial-replay/` (`wip841_primary_replay.json`, `wip841_s7_snapshot.json`). The work preserves all existing WIP-8.4 documents, parser results, estimate lines and metrics. Do not start mass document processing before the commercial result and queue reconciliation are complete.
