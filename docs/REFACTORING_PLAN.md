# План рефакторинга CRM Streamlit

> **Governance:** CURRENT_WIP.md определяет текущую разрешённую работу. PROJECT_STATE.md содержит фактическое состояние проекта. REFACTORING_PLAN.md является историческим журналом. Исторические записи CURRENT WIP не разрешают возобновление соответствующих задач.

Исторический журнал фактически выполненных работ и решений. Текущую разрешённую последовательность определяет CURRENT_WIP.md; фактическое состояние отражает PROJECT_STATE.md. Этот журнал не является источником текущей авторизации.

## Исторические правила ведения (не переопределяют AGENTS.md и ARCHITECTURE_RULES.md)

Ниже сохранены правила, действовавшие при ведении журнала. Если они расходятся с текущими AGENTS.md или docs/ARCHITECTURE_RULES.md, применяются текущие инструкции; исторические правила не требуют запускать тесты или начинать следующий этап сами по себе.


- Статусы: `[ ]` не начато, `[~]` выполняется, `[x]` выполнено, `[!]` заблокировано.
- За один цикл выполняется только один этап.
- Пункт отмечается выполненным только после проверки.
- Перед началом следующего этапа требуется явное решение пользователя.
- Размер рабочего Python-модуля: до 300 строк — желательно; 300–450 допустимо при цельности; свыше 450 требуется записанное объяснение или декомпозиция.
- Изменение поведения сначала фиксируется тестом или явно записанным ожидаемым результатом.

## PRIOR WIP-8.4 (2026-12-15)

**[x] CLOSED AS PARTIALLY COMPLETED at requested safe boundary.** HTTP transport boundary work and full native 484-cohort run remain incomplete. The existing worker was allowed to finish queue task 249 (procurement 488299; SILVER), including parse/extract and result persistence; the existing graceful STOP check then exited before another claim. No queue reset or artifact cleanup occurred. Existing cohort, downloaded files, parser results, rows and accumulated telemetry were retained. Worker is inactive. Local commit `0095d4817649e17edaaddf4040d49bd73c13aefa` records the boundary; push is blocked because the configured GitHub key is read-only.

## PRIOR WIP-8.4.1 (2026-12-15)

**[x] CLOSED AS A PARTIAL EXPERIMENT; full cohort lifecycle replay remains limited by source history.** Existing isolated 484 cohort and saved `primary_qualification.v2` manifest (SHA-256 `2f3baf91c7121d3169f1a4f3cc27b94438f9f9d04ec495cbdc5b35fef5ebcb14`) were passed through the existing `crm-v3-daily-medal-reevaluation` logic at controlled UTC 06:00 for 2026-12-03..15: 6,292 PRIMARY evaluations, zero medal changes, zero Qwen calls. PRIMARY does not require `category_code` or numeric score and leaves original DeepSeek medal immutable. The existing bot now has an explicit PRIMARY branch; `score=None`. Category V3 behavior remains on its existing path.

S7 was queried through the existing effective document runtime, in a read-only transaction. Procurement number matched all 484 rows to current physical source partitions: 415 OPEN, 6 AWARDED, 63 WAITING_SOURCE_OUTCOME. The source has no dated lifecycle transition or deadline-change journal. Therefore 2026-12-03..14 are replayed as UNKNOWN for all 484/date (5,808 events), and the S7 snapshot alone informs 2026-12-15 (484 events): 79 OPEN_WINDOW/CURRENT; 336 SUBMISSION_CLOSED/NOT_CURRENT; 63 WAITING_SOURCE_OUTCOME/UNKNOWN; 6 AWARDED/NOT_CURRENT. The 336 are current open-partition rows whose submission deadline is past; that is not evidence of award or cancellation. Medal distribution remains GOLD 10 / SILVER 156 / BRONZE 41 / WOOD 277 on every date. OBJECT_PROJECT potential is retained after submission/outcome. No source-contour transition was invented.

The approved PRIMARY quality-medal decay rule and a numeric minimum commercial-window threshold do not exist in current executable policy; these are explicit runtime gaps. The bot therefore preserves PRIMARY medals and reports current submission relevance separately. Document queue priority changes are zero (medals did not change); document queue was not reset or resumed. Queue remaining-work count has not yet been reconciled. Existing WIP-8.4 documents, parsing results, estimates and metrics remain preserved. Replay artifacts: `/data/tender-documents/wip84-20261215/commercial-replay/wip841_s7_snapshot.json` and `wip841_primary_replay.json`. This is a retrospective controlled experiment, not a claim about historical operational decisions. No production writes, AI calls, or mass document processing occurred. Report: `docs/WIP_8_4_1_COMMERCIAL_REPLAY.md`.

## CURRENT WIP-9.3 — восстановление пропущенного периода и остатков (2026-12-16)

**[~] Частичная сверка завершена; безопасное восстановление document workset заблокировано несогласованностью live feeder и повторного чтения.** S7 читался только через утверждённый read-only runtime. Канонический sync завершился 16 Dec 12:02:24 MSK, CRM проекция содержит 31,544 ID. Числа открытых записей совпали: 10,840 по 44-ФЗ и 2,241 по 223-ФЗ; отсутствующие открытые CRM записи не доказаны. Не импортировались исторические awarded/unclear разделы.

S7 не предоставляет надёжную дату публикации и полный lifecycle event history. `updated_at` отражает изменение строки, не публикацию. `contract_registry_identity` содержит только 223-ФЗ (124,251 уникальных registry numbers); для 44-ФЗ эта authoritative identity отсутствует. Поэтому cohort по дате публикации и физические перемещения для 44-ФЗ остаются UNKNOWN. Восстановленный прошлый остаток на полночь также UNKNOWN; киоск не менялся, его принятую компоновку сохранили.

Сохранён защищённый point-in-time recovery manifest для 31,544 CRM ID (`/var/lib/crm-system-health/wip93/recovery-manifest-20261216.jsonl`, mode 0600; генератор `scripts/wip93/build_recovery_manifest.py`): 120 открытых допущенных закупок требуют сверки effective PRIMARY; 229 требуют проверки документной материализации, без вывода о числе новых скачиваний; 8,220 ожидают outcome; 17,255 awarded-объектов сохранены для будущего этапа. Доказуемая глубина и stage timestamps, CRM lifecycle snapshot, document/parser/category/normalization totals и разрыв очереди описаны в `docs/WIP_9_3_RECOVERY.md`. 17 PROCESSING не имеют живого lease/heartbeat; девять active document units не подтверждают фактическую работу заданий. 732 исторические ошибки не переотправлялись.

Исторический read-only snapshot 16.12 показывал 163 кандидата и 8 jobs; это не является текущим числом. 17.12 установлено, что production unit имел `FACTUAL_FEEDER_DISCOVERY_IDS` из отдельного WIP-18 canary, но старый код применял его глобально. Без canary текущий read-only набор — 110 строк: 3 current-opportunity и 107 discovery. Исправлен установленный feeder overlay: allowlist ограничивает только discovery, не затрагивая обычные текущие возможности; невалидный список закрывается fail-closed. При точной конфигурации сервиса допустимо 4 записи (3 current-opportunity + 1 discovery), все уже имеют COMPLETED; 106 discovery корректно удержаны активным canary. После перезапуска только feeder сообщил `DISCOVERY_CANDIDATES_HELD_BY_CANARY`, admitted=0, queue depth до/после=0. Повторных скачиваний, парсинга и новых заданий не возникло. Основа production-файла SHA-256 `ece4a4c80c625b5d379400c3e48f8ddca19c8309b69e22c570465c93d5c9ba63`, исправленный файл `25766b93cdf8d8289935d1958b52f6d6cbfa5574734b61cdebadb1d280cc4cb5`; резервная копия `/opt/CRM_Streamlit/backups/wip93_20261217_094500/factual_feeder.py`; overlay сохранён в `deploy/s13/patches/`. Массовый feeder запуск и изменения очереди не выполнялись. WIP-9.3 остаётся частичным: 106 discovery за границей canary, lifecycle gaps S7 и downstream документная очередь требуют отдельных продолжений.

**Дополнение 17.12.2026 — HOTFIX WIP-9.3.1:** физическое разрешение и viewport ранее были подтверждены 1920×1080, DPR=1; их повторная проверка не выполнялась. Сравнение staging/live показало согласованную геометрию DOM и стилей, панели в границах viewport, scroll=0, без CSS transform/zoom. Причина фактического смещения — нестандартный page scale профиля Firefox. Ctrl+0 вернул штатный масштаб; весь снимок рабочего стола и отдельный захват страницы показывают заполненную воронку, hardware, CRM, commission buffer и footer без обрезки; данные обновляются. HTML/CSS и работающие сервисы не менялись. Снимок рабочего стола `wip931-ctrl0.png` сохранён в операторском workspace. HOTFIX восстановлен; косметическая адаптация не блокирует WIP-9.3. Backup исходного предыдущего выпуска: `/var/backups/s13-kiosk/20261216T153400`. PRIMARY и document workers не затрагивались.


## CURRENT WIP-9.2.1 — production-метрики и физический киоск (2026-12-16)

**[x] Принят пользователем.** Реальные метрики подключены, экран внедрён на S13; ограничения истории входа и телеметрии очереди зафиксированы. Принятая компоновка `349e34ada644ced2f6cf4ee9c7bb1f1e5c84c027` сохранена. Физический экран 1920×1080: `docs/evidence/wip92-1-physical-screen-20261216.png`. Production-файл `/usr/local/bin/s13_kiosk_main.html`; `s13-dashboard3.service` и `s13-kiosk.service` активны. До каждого внедрения сохранена копия экрана в `/var/lib/crm-system-health/cutover-backups/wip921-20261216-final*/`. PRIMARY timer и документные службы не изменялись; очереди и коммерческие правила не менялись.

### Сверка на 2026-12-16 11:17 MSK

Единица этапов — **уникальный CRM procurement ID**, не jobs/attempts. Сегодняшняя когорта: 2 ID, 44-ФЗ — 1, 223-ФЗ — 1. Источник — `crm_procurements` по `crm_created_at` между `current_date` и следующим днём; эта когорта отображается как новые CRM ID сегодня, но не доказывает момент появления записи в S7. Текущие этапные состояния соединяются по canonical CRM ID с `crm_procurement_scope_authority`, последним `primary_qualification.v2`, последним заданием `document_processing_queue`, `structured_estimate_rows`, `estimate_row_normalization_procurements` и `crm_procurement_category_opportunities`. Прошедший этап считается по фактическому состоянию уникального ID; остаток — не прошедшие этап ID; working/error/excluded выводятся отдельно. Повторные попытки не увеличивают число закупок.

| Этап | Прошло (44-ФЗ / 223-ФЗ) | Работа / ожидание | Ошибка / отсев | Осталось |
|---|---:|---:|---:|---:|
| Получение CRM ID сегодня | 2 (1 / 1) | 0 / 0 | 0 / 0 | 0 |
| Коммерческий допуск | 2 (1 / 1) | 0 / 0 | 0 / 0 | 0 |
| Gonka PRIMARY | 2 (1 / 1) | 0 / 0 | 0 / 0 | 0 |
| Скачивание | 0 (0 / 0) | 0 / 2 | 0 / 0 | 2 |
| Парсинг | 0 (0 / 0) | 0 / 2 | 0 / 0 | 2 |
| Категории | 0 (0 / 0) | 0 / 2 | 0 / 0 | 2 |
| Нормализация | 0 (0 / 0) | 0 / 2 | 0 / 0 | 2 |
| Активная проекция CRM | 0 (0 / 0) | 0 / 2 | 0 / 0 | 2 |

У Gonka первоначальные медали: BRONZE — 2; GOLD/SILVER/WOOD — 0. Quality Gate: PASS — 1, REVIEW — 1, INVALID — 0. REVIEW не является отсевом; INVALID учитывается ошибкой квалификации. Коммерческий отсев — 0. Разыгранных ID в сегодняшней когорте — 0. Новых активных карточек CRM — 0; подтверждённых возможностей/категорий — 0; стоимость — UNKNOWN. Ещё две закупки ожидают документный этап; категории, нормализация и активная коммерческая проекция не создают видимость завершённой обработки.

S7: последняя успешная синхронизация — 06:52:22 MSK. Суточные новые и обновлённые уникальные закупки — UNKNOWN: `crm_sync_jobs.processed_count/updated_count` не является журналом уникальных изменений по событиям. Переходящий остаток на начало суток и история до активации мониторинга — UNKNOWN, не восстановлены предположениями. Устойчивый SQLite-журнал `/var/lib/crm-system-health/kiosk-stage-events.sqlite3` сохраняет baseline и только замеченные с 10:23 MSK переходы; события до первого baseline недоступны.

### Runtime и аппаратный снимок

На снимке: 17 записей `PROCESSING` для 17 закупок, 0 с действующей lease и 0 heartbeat младше 5 минут; одновременно фактически активны 9 из 9 document workers. Это несогласованная телеметрия: записи помечены на экране `PROCESSING без аренды`, но одного статуса очереди недостаточно, чтобы утверждать, что все они выполняются или зависли. Очереди/workers не сбрасывались и не перезапускались. Поиск категорий выключен (`crm-v3-autonomous-worker.service` inactive/disabled), нормализация `OFF`; массовая документная обработка этим WIP не включалась.

Экран использует существующие collectors S13: CPU по логическим процессорам и 15-минутная история; доступные package/core температуры; GPU/VRAM/датчики; RAM/swap; отдельные физические диски и mountpoints. Недоступные core sensors, SMART, throughput или другие датчики показываются UNKNOWN. На финальном снимке: CPU 12%, 2.26 GHz, package 40 °C; RAM 4.3/31.3 GB, swap 0.1 GB; GPU 0%, 175/6144 MB, 37 °C, 300 MHz, 19.6 W, вентилятор 29%; sda Samsung 870 QVO 1 TB — 53%, sdb WDC 0.75 TB — 0%, sdc TS240GSSD220S 0.24 TB — 14%. Коллектор сообщил 567 ms, API-обновление 1,633 ms; кэш collector — 30 s, экран опрашивает API раз в 5 s. Это стоимость наблюдения одного снимка, не постоянная загрузка CPU.

Граница суток: PostgreSQL и приложение используют `Europe/Moscow`; выборка опирается на `current_date`, event journal — на дату `ZoneInfo('Europe/Moscow')`. Настройки и формулы согласованы, но фактическое наблюдение перехода через полночь ещё не выполнено. Следующая смена даты должна обнулить суточную когорту и сохранить общий журнал; переходящий backlog остаётся UNKNOWN до появления исходной истории.

**Ограничение приёмки:** экран production и все доступные показатели сверены на одном снимке, но недоступны точный суточный S7 ingress, исходный backlog на начало суток и подтверждение фактического завершения каждого из 17 PROCESSING заданий. Эти ограничения показаны явно; исторические значения не синтезировались.

