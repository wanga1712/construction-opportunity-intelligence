# WIP-8.4 — фактический прогон исторической когорты

Current status: **BLOCKED / INCOMPLETE**. This document retains the initial run below. The subsequently approved two-SQL runtime patch is installed; direct canary passed, but extended testing found unsafe actual HTTP-start spacing. See [current report](WIP_8_4_SHARED_THROTTLE_RESUME.md). Worker remains inactive. Historical lifecycle was repaired only in isolation; task 312 is now PENDING.

## Initial run snapshot (superseded where noted above)

Статус: **BLOCKED / INCOMPLETE**, 15.12.2026. Прогон начат, но не завершён: существующий общий throttle допускает интервалы меньше согласованных 5 секунд. Экспериментальный worker остановлен; production-код, сервисы и очереди не переключались. Для продолжения необходимо отдельное согласование исправления общего production runtime, затем проверка исправления. Повторять квалификацию или PostgreSQL acceptance не требуется.

## Контур и границы

Разработка и запуск: S13 Linux, `/opt/construction-opportunity-intelligence`, ветка `wip-8.4-live-cohort-pipeline`, база Git `0be9e2f8afddaed11076244e9b8a54acc2c96355`. Исполняемый существующий runtime: `/opt/tender_documents_research`, его venv; канонические исходники и установленный runtime различаются, хеши реально использованных файлов сохранены в evidence.

Изолированная БД `crm_wip84_documents_20261215` создана с существующей схемой document_intelligence, без изменения схемы. Файлы, приватный снимок effective environment, сохранённый manifest и планы: `/data/tender-documents/wip84-20261215`. Приватное окружение с credentials не публикуется. Исходные и распакованные файлы сохранены. Ничего не очищено и не сброшено, задача PROCESSING оставлена для последующего контролируемого восстановления.

Production-соединения источников и CRM принудительно read-only. Исключения — существующие DownloadCoordinator и PostgresEisStateStore для разрешённых advisory locks, download_throttle и EIS telemetry/state. Задания, document_files и structured_estimate_rows записывались только в изолированную БД. S7, реальные коммерческие статусы, категорийные карточки и медали не изменялись. DeepSeek, нормализатор, категорийный скоринг и повторный acceptance не запускались.

## Использованный путь

Существующие prepare_document_plans/write_queue_plan, native daemon run_forever/run_once, weighted claim, prefetch/downloader, archive extractor, parser factory и raw estimate persistence. Альтернативной очереди и собственного алгоритма выдачи нет. Инициализация daemon собрана без глобального startup maintenance/reset и категорийной проекции. Адаптеры ограничивают идентичности когорты, подставляют сохранённую квалификацию и историческую дату, направляют persistence в изоляцию и записывают наблюдения. Извлечение использует существующий универсальный extractor и writer; категория не вычисляется.

Сохранённая когорта: saved484.json WIP-8.2, SHA256 `2f3baf91c7121d3169f1a4f3cc27b94438f9f9d04ec495cbdc5b35fef5ebcb14`. Верифицированы 484 уникальных canonical id, полное равенство сохранённых результатов и обеих медалей в очереди. Дополнительные acceptance-записи не включались.

## Учёт 484 закупок

| Показатель | Количество |
|---|---:|
| GOLD / SILVER / BRONZE / WOOD | 10 / 156 / 41 / 277 |
| OBJECT_PROJECT / DIRECT_SUPPLY / DESIGN / OTHER | 229 / 175 / 31 / 49 |
| Исходные Quality Gate PASS / REVIEW / INVALID | 384 / 98 / 2 |
| PRE_RESEARCH_WAITING после остановки | 411 |
| PROCESSING после остановки | 1 |
| SKIPPED_NOT_TARGET | 49 |
| NO_LINKS | 23 |

Все 484 учтены, но не все обработаны. Два INVALID сохранены; документный admission не означает принятия квалификации. В provenance явно записаны `primary_quality_gate_accepted=false` и `NOT_GRANTED_BY_DOCUMENT_ADMISSION`.

Историческая дата адаптирована на 03.12.2026 без записи в CRM. Ограничение: у manifest нет award_status и source_status отсутствует; native classifier присвоил первому заданию SUBMISSION_CLOSED. Полная корректность исторической коммерческой актуальности пока не подтверждена; это необходимо разрешить перед продолжением, не подменяя реальные статусы.

Фактический claim только один: queue_id=312, procurement_id=488408, GOLD, OBJECT_PROJECT, work_tier=2. Полный порядок GOLD/SILVER/BRONZE/WOOD и преимущество DIRECT_SUPPLY **не подтверждены** из-за остановки. Нативная взвешенная очередь сохранена; строгую сортировку всех медалей и коммерческий бонус не внедряли. Категорийный +4 не применялся. Наличие требуемого преимущества DIRECT_SUPPLY остаётся открытым критерием, не объявлено выполненным.

