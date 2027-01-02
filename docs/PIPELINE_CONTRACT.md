# Analytical pipeline contract — target direction and implementation evidence

User-directed correction, 2027-01-02 (WIP-9.6). Stage6 is restored as an independent downstream category-search stage over persisted Stage5 results. It does not become a prerequisite for downloading or parsing. Procurement medals, including PRIMARY, remain unchanged. A procurement may match multiple categories. A completed search with no matches is a confirmed Stage6 outcome. Stage7 normalization remains deferred and must not run.

| Stage | Boundary | Implementation / acceptance status |
|---:|---|---|
| 1 | S7 → S13 source/history transfer | Existing source authority; exact runtime handoff not fully verified |
| 2 | Business admission | Commercial eligibility, not mandatory category presence; existing canonical authority |
| 3 | Gonka PRIMARY, procurement-level qualification and medal | Append-only accepted result; no Stage6 medal mutation |
| 4 | Document download | Existing downloader; independent of Stage6 completion |
| 5 | Parsing and extraction of document content | Persisted per-document results in `stage5_parse_results`; continues independently |
| 6 | Category search and assignment | Restored as an independent downstream queue over saved Stage5 results; reuses `MatchEngine`, CRM taxonomy and `document_matches` / `document_match_details`; complete no-match search is recorded; deployment and 20-procurement quality gate tracked in CURRENT_WIP.md |
| 7 | Structuring and normalization of extracted facts | Deferred; do not launch in WIP-9.6 |
| 8 | Commercial object/card projection | Deferred; do not launch in WIP-9.6 |

Stage6 searches saved Stage5 text and structured rows, including search terms and brands, with exact/fuzzy MatchEngine behavior and subcategory exclusions. Results retain procurement, source Stage5 result/document and source row provenance. Queue retries must be idempotent by Stage5 result identity and preserve existing confirmation data. New completed Stage5 results re-open downstream search independently of download/parsing. Kiosk reports Stage6 debt and completion from `post_parse_category_jobs`.

## Stage 4 contract requirements (WIP-9.6.1 implementation prepared; production acceptance pending)

- Input: canonical CRM procurement ID, accepted applicable PRIMARY result, commercial eligibility and canonical document links. Do not require category_code, current category opportunity or a category job.
- Acquisition: targeted documents before HTTP, using existing document routing and skip-list rules; estimates, quantity statements, specifications and applicable technical/project documents, not every attachment. Every supported ZIP/RAR archive surviving the baseline skip list is selected regardless of procurement mode, medal or separately named targets; retain incomplete/unsupported archive cases for review. Always select GSFX by extension; validate its native container integrity, preserve it intact for stage 5. Do not infer archive content or structured estimate completeness from a filename. Persist selection evidence; no automatic exhaustive fallback. Distinguish no eligible links from links present but no selected target. This is independent of product-category matching.
- Output: verified downloaded artifact and durable file identity/metadata for the selected scope, or explicit no-links/failure/hold disposition. Reuse valid existing artifacts; retain evidence for intentional file retirement. Do not conflate stage-4 completion with full research completion.
- Execution: existing downloader and persistence, with isolated DOWNLOAD_ONLY boundary, bounded claims and safe retries. The published legacy document worker combines download, parse and match; this is a known implementation gap, not permission to run all stages.
- Acceptance: exact ID-level dry-run, staging evidence that download works without invoking stages 5 onward, idempotency, preserved history and prepared rollback. WIP-9.6.1 authorizes scoped publication and controlled deployment; production acceptance remains pending until runtime evidence is recorded in CURRENT_WIP.md.
- Other stage owners, exact state names, transition predicates and schema changes must be verified in their own WIPs. Do not invent runtime state values in this document.

The technical pipeline is distinct from commercial lifecycle, medal lineage and user-facing availability. Kiosk monitoring is observational, not business authority. Existing approved commercial timing and lifecycle rules remain applicable. WIP-9.6.1 implementation and deployment status is recorded in CURRENT_WIP.md; this contract alone does not establish runtime acceptance.

## Суточный учёт и перенос очередей киоска

Для всех восьми этапов суточные поступления и завершения считаются по фактическим временным меткам в интервале 00:00–24:00 `Europe/Moscow`. Остаток на начало суток фиксируется при первом доступном достоверном снимке каждого этапа и сохраняется неизменным до следующей даты; его значение и время фиксации сохраняются в существующем `kiosk_monitor_meta`. Текущие задания, отложенные повторы, незавершённые ошибки и HOLD не обнуляются при смене суток, сне или перезапуске S13; они восстанавливаются из штатных источников БД. Новые суточные счётчики начинаются с нуля, а рабочий остаток переносится. Если источник недоступен или состояние не доказано, киоск показывает неизвестное значение, а не ноль. При старте мониторинга и после пробуждения выполняется немедленный полный снимок независимо от расписания таймера. В колонке «Поступило сегодня» основной объём для каждого этапа равен зафиксированному остатку на начало суток плюс подтверждённым новым поступлениям текущих суток; подпись показывает «Остаток: N · Новые: +M». Обработка в течение дня не уменьшает начальный остаток. Текущий необработанный объём показывается отдельно в «В работе / ожидают»; при отсутствии новых поступлений накопленная задолженность всё равно входит в объём работы на сегодня. Если любая часть суммы неизвестна, итог также остаётся неизвестным.