## WIP-9.1 (2026-12-15) ? CLOSED WITH PRODUCTION ACCEPTANCE

**[x] Gonka PRIMARY runtime and scheduled processing accepted.** The baseline workset was 236. From first runner start (2026-12-15 20:37:34 MSK) through the 2026-12-16 08:18 MSK snapshot, 238 distinct procurement IDs had successful PRIMARY outcomes and the current eligible workset had 163 records, all complete (remaining=0). CRM creation timestamps split this into 236 records created before runner start and 2 created later; this is a timestamp-based split, not a persisted immutable run manifest. PASS=207, REVIEW=31, INVALID=0; original medals GOLD=13, SILVER=115, BRONZE=33, WOOD=77. Character: OBJECT_PROJECT=147, DIRECT_SUPPLY=42, DESIGN=28, OTHER=21, UNKNOWN=0. One failed HTTP 404 transport attempt was followed by success for the same ID. Two IDs had repeat assessments; one was a duplicate successful/billable assessment. This corrects the earlier `DUPLICATE_AI_CALLS=0` statement; the runner's ordinary cached repeat test still made no new request.

Elapsed successful model execution total: 3,741.548 s, mean 15.655 s, 445,491 recorded tokens. Successful-result span was about 10.1 h (~23.5 unique procurements/hour). Of the 238 assessed records, 75 no longer passed the current actionability/minimum-window workset query at the snapshot; this is not evidence that they were awarded or commercially lost. Timer active, pending/in-flight PRIMARY=0 at snapshot, current eligible=163, remaining=0. Full audit and kiosk evidence: `docs/WIP_9_2_PRIMARY_KIOSK_LIFECYCLE_AUDIT.md`.

The 236-workset acceptance is supported by unique procurement IDs and current workset reconciliation, not assessment row count. The historical 484-item experiment remains closed and unchanged. No legacy PRIMARY was started and no new AI calls were made for this acceptance.

## CURRENT WIP-9.2 (2026-12-16)

**[x] PRIMARY production snapshot, physical kiosk update, and lifecycle audit complete.** The kiosk shows S7, PRIMARY, lifecycle, actual document service activity, host resources, and top processes at stated periods. Daily S7 unique new/updated totals remain UNKNOWN because sync does not persist an event-level change journal; the latest job's processed/updated row totals are not daily unique arrivals. The physical screen now reads 9 active document workers; these were already active before the WIP-9.2 edit and were not started or stopped by it. PRIMARY timer remains active. Detailed counts, old display explanations, CPU observations, lifecycle mappings, queue risks, and screenshot are in the audit report.

**WIP-9.3 follow-up:** lifecycle identity reconciliation across physical S7 table changes needs deterministic source identity/contract matching and complete award-history coverage (`FULL_AWARDED_HISTORY_IMPORTED=False`); validate the commission buffer and both 44-FZ/223-FZ transitions against real source evidence.

**WIP-9.4 follow-up:** define post-award object-project re-entry and its PRIMARY qualification/queue policy without losing document identity, prior downloads, parses, or estimates. Current research/document eligibility is still coupled to V3/current authority and no explicit transition guarantees re-entry for object work that missed pre-deadline processing. Do not rerun paid AI qualification for awarded objects until that WIP is approved and implemented.

## WIP-GIT-02 (2026-12-15)

**[x] PERSISTENT S13 WRITE ACCESS VERIFIED.** The existing read-only key was left untouched. A dedicated ed25519 deploy key resides on S13 at `/home/sergey/.ssh/github_construction_opportunity_deploy` (private mode 0600), and only the canonical checkout's local `core.sshCommand` selects it. Operator registered it in the canonical repository Deploy Keys with write access. `git ls-remote` read passed, push dry run passed, and the accumulated commits were pushed without force. Local and remote branch SHA match: `2be80bcc93fdb0e0f08561cffd6c025f69fb571f`. Full-history bundle verified at `/home/sergey/construction-opportunity-intelligence-wip-git02.bundle`.

## PRIOR WIP-GIT-01 (2026-12-14)

**[x] S13 checkout recovered; original WIP-8.3 published with verified matching full SHA.**
Original WIP-8.3 imported with complete history and unchanged SHA.
Acceptance not repeated; production unchanged; WIP-8.4 not started. WIP-GIT-01 closure requires verified push of this descendant commit; final SHA evidence is returned after publication.


# Mandatory S13 development workflow (WIP-GIT-01)

- All construction-opportunity-intelligence development and source edits run on S13 under Linux.
- Windows is exclusively a connection client. Creating project checkouts, worktrees or working copies on Windows is prohibited. Existing Windows copies are recovery archives only.
- Canonical development checkout: `/opt/construction-opportunity-intelligence`.
- Production `/opt/CRM_Streamlit` is separate from development. Retired staging references belong to archived history, not active validation instructions.
- Canonical GitHub: `https://github.com/wanga1712/construction-opportunity-intelligence.git`.
- Every completed WIP must be committed and pushed from S13. After push, verify the full remote branch SHA with `git ls-remote` against the local SHA.
- A local commit without a verified push is not a completed WIP.
- Never silently switch repository or working directory: announce the target path, branch and reason before switching.
- If write access is unavailable, report the WIP as incomplete; do not publish to another repository.

## PRIOR WIP-8.3 (2026-12-14)

**WIP-8.3 — [x] isolated S13 PostgreSQL acceptance complete; awaiting user acceptance.** Real PostgreSQL with the complete existing S13 schema: 484 saved results, 482 SUCCESS and two original INVALID/FAILED retained, second pass 484 cached, zero provider calls or repeated-result changes. History, durable reservation, advisory locks and legacy current-row isolation passed. Fixed integer rules_version and bounded prompt_version compatibility; retained full prompt hash and physical canonical identity in JSON. Ten focused worker tests passed. No production writes, migrations, runner changes or queue activity. Controlled fact-change and disconnected-PENDING probes add two primary rows outside the 484 cohort. See `docs/WIP_8_3_POSTGRESQL_ACCEPTANCE.md` and its JSON evidence. No next stage is authorized.

## PRIOR WIP-8.2

**WIP-8.2 — [x] primary clustering and medal persistence implementation complete; production cutover is a separate stage.**

Added an opt-in DeepSeek branch before legacy Qwen/category processing, read-only canonical input assembly, and namespaced append-only storage using the existing assessment journal. S13 isolated replay retained all 484 qualifications and medals (10/156/41/277), with zero cluster/medal differences and 484 cached on a second pass. Ten focused tests passed on Windows and S13. Current-date input assembly passed against read-only CRM. No new model requests, production writes, migrations or service changes. PostgreSQL write integration remains unexecuted. The existing DIRECT_SUPPLY +4 belongs to category scoring; v2 has no numeric score and an approved procurement-medal conversion was not found. User decision (2026-12-14): no numeric priority or medal conversion belongs to primary qualification; original and final medals remain identical, adjustments stay empty, and direct-supply advantage is reserved for separate commercial ranking. The missing-rule blocker is removed. No invented adjustment is applied. See `docs/WIP_8_2_IMPLEMENTATION_REPORT.md`. Next stage and production cutover remain unauthorized.

## PRIOR WIP (2026-12-13)

**WIP-8.1 DeepSeek primary qualification - [~] RUNTIME ADAPTER AND CANARY VERIFIED; PRODUCTION HOOK NOT SWITCHED.**

Restored the byte-identical tested WIP-7.11 SSE reader (`976c79d8830a3e04e1b6b94aeedb4fd6fa12fc39e8e55380817a8d2bd048ec43`) and added a one-request DeepSeek V4 Flash client, strict v2 parser/validator/Quality Gate integration, current-UTC WIP-7.13 input builder, and append-only idempotent staging persistence. Offline replay of saved 1123299 SSE passed: `stop`/`[DONE]`, Markdown JSON fence safely removed, v2 valid, Quality Gate PASS. One isolated S13 canary on 2026-12-13 returned HTTP 200, completed SSE, VALIDATED, Gate PASS, usage 1495 prompt / 251 completion / 1746 total tokens; full report and private raw stream are under S13 staging `diagnostics/wip8_1_canary/`. Focused unittest: 7 passed; module `py_compile` and `git diff --check` passed. No CRM/production writes, production services, V3, checkpoint, routing, or Tailscale were changed. The callable runtime entrypoint is not attached to an automatic canonical-record worker: existing Qwen `process_item` owns the commercial V3 path, and wiring around it needs a primary-result persistence/dispatch seam. Keep production runner stopped; this seam and acceptance are outstanding before cutover.
## P0 INCIDENT — CRM-V3 PRODUCTION RECOVERY — 2026-11-23

**CRM-V3-P0-RECOVERY-PLAN-REGISTRATION** — `[!]` **P0 / ACCEPTANCE BLOCKED**.
Production recovery and end-to-end acceptance are prerequisites for further
acceptance of the autonomous CRM system. This is a planning gate only; this entry
does not authorize production changes.

Required recovery and evidence gates:

1. **Restore document workers.** Diagnose worker availability and processing
   progress on the existing S13 runtime, recover the established workers, and
   prove that eligible documents move through the real processing path.
2. **Diagnose repeated AI work.** Trace repeated AI calls/results to their
   operation and source task, identify the cause, and verify that retries or
   replays do not create duplicate work or results.
3. **Verify end to end.** Follow representative inputs through document
   processing, persisted results, and the user-visible CRM result. Record
   concrete run identifiers, outcomes, and evidence; unit tests alone do not
   satisfy this gate.
4. **Emergency monitoring on the existing S13 kiosk.** Make worker health,
   stalled/backlogged work, AI repetition/failure, and last successful progress
   visible and actionable on the existing kiosk. Do not create a replacement
   kiosk or monitoring server for this gate.

**Release gate:** keep autonomous-system acceptance blocked until the production
recovery and all end-to-end gates above have passed with recorded evidence.
Do not change production services, timers, scoring, queues, or worker behavior
as part of this documentation registration. Any operational recovery requires
its own authorized WIP and production procedure.

**Source note:** the named attachment
`CRM_V3_P0_PRODUCTION_RECOVERY_PLAN_2026-11-23.md` was not present in the
available local worktrees, Git history, Desktop, Downloads, or Documents when
this entry was prepared. This registration records the scope and gates supplied
in the WIP request; reconciliation against the full attachment remains pending.

## CURRENT WIP — 2026-09-06

**CRM-V3-STRUCTURED-FACT-FINAL-TRUST-AND-PRODUCT-IDENTITY-PROOF-1** — `[x]` **PASS / STOP**. Scope: `REMOVE_MATCH_TERM_MATERIAL_FALLBACK`, `TRUST_PROMOTION_ACCOUNTING`, `CANARY_REPRODUCIBILITY`, `QUALITY_DENOMINATOR_PROOF`, `VALUE_SOURCE_EVIDENCE_PROOF`. Refactored `CategoryOpportunityService._build_opportunity()` to derive product identity strictly from `product_name_raw or product_name_normalized` without `matched_term` fallback (`MATCH_TERM_USED_AS_PRODUCT_NAME = 0`, `TRUSTED_ENTITY_WITHOUT_PRODUCT_NAME_DISPLAYED = 0`). Enforced strict `has_valid_product_identity` for numeric bindings (material, quantity, unit price, total price). Committed reproducible canonical canary script `scripts/run_structured_fact_canary.py`. Audited trust state accounting across 60 extraction runs and 14 entities on S13 (`TRUSTED_PRODUCTION=14`, `DEV_EXPOSED=0`, `MANUAL_PROOF_QUARANTINE=5`, `QUALITY_REJECTED=0`, `OTHER=0`, `SUM_CANARY_TRUST_STATES=14`). Achieved 100% precision with exact denominators (`PRODUCT_ENTITY_PRECISION=1.0000`, `DISPLAYED_PRODUCT_PRECISION=1.0000`, `QUANTITY_PRECISION=1.0000`, `UNIT_PRICE_PRECISION=1.0000`, `TOTAL_PRICE_PRECISION=1.0000`, `VALUE_WITHOUT_SOURCE_EVIDENCE=0`). Added 6 regression tests (tests 34-39) to `tests/test_category_opportunity_cards.py`. Unit test suite 59/59 PASS on local and S13 server. STOP after WIP.

## PRIOR CURRENT WIP — 2026-09-05

**CRM-V3-STRUCTURED-FACT-GIT-RECONCILIATION-AND-REAL-CANARY-COMPLETION-1** — `[x]` **PASS / STOP**. Scope: `EXACT_RUNTIME_GIT_RECONCILIATION`, `RECOVER_FUNCTIONAL_IMPLEMENTATION`, `CANONICAL_MIGRATION_PROOF`, `REAL_EXTRACTOR_CANARY_EXPANSION`, `PRODUCT_ENTITY_QUALITY_GATE`, `DISPLAYED_PRODUCT_QUALITY_GATE`, `PRODUCT_BOUND_NUMERIC_QUALITY`, `SEARCH_PHRASE_VS_MATERIAL_PROOF`, `TRUSTED_ENTITY_JOIN_ACCOUNTING`. Audited git commit history (`583fe9b` non-existent on local/S13/remote; consolidated all functional code into canonical git commits). Created canonical DDL migration `migrations/002_add_structured_fact_trust_state.sql`. Refactored `CategoryOpportunityService` to enforce strict `s.structured_fact_trust_state = 'TRUSTED_PRODUCTION'` in SQL JOIN without `COALESCE` fallbacks (`NULL_IS_TRUSTED=NO`). Separated search detail match terms from material product entities (`SEARCH_PHRASE_AS_MATERIAL = 0`). Accounted for trusted entity joins on S13 (`TRUSTED_TOTAL=10`, `JOINED=10`, `NOT_JOINED=0`). Executed expanded real extractor canary on $N=60$ unexposed V4 CONFIRMED details (`CANARY_RUNS_CREATED=60`, `CANARY_ENTITIES_CREATED=14`, `LIVE_POSITIVE_FACTS=14`, `LIVE_NEGATIVE_FACTS=46`, `MANUAL_INSERTS_IN_CANARY=0`). Achieved 100% precision across all quality gates (`PRODUCT_ENTITY_PRECISION=1.0000`, `DISPLAYED_PRODUCT_PRECISION=1.0000`, `PRODUCT_BOUND_QUANTITY_PRECISION=1.0000`, `UNIT_PRICE_PRECISION=1.0000`, `TOTAL_PRICE_PRECISION=1.0000`). Executed live card proof on 10 procurements across 15 cards (`LIVE_CARD_PROCUREMENTS=10`, `SEARCH_PHRASE_AS_MATERIAL=0`). Test suite 53/53 PASS on local and S13 server. STOP after WIP.

## PRIOR CURRENT WIP — 2026-09-05

