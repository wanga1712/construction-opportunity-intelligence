# Analytical pipeline contract — target direction and implementation evidence

User-directed correction, 2026-12-21/22. The target pipeline is procurement-level: Gonka PRIMARY assigns the procurement medal. Predefined product-category search is not a mandatory independent stage or a prerequisite for download, parsing or subsequent analytical processing. Historical category opportunities, matches and medal lineage remain preserved; their presence is not proof of completion of the new pipeline. This supersedes the mandatory category-search dependency in earlier V3 workflow descriptions, not historical facts or unrelated business contracts.

| Legacy stage ID | Target boundary | Implementation / acceptance status |
|---:|---|---|
| 1 | S7 → S13 source/history transfer | Existing source authority; exact runtime handoff not fully verified |
| 2 | Business admission | Commercial eligibility, not mandatory category presence; existing canonical authority |
| 3 | Gonka PRIMARY, procurement-level qualification and medal | Append-only accepted result; requalification recovery components PARTIAL |
| 4 | Document download | Current recovery scope, WIP-9.4.1; reuse existing downloader; isolate from parsing/matching |
| 5 | Parsing and extraction of document content | Deferred, separately authorized after stage 4 acceptance; no mandatory category matching |
| 6 | Historical category search and assignment | REMOVED as mandatory target stage; do not restore or dispatch post_parse_category_jobs for this recovery |
| 7 | Structuring and normalization of extracted facts | Deferred; precise contracts to be established in its own WIP |
| 8 | Commercial object/card projection | Deferred; precise contracts to be established in its own WIP |

There are seven target processing boundaries, retaining legacy identifiers here solely for continuity with existing logs and kiosk references. No kiosk renumbering or UI change is authorized by this correction.

## Stage 4 contract requirements (approved direction; implementation pending)

- Input: canonical CRM procurement ID, accepted applicable PRIMARY result, commercial eligibility and canonical document links. Do not require category_code, current category opportunity or a category job.
- Acquisition: targeted documents before HTTP, using existing document routing and skip-list rules; estimates, quantity statements, specifications and applicable technical/project documents, not every attachment. Every supported ZIP/RAR archive surviving the baseline skip list is selected regardless of procurement mode, medal or separately named targets; retain incomplete/unsupported archive cases for review. Always select GSFX by extension; validate its native container integrity, preserve it intact for stage 5. Do not infer archive content or structured estimate completeness from a filename. Persist selection evidence; no automatic exhaustive fallback. Distinguish no eligible links from links present but no selected target. This is independent of product-category matching.
- Output: verified downloaded artifact and durable file identity/metadata for the selected scope, or explicit no-links/failure/hold disposition. Reuse valid existing artifacts; retain evidence for intentional file retirement. Do not conflate stage-4 completion with full research completion.
- Execution: existing downloader and persistence, with isolated DOWNLOAD_ONLY boundary, bounded claims and safe retries. The published legacy document worker combines download, parse and match; this is a known implementation gap, not permission to run all stages.
- Acceptance: exact ID-level dry-run, staging evidence that download works without invoking stages 5 onward, idempotency, preserved history and prepared rollback. Production requires separate approval.
- Other stage owners, exact state names, transition predicates and schema changes must be verified in their own WIPs. Do not invent runtime state values in this document.

The technical pipeline is distinct from commercial lifecycle, medal lineage and user-facing availability. Kiosk monitoring is observational, not business authority. Existing approved commercial timing and lifecycle rules remain applicable. This document changes target scope only; it does not deploy code, mutate databases, queues or services, or establish implementation success.

## Суточный учёт и перенос очередей киоска

Для всех восьми этапов суточные поступления и завершения считаются по фактическим временным меткам в интервале 00:00–24:00 `Europe/Moscow`. Остаток на начало суток фиксируется при первом доступном достоверном снимке каждого этапа и сохраняется неизменным до следующей даты; его значение и время фиксации сохраняются в существующем `kiosk_monitor_meta`. Текущие задания, отложенные повторы, незавершённые ошибки и HOLD не обнуляются при смене суток, сне или перезапуске S13; они восстанавливаются из штатных источников БД. Новые суточные счётчики начинаются с нуля, а рабочий остаток переносится. Если источник недоступен или состояние не доказано, киоск показывает неизвестное значение, а не ноль. При старте мониторинга и после пробуждения выполняется немедленный полный снимок независимо от расписания таймера. В колонке «Поступило сегодня» основной объём для каждого этапа равен зафиксированному остатку на начало суток плюс подтверждённым новым поступлениям текущих суток; подпись показывает «Остаток: N · Новые: +M». Обработка в течение дня не уменьшает начальный остаток. Текущий необработанный объём показывается отдельно в «В работе / ожидают»; при отсутствии новых поступлений накопленная задолженность всё равно входит в объём работы на сегодня. Если любая часть суммы неизвестна, итог также остаётся неизвестным.
