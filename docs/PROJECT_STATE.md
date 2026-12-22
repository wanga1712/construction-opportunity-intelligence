# Project state — dated evidence snapshot

Snapshot basis: repository documentation available 2026-12-20; most recent supplied quantitative checkpoint is 2026-12-18. These are historical independent storage counts, not a verified sequential funnel and not live metrics.

| Indicator | Reported 2026-12-18 |
|---|---:|
| Unique CRM IDs | 31,674 |
| 44-FZ / 223-FZ | 19,526 / 12,148 |
| CURRENT opportunities | 6,907 |
| IDs with CURRENT opportunities | 2,478 |
| Categories in CURRENT opportunities | 12 |
| Document queue COMPLETED procurement IDs | 10,690 |
| Completed parsing procurement IDs | 10,974 |
| IDs with estimate rows / estimate rows | 3,094 / 4,781,556 |
| IDs with confirmed category facts | 524 |
| IDs with completed normalization | 1,078 |

## Verified locations

Development: /opt/construction-opportunity-intelligence on S13. Production CRM: /opt/CRM_Streamlit. Staging is WIP-specific and must be built from the reviewed canonical revision with isolated test resources. Document runtime: /opt/tender_documents_research. This snapshot does not claim current deployed revision or service health; no production inspection was performed as part of this governance change.

## Known gaps from latest kiosk continuation record

- WIP-9.3.2 kiosk is partial and not accepted; complete inventory and recovery manifest accounting remain open.
- Adaptive 15-minute monitoring is not fully accepted; do not change schedule in this WIP.
- PRIMARY-to-document handoff requires investigation.
- Lifecycle synchronization was disabled in the last verified report; dry-run proposed 702 commercial-state transitions.
- 223-FZ median-duration implementation and user-facing commercial availability are not verified/reconciled.
- Commercial requalification has not started.
- Historical WIP record corrects an earlier residual arithmetic claim; missing history is UNKNOWN, not zero.

Last reported kiosk deployment revision: e3e0144d71b2d13581920f4ca7b95b642d865598. Governance commit: 3f9390e618aca7a2c048d7f53349bbb2f9cb8ecb. The actual installed production SHA requires a separate check when kiosk work is explicitly resumed; it is not established by these reports. Current authorized work is WIP-GOVERNANCE-04 (unified infrastructure documentation). WIP-GOVERNANCE-02 is closed. Stopped work is WIP-9.3.2-KIOSK.