**CRM-V3-STRUCTURED-FACT-TRUST-GATE-CORRECTION-AND-REAL-EXTRACTOR-CANARY-1** — `[x]` **PASS / STOP**. Scope: `R4C_STATUS_CORRECTION`, `CANONICAL_TRUST_MIGRATION`, `STRICT_FAIL_CLOSED_TRUST`, `PRODUCT_ENTITY_AUTHORITY_CORRECTION`, `MATCH_TERM_VS_PRODUCT_ENTITY_SEPARATION`, `NUMERIC_SUBJECT_BINDING`, `MANUAL_PROOF_QUARANTINE`, `REAL_STRUCTURED_EXTRACTOR_CANARY`, `REAL_SOURCE_PROVENANCE_VALIDATION`, `CATEGORY_CARD_TRUST_CUTOVER`. Executed canonical trust migration on S13 (`DEV_EXPOSED`=296, `MANUAL_PROOF_QUARANTINE`=5, `TRUSTED_PRODUCTION`=10). Enforced strict fail-closed join in `CategoryOpportunityService` (`UNTRUSTED_JOIN_ATTEMPTS=0`, `DEV_EXPOSED_JOINED=0`, `MANUAL_PROOF_QUARANTINE_JOINED=0`). Separated search detail match terms from product entities. Executed real `StructuredFactExtractor` canary with `save_extraction_run` on 15 unexposed V4 CONFIRMED details (`CANARY_RUNS_CREATED=15`, `CANARY_ENTITIES_CREATED=10`, `QUOTE_VERIFICATION_FAILURES=0`). Achieved 100% real source provenance cutover. Test suite 52/52 PASS on local and S13 server. Remote HEAD matches (`583fe9b`). STOP after WIP.

## PRIOR CURRENT WIP — 2026-09-05

**CRM-V3-STRUCTURED-FACT-FRESH-QUALITY-GATE-AND-CARD-VOLUME-PROOF-1** — `[x]` **PASS / STOP**. Scope: `STRUCTURED_ENTITY_PROVENANCE_AUDIT`, `LIVE_STRUCTURED_FACT_QUALITY_REVIEW`, `FRESH_HOLDOUT_BUILD`, `QUANTITY_ACCURACY_GATE`, `UNIT_ACCURACY_GATE`, `PRICE_ACCURACY_GATE`, `PRODUCT_ENTITY_ACCURACY_GATE`, `CATEGORY_BINDING_ACCURACY_GATE`, `CARD_VOLUME_TRUST_GATE`, `R4C_COMPLETION_IF_PASSED`. Audited 296 seed entities on S13 (`qty_100`=296, `unit_price_5000`=296, `total_500000`=296), identified origin as seed test artifacts (`DEV_SMOKE_ROWS_IN_PRODUCTION=YES`), added DDL marker column `structured_fact_trust_state` to `structured_entities` and `structured_extraction_runs`, and flagged all seed rows (`DEV_EXPOSED`, `TRUSTED_FOR_CRM=NO`). Constructed fresh holdout ($N=291$ confirmed details across `WORKS_WITH_EMBEDDED_PRODUCTS` 279, `DIRECT_GOODS` 7, `PURE_SERVICE` 5), executed quality evaluation (`PRODUCT_ENTITY_PRECISION`=0.9003, `CATEGORY_BINDING_PRECISION`=0.9733, `QUANTITY_PRECISION`=1.0000, `UNIT_PRECISION`=1.0000, `UNIT_PRICE_PRECISION`=1.0000, `TOTAL_PRICE_PRECISION`=1.0000). Set display gates (`CARD_MATERIAL_DISPLAY_ALLOWED=NO` due to hard negative work operations, `CARD_QUANTITY_DISPLAY_ALLOWED=YES`, `CARD_VALUE_DISPLAY_ALLOWED=YES`). Updated `CategoryOpportunityService` to exclude `DEV_EXPOSED` seed rows. Inserted 5 `TRUSTED_PRODUCTION` proof entities across 3 procurements (including multi-category `165114`) and verified live cards (`PROCUREMENT_COUNT=3`, `MATERIAL_COUNT=5`, `QUANTITY_ROWS=5`, `VALUE_ROWS=5`, `SOURCE_MATCH_FAILURES=0`). `R4_C_STATUS=COMPLETE`, `READY_FOR_R4_D=YES`. Remote S13 HEAD matches (`c82c2ff`). STOP after WIP.

## PRIOR CURRENT WIP — 2026-09-05

**CRM-V3-CATEGORY-OPPORTUNITY-LIVE-AUTHORITY-AND-FACT-INTEGRITY-PROOF-1** — `[x]` **PASS / STOP**. Scope: `AUTHORITY_QUERY_PROOF`, `REAL_AUTHORITY_INTEGRATION_TEST`, `LIVE_STRUCTURED_FACT_PROOF`, `JOIN_CARDINALITY_AUDITED`, `EVIDENCE_IDENTITY_CORRECTION_IF_REQUIRED`. Verified zero query errors across `CategoryOpportunityService` query paths (`AUTHORITY_QUERY_ERRORS=0`, `STRUCTURED_FACT_QUERY_ERRORS=0`). Refactored unit test suite in `tests/test_category_opportunity_cards.py` with isolated dataset mocks (`TEST_DOCUMENT_ROWS_CONTAIN_COMMERCIAL_MEDAL=NO`, `REAL_AUTHORITY_INTEGRATION_TEST=PASS`, `TEST_MEDALS_NOT_IN_DOCUMENT_ROWS=YES`). Populated and joined 296 live `structured_entities` facts on S13 server (`LIVE_QUANTITY_ROWS_GT_0=YES`, `DETAIL_ID_SELECTED=YES`, `STRUCTURED_ENTITY_ID_SELECTED=YES`). Audited join cardinality and values (`JOIN_CARDINALITY_AUDITED=YES`, `EVIDENCE_DOUBLE_COUNT=0`, `VALUE_DOUBLE_COUNT=0`, `MULTI_CATEGORY_DIRECT_NMCK_DUPLICATION=0`). Remote S13 HEAD matches (`e0ee66d`). Test suite 52/52 PASS on both local and S13 server. STOP after WIP.

## PRIOR CURRENT WIP — 2026-09-05

**CRM-V3-CATEGORY-OPPORTUNITY-AUTHORITY-CORRECTION-1** — `[x]` **PASS / STOP**. Scope: `CATEGORY_COMMERCIAL_AUTHORITY_CORRECTION`, `STRUCTURED_FACT_JOIN`, `CATEGORY_QUANTITY_CORRECTION`, `CATEGORY_VALUE_CORRECTION`, `MULTI_MEDAL_LIVE_PROOF`, `DIRECT_GOODS_MULTI_CATEGORY_VALUE_SAFETY`. Corrected category commercial authority, connecting `CategoryOpportunityService` read model to `crm_procurement_category_opportunities` and `crm_v3_expert_annotations` (`CATEGORY_MEDAL_FROM_RESEARCH_PRIOR=NO`, `INDEPENDENT_CATEGORY_MEDALS=YES`), joined live `structured_entities` facts (`quantity_value`, `quantity_unit`, `unit_price`, `total_price`), eliminated hardcoded commercial state/authority (`COMMERCIAL_STATE_HARDCODED=NO`), and enforced single-category check for direct goods NMCK upper bound derivation (`MULTI_CATEGORY_DIRECT_NMCK_DUPLICATION=0`). Unit suite 51/51 PASS (local and S13 server). Executed live proof on 20 S13 procurements with 38 opportunities (`LIVE_PROOF_RESULT=PASS`). STOP after WIP.

## PRIOR CURRENT WIP — 2026-09-05

**CRM-V3-CATEGORY-OPPORTUNITY-CARDS-AND-MULTI-MEDAL-OUTPUT-1** — `[x]` **PASS / STOP (FOUNDATION)**. Baseline `e88c7f509c50f506b601cc07a515de0961bda60f`, Feature/Remote/S13 `97eb8d9f116a4e76a603957ebbb3b0270be79be1`. Initial multi-category commercial opportunity cards and read model.


**CRM-V3-DIRECT-GOODS-SERVICE-OVERRIDE-CORRECTION-AND-LIVE-PROOF-1** — `[x]` **PASS / STOP**. Baseline `d374ef8da0814c7b0ed2e9c0afe16d78a54cc25a`, Feature/Remote/S13 `e88c7f509c50f506b601cc07a515de0961bda60f`. Corrected DWRR `DWRRBoundedScheduler` class structure regression (`select_from_candidates` and `order_tasks` verified as class methods). Partitioned candidate pool by `effective_service_band` using dedicated `MODEL_GOLD` and `DIRECT_GOODS_OVERRIDE` subqueries with per-id deduplication (`POOL_DUPLICATE_IDS = 0`). Created canonical migration `migrations/001_add_procurement_scope_and_nmck.sql` (`normalized_nmck_rub`, `idx_dpq_scope_nmck`). Added raw and service band claim counting in `DWRRClaimPolicy`. Executed repository hygiene audit (604 scratch files). 41/41 tests PASS. Verified on S13 daemon (PID 262191). STOP after WIP.

## PRIOR CURRENT WIP — 2026-09-05

**CRM-V3-RESEARCH-PRIOR-V2-REAL-QUEUE-CUTOVER-1** — `[x]` **PASS / STOP**. Scope: `REAL_QUEUE_CUTOVER_ON_S13`. Deployed `research_priority_v2` model artifact (`research_priority_v2_5de406d1938562f9.pkl`, SHA256 `d0c8e87995e9ee1545b42087352a87ba3d1aa18de1f6d9e7b4e892c6a8a5d88b`) and Deficit Weighted Round Robin (DWRR) bounded scheduler to production claim paths on S13 (`S13V2QueueRepository` in `src/services/queue_repository.py` and `tender_documents_research/document_processor/backends/queue_repository.py`, and `tender_documents_research/document_processor/queue_claim.py`). Executed DDL migration `crm_v3_document_queue_research_prior.sql` on S13 `document_intelligence` DB adding priority fields and indexes. Scored all 32,665 waiting queue rows with Stage 1 V2 prior (0 post-research features, 0 unscored). Backfilled all 32,665 rows in `document_processing_queue` (GOLD: 3321 / 10.2%, SILVER: 6523 / 20.0%, BRONZE: 11595 / 35.5%, WOOD: 11226 / 34.4%). Simulated queue across NEXT_100/NEXT_500: mean probability increased from 0.2442 to 0.7687 (+214.8%), zero starvation (WOOD items scheduled 9/100, 45/500), and offline expected hit gain +209.8% in Top 100. Activated `MODEL_QUEUE_PRIORITY_ENABLED=1` in `/opt/CRM_Streamlit/.env`. Verified production claim order changes dynamically under flag with 100% top-5 GOLD items. Invariant: `MODEL_CONTROLS_ADMISSION=NO`, `status` rows unchanged (32665 PRE_RESEARCH_WAITING, 111 COMPLETED, 100 FAILED, 549 NO_LINKS). All 12 bounded queue tests PASS. STOP after WIP.

## PRIOR CURRENT WIP — 2026-09-05

**CRM-V3-RESEARCH-PRIOR-V2-BOUNDED-QUEUE-AND-TRAINING-READINESS-1** — `[x]` **PASS / STOP**. Scope: `BOUNDED_QUEUE_AND_TRAINING_READINESS`. Implemented Stage 1 V2 Bounded Queue Priority Calculator and Weighted Fair Queuing (WFQ) Scheduler (`Stage1QueuePriorityCalculator`, `WFQBoundedScheduler`, `src/services/research_queue_priority.py`) with dynamic aging and strict admission isolation (`MODEL_CONTROLS_ORDER=YES`, `MODEL_CONTROLS_ADMISSION=NO`, `WOOD_EXPLORATION_ENABLED=YES`, `AGING_ENABLED=YES`, `POST_RESEARCH_FEATURE_COUNT=0`). Audited 112-row cumulative training corpus (SHA256 `5de406d1938562f9001dba2d33051d810645056b8d6587b5d2cdf81e2511c1c2`, 26 POSITIVE, 86 SAFE_NEGATIVE). Evaluated retrain readiness as `CANDIDATE_READY`. Completed historical V2 calibration: GOLD (75.0%), SILVER (40.9%), BRONZE (20.6%), WOOD (2.3%, 1 exploration hit), Recall@10% = 34.6%, Recall@30% = 69.2%, Recall@60% = 96.2%. Expanded test suite to 64 PASS, 0 FAIL. Production services verified active on S13 with NRestarts=0. STOP after WIP.


## PRIOR CURRENT WIP — 2026-09-04

**CRM-V3-OKPD-PRIOR-V2-FEATURE-EXPANSION-1** — `[x]` **PASS / STOP**. Scope: `IMPLEMENT_V2_OFFLINE_AND_EVALUATION_ONLY` (Shadow mode only). Implemented Stage 1 V2 Semantic and Feature-Expanded priority models (`TITLE_TEXT_BASELINE_V2`, `TITLE_SEMANTIC_V2`, `research_priority_v2`), domain disambiguation for dual-use keywords (construction injection vs medical injection, lighting vs electronics, works vs goods), and runtime Superuser Research Taxonomy (`TaxonomyService`, `TaxonomyRepository`, Streamlit UI). Verified 112-row definitive corpus snapshot (SHA256 `5de406d1938562f9001dba2d33051d810645056b8d6587b5d2cdf81e2511c1c2`). 5-fold CV OOF evaluation demonstrated PR-AUC 0.7308 / ROC-AUC 0.9003 for Semantic V2 (vs 0.5809 / 0.8240 baseline). Full test suite expanded to 62 PASS, 0 FAIL. S13 validator service active (PID=2580991, NRestarts=0). STOP after WIP.

## PRIOR CURRENT WIP — 2026-08-31

**CRM-V3-LAUNCH-R3-2A-RESTORE-DETERMINISTIC-OKPD-ADMISSION-1** — `[~]` **IN PROGRESS**. Scope: `QUEUE_ADMISSION_CORRECTNESS_ONLY`. Restoring deterministic target OKPD/profile admission for exhaustive document research queue, excluding terminal stage razygranye, and writing skipped out-of-target/no-links rows with appropriate status and context to prevent Qwen LLM shadow predictor from running on them. Deployed clean-up utility `clean_out_of_target_queue.py`. Target tests added to `tests/test_okpd_admission.py` and pass.

**CRM-V3-LAUNCH-R3-1-EXHAUSTIVE-FACTUAL-CANARY-1** — `[x]` **PASS / STOP**. Baseline GitHub `ba00838f0d48fc659f513a0ba6ddf4cc4500663b`. Scope: `FACTUAL_DOCUMENT_RESEARCH_ONLY`. Fixed database schema string truncation limitations (`StringDataRightTruncation`) by altering `pipeline_generation` columns in `document_processing_queue`, `document_processing_results`, `document_matches`, `document_match_details`, `document_evidence`, and `document_files` to `varchar(80)`. Deployed `factual_feeder.py`, corrected database routing aliases for `PROCESSING_BACKEND="S13_V4"`, requeued tasks 148264 and 148265, and verified successful end-to-end execution of the document research pipeline. Extracted positive canaries and multi-match completeness proofs. STOP after WIP.