## Effective configuration

MAX_ACTIVE_DOWNLOADS=4; DOWNLOAD_STAGGER_INTERVAL_MS=5000; DOWNLOAD_PARALLEL=2; DOWNLOAD_START_PARALLEL=1; DOWNLOAD_DELAY_SECONDS=2; MAX_DOWNLOAD_RETRIES=3. Shared crm-background-compute.slice: 5 CPU. Использованы реальные environment и service properties существующего open worker, а не значения по умолчанию. Новых числовых лимитов времени/объёма эксперимента нет.

Наблюдавшиеся EIS connect/read timeouts: 75/300 секунд. Все семь запросов прошли direct path, HTTP 200. Proxy/fallback в этом частичном запуске не упражнялись; `_request` остаётся штатным с общей координацией, дополнительное наблюдение останавливает запросы при 403/429/недоступности guard. Обход блокировок не выполнялся. Общий limiter, история и счётчики не сбрасывались.

## Время и объём (частичный запуск)

| Этап | Наблюдения | Суммарное время, с |
|---|---:|---:|
| Подготовка и постановка 484 | 1 | 47.313 |
| Копирование 18 уже имеющихся файлов | 1 | 0.173 |
| Native claim | 1 | 0.110 |
| Загрузка и распаковка native prefetch | 1 | 22.365 |
| HTTP, включая ожидание в native пути | 7 | 28.574 |
| Распаковка | 7 | 0.487 |
| Извлечение/сохранение исходных строк | 31 | 1.644 |

Постановка: 10.23 закупки/с; копирование cache: 5 687 757 байт. Сетевой объём семи исходных файлов: **32 753 513 байт**; request telemetry bytes_received остался 0, поэтому объём взят из native document_files для семи реально захваченных document id 1820–1826. Это не число wire bytes с HTTP overhead. После распаковки/cache всего 98 COMPLETED file records, 83 498 001 байт; исходных ссылок 3046, после распаковки всего 3119 file records. Суммировать распакованные файлы как скачанный объём нельзя.

Извлечено **275 строк** одной закупки, 16 source identities; category_code заполнен у 0 строк. Ошибок raw extraction в журнале нет. Полный parse/task/persistence span не завершён к остановке, итоговая производительность закупок и средняя скорость полного конвейера **не измерены**. Интервалы вложены и часть работ параллельна: суммы таблицы не являются wall-clock временем всего прогона. Run start 12:22:48 MSK; stop marker примерно 12:25:02 MSK, включая диагностическое наблюдение. Нельзя экстраполировать эту выборку на 484 или трактовать HTTP duration как отдельное чистое сетевое время.

## Блокирующий дефект

В `_throttle` транзакция начинается до ожидания блокировки/паузы, а NOW() фиксирует время начала транзакции. Запись last_start_at после ожидания получает устаревшее время. Зафиксированы request events 247377–247383, HTTP 200; интервалы 5.009, **0.468**, 5.005, **0.656**, 5.001, **4.848** секунды при effective 5 секундах. Сопоставление запросов с экспериментом — SHA256 URL в evidence; исходные URL не публикуются.

Получения 403/429 в эксперименте не было; остановка вызвана нарушением интервала, а не попыткой обхода ограничения доступа. Canonical concurrency_manager.py содержит минимальную замену NOW() на clock_timestamp() для измерения и записи времени. Существующие блокировки, общая строка и лимиты сохранены. **Исправление не развернуто и не проверено реальным runtime.** Файл network-blocker.json запрещает повторный запуск worker через launch.py.

Дополнительно исправлен unbound parse_path в PDF raw extraction (одна строка); в экспериментальном процессе применена та же строка без изменения установленного runtime. Начальная подготовка неверным интерпретатором завершилась отсутствием dotenv до постановки; последующий штатный venv использован успешно. Глобальных reset/requeue/cleanup не было.

## Проверки и публикация

Выполнены read-only сверки изолированной БД с сохранённой когортой, снимок telemetry, проверка остановленного worker. Перед commit: синтаксическая компиляция изменённых Python без исполнения, git diff --check. Широкие тесты, повторный PostgreSQL acceptance и повторная AI-квалификация не выполнялись. Эти проверки не подтверждают runtime исправление throttle.

Evidence: `docs/diagnostics/wip8_4/summary.json`, `cohort_queue_484.json`, `claim_order.json`, `eis_request_evidence.json`, `events.jsonl`, `runtime_hashes.json`, `network-blocker.json`. Скрипты: `scripts/wip84/`. Публикация выполняется с S13; полный локальный и удалённый SHA сверяется после push и сообщается в результате. Merge в main не выполняется.