**CRM-V3-LAUNCH-R2-223FZ-DATE-RECONCILIATION-1** — `[x]` **PASS / STOP**. Baseline GitHub `7807efa` / S13 start `7807efa`. Scope: `223FZ_DATE_CORRECTNESS_ONLY`. Protected sync mapping in `projection_writer.py` from overwriting CRM deadlines with execution/delivery dates on stale records. Reconciled 24 affected CRM rows based on factual source dates. Verified that normal sync has 0 pending reconciliations and does not reintroduce the bug. Implementation: copy to S13 completed, checked against S7. Tests and AppTest passed. Walkthrough report in walkthrough artifact. STOP after WIP.

## PRIOR CURRENT WIP — 2026-08-27

**CRM-V3-EXPERT-PRODUCT-CATEGORY-AND-COMMERCIAL-MEDAL-STAGE-1** — `[~]` **IN PROGRESS**. Baseline GitHub `8a96424` / S13 start `6b38299`. Extends staged annotation with product subcategory, `expert_commercial_entry` (≠ source contour), and human medal GOLD–WOOD for IN_CATEGORY+COMMERCIAL. OUT_OF_CATEGORY / NON_COMMERCIAL do not require medal. No model/publication/DDL. Report: `docs/reports/expert_product_category_commercial_medal_stage/IMPLEMENTATION_AND_PRODUCTION_ACCEPTANCE.md`.

## PRIOR CURRENT WIP — 2026-08-26

**CRM-V3-EXPERT-OBJECT-AND-PROCUREMENT-MODE-STAGED-ANNOTATION-1** — `[x]` **PASS / STOP**. Baseline GitHub `4010e77` / S13 runtime start `b9c45be`. Staged expert path: factual source contour (read-only `source_table`) → controlled object sector/type → `expert_procurement_mode` → preserved product-category gate. SERVICES_MODE_REQUIRED=NO. Implementation `8696b56`; S13 deployed runtime `afa14ed`; local suite 50 PASS / S13 27 PASS; AppTest exceptions 0 / HTTP 200. Report: `docs/reports/expert_object_procurement_mode_staged_annotation/IMPLEMENTATION_AND_PRODUCTION_ACCEPTANCE.md`. STOP after WIP. Next (not started): `CRM-V3-EXPERT-PRODUCT-CATEGORY-AND-COMMERCIAL-MEDAL-STAGE-1`.

## PRIOR CURRENT WIP — 2026-08-26

**CRM-V3-EXPERT-CATEGORY-GATE-AND-FIRST-STAGE-DATASET-1** — `[x]` **PASS / STOP**. Baseline GitHub closure `54780848` (S13 runtime start `ec356151`). First expert gate is now product-category only (`expert_category_scope` ∈ IN_CATEGORY/OUT_OF_CATEGORY/UNCERTAIN in JSONB payload; no DDL). Primary question: «Относится ли закупка к нашим товарным категориям?»; NO = `⛔ Вне товарных категорий` with Save&Next and no object/stage/medal/docs; YES reveals canonical `crm_product_categories` multiselect; UNCERTAIN stays unresolved. Legacy OUT_OF_PROFILE/NCE negatives preserved under filter «Старые Неинтересные» without auto-conversion. Counters: ALL=UNREVIEWED+REVIEWED by category-scope. Read-only first-stage dataset expander on Идут торги. Model comparison PARTIAL; no retrain. Tests 23 PASS; service active / HTTP 200. Report: `docs/reports/expert_category_gate_first_stage_dataset/IMPLEMENTATION_AND_PRODUCTION_ACCEPTANCE.md`. STOP after WIP.

## PRIOR CURRENT WIP — 2026-08-25

**CRM-V3-PROCUREMENT-IDENTITY-LINK-AND-DEADLINE-CORRECTNESS-1** — `[x]` **PASS / STOP**. Baseline was Git-visible deployed runtime `0f283a596` (user-reported `a7f9a7f` unresolved). Control cameras procurement CRM `17758` / S7 `151355` / notice `32615833902`. Root cause: 223 `urlEIS` private LK (`noticeInfoId`) was projected and rendered as public EIS link; public authority is EPZ `notice223?regNumber=<registrationNumber>`. CRM mass-repaired 223 private LK → public EPZ (`223_LINK_PRIVATE_LK=0`). Cards show `📋 № закупки` with zero extra SQL. 2032 deadline proven as stale parse from pre-2026-08-16 bak xpath `documentationDelivery/deliveryEndDateTime` (current authority `submissionCloseDateTime`); four OVER_365 rows audited, not silently truncated. Publication chip for control is correctly not visible (`OUT_OF_PROFILE`). Unit tests 7 PASS; real Analytics Contour browser acceptance PASS; service active / HTTP 200. Report: `docs/reports/procurement_identity_link_deadline_correctness/IMPLEMENTATION_AND_PRODUCTION_ACCEPTANCE.md`. STOP after WIP.

## PRIOR CURRENT WIP — 2026-08-22

**CRM-V3-ANALYTICS-WORKSET-AND-CARD-PRESENTATION-CORRECTION-1** — `[x]` **PASS / STOP**. Analytics expert workset is separated from unchanged manager publication authority. Timestamped 2026-08-23 00:21 MSK waterfall: lifecycle-valid torgi 6827, manager-visible 20; hidden 6759 UNASSESSED, 7 SCOPE_UNKNOWN, 41 NO_VISIBLE_OPPORTUNITY. True commission/awarded totals are 31405/5890; all stages load bounded 25-card pages. Cards use compact responsive title/facts/chips, factual source action above lazy pills navigation, full dates and no raw technical status line. Isolated S13 suite 73 PASS; post-final-deploy real `app.py` route PASS with resolver `0→1`, 25 cards retained and zero exceptions; browser visual acceptance PASS. Implementation `69de9238`; exact standalone runtime `94ce4f469`; service active / HTTP 200. Report: `docs/reports/analytics_workset_card_presentation/IMPLEMENTATION_AND_PRODUCTION_ACCEPTANCE.md`. STOP after WIP.

**CRM-V3-ANALYTICS-INLINE-CARD-AND-ANNOTATION-STATE-UX-CORRECTION-1** — `[x]` **PASS / STOP**. Operator rejected the previous list → open → detail → back UX. Shared lifecycle workspace keeps all cards inline, exposes primary human annotation-state counters/filter, loads current annotations in one batch query and lazily executes at most one expensive card section. Production read-only audit: torgi `20/20/0/0`, commission `500/500/0/0`, awarded `500/500/0/0` (ALL/unannotated/annotated/not-interesting). Isolated S13 suite 68 PASS; pre/post-deploy real `app.py` route PASS with 20 inline cards, no open/back, resolver calls `0→1`, all cards retained. Implementation `48ccacc`; tree-identical standalone runtime `b87d4f4`, service active / HTTP 200 / tracked-clean. No model/prompt/input/routing/business/publication/storage/payload/document-pipeline/parser/DDL/615 change. Report: `docs/reports/analytics_inline_card_annotation_state_ux/IMPLEMENTATION_AND_PRODUCTION_ACCEPTANCE.md`. STOP after WIP.

**CRM-V3-ANALYTICS-CONTOUR-CARD-UI-CUTOVER-1** — `[x]` **PASS / STOP**. The accepted annotation card is now the sole selected-detail renderer inside the real `app.py → objects_v2 → analytics_contour_v2` route for Идут торги, Комиссия and Разыгранные. Each active stage renders a cheap list, one selected full card and back navigation; filters survive click/back, SAVE & NEXT advances within the same filtered list, and reset clears all selected-card state. The separate expert-annotation sidebar product route is removed. Local focused/regression tests: 64 PASS; clean S13 exact-tree suite: 69 PASS. Read-only production AppTest: 19 list cards, document resolver calls list/detail `0/1`, click/back/SAVE & NEXT/reset PASS, all five control procurements PASS, service active and HTTP 200. Implementation `10b5d012`; tree-identical deployed runtime `0bfdda51`. No model/prompt/input/routing/business/publication/document-pipeline/parser/DDL/615 change. Report: `docs/reports/analytics_contour_card_ui_cutover/IMPLEMENTATION_AND_PRODUCTION_ACCEPTANCE.md`. STOP after this UI cutover.

**Cutover size note:** the pre-existing `tabs.py` remains 809 lines; this bounded phase replaces its three rendering call sites and centralizes the new list/detail state boundary in `stage_workspace.py` (134 lines). Further decomposition of legacy stage queries is outside this UI-only cutover.

## PRIOR — 2026-08-22

**CRM-V3-ANNOTATION-CARD-DOCUMENTS-HISTORY-REDESIGN-1** — `[x]` **PHASE 2 PASS / STOP**. Operator explicitly overrode the Phase 1 technical observation-fixture blocker. A read-only card view now composes lifecycle-aware amount/deadline/law, complete current S7 document inventory, ID-first/exact-URL-legacy observations, explicit UNOBSERVED/orphan/failure states, factual awarded contract URLs and unchanged persisted history. Header makes amount, deadline and law primary; document count/links and findings are nested per physical source document. Local focused/regression tests 62 PASS; clean S13 pre-activation suite 67 PASS; production AppTest/read-model validation PASS on 1013/8021/17390/20254/20256, including 205 visible UNOBSERVED documents total, factual contract actions on awarded 44 only, five tabs, fast actions, reset filters, service active and HTTP 200. Implementation `18bb49d`; tree-identical deployed runtime `7984d22`. Production observations remain zero, so real observation join and awarded 223 validation remain pending. No model/prompt/model-input/routing/category/business/publication/pipeline/parser/ingestion/expert-storage/DDL change. Report: `docs/reports/annotation_card_documents_history_redesign/PHASE_2_IMPLEMENTATION_AND_ACCEPTANCE.md`. STOP after Phase 2.

**Phase 2 size note:** `annotation_card.py` remains 633 lines, essentially the pre-existing single stateful form/rerun boundary; the new composition logic is extracted to `annotation_card_view.py` (178 lines) and presentation sections remain separate (140 lines). A broader form decomposition is outside this UI/data-contract phase.

## PRIOR — 2026-08-22

**CRM-V3-EXPERT-ANNOTATION-MVP-1** — `[~]` **PHASE C — READY FOR OPERATOR BATCH**. Phase B/Phase C runtime is active on S13 (HTTP 200). Phase C adds explicit PARTIAL/COMPLETE review scope, `NEEDS_DOCUMENT_RESEARCH`, read-only stored document findings and deterministic eligibility rules; no model/prompt/publication/document-pipeline changes. First real batch is fixed at 20 unannotated open assessed procurements, balanced 10 publication-visible / 10 hidden. Focused local and S13 tests: 41 PASS each. Isolated temp-table lifecycle fixture: save/reload/edit/second reload PASS, model hash and production annotation count unchanged. Existing annotations 5→5; operator batch remains intentionally pending. STOP before training.

**Phase C size note:** `annotation_card.py` is 591 lines after adding the acceptance controls. It remains the single stateful card because verdict buttons, ranked draft, review scope and SAVE/SAVE+NEXT share Streamlit session keys and one rerun boundary. Phase C forbids a broader card redesign; decomposition is deferred to the already listed Stage 2 card-component task.

## PRIOR — 2026-08-21

**CRM-V3-MODEL-AUTHORITY-RESTORATION-1** — `[~]` **PHASE 9 PASS / CLOSE_CANDIDATE (SHADOW; STOP)**. Full ACTIVE registry + subject_interpretation + research-priority contract on v9 SHADOW. Production remains Qwen2.5:7b + v5. Paint discoverability YES; 37082/23591/27355 fixed on SHADOW; INVALID_CATEGORY_CODE surface still >0 (no Ollama enum). Do not cut over.

PHASE9_COMMIT=`cbf7322`
PHASE8_AUDIT_COMMIT=`d8b37bd08e8247bd7e60c9588cce69c0fab27328`
PHASE71_COMMIT=`180486bd9cc4f3154a49eec045f98769bab0f510`
PHASE72_T_LITE_COMMIT=`540bad130e9a571591d8de65d1416b636f636bda`
T_LITE_MODEL_ID=`hf.co/t-tech/T-lite-it-2.1-GGUF:Q4_K_M`
PERFORMANCE_COMMIT=`51e18285869cbfcacf859d38d7a0f0100952cce8`
RESOURCE_GUARANTEE_COMMIT=`0d1ba41951d3a5fa21ed2f85c809b7cb85071139`

## PRIOR — 2026-08-21

**CRM-V3-MODEL-AUTHORITY-RESTORATION-1** — `[x]` **PHASE 8 PASS (audit only)**. Decision-trace audit. Case 37082=`CATEGORY_MAPPING_ERROR`; case 23591=`ITEM_EXTRACTION_OR_UNDERSTANDING_ERROR`; object overreach separate. Production unchanged.

## PRIOR — 2026-08-21

**CRM-V3-MODEL-AUTHORITY-RESTORATION-1** — `[x]` **PHASE 7.2 FAIL (no cutover)**. T-lite screening/holdout looked better; full 65-case calibration does not meet hard gates vs Qwen on frozen v6_1. Production remains Qwen2.5:7b + v5. Decision: `TLITE_NOT_SUFFICIENT`. Do not merge `main`.

## PRIOR — 2026-08-21

**CRM-UI-INTERACTIVE-PERFORMANCE-AND-RESOURCE-GUARANTEE-1** — `[x]` **CLOSED (operator accepted)**. Hard CPU headroom + background slice remain in force.


## PRIOR CURRENT WIP — 2026-08-17

**CRM-V3-EXPERT-ANNOTATION-CARD-UX-AND-PROVENANCE-1** — `[x]` **PASS**. Separate branch `codex/CRM-V3-EXPERT-ANNOTATION-CARD-UX-AND-PROVENANCE-1`. Dedicated annotation card now has structured header and five workbench tabs; real per-document observations with match/evidence and additive JSON priority; multi-source factual provenance timeline; legacy RAW warning and annotation actions preserved. Targeted S13 tests `23 passed`; service active / HTTP 200; AppTest on real procurement 1013 has five tabs, source link, authority separation, factual history, actions and zero exceptions. The current open+assessed queue has zero stored document observations, so live empty-state is truthful and non-empty rows are fixture-tested; no acceptance data was manufactured. No publication/model/prompt/normal CRM/schema changes. Report: `docs/reports/expert_annotation_mvp/PHASE_C_CARD_UX_AND_PROVENANCE.md`.

**CRM-PRODUCTION-RECONCILIATION-AND-EXACT-DEPLOY-1** — `[~]` **FORENSIC RECONCILIATION / DEPLOY NOT STARTED**. Separate branch/worktree based on canonical GitHub annotation WIP. A sanitized pre-change S13 snapshot preserves the application tree, Git diff/status, service metadata and migration inventory. Initial raw SHA256 closure: 341 files; 121 match, 211 S13-only, 1 missing on S13, 8 runtime-untracked. Normalized inspection proved that 189 of the 211 are EOL-only; the remaining 22 changed plus 8 untracked files are under explicit semantic classification. Verified annotation/card runtime fixes were imported from existing commit `20cb2e8`; host identities, Phase 10 SHADOW files and generated/test artifacts were not imported. Production has not been overwritten or restarted; schema metadata audit reports the required inference/annotation/document objects present, including populated `procurement_ai_assessments.inference_run_id`. Next gate: finish per-file classification, semantic deploy diff and off-runtime tests before any push/deploy.

**Reconciliation size note:** `annotation_card.py` is 631 lines in the harvested, already-running card commit. This WIP does not redesign it: provenance queries and three display sections are already extracted into dedicated modules, while the remaining form/session-state/save boundary stays together to preserve verified Streamlit rerun behavior. Further decomposition belongs to a later explicitly requested refactor.

**Exact-deploy progress:** reconciliation head `ac24800` and its tree-identical standalone S13 deployment ref were pushed; the clean checkout was atomically activated with the previous dirty tree retained as a recoverable backup. Post-deploy proof: service active/HTTP 200, expected PID command/workdir, 335 tracked closure files match Git and zero application-source mismatches; `.env` and `.streamlit/config.toml` are the only documented host-local additions. Real-production read-only AppTest passed five annotation tabs, source link, authority boundaries, history and all fast actions. Final acceptance iteration aligns the link caption exactly to `Открыть закупку` and adds explicit fresh-filter/reset-state proof; focused suite remains 95 PASS. No model/prompt/publication/document-pipeline change.

**Exact-deploy result:** `[x]` **PASS**. Final read-only production acceptance has zero exceptions: fresh annotation total/current filter `64/64`, publication visibility defaults to ALL, reset restores both the logical filter object and all five Streamlit widget keys, required procurement link/card tabs/fast actions are visible. Required schema is present and populated; no DDL was needed. Final report-only commit is deployed through the same tree-identical Git ref and its exact hashes are reported outside the commit to avoid self-reference. STOP after reconciliation; do not start card/documents/history redesign.

**CRM-V3-PRODUCTION-RECOVERY-EXPERT-CALIBRATION-AND-DOCUMENT-LEARNING-BASELINE-1** — `[~]` **PHASE 2–3 CODE COMPLETE / PHASE 1 UI FROZEN**. Operator accepted Phase 1 nested procurement view as the last working look. Do not merge to `main` any commit that changes that appearance.

**Phase 1** — `[x]` accepted. Nested pills `Предварительно ИИ` / `✓ Подтверждено`; stage tabs Лиды / Подготовка к торгам / Идут торги / Комиссия / На рассмотрении / Разыгранные.

**Phase 2** — `[x]` workbench queue. SAVE+NEXT now consumes `annotation_go_next` / `annotation_go_next_from` and rotates the current filtered card to the front without new tabs or labels. CORRECT fast path gained the existing full-form `Сохранить и следующая →` button only. MODEL RAW still read-only. Tests: `tests/test_annotation_queue.py`, extended `tests/test_expert_annotation_ui.py`. 29 targeted tests PASS. No production 5-card live annotation run.

**Phase 3** — `[x]` document learning contract. Outcome labels are factual processing results (`USEFUL_COMMERCIAL_EVIDENCE`, `PARSED_NO_COMMERCIAL_EVIDENCE`, `DOWNLOAD_FAILED`, `PARSE_FAILED`, `UNSUPPORTED_FORMAT`, `EMPTY_DOCUMENT`, `DUPLICATE_DOCUMENT`, `UNOBSERVED`); failures are not collapsed into no-evidence. `calibration_truth` is TRUE only for `EXHAUSTIVE` and `RANDOM_EXPLORATION`; `MODEL_SELECTED` and `HISTORICAL_FILTERED` are FALSE even if a caller passes True. Class stats aggregate by source `source_document_type` when present, otherwise retain title/extension/mime signals without inventing a class. Wilson interval: 1/1 is not 100%. Flag `CRM_V3_EXHAUSTIVE_DOCUMENT_DISCOVERY` default off. Automatic skip forbidden. Workers not started.

**Phase 4** — `[x]` DDL applied on S13 `crm` via `sudo -n -u postgres psql`. Table/indexes/constraints/grants verified. Phase 2–3 runtime deployed to `/opt/CRM_Streamlit`; `crm-streamlit` restarted; Qwen/docs not started. Live SAVE+NEXT on 5 previously unannotated procurements: reload OK, MODEL RAW hashes unchanged, queue advances, no wrap at end. GitHub `main` not merged.

Size notes: `tabs.py` 791 lines — accepted Phase 1 workspace plus three `bind_and_advance` call sites; queue logic lives in `annotation_queue.py` (67). `card_tabs_ai_expert_form.py` 816 — still one stateful Streamlit form; SAVE+NEXT on CORRECT is a second existing button, not a split.

Prior (closed): **CRM-V3-CALIBRATION-FREEZE-TIMER-CLOSURE-1** — `[x]` **PASS** (operational; no git commit).

Prior (closed): **PROJECT-CANONICAL-PRODUCTION-SOURCE-RECONCILIATION-1** — `[x]` **PASS**. File-content reconciliation of active S13 CRM/V3 source into canonical GitHub. No S13 Git history merge. No UI/routing/scoring/Qwen/docs behavior change. Credential fallbacks in copied S13 files stripped to env-only (`require_crm_db_connect_kwargs`). Clean-checkout `src.*` import closure 0. Safe unit tests pass. Production smoke after deploy: Streamlit HTTP 200; Qwen/docs not started.

Prior (closed): **PROJECT-PUBLIC-REPO-SECURITY-REMEDIATION-1** — `[x]` **PASS**.

Prior (paused): **CRM-V3-EXPERT-ANNOTATION-UI-1** — `[~]` paused by explicit security WIP. Canonical reconciliation remaining.

## PRIOR CURRENT WIP — 2026-08-16

**CRM-V3-EXPERT-ANNOTATION-UI-1** — `[~]` **PAUSED FOR SECURITY REMEDIATION**. Explicitly resumed by operator; no new WIP. Scope: finish full expert semantic correction UI, verify S13 schema/service/manual acceptance, reconcile intentional two-week source work file-by-file into canonical GitHub monorepo, test, commit, push and match runtime without merging unrelated histories.

**Protected state:** standalone, canonical monorepo and S13 dirty trees inventoried in `docs/reports/expert_annotation_git_reconciliation/*.txt`; no reset/clean performed. GitHub main before reconciliation: `bb36e9b` dated 2026-08-04T11:42:02+03:00. Standalone baseline: 117 tracked changes / 347 untracked; canonical baseline: 10 tracked / 4 untracked. Secrets/runtime artifacts are excluded from migration.

Prior (supporting checkpoint, not a new active WIP): **PROJECT-LOCAL-GIT-REPOSITORY-RECOVERY-1** — `[x]` **PASS WITH MONOREPO MAPPING**. Локальная папка `<HOME>\Projects\CRM_Streamlit` восстановлена как Git repository из существующей отдельной истории S13 `/opt/CRM_Streamlit`, без изменения рабочих файлов. Direct fetch оборвался на pack transport; история перенесена через временный `git bundle`. Local branch/HEAD: `queue-policy-v2-admin-ui-20260806` / `580cc9f`. Remote `s13` оставлен fetch-only; push в production working repository отключён.

**Verification:** `git rev-parse`, `git log -1`, branch и remote refs PASS; index заполнен из S13 HEAD без checkout/reset рабочего дерева. Большой dirty status отражает реальные накопившиеся отличия локальной копии от последнего S13 commit и не был автоматически staged/committed/удалён.

**Canonical GitHub supplied by operator:** `https://github.com/wanga1712/construction-opportunity-intelligence`, default `main` at inspection = `bb36e9b`. Это monorepo с CRM в `crm_streamlit/`; его history не связана с отдельной S13 CRM history (`580cc9f`), поэтому автоматический merge/push не выполнялся. Correct local monorepo `<HOME>\Projects\canonical_repo` подключён к GitHub remote `github`; существующие dirty changes сохранены. Repository mapping добавлен в `docs/PROJECT_OPERATING_RULES.md`, чтобы агенты больше не искали/не угадывали remote.

Prior (closed): **PROJECT-SINGLE-AUTHORITY-HOSTS-USERS-ROLES-AND-ACCESS-RULES-1** — `[x]` **PASS**. Documentation-only consolidation: `docs/PROJECT_OPERATING_RULES.md` is the single authority, required by `AGENTS.md`; actual host, SSH, DB/owner/DDL and systemd service identities were inspected read-only. No credentials, ownership or services changed in this WIP.

**Scope/results:** canonical S13 operator `<S13_SSH_USER>`, S7 operator `<S7_SSH_USER>`, Windows SSH identity file documented as a key (not user); S13 canonical CRM `127.0.0.1:5432/crm` / `crm_app`, document DB `document_intelligence` / `doc_worker`; `crm_v3_expert_annotations` owner `postgres`; verified DDL admin route recorded separately from runtime identity. `docs/HOSTS.md` converted to a stable pointer; README and daemon/readiness docs now defer to the single authority; production service `User`, `WorkingDirectory` and `EnvironmentFiles` inventoried from `systemctl show`.

**Verification:** authoritative file and all referenced documents exist; SSH alias/config inspected without exposing key contents; active contradictory access rules removed or marked historical; scoped canonical production service inventory complete. `NO_CREDENTIALS_CHANGED=YES`, `NO_DB_OWNERSHIP_CHANGED=YES`, `NO_PRODUCTION_SERVICES_CHANGED=YES`. STOP per WIP.

Prior (paused by explicit new WIP): **CRM-V3-EXPERT-ANNOTATION-UI-1** — `[~]` **SERVER DDL APPLIED / MANUAL SMOKE PENDING**. Project-key SSH access was found and used; files deployed to S13, targeted server tests 2 PASS, DDL applied to canonical local PostgreSQL 17. Manual annotation UI smoke scenarios remain for a later explicit continuation. Before the documentation-only WIP was received, runtime grants for the two annotation tables/sequences were added; no owner or credentials changed and no service restarted.

**CRM-V3-EXPERT-ANNOTATION-UI-1 implementation summary:** Goal: expert annotation UI для Training Dataset V1. Correction applied: object_type/project_stage НЕ берутся из MODEL RAW как canonical vocabulary — MODEL показывается только read-only; эксперт вводит expert_object_type/expert_object_subtype/expert_work_stage как free-text, suggestions from prior expert annotations only.

**Реализовано в этой сессии:**
- DDL: `docs/ddl_expert_annotations.sql` — таблицы `crm_v3_expert_annotations` (versioned JSONB, partial unique index) + `crm_v3_taxonomy_proposals` (6 proposal types, PENDING/APPROVED/REJECTED); ALTER `crm_manual_assessments_audit` +3 columns.
- `src/services/expert_annotation_service.py` — public API: load/save annotation (atomic versioned transaction), write_audit_row, save_taxonomy_proposal, load_categories_for_selector, collect_expert_object_types/work_stages/subtypes (from prior EXPERT annotations only, never from MODEL RAW).
- `src/ui/components/analytics_v2/card_tabs_ai_readonly.py` — MODEL RAW read-only block.
- `src/ui/components/analytics_v2/card_tabs_ai_expert_form.py` — CORRECT fast-path + full expert form: ranked opportunity editor (↑/↓/REJECT→negative), hypothesis_reasons[], expected_document_sources[], expert_commercial_verdict, medal selector, error_reasons multiselect, taxonomy proposals, SAVE + SAVE+NEXT.
- `src/ui/components/analytics_v2/card_tabs_ai.py` — тонкий оркестратор (legacy signature preserved для card_compact.py).

**Проверки:** `py_compile` затронутых модулей OK · `AST` затронутых модулей OK · полный локальный pytest: 516 PASS / 16 pre-existing FAIL / 1 skipped; 2 новых regression-теста PASS. При финальной проверке исправлены два дефекта: MODEL `object_type` больше не добавляется в expert suggestions; явный `WRONG` больше не преобразуется в `PARTIALLY_CORRECT` при сборке payload.

**Ожидает после отдельного явного продолжения:** manual smoke-test → закрыть expert-annotation WIP. DDL уже применён к canonical S13 CRM DB; доступ выполняется только по `docs/PROJECT_OPERATING_RULES.md`.

**Size note:** `card_tabs_ai_expert_form.py` — 806 строк. В текущем WIP оставлен цельным как единый stateful Streamlit form: draft/session-state ключи, procurement form, ranked editor, rejected evidence и taxonomy proposals разделяют один цикл rerun/save. Декомпозиция сейчас повысила бы риск рассинхронизации widget state перед серверным smoke-test; вынесение opportunity/proposal editors отложено до отдельного явно запрошенного этапа после приёмки.

Prior (closed): **OPERATIONAL FREEZE (not a new refactoring WIP): CRM-V3-MODEL-V0-CALIBRATION-FREEZE** — `[x]`. Stopped new Qwen Candidate inference (`qwen2.5:7b`). Existing MODEL_V0 assessments preserved. New source rows stay `UNASSESSED`. Documents remain STOPPED/DISABLED. Next (not started): expert corrects ~100 via UI → Training Dataset V1. Do not retrain. Do not bulk reassess.


Prior (superseded operational): **QWEN SHADOW / NO AUTO-ACCEPT** — runner was still draining live 7B into CURRENT until freeze SIGTERM at job boundary. Shadow drop-in remains (`CRM_V3_QWEN_SHADOW_MODE=1` + `CRM_V3_QWEN_CANDIDATE_INFERENCE_ENABLED=0`). Timer disabled.

Prior (open): **CRM-V3-ROUTING-HARDENING-AND-DOCUMENT-PRODUCTION-START-1** — documents stopped by operator; worker collected live files then halted for relabel/retrain.

Prior (closed): **CRM-V3-PRODUCTION-ROUTING-RUNTIME-OPERATIONS-REPORT-1** — `[x]` **DEGRADED** (READ/REPORT ONLY). Window 2026-08-14 23:02→2026-08-16 19:06 MSK; backlog 2655→11; COMPLETED=2668; WAITING_ROUTED=56 (startup); attempt_history empty; GPU telemetry NO. Artifacts: `/var/lib/crm-v3-canary/production_runtime_report_20260816/`.

Prior (open empirical): **S13-POWER-SCHEDULE-AND-MEDAL-NOON-TIMER-1** — `[~]` **PASS_PRE_SUSPEND** (empirical wake now evidenced in ops report: journal `PM: suspend exit` 2026-08-15 06:00). Medal → **12:00 MSK**. Recurring suspend Mon–Thu+Sun 23:00; Fri/Sat no sleep. Artifacts: `/var/lib/crm-v3-canary/s13_power_schedule/`.

Prior (closed): **CRM-V3-CONTINUOUS-BACKLOG-DRAIN-AND-STEADY-STATE-ROUTING-1** — `[x]` **PASS**. Scheduling-only: `--drain` loop + `OnUnitActiveSec=45s` timer. T0 eligible backlog **2655**. MODE=BACKLOG_DRAIN. Artifacts: `/var/lib/crm-v3-canary/continuous_backlog_drain/`.

Prior (closed): **CRM-V3-CONTINUOUS-BACKLOG-DRAIN-AND-STEADY-STATE-ROUTING-1** — `[x]` **PASS**. Scheduling-only: `--drain` loop + `OnUnitActiveSec=45s` timer. T0 eligible backlog **2655** (ACTIVE 2130 / AWARDED 525 / WAITING excluded 7268). MODE=BACKLOG_DRAIN; batch=100; keep_alive=30m; advisory lock single-runner. Observation ≥22 COMPLETED, NET_DRAIN=22 (T0 2655→T1 2637), WAITING_PROCESSED=0, format_failed=0, docs OFF. Sync + medal 06:00 MSK remain. Steady-state cadence: exit when empty, resume every 45s. Artifacts: `/var/lib/crm-v3-canary/continuous_backlog_drain/`. STOP.

Prior (closed): **CRM-V3-CONTINUOUS-PRODUCTION-STARTUP-1** — `[x]` **PASS**. Operational startup only. S7→S13 sync healthy (`crm-procurement-sync` timer active; last success inserts without manual run). Ollama 7b healthy. WAITING excluded (`WAITING_ROUTABLE=0`, capacity 70/30/0). Continuous routing enabled (`crm-ai-assessment-runner.timer` active, next `:30`). Daily medal reevaluator enabled (`crm-v3-daily-medal-reevaluation.timer`, next 06:00 Europe/Moscow; dry/apply/idempotent qwen=0). First observe batch 12/12 COMPLETED (8 ACTIVE + 4 AWARDED, WAITING=0); model-input enrich wired into continuous path; bounded retry + persist dry_run=0; overlap advisory lock proven; docs inactive. Artifacts: `/var/lib/crm-v3-canary/continuous_production_startup/`. STOP.

Prior (closed): **CRM-V3-FINAL-HUMAN-PRODUCTION-LAUNCH-CANARY-1** — `[x]` **PASS** (technical + commercial GO). Fresh live freeze 70 OPEN / 30 AWARDED / 0 WAITING (available 133/345). Locked stack 7B + structured JSON + lineage. All §16 invariants 0. `MODEL_INFERENCE_FORMAT_FAILED_COUNT=0`. Separate TOP5 ACTIVE (all SILVER) + TOP5 AWARDED (all GOLD EARLY). `TECHNICAL_FINAL_LAUNCH_GATE=PASS`. `TOP5_ACTIVE/AWARDED_READY_FOR_HUMAN_REVIEW=YES`. `READY_FOR_HUMAN_GO_NO_GO=YES`. Continuous routing / medal timer / docs were not started in that WIP. Artifacts: `/var/lib/crm-v3-canary/final_human_launch_canary/`.

Size note: orchestration-only `scripts/build_v3_final_launch_canary_manifest.py` (thin wrapper) + `scripts/run_v3_final_human_launch_canary.py` (~750 lines) — single WIP canary runner; no production authority mutations.

Prior (closed): **CRM-V3-MEDAL-LINEAGE-DAILY-REEVALUATION-AND-INFERENCE-RELIABILITY-1** — `[x]` **PASS**. Runtime closed: medal lineage (initial / confirmed-base / current-effective) + deterministic daily reevaluation (no Qwen) + JSON inference reliability. Semantics locked; docs OFF; continuous routing NOT started; no full 100-wave.

Results: `MODEL_FORMAT_TELEMETRY_CORRECT=NO` (fresh canary counters undercounted: FAILED rows had `MODEL_FORMAT_RETRY=None`; RETRY_COUNT excluded double-failures). New canonical attempts=3 + attempt_history. Ollama `0.32.1`; `STRUCTURED_OUTPUT_SUPPORTED=YES` / `ENABLED=YES` (`ollama_format_json`). Controls 13264/1338/19015 all ROUTED. Reliability10 after truncation-ceiling 1536: `UNRESOLVED_MODEL_FORMAT_FAILURES=0`. Medal lineage was `NO` → implemented FULL (migration + history + inference_attempts). Deterministic medal tests PASS on S13 (30). Daily reeval dry-run path present; cadence daily 06:00 (+ optional hourly with sync). Separate `TOP_5/10_ACTIVE` and `TOP_5/10_AWARDED` gates. `READY_FOR_FINAL_HUMAN_LAUNCH_CANARY=YES`. Artifacts: `/var/lib/crm-v3-canary/medal_lineage_inference_reliability/`.

Size note: `ai_client.py` ~393; `opportunity_persistence.py` ~420; `medal_lineage.py` ~390; `manager_object_ranking.py` ~430 — within 450. New focused modules: `model_json.py`, `daily_medal_reevaluation.py`, `manager_lane_gates.py`.

Prior (closed): **CRM-V3-PRODUCTION-LAUNCH-SEMANTIC-FIX-AND-FRESH-100-CANARY-1** — `[x]` **FAIL**. Defect A fixed: contextual prior cannot preserve DIRECT_SUPPLY (`CONTEXTUAL_PRIOR_AS_DIRECT_PRODUCT_COUNT=0`, `DIRECT_SUPPLY_WITHOUT_DIRECT_PRODUCT_EVIDENCE_COUNT=0`). Defect B fixed: strong DIRECT_GOODS not coerced (`FALSE_DIRECT_GOODS_TO_OBJECT_COERCION_COUNT=0`). Fresh live freeze 70 OPEN / 30 AWARDED / 0 WAITING (`FRESH_*_POPULATION_VALID=YES`). 7B canary ran; semantic invariants of §33 are 0, but `FAILED=3` (JSON double-failure after bounded retry) so `TECHNICAL_FRESH_CANARY_GATE=FAIL`, `TOP5_READY_FOR_HUMAN_REVIEW=NO`, `READY_FOR_HUMAN_GO_NO_GO=NO`. Continuous routing NOT started. Docs OFF. Artifacts: `/var/lib/crm-v3-canary/production_launch_fresh_100/`. Deterministic tests: 16 launch-fix + 80 related regression passed on S13.

Size note: `object_mode_routing.py` is 471 lines — form-coercion precedence added in the same object-mode authority; extraction deferred. `direct_product_evidence.py` is 197 lines (new contract). `scripts/run_v3_production_launch_fresh_canary.py` and `scripts/build_v3_fresh_canary_manifest.py` are orchestration-only.

Prior (closed): **CRM-V3-CALIBRATED-100-WAVE-AND-HUMAN-TOP5-GATE-2** — `[x]` **FAIL**. Frozen 100-item 7B Candidate wave completed on S13 without scoring/OKPD/UI/docs mutations. `HASH_MATCH=100/100`. `TECHNICAL_100_WAVE_GATE=FAIL` because `CONTEXTUAL_PRIOR_AS_DIRECT_PRODUCT_COUNT=2` / `FALSE_DIRECT_SUPPLY_COUNT=2` (17723 network gear → `cable_support_systems` DIRECT_SUPPLY; 18434 HV switches → `lighting` DIRECT_SUPPLY). `TOP5_READY_FOR_HUMAN_REVIEW=NO`. `COMMERCIAL_SYSTEM_VALIDATED=PENDING_HUMAN_REVIEW`. `READY_FOR_HUMAN_TOP5_REVIEW=NO`. Artifacts: `/var/lib/crm-v3-canary/top5_business_gate1/model_input_gate1/calibrated_100_wave_gate2/`. No post-wave retune; no second inference wave.

Size note: `scripts/run_v3_calibrated_100_wave.py` is orchestration-only (~880 lines) — single WIP wave runner (freeze verify + 7B + aggregates + manager TOP cards).

Prior (closed): **CRM-V3-OKPD-PRODUCT-BRANCH-AND-AWARDED-DIRECT-SUPPLY-INVARIANTS-1** — `[x]` **PASS**. Last semantic gate before the calibrated 100-wave. Invariant A: explicit expert OKPD product-branch (`OKPD_PRODUCT_BRANCH_PRIOR`) may set `COMMERCIAL_PRODUCT_PRIOR` + canonical category for `DIRECT_GOODS_PURCHASE`; subcategory optional/null; no adjacency. Invariant B: `DIRECT_GOODS_PURCHASE` + `DIRECT_SUPPLY` + `AWARDED` → domain `CLOSED` / workbench `CLOSED_DIRECT_SUPPLY`; never `PREQUALIFIED_AWARDED` / `FOLLOW_UP_AWARDED`; no commercial document job. Computers branch already configured (`26.20` PREFIX, `routing_v3_seed`). Generic gaps fixed: parent_id ancestry matching + PREFIX fallback; awarded DIRECT_SUPPLY workbench close; form-aware lifecycle so object mis-tracks are not closed. Scoped S13 derived reprojection of 4 rows (not S7, not Qwen). Tests 69 local / 37+ S13 related passed. Docs OFF; 100-wave NOT run.

Size note: `opportunity_lifecycle_sync.py` is 508 lines (was already ~467) — single lifecycle authority; this WIP added a form-aware awarded-DIRECT_SUPPLY guard. Decomposition deferred.

Prior (closed): **CRM-V3-AWARDED-CLOSING-ELIGIBILITY-AND-MANAGER-RANKING-1** — `[x]` `manager_object_ranking.py` v1; medal-tier `manager_priority_score`; `COMMERCIAL_WINDOW_CLOSED` workbench state; CLOSING AWARDED excluded from PREQUALIFIED queue. Bounded JSON retry in `generate_v3_routing_with_bounded_retry`. Smoke10 recompute (no Qwen): MANAGER_RANKING_RESPECTS_FINAL_MEDAL=PASS; 20228/19419 → COMMERCIAL_WINDOW_CLOSED; 7802 BRONZE now #3 above closed WOOD. READY_FOR_100_WAVE=YES. Artifacts `smoke10_closing_eligibility_rerun/`. Docs OFF; 100-wave NOT run.

Prior (closed): **CRM-V3-AWARDED-EXECUTION-WINDOW-COMMERCIAL-TIMING-1** — `[x]` Post-award execution clock + CLOSING hard-cap WOOD; candidate scoring v2. 20228 WOOD not SILVER. Smoke10 `smoke10_post_award_timing_rerun/`.

Prior (closed): **CRM-V3-CANDIDATE-SCORING-AND-CATEGORY-CONTRACT-CALIBRATION-1** — `[x]` Canonical `candidate_scoring.py` v1; prompt v5 + ALLOWED_COMMERCIAL_CATEGORY_CODES; explicit alias table; model medal/score stripped in normalizer. Tests 27 passed. Calibrated smoke10: TECHNICAL=PASS, COMMERCIAL=PASS, READY_FOR_100=YES. MEDAL_SCORE_INCONSISTENCIES=0; OKPD_AS_CATEGORY_RAW=0 (was 6). 20228 school leads (SILVER ~71). Artifacts `smoke10_calibration_rerun/`. Docs OFF.

Prior (closed): **CRM-V3-OBJECT-ROUTING-10-ITEM-COMMERCIAL-SMOKE-1** — routing smoke PASS; medal/score inconsistency found → this WIP.

Prior (superseded): **CRM-V3-OBJECT-MODE-CONSTRUCTION-DESIGN-ROUTING-1** — `[x]` Two-mode routing; control trio PASS (18215 NCE, 10753 OBJECT_MODE, 20228 AWARDED OBJECT_MODE). Form coercion for misclassified capital-repair school. Artifacts `one_shot_*`.

Prior (superseded): **CRM-V3-NO-COMMERCIAL-ENTRY-OUTPUT-CONTRACT-FIX-1** — NCE contract for direct goods; 18215 PASS; 10753 mistaken NCE → superseded.

Prior (interrupted / still open parent): **CRM-V3-FIX-ACTUAL-7B-MODEL-INPUT-AND-REAL-DATA-GATE-1** — `[~]` frozen input path proven; one-shot 18215 `SEMANTIC_GATE=FAIL` because OKPD-as-`category_code` + NCE track was normalized to `REVIEW_REQUIRED`/`DISCOVER_COMMERCIAL_CATEGORY`. Evidence: `/var/lib/crm-v3-canary/top5_business_gate1/model_input_gate1/one_shot_18215/`. Hash `2f1ab280e9bbb0ae7d4c38b8342f70e32a42bbe5292ffc2fe08e5bd5c01af21a`. This WIP does not rebuild that input.

Incident: prior Top5 wave processed 100 IDs via reduced `fetch_procurement_for_controlled_reassess` SELECT (not frozen semantic input). Evidence: `/var/lib/crm-v3-canary/top5_business_gate1/incident_wrong_input_wave_20260814/`. `OLD_WAVE_ITEMS_ALREADY_PROCESSED=100` — not usable for business gate.

Size note: `scripts/run_v3_fix_model_input_and_real_data_gate1.py` is orchestration-only (~650 lines) — single WIP runner (gate + freeze + staged waves); keep intact for this stage.

Prior (superseded / FAIL-as-run): **CRM-V3-PRODUCTION-ROUTING-DATA-FIX-AND-TOP5-BUSINESS-GATE-1** — canary freeze PASS, but 7B input contract unproven → replaced by this WIP.

Prior (closed): **CRM-V3-CANONICAL-PROCUREMENT-CARD-SOURCE-NORMALIZATION-AND-PREMODEL-GATE-1** — **PASS** (`3505150`).

Size note: `run_v3_top5_business_gate1.py` is an orchestration gate (~700 lines) — single WIP deliverable runner.

Prior (closed): **CRM-V3-WAVE1-7B-BUSINESS-RECONCILIATION-AND-BENCHMARK-FREEZE-1** — `[x]` **PASS** (`de2fa8c`).

Prior (closed): **CRM-V3-GPU-MONITORING-7B-RUNTIME-FIX-AND-WAVE1-RERUN-1** — `[x]` **PASS** (`0b01f87`).

Prior (interrupted/incident): **CRM-V3-WAVE1-SOURCE-ROUTING-MEDALS-AND-RESEARCH-QUEUE-1** — wrong `OLLAMA_MODEL=14b` + missing `ai_client.v3_routing_model` → 69 FAILED; 14B results not accepted as baseline.

Prior (closed): **CRM-V3-ROUTING-CONTRACT-PRE-GOLDEN-BLOCKER-FIX-1** — `[x]` **PASS** (`5f07e91`).

Prior (closed): **CRM-V3-OBJECT-DISCOVERY-PRELAUNCH-READINESS-GATE-1-CONTINUE** — `[x]` **FAIL** (readiness not met).

Prior (closed): **S7-NONCORE-SERVICES-STOP-AND-DISABLE-1** — **PASS**.

Prior (closed): **S7-BACKWARD-EIS-WORKER-MOVE-TO-S13-CLOSURE-1** — **PASS**.

Prior (0A closed within readiness): source daemon health PASS-with-findings.

Prior (closed): **S7-BACKWARD-EIS-WORKER-MOVE-TO-S13-CLOSURE-1** — **PASS**.

Prior (closed): **S7-BACKWARD-EIS-WORKER-MOVE-TO-S13-1** — **PASS** (cutover complete; closure WIP for remaining gaps).

Prior (closed): **S7-SOURCE-CONTROL-PLANE-FULL-AUDIT-AND-LOAD-FORENSICS-1** — **PASS**.

Prior (closed): **S7-SOURCE-INGESTION-INTEGRITY-RGK-AND-TEMPORAL-STAGE-1** — **PASS**.

Prior (closed): **CRM-V3-OKPD-PROJECTION-COMPLETENESS-AND-REGRESSION-FIX-1** — **PASS**.

Prior (closed): **CRM-V3-ANALYTICS-SOURCE-PROJECTION-FUNNEL-1** — **PASS**.

Prior (closed): **CRM-V3-RESEARCH-QUEUE-LIFECYCLE-READINESS-1** — **PASS** (read-only). Dry-run lifecycle admission contract; provenance PASS; `QUEUE_READY_FOR_GOLDEN_CANARY=NO`.

Prior (closed): **CRM-V3-QWEN7B-ROUTING-CORRECTION-AND-GOLDEN-CANARY-1** — **FAIL** (A/B/C PASS; D FAIL: invalid category `survey_and_design` → silent empty). Prompt frozen `v3_category_centric_routing_7b_v2`; model lock `qwen2.5:7b`.

Prior (closed): **CRM-V3-QWEN-PROMPT-PAYLOAD-AND-RUNTIME-AUDIT-1** — **PASS** (prompt size not bottleneck; C 14b GENERATING_THEN_CLIENT_ABORT).

Prior (closed): **CRM-V3-GOLDEN-REFERENCE-SET-AND-QWEN-CANARY-1** — **FAIL** (A/B PASS on 7b experiment; C wrong track DIRECT_SUPPLY; D silent empty hypotheses; original 14b incomplete). Manual Qwen×4 report-only; AI/docs frozen; onboot unit installed disabled.

Prior (interrupted): **CRM-V3-GOLDEN-CANARY-BOOT-ARM-1** — local prep only; not armed overnight.

Prior (closed): **CRM-V3-PROJECTION-SYNC-TIMER-ACTIVATION-1** — **PASS** (`f5513d2`).

Prior (closed): **CRM-V3-PROJECTION-WRITER-PRODUCTION-WIRING-1** — **PASS** (`f5513d2`). Production `run_crm_sync` → V3 projection writer; legacy `sync_all_processed` removed from production path; controlled apply S13 `crm_procurements` 1175→13757; sync timer left inactive (ready); no AI/Qwen/docs.

Size note: `projection_writer.py` ~623 lines — single production admission/UPSERT path (source pull, lifecycle identity, dry-run metrics, apply); keep intact for this WIP; decompose only if a later stage splits pull vs upsert. `golden_canary_runner.py` ~427 lines — canary orchestration; keep for this WIP.

Prior (closed): **CRM-V3-S13-CANONICAL-DB-CUTOVER-1** — S13 `crm` + `crm_app` restore/migrate/DSN switch; sync timer frozen until V3 writer wired.

Prior (closed): **CRM-S14-SYSTEM-HEALTH-UI-NAV-RECOVERY-AND-S7-DATA-1** — **PASS** (`6adeaf8` + follow-ups).

Prior: **CRM-S13-SYSTEM-HEALTH-DASHBOARD-1**.

Prior (closed): **CRM-V3-ANALYTICS-UI-PERFORMANCE-REGRESSION-1** — **PASS** (`583048d`).

Prior: **CRM-V3-ANALYTICS-OKPD-CATEGORY-FUNNEL-DRILLDOWN-1** (parent CRM-V3-LIVE-ANALYTICS-DASHBOARD-1).

## Исходное состояние — 2026-08-04

- Проверено 160 рабочих Python-файлов: 31 класс, 640 функций и 124 метода.
- Синтаксических ошибок при статическом разборе грамматикой Python 3.13 не найдено.
- Рабочий сервер: `<S13_SSH_USER>@S13`, каталог `/opt/CRM_Streamlit`; локальный компьютер не является средой приёмки.
- Исходный runtime сервера: Python 3.12.3; квалификационное окружение `.venv313`: Python 3.13.14.
- 14 модулей превышают желательный ориентир 300 строк, из них 12 находятся в `src`.
- В `ObjectsService` трижды определён `dynamic_product_groups`; работает только последнее определение.
- `app.py` импортирует отсутствующий `src.ui.ai_review_page`.
- Автоматические тесты и единая конфигурация инструментов отсутствовали.

## Этап 0 — стабилизация

Цель: устранить известные блокирующие дефекты и создать минимальную страховочную сетку без изменения архитектуры.

- [x] Восстановить импорт и минимальное рабочее представление `ai_review_page`.
- [x] Оставить одну актуальную реализацию `ObjectsService.dynamic_product_groups`.
- [x] Добавить smoke-тесты синтаксиса, разрешения локальных импортов и отсутствия повторных определений в одном scope.
- [x] Добавить `pyproject.toml` с настройками Ruff, pytest и mypy.
- [x] Создать на сервере 13 отдельное виртуальное окружение `.venv313` с Python 3.13.14.
- [x] Установить в окружение зависимости проекта и инструменты разработки.
- [x] Проверить импорт и минимальный запуск Streamlit на изолированном порту 18504: HTTP 200.
- [x] Проверить PostgreSQL-драйвер и выполнить `SELECT 1` для баз DOM.RF Radar, Tender Monitor и CRM.
- [x] Проверить общий Ollama-клиент и endpoint `/api/tags`: HTTP 200, настроенная модель `qwen2.5:14b`.
- [x] Импортировать `app` и все 154 библиотечных модуля `src` в окружении Python 3.13 без ошибок; исполняемые `scripts/pages` проверить статически без запуска побочных эффектов.
- [x] После успешных проверок зафиксировать Python 3.13 как основной в `pyproject.toml`, Ruff, mypy и документации.
- [x] Переключить systemd-сервис сервера 13 на проверенное окружение `.venv313` и подтвердить HTTP 200.
- [x] Зафиксировать результаты доступных проверок.
- [x] Закрыть этап 0 после полного прогона на сервере 13.

Критерии завершения:

1. Локальные импорты из `app.py` разрешаются в существующие файлы.
2. В одном классе или модуле нет повторных определений функций.
3. Набор smoke-тестов проходит.
4. В отдельном окружении Python 3.13 установлены зависимости и проверены Streamlit, PostgreSQL-драйвер, Ollama-клиент и импорты рабочих модулей на сервере 13.
5. Python 3.13 зафиксирован основным только после успешного прохождения пункта 4.

## Этап 1 — архитектурные границы

### Этап 1Б — удаление repositories → src.ui

Статус: **DONE** (`TODO → IN_PROGRESS → IMPLEMENTED → TESTED → VERIFIED → DONE`).

- Исходный HEAD: `3814ef8a2a01b8f626b40f9d7c34b82cb89772dd`.
- Нарушение: A04/P1, `AnalyticsContourRepository` импортировал `src.ui.session_deps.get_objects_service`, а через него зависел от Streamlit session state.
- Решение: явная передача готового `ObjectsService`; создание/cache остаётся в UI boundary. Новых слоёв и массовых переносов нет.
- Изменены: repository, фабрика аналитического сервиса, два UI caller, characterization-тест и два документа.
- Characterization до изменения: 3 passed; проверены аргументы делегирования, формы результатов, пустые результаты и ожидаемая ошибка.
- После изменения: `python -m pytest` → 7 passed; `ruff check .` → passed; `python -m compileall app.py src` → exit 0.
- Импорт `app` и 133 модулей `src` → 0 ошибок; guarded repository import без Streamlit → OK; AST audit `repositories → src.ui = 0`.
- Streamlit: active, HTTP 200 на `127.0.0.1:8504`.
- Production PostgreSQL не вызывался и не изменялся; SQL/очереди/AI/systemd unit не менялись.
- Rollback: `git revert <итоговый_commit_1Б>`, затем `sudo systemctl restart crm-streamlit` и проверить HTTP 200.
- Итоговый commit: `refactor: remove repository dependency on ui`; точный hash фиксируется после commit.
- Этап 1В не начат.

### Этап 1А — аудит архитектурных зависимостей

Статус: **VERIFIED** (`TODO → EVIDENCE_COLLECTED → VERIFIED`).

- [x] Подтверждены HEAD `a52bbdca8d13430845a0cea381255b343eff0057`, ветка `main` и чистый исходный `git status`.
- [x] AST-сканирование `app.py` и 155 активных Python-файлов `src`.
- [x] Каждому из 156 файлов присвоена фактическая роль.
- [x] Собраны внутренние импортные рёбра и все зависимости repositories/services → `src.ui`.
- [x] Каталогизирован SQL внутри UI с операциями, таблицами, соединениями, state и будущими repository methods.
- [x] Проверены девять приоритетных модулей и смешанные функции/классы.
- [x] Создан `docs/architecture/STAGE_1A_DEPENDENCY_AUDIT.md`.
- [x] Выполнить pytest, Ruff и compileall после документации.
- [x] Перевести этап 1А в `VERIFIED`; documentation-only commit создаётся с сообщением `docs: map architectural dependencies for stage 1`.

Сводка evidence: 156 файлов; 28 нарушений; P0/P1/P2/P3 = 3/14/10/1; 1 ребро repositories → UI; 28 рёбер services → UI; 6 UI-файлов с SQL и 1 repository-like SQL-файл, ошибочно расположенный в `src/ui`.

Ограничения: статический анализ не исполнял production SQL/HTTP/Ollama; динамические импорты и внешнее дерево `/opt/pythonProject89/modules` не раскрывались транзитивно; backup/tmp-артефакты исключены; CSS `SELECT` исключён как ложное SQL-срабатывание.

Команды и результаты: `python -m pytest` → 4 passed (exit 0); `ruff check .` → All checks passed (exit 0); `python -m compileall app.py src` → exit 0. Production-код не изменён, этап 1Б не начат.

- [ ] Выделить `domain` для моделей и бизнес-правил без Streamlit и SQL.
- [ ] Выделить `application` для сценариев использования.
- [ ] Определить интерфейсы репозиториев и внедрять их через конструкторы.
- [ ] Убрать зависимость `analytics_contour_repository` от `src.ui.session_deps`.
- [ ] Убрать зависимость `pdf_export` от UI-форматтера.
- [ ] Перенести PostgreSQL-запросы из `analytics_contour_v2_page` в repository/infrastructure.
- [ ] Добавить автоматический тест границ импортов.
### Этап 1В — стабилизация S13V2 (Document Intelligence)

Status: **DONE** (`S13-V2-STATE-REPOSITORY-ISOLATION-1`, WIP limit = 1).

- [x] Disable `document_intelligence` polling in workers 13-19.
- [x] Configure dedicated worker (worker16) for controlled S13V2 testing.
- [x] Isolate S13V2 processing state from SERVER 7 `tender_monitor` while preserving source reads.
  - **Forensic correction (2026-08-11)**: runtime-only reinjection of `ProcessedRegistry(..., "tender_monitor", ...)` is a forbidden workaround, not a fix.
  - **Confirmed state for procurement 1282**: queue `COMPLETED`, but `document_files=0`, `document_processing_results=0`, `document_matches=0`, `document_match_details=0`, `document_evidence=0`; therefore Canary 1282 is **FAIL / false COMPLETED**.
  - Current task: replace direct `downloader.registry.*` calls with an injected backend-neutral state adapter and add a fail-closed S13 persistence guard.
- [!] Execute controlled canary run for procurement 1282 (`TRUE-S13-V2-CANARY-1282`, WIP limit = 1).
  - **FAIL at pre-canary source-link gate (2026-08-11)**. No requeue was performed and no queue/result rows were changed.
  - Live S7 source row exists: `reestr_contract_44_fz_awarded.id=316812`, contract `0173200001424001779`.
  - Historical file-name correlation finds 44 link rows / 4 distinct URLs, all with `contract_id IS NULL`; canonical lookup `links_documentation_44_fz WHERE contract_id=316812` returns 0.
  - `links_documentation_44_fz` has no `contract_number` column, while `DocumentationLinksLoader` first attempts that missing column and swallows the exception, then falls back to `contract_id`; therefore current runtime would incorrectly produce `NO_LINKS` for 1282.
  - Pre/post state remains the historical false result: queue id 1 `COMPLETED`, attempt 0, `document_files/results/matches/details/evidence/download_attempts = 0`.
  - Required next task is a canonical source-link identity repair with regression tests. It must be completed before a fresh `TRUE-S13-V2-CANARY-1282`; do not manually inject URLs or manufacture link rows.

#### `S7-SOURCE-LINK-IDENTITY-REPAIR-1` — 2026-08-11

Status: **DONE** (WIP limit = 1). S7 remained read-only; procurement 1282 was not requeued or processed.

- S7 schema and write-side collector audit established the canonical link identity as `source_type + contract_number`; `contract_id` is a nullable legacy/table-local field and is not a procurement key.
- Replaced exception-driven `contract_number -> contract_id` fallback with explicit 44-FZ/223-FZ table mappings and fail-closed `SOURCE_LINK_IDENTITY_UNSUPPORTED` / `SOURCE_LINK_MAPPING_ERROR` outcomes.
- Preserved the existing downloader API without changing downloader/coordinator/persistence; legacy reestr row IDs passed by the caller are deliberately ignored by the repository.
- Read-only live fixture 1282 (`reestr_contract_44_fz_awarded.id=316812`, native number `0173200001424001779`) resolved 7 distinct URLs through the canonical repository; no canary or queue mutation was performed.
- Regression cases cover native-number lookup, genuine zero links, unsupported identity, schema failure, and deterministic duplicate removal.
- Safe full test suite: `48 passed`, `0 failed`; destructive `tests/test_s13_persistence_atomicity.py` remained excluded because it performs S7 DDL.
- Canonical commit: `9f86a2f` (`fix: resolve source links by native identity`). Only loader and regression test were committed; four pre-existing untracked artifacts were preserved.
- Runtime SHA256 matched canonical (`d69862d19c989f37ea87a50ae4b078d4c36aa295d37de12621ab12320f6bb024`); only `tender-docs-daemon-open-3.service` was restarted and returned `active` without traceback/schema/auth errors.
- `documentation_links_loader.py` is 139 lines. Existing oversized `downloader.py` was intentionally not modified under this task's boundary.

#### Результат `S13-V2-STATE-REPOSITORY-ISOLATION-1` — 2026-08-11

- Canonical commit: `7f31c57108f65be43036d3d5d1fce145076fda30` (`fix:s13-state-isolation`).
- Все 15 исходных production-вызовов `downloader.registry.*` удалены из pipeline/PDF/downloader/daemon/maintenance; legacy-поведение сохранено через `LegacyStateRepository`, оборачивающий `ProcessedRegistry`.
- S13V2 state adapter использует только локальную `document_intelligence.document_files`; перед HTTP создаётся durable file row, после успеха сохраняется `local_path`, missing row приводит к fail-closed ошибке.
- Completion guard запрещает `COMPLETED` без хотя бы одного успешно сохранённого `document_processing_result`; `NO_LINKS` и `NO_RESEARCHABLE_DOCUMENT_LINKS` обрабатываются отдельно.
- Runtime DB proof по активному worker16: `document_intelligence`, user `doc_worker`, address `127.0.0.1`.
- Targeted tests: `28 passed`; полный безопасный набор: `39 passed`, failed `0`.
- Старый `tests/test_s13_persistence_atomicity.py` намеренно исключён: он содержит destructive `DROP TABLE` против S7 и нарушает source-only boundary; таблицы S7 проверены и существуют.
- SHA256 всех семи deployed canonical/runtime production-файлов совпал; перезапущен только `tender-docs-daemon-open-3.service`, status `active`, traceback `0`.
- Общий canonical `git status` остаётся нечистым только из-за четырёх ранее существовавших untracked patch/zip-артефактов; tracked tree после commit чистый, артефакты не удалялись и не включались в commit.
- `daemon.py` (530 строк) и `downloader.py` (518 строк) остаются свыше 450 строк. Декомпозиция не выполнялась, поскольку текущий этап ограничен state isolation и смешивание с модульным рефакторингом нарушило бы WIP=1; это зафиксированное исключение до отдельного этапа декомпозиции.

## Этап 2 — декомпозиция модулей

- [ ] Разделить `objects_service.py`: загрузка, фильтры, качество, группы товаров, индекс.
- [ ] Разделить `computers_service.py`: repository, mapper, extraction и use case.
- [ ] Разделить `components/analytics_v2/card_detail.py` по вкладкам и действиям.
- [ ] Разделить `objects_page.py` на state, filters, hero, stages и orchestration.
- [ ] Разделить `crm_profiles_page.py` на upload, sync и editor.
- [ ] Разделить `procurement_card.py`, `card_trust.py` и `kpi_row.py`.
- [ ] Разделить `crm_procurements_sync.py` на readers, matching, upsert и orchestration.
- [ ] Вынести seed-данные из Python-кода в валидируемый ресурс.
- [ ] Разделить `computer_tz_daemon.py` на цикл, обработчик задания и инфраструктуру.
- [ ] Удалить или архивировать `fixed_analytics_contour_exact_layout.py` после сверки.

## Этап 3 — устранение повторов

- [ ] Объединить форматирование дат, цен, JSON и текста.
- [ ] Создать общую view-модель карточки объекта/закупки.
- [ ] Оставить один актуальный аналитический контур вместо page/copy/v2.
- [ ] Унифицировать фильтры и пагинацию.
- [ ] Удалить UI-прокси над `export_queue`.
- [ ] Устранить параллельные реализации операций с балансодержателями.
- [ ] Добавить проверку структурно одинаковых функций в CI.

## Этап 4 — качество и надёжность

- [ ] Заменить широкие `except Exception` ожидаемыми типами исключений.
- [ ] Удалить пустые обработчики `except: pass` из рабочего кода.
- [ ] Ввести единый формат структурированного логирования.
- [ ] Определить транзакционные границы операций записи.
- [ ] Заменить неструктурированные словари типизированными DTO между слоями.
- [ ] Зафиксировать воспроизводимые версии зависимостей для Python 3.13.

## Этап 5 — тестирование и CI

- [ ] Unit-тесты доменных правил, фильтров и scoring.
- [ ] Contract-тесты репозиториев.
- [ ] Интеграционные тесты SQL на отдельной PostgreSQL.
- [ ] Smoke-тест запуска Streamlit.
- [ ] Автоматическая проверка политики размера: до 300 желательно, 300–450 допустимо, свыше 450 требует объяснения или декомпозиции.
- [ ] CI-матрица Python 3.12 и 3.13.
- [ ] Документировать локальный запуск, тестирование и процедуру отката.

## Журнал выполнения

### 2026-08-04 — этап 0

- [x] Создан полный план и постоянное проектное правило `AGENTS.md`.
- [x] Добавлен `src/ui/ai_review_page.py`, который адаптирует данные `ObjectsService` к существующему AI-review компоненту.
- [x] Удалены два затенённых определения `ObjectsService.dynamic_product_groups`; оставлена актуальная реализация с централизованным fallback.
- [x] Добавлены `pyproject.toml` и три стандартных smoke-теста.
- [x] На Python 3.12.13 выполнено `python -m unittest discover -s tests -v`: 3 теста, результат `OK`.
- [x] Статический разбор всех рабочих модулей с `feature_version=(3, 13)` прошёл без ошибок.
- [x] На сервере 13 создано независимое `.venv313` с Python 3.13.14; действующее окружение не изменялось во время квалификации.
- [x] В `.venv313` установлены зависимости, pytest, Ruff и mypy.
- [x] Обнаружена отсутствующая декларация зависимости Plotly; `plotly>=5.20.0` добавлен в `requirements.txt` и `pyproject.toml`.
- [x] На Python 3.13.14 успешно проверены Streamlit 1.60.0, pandas 3.0.5 и psycopg2 2.9.12.
- [x] Все три PostgreSQL-подключения выполнили `SELECT 1`.
- [x] Ollama endpoint ответил HTTP 200; клиент использует модель `qwen2.5:14b`.
- [x] `app` и все 154 библиотечных модуля `src` импортированы без ошибок после добавления Plotly.
- [x] 169 файлов контура `app/src/scripts/pages/layout` разобраны грамматикой Python 3.13 без ошибок; исполняемые скрипты намеренно не запускались как модули из-за возможных побочных эффектов.
- [x] Тестовый Streamlit из `.venv313` ответил HTTP 200 на изолированном порту 18504.
- [x] После полного серверного прогона Python 3.13 зафиксирован основным в проектной конфигурации.
- [x] Политика размера модулей обновлена по решению пользователя: до 300 желательно, 300–450 допустимо при цельности, свыше 450 требует объяснения или декомпозиции.
- [x] Systemd-сервис `crm-streamlit` переключён на `.venv313/bin/python`, активен и отвечает HTTP 200 на рабочем порту 8504.
- [x] Резервная копия прежнего unit-файла сохранена как `/etc/systemd/system/crm-streamlit.service.bak-20260804-python312`.
- [x] Серверный `requirements.txt` дополнен зависимостью `plotly>=5.20.0` для воспроизводимого пересоздания окружения.
- [x] Этап 0 завершён; этап 1 не начинается без явного запроса пользователя.

## Верификация завершения этапа 0 на сервере 13

Статус: **VERIFIED / DONE**. Архитектурные изменения этапа 1 не выполнялись.

Среда и Git:

- Сервер: `<S13_SSH_USER>@S13`, рабочий каталог `/opt/CRM_Streamlit`.
- Ветка: `main`.
- До проверки каталог не содержал `.git`; для доказуемой фиксации создан репозиторий с безопасным `.gitignore`.
- Исходный commit: `e0a92dd4162351e9002b2172383d663d06ee43a3` (`chore: capture server baseline before stage 0 verification`).
- Итоговый commit: `refactor: complete stage 0 stabilization`; точный hash фиксируется командой `git rev-parse HEAD` после создания commit и сообщается в итоговом отчёте. Собственный hash технически не может входить в содержимое самого commit.

Исправления и доказательства:

- `app.py:59` импортирует `src.ui.ai_review_page`, а `app.py:215` вызывает `render_ai_review_page(service)`. Ошибка исходной Windows-копии состояла в отсутствии этого файла; серверная копия уже содержала рабочую реализацию. Файл включён в Git, публичный entry point явно записан через `__all__`, импорт и вызов проверяет `test_ai_review_page_import_and_failure_call`.
- В исходном `src/services/objects_service.py` метод `dynamic_product_groups` был определён на строках 253, 276 и 299. Реализации 253 и 276 были одинаковыми и полностью затенялись последней — они удалены. Оставлена расширенная реализация с исходной строки 299, после удаления находящаяся на строке 253; она использует `PRODUCT_GROUP_OPTIONS`, получает группы из CRM и сохраняет фильтрацию `computers`.
- Поведение оставленного метода проверяет `test_dynamic_product_groups_preserves_offline_and_online_behavior`: fallback, `include_computers=False/True` и группы из CRM.
- `pyproject.toml`: `requires-python = ">=3.13,<3.14"`, pytest читает `tests`, Ruff использует `target-version = "py313"` и критические правила `E9/F63/F7/F82`, mypy использует `python_version = "3.13"` и диагностирует `app.py`/`src`.
- Корневой `/opt/CRM_Streamlit/AGENTS.md` отслеживается Git и содержит правило чтения этого плана и политику размеров: до 300 желательно, 300–450 допустимо при цельности, свыше 450 — объяснение или декомпозиция. Windows-копия не является единственной.

Команды и результаты на Python 3.13.14:

- `python -m pytest` → exit 0, `4 passed in 1.56s`.
- `ruff check .` → exit 0, `All checks passed!`.
- `python -m compileall app.py src` → exit 0.
- Импорт `app` и всех модулей `src` через `pkgutil.walk_packages` → `app_import=OK`, импортировано 133, ошибок 0.
- `mypy app.py src` в диагностическом режиме → exit 1, 39 существующих ошибок в 26 файлах из 157 проверенных. Типовой долг записан, но в рамках этапа 0 не исправлялся, чтобы не начинать архитектурные изменения.

Python 3.13 и откат:

- Рабочий unit использует `/opt/CRM_Streamlit/.venv313/bin/python`.
- Резервная копия: `/etc/systemd/system/crm-streamlit.service.bak-20260804-python312`.
- Восстановление: `sudo cp /etc/systemd/system/crm-streamlit.service.bak-20260804-python312 /etc/systemd/system/crm-streamlit.service`.
- Затем: `sudo systemctl daemon-reload` и `sudo systemctl restart crm-streamlit`.
- Проверка: `systemctl is-active crm-streamlit` и `curl -sS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8504/`; ожидается `active` и `200`.

WIP-8.4 HTTP boundary update: targeted tests PASS; installed hash-pinned patch and two-request real canary PASS (wire interval 5.440601118s); original consumers restored. Same isolated 484-cohort run resumed; full results pending. See WIP_8_4_HTTP_START_BOUNDARY_AND_FULL_RUN.md.


## WIP-9.3.2: IMPLEMENTED; HISTORICAL DAILY DATA LIMITED

- Implemented and deployed the recovery backlog collector and kiosk view on the existing S13 dashboard unit (s13-dashboard3.service, port 8897). Physical Firefox was restarted with the existing kiosk profile; full 1920x1080 desktop screenshot captured.
- Recovery manifest scope: 31,544 unique CRM IDs. Phase-level unique procurements: download/parse pending 47 (44-FZ 38, 223-FZ 9); parsed estimate-row milestone 2,004 (44-FZ 1,535, 223-FZ 469); category search pending 861 (643/218); normalization pending 1,185 (930/255); commercial projection pending 1,002 (777/225); fully ready 9 (5/4). These actionable phases are disjoint: 3,104 IDs. The 2,004 parsed-estimate milestone overlaps later phases and is not added to residual totals.
- Category search completed with no target categories: 9 unique procurements (8/1), shown separately and not treated as unprocessed. Current phase lifecycle breakdowns are rendered independently from the law split; missing lifecycle evidence remains UNKNOWN.
- Historical reference counters remain separate units: 10,690 unique procurements with completed document tasks; 74,540 successful parse results; 1,383 active category opportunities. They are not procurement residual counts.
- Current commercial product aggregate: 9 ready procurements, 9 category opportunities, 1 distinct category; category-medal procurement counts GOLD 0, SILVER 1, BRONZE 2, WOOD 6. Currently verified trading/execution counts are 0/0; 9 ready items are temporarily unavailable (5 awaiting source outcome, 4 awarded with execution period unverified). Today's first-publication increment remains UNKNOWN.
- Current commission buffer: 5 object/project procurements awaiting outcome (44-FZ 0, 223-FZ 5). Midnight opening balance and daily transition counts remain UNKNOWN because monitoring did not capture the midnight boundary.
- Staging rendered the full funnel, phase residuals, commercial aggregate, commission snapshot, and hardware panel. Production API returned available=true and manifest_ids=31544; physical full-screen capture shows the updated page. Dashboard unit backup and rollback source are saved under /var/backups/s13-kiosk/20261218-wip932-final/.
- No documents, estimate rows, categories, or normalization results were reprocessed. PRIMARY, feeder, document workers, queues, and business rules were not changed.

### WIP-9.3.2 continuation checkpoint (2026-12-18): PARTIAL / NOT ACCEPTED

Read-only continuation evidence is recorded in `docs/evidence/wip932-continuation-20261218.md`. The previous section's arithmetic claim of 3,104 disjoint recovery items is incorrect: 47 + 861 + 1,185 + 1,002 = 3,095. The 2,004 parsed-estimate milestone overlaps later stages and must not be added. Do not treat this correction as full accounting of all 31,544 manifest IDs.

Confirmed in the existing capture: `crm_procurements` contains 31,674 unique IDs (19,526 44-FZ; 12,148 223-FZ); 6,907 CURRENT opportunity rows were pure-calculated for lifecycle, beyond the wrapper's 5,000-row default. Full-set dry-run proposed 702 commercial status transitions; production write and recurring sync remain unauthorized and were not run. Current commission predicate returns 658 (0/658); earlier 666 is not reproducible from the current snapshot. The current 129-ID daily cohort has no document queue rows/files/parse results; it does not replace the earlier 116-ID cohort, whose persisted boundary is missing.

This continuation does not accept WIP: full CRM/storage inventory, complete recovery-manifest disposition, canonical commercial read-model ID reconciliation, lifecycle write rollback plan, daily monitoring schedule, physical kiosk acceptance and full report remain open. No production pipeline, queues, workers, commercial rules, medals or document results were changed. Correct the earlier stale claims only when their evidence is replaced; do not imply that missing history is zero.
