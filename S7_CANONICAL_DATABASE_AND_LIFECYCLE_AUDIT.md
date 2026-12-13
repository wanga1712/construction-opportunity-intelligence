# S7: аудит канонической БД и жизненного цикла закупок

**Дата проверки:** 13.12.2026 (MSK). **Режим:** read-only. Проверялись метаданные PostgreSQL, его накопленная статистика, код на S7, systemd и journal. DDL, запуск обработчиков и изменения не выполнялись.

## 1. Карта СУБД, баз и схем S7

На проверенном хосте используется PostgreSQL 17 (`postgresql@17-main.service`, active). В кластере видны базы: `Reestrzakluch`, `ai_code_assistant`, `chestnye_otzyvy_rf`, `crm`, `eis_s13_parity`, `english_lessons`, `expertise_registry`, `hh_job_bot`, `kids_games`, `kp_database`, `marketplace_finance`, `my_new_database`, `nspd_parking`, `postgres`, `product_catalog`, `product_catalog_2`, `radar_domrf`, `royalty_db`, `superpuper`, `tender_documents_research`, `tender_monitor`, `tender_plans_db`, `tender_pro_db`, `test_superpuper`, `traiding_pilot`.

Канонический реестр закупок находится в `tender_monitor.public`. Эта БД содержит и документы/индексы/обработанные документы, CRM-объекты и статистику. `tender_pro_db` и `tender_documents_research` не показали пользовательских таблиц в статистике каталога. `tender_plans_db.public` содержит семь таблиц планов/витрин; статистика строк для них нулевая. `Reestrzakluch.public` — отдельная схема реестра экспертиз/объектов, не канонический жизненный цикл закупок. Для остальных БД проверялась только инвентаризация баз; не делается вывод о назначении их приложений без анализа владельцев и кода подключения.

Активный загрузчик: `tendermonitor-eis-parser.service`, entrypoint `/opt/tendermonitor/main.py`. Код использует общую БД через `database_work/database_connection.py`. Статусный перенос работает в `tender_monitor`. В доступных unit-файлах не обнаружена отдельная служба синхронизации S7→S13; сама база `eis_s13_parity` присутствует, но её наличие не доказывает поток синхронизации. В репозитории на S7 найден код обработки закупок/документов, но конкретный работающий потребитель S13 не подтверждён.

## 2. Каталог таблиц и размеров

Ниже — закупочные, связанные с документами, идентичностью и обработкой таблицы `tender_monitor.public`. Строки — оценки `pg_stat_user_tables.n_live_tup`, не точные `COUNT(*)`; физический размер — `pg_total_relation_size` (данные + индексы/TOAST). Нулевые оценки при ненулевом размере означают, что статистика не даёт надёжного числа, а не доказанное отсутствие строк.

| Таблица | Оценка строк | Размер |
|---|---:|---:|
| `source_xml_manifest` | 16,249,778 | 9,681 MB |
| `file_names_xml` | 1,871,974 | 8,720 MB |
| `rgk_contract_unresolved` | 7,583,275 | 6,914 MB |
| `links_documentation_44_fz` | 254,848 | 2,491 MB |
| `tender_document_match_details` | 0* | 626 MB |
| `reestr_contract_44_fz_unclear` | 0* | 379 MB |
| `tender_plan_2020_position` | 0* | 332 MB |
| `tender_plan_2020` | 0* | 320 MB |
| `links_documentation_223_fz` | 96,816 | 280 MB |
| `reestr_contract_44_fz` | 156,953 | 276 MB |
| `reestr_contract_44_fz_completed` | 304,254 | 215 MB |
| `reestr_contract_44_fz_awarded` | 160,624 | 150 MB |
| `source_archive_manifest` | 320,328 | 143 MB |
| `reestr_contract_223_fz` | 10,308 | 118 MB |
| `reestr_contract_223_fz_unclear` | 29,384 | 72 MB |
| `reestr_contract_223_fz_commission_work` | 5,937 | 63 MB |
| `reestr_contract_223_fz_completed` | 65,435 | 55 MB |
| `contractor` | 116,463 | 51 MB |
| `reestr_contract_223_fz_awarded` | 32,118 | 46 MB |
| `customer` | 389 | 37 MB |
| `reestr_contract_44_fz_commission_work` | 27 | 34 MB |
| `contract_registry_identity` | 124,178 | 32 MB |
| `expertise_tender_window_score` | 0* | 27 MB |
| `reestr_contract_223_fz_nodates` | 27,820 | 26 MB |
| `reestr_contract_44_fz_nodates` | 43,045 | 22 MB |
| `procurement_ai_assessments` | 0* | 13 MB |
| `tender_document_matches` | 2,249 | 2,592 kB |
| `processed_documents` | 0* | 5,336 kB |
| `crm_tender_match_cache` | 0* | 224 kB |

Другие видимые таблицы закупочного контура включают `reestr_contract_44_fz_unknown`, `reestr_contract_44_fz_bad`, архивы `links_documentation_*_archive`, `contract_category_scores`, `collection_codes_okpd`, `tender_statuses`, `trading_platform`, `region`, `customer`, `contractor`, `tenders`, очереди/аудит `queue_policy_shadow_*`, `ai_analysis_logs`, `parser_logs`, `audit_logs`, а также отдельную ветку `reestr_contract_615_pp*`. Вся БД имеет 154 пользовательские таблицы. Полный воспроизводимый список и размеры выдаёт SQL в разделе 10; системные каталоги в отчёт не включены.

Отдельная база планов: `tender_plans_db.public`: `plan_positions_p3` (128 kB), `plan_positions_p0` (128 kB), `plan_positions_p1` (128 kB), `plan_positions_p2` (80 kB), `plans_registry` (64 kB), `customer_analytics_mart` (40 kB), `plan_positions` (0 bytes); оценка строк у всех 0. `tender_pro_db` и `tender_documents_research` не дали строк `pg_stat_user_tables`.

## 3. ER-диаграмма существующих связей

```mermaid
erDiagram
  MAIN44 ||--o{ LINKS44 : "FK contract_id"
  MAIN44 }o--|| CUSTOMER : customer_id
  MAIN44 }o--|| CONTRACTOR : contractor_id
  MAIN44 }o--|| OKPD : okpd_id
  MAIN44 }o--|| STATUS : status_id
  MAIN44 }o--|| PLATFORM : trading_platform_id
  MAIN223 }o--|| CUSTOMER : customer_id
  MAIN223 }o--|| CONTRACTOR : contractor_id
  MAIN223 }o--|| OKPD : okpd_id
  MAIN223 }o--|| STATUS : status_id
  MAIN223 }o--|| PLATFORM : trading_platform_id
  REGISTRY_IDENTITY }o..o{ MAIN44 : "logical fz_type + contract_number"
  REGISTRY_IDENTITY }o..o{ MAIN223 : "logical fz_type + contract_number"
  LINKS223 }o..o{ MAIN223 : "contract_number; code-level"
  DOC_MATCH }o..o{ REGISTRY : "application-level identity"
  PROCESSED_DOC }o..o{ REGISTRY : "table_source/tender_id; application-level"
```

Схема: статусы (main, commission, unclear/unknown, awarded, completed, nodates) — независимые таблицы с собственным PK `id`. Реальная FK обнаружена для `links_documentation_44_fz.contract_id → reestr_contract_44_fz.id ON DELETE CASCADE`, только пока строка находится в основной 44-ФЗ таблице. Для 223-ФЗ документационная ссылка хранит `contract_number`, но FK не обнаружен. Основные таблицы имеют FK на `customer`, `contractor`, `collection_codes_okpd`, `trading_platform`, `tender_statuses`; у статусных таблиц проверенных FK к родительской основной таблице нет. Остальные пунктирные связи — логические, по полям/коду, не ограничения БД.

## 4. Фактический алгоритм переходов

Основной работающий перенос — `/opt/tendermonitor/database_work/daily_status_migration.py`, `run_daily_status_migration()` вызывает последовательно переносы для 44-ФЗ и 223-ФЗ. Timer запускает его ежедневно около 00:01–00:02 MSK.

* Main → `commission_work`: predicate из `main_to_commission_predicate`; код проверяет наличие/дубли по `contract_number` в других статусных таблицах и применяет дату срока заявок. По коду условие включается при близком/прошедшем `end_date` (комментарий функции называет границу один день). Выполняется `INSERT INTO target SELECT m.* ... WHERE id=...`, commit вставки, затем `DELETE FROM source WHERE id IN (...)` отдельной транзакцией; на время удаления код выставляет `session_replication_role='replica'`.
* Из комиссии в `awarded`: `delivery_start_date IS NOT NULL`, если номер ещё не найден в awarded. Вставка `SELECT c.*`, затем удаление из комиссии.
* Из комиссии в `unclear`: predicate по просроченному `end_date` (функция `commission_to_unclear_predicate`) и отсутствие совпадения номера в unclear. Для 223-ФЗ `unknown` нет; для 44-ФЗ также существует историческая таблица `unknown`, но ежедневный алгоритм направляет неясный результат в `unclear`.
* `nodates`: если в main нет `start_date` и `end_date`, строка вставляется в nodates при отсутствии того же `contract_number`, затем удаляется из main.
* `completed`: источники main, commission, unclear, awarded; если `delivery_end_date < CURRENT_DATE - 90 days` и номера ещё нет в completed, переносится набор явно сопоставленных колонок, затем исходная строка удаляется. `completed` для обеих процедур является конечной таблицей. Отдельной ветки отменённых как стадии ежедневного переносчика в найденном коде нет; признаки/коды могут быть в статусах источника, но перевод в отдельную cancelled-таблицу не обнаружен.
* Это **физический перенос**, не только `status_id` update: INSERT и DELETE; ID в `SELECT *` или явном переносе включён в набор данных. В целевой таблице PK допускает сохранение того же `id`, однако глобальной последовательности ID по таблицам нет. На следующем INSERT другой записи sequence может конфликтовать с сохранённым ID — поведение зависит от sequence/default и должно считаться риском, пока не проверено отдельной безопасной проверкой.
* История прежних состояний в реестровых таблицах не остаётся. Мигратор пишет агрегаты в journald (сколько перенесено), не персональную историю `id`/номера. Журнал 13.12.2026: 44-ФЗ — 70 всего, все 70 в completed; 223-ФЗ — 4 main→commission и 4 в completed, итого 8. Это один фактический запуск, не средняя суточная интенсивность.

Другие входные обновления выполняет парсер (`main.py`, `parsing_xml/xml_parser.py` и `database_work/*`). `contract_registry_locator.py` ищет по номеру терминальные таблицы сначала, чтобы повторный XML не создал запись обратно в main. `contract_awarded_promoter.py` также имеет отдельный путь `INSERT`→`DELETE` в awarded. Код `contracts_migration.py` содержит дополнительные архивные/исторические миграционные процедуры; наличие в файле не доказывает, что они запускаются ежедневно.

Идемпотентность реализована главным образом прикладно: `NOT EXISTS` по `contract_number`, повторные поиски, обработка ошибки duplicate/unique и `ON CONFLICT (id) DO NOTHING` в отдельных архивных/миграционных функциях. Во многих статусных таблицах уникальность номера не ограничена БД. Вставка и удаление — отдельные commit, поэтому при сбое между ними возможны временные или постоянные копии; код старается убрать дубль при повторе, но без общей транзакции полного атомарного перехода нет.

## 5. Проверенные цепочки реальных закупок

Не удалось построить 10 доказуемых исторических цепочек «исходная таблица/id → промежуточная таблица/id → конечная таблица/id» только из безопасно доступных источников. В таблицах статусов нет общего FK, audit/history с прежними локациями не обнаружен, а journald за запуск хранит только количества, не номера/ID. `id` внутри текущей таблицы — единственное непосредственно проверяемое состояние записи. Поэтому выдавать текущие 10 строк за доказанную историю их предыдущих переходов было бы неверно.

Подтверждённая фактическая агрегатная цепочка за 13.12.2026: 44-ФЗ: **70 текущих строк из рабочих источников → `reestr_contract_44_fz_completed`**, 70 удалений из источников; 223-ФЗ: **4 main → commission**, затем **4 рабочих строки → completed**, 8 переходов суммарно по логу. Персональный номер закупки для каждого перехода журнал не сохранил. Текущие статистические оценки из раздела 2 — снимок состояния, не lineage.

## 6. Службы и расписания

| Unit | Состояние / расписание | Entrypoint / назначение |
|---|---|---|
| `postgresql@17-main.service` | active/running | PostgreSQL 17 |
| `tendermonitor-eis-parser.service` | active/running; постоянная служба, Restart=on-failure; systemd timer для неё не найден | `/opt/tendermonitor/main.py`; загрузка/обновление из EIS |
| `tendermonitor-daily-status-migration.timer` | active; ежедневно, следующий запуск 14.12.2026 00:02:31 MSK | триггерит статусный перенос |
| `tendermonitor-daily-status-migration.service` | inactive/dead после успешного запуска 13.12.2026 00:01:31–00:36:34 MSK | `python3 -m database_work.daily_status_migration` |
| `tendermonitor-eis-parser-backward.service` | inactive/dead, timer не найден | тот же `main.py`, исторический режим загрузчика; конфигурация ограничивает период до 2021-01-01 |
| `eis-stunnel.service`, `eis-stunnel-vpn-forward.service` | active/running | транспорт к EIS, не мигратор стадий |
| `eis-archive-retention.timer` | ежедневный, около 03:02:45 MSK | очистка/retention архива EIS; отдельный `eis-archive-retention.service` |

В списке служб/таймеров не найден выделенный работающий unit дедупликации, очереди документов или синхронизации S7→S13. В `tender_monitor` есть связанные таблицы очередей/матчей/AI, но наличие таблицы не подтверждает работающий consumer. Unit-файлы: `/etc/systemd/system/tendermonitor-eis-parser.service`, `tendermonitor-daily-status-migration.service`, соответствующий `.timer`, `tendermonitor-eis-parser-backward.service`, `eis-archive-retention.timer`.

## 7. Карта связей S7 → S13

Подтверждено наличие базы `eis_s13_parity` в том же PostgreSQL-кластере. В проверенных активных systemd unit-ах нет процесса/entrypoint, явно являющегося S7→S13 синхронизатором. В проверенном коде парсера и мигратора статус закупок ведётся локально в `tender_monitor`; фактическая передача закупок в CRM S13 этим обследованием не установлена. Нельзя уверенно назвать таблицу-источник или расписание репликации без подтверждения конкретного S13-потребителя/кода. Это открытый факт, а не вывод, что синхронизации нигде нет.

## 8. Возможность одной аналитической таблицы без копирования

**На уровне модели это возможно только с логической ссылкой, но устойчивый FK-ключ между статусными таблицами сейчас отсутствует.** `id` сохраняется при штатном переносе, однако PK действует отдельно в каждой таблице и запись меняет имя таблицы. Одна колонка `source_id` не указывает, в какой из таблиц искать; пара `(fz_type, source_table, id)` разрешает адресацию текущей локации, но требует обновлять `source_table` при каждом переносе и не является FK. Логический ключ `(fz_type, contract_number)` — естественный текущий fallback: код использует его для поиска между стадиями, а уникальные btree индексы по номеру ускоряют поиск. Но таблицы не имеют UNIQUE по номеру, дубли между статусами фактически возможны по конструкции, а одинаковый номер без `fz_type` неоднозначен.

Есть `contract_registry_identity`: уникальность `(fz_type, registry_number)` обеспечена БД, есть `registry_number → contract_number` индекс; это сильный внешний identity-кандидат только если `registry_number` заполнен, корректно синхронизирован и однозначно относится к нужной закупке. Он не ссылается FK на lifecycle row, а locator затем разрешает номер в таблицу стадий. Реестровые номера в этой таблице и `contract_number` — отдельные понятия. По текущей схеме аналитическая запись могла бы хранить `fz_type + contract_number` либо `fz_type + registry_number` и разрешать актуальную таблицу через код/locator; это не является гарантированной FK-связью.

Новые закупки можно обнаруживать по регулярному indexed lookup/poll или сопоставлению с `contract_registry_identity`; изменений стадии — сравнением location (таблица/ID) и статуса/дат с текущим значением. Отдельное хранение результата первичной медали и статуса DeepSeek схемно возможно в аналитической записи, однако таблица `procurement_ai_assessments` уже существует (оценка статистики 0, размер 13 MB; точно проверить количество без сканирования нельзя). Следовательно, утверждать, что для этого нужна новая таблица, нельзя. Существующие btree индексы `contract_number`, PK `id`, индекс `(fz_type, registry_number)` подходят для адресных lookup. Одна связующая таблица ограничена отсутствием общего родительского реестра/FK и атомарного события перехода; окончательное решение не проектировалось.

## 9. Ограничения и риски

1. `id` — повторяемый локальный PK по таблицам, не глобальная identity; нет общего FK/родительской строки для стадий.
2. `contract_number` индексирован, но не уникален в lifecycle-таблицах; уникальность/дедупликация во многом в коде. Различать 44-ФЗ и 223-ФЗ нужно явно.
3. Переносы INSERT и DELETE фиксируются отдельными commit. Возможны состояния с временными дублями или пропуском при ошибке/падении; `session_replication_role='replica'` подавляет FK/триггеры при удалении в рамках сессии.
4. 44-ФЗ FK документации `contract_id` ведёт только в main и `ON DELETE CASCADE`; перенос строки/удаление main может удалить ссылку, если она не перепривязана другим кодом. В 223-ФЗ документация логически связана номером и FK нет.
5. В `pg_stat_user_tables` много нулевых оценок при больших физических размерах. Это ограничивает точное сравнение «сколько записей»; полный COUNT по гигантским таблицам намеренно не запускался. Физические размеры точны для момента запроса, числа строк приблизительные/могут быть stale.
6. Самые тяжёлые объекты — XML manifest/имена файлов, unresolved RGK и документационные ссылки. По одним размерам нельзя утверждать, что именно они создают текущую нагрузку. Использовалась только накопленная статистика и не выполнялся `EXPLAIN ANALYZE`.
7. Суточные изменения/переходы по журналу доступны лишь для одного запуска; регулярные новые/обновлённые строки по таблицам нельзя достоверно вывести из текущих агрегатов без аккуратного среза счётчиков/временных полей. Статистика `n_tup_ins/upd/del` имеет период с последнего сброса и не равна суточному приросту.
8. Персональные десять исторических lineage-примеров и фактический S7→S13 поток не подтверждены имеющимися audit/log/службами.

## 10. Итог и использованные read-only запросы

**Фактически S7 хранит закупки в раздельных таблицах стадий `tender_monitor.public`; ежедневный бот физически перемещает строки между ними и штатно сохраняет `id`, а не просто меняет `status_id`.** Повторное обнаружение обрабатывается через логический поиск номера по всем таблицам с terminal-first приоритетом. Устойчивый общий ключ с FK и долговременная история переходов отсутствуют. Поэтому подключение аналитики без копирования содержимого возможно через логическую identity-ссылку и повторное разрешение текущей локации, но целостность такой ссылки обеспечивается приложением, не БД. Наличие `contract_registry_identity` даёт более сильную уникальность для `(fz_type, registry_number)`, но не FK на текущую lifecycle-строку. Перенос DeepSeek/новой очереди не выполнялся.

Использованные основные безопасные SQL-шаблоны (секретные параметры подключения в отчёт не включались):

```sql
-- Базы и схемы
SELECT datname FROM pg_database WHERE datistemplate = false ORDER BY 1;
SELECT schema_name FROM information_schema.schemata ORDER BY 1;

-- Таблицы/оценки/размеры (повторить для соответствующих БД)
SELECT relname, n_live_tup, pg_total_relation_size(relid)
FROM pg_stat_user_tables ORDER BY pg_total_relation_size(relid) DESC;

-- Фактические колонки и PK/FK/UNIQUE
SELECT table_name, column_name, data_type, is_nullable
FROM information_schema.columns WHERE table_schema='public' ORDER BY table_name, ordinal_position;
SELECT conrelid::regclass, conname, contype, pg_get_constraintdef(oid)
FROM pg_constraint WHERE connamespace='public'::regnamespace;

-- Индексы по закупочным таблицам
SELECT tablename, indexname, indexdef FROM pg_indexes
WHERE schemaname='public' AND tablename LIKE 'reestr_contract_%';

-- Статистика активности (накопительная, не суточная)
SELECT relname, n_tup_ins, n_tup_upd, n_tup_del, last_vacuum, last_autovacuum,
       last_analyze, last_autoanalyze
FROM pg_stat_user_tables ORDER BY relname;

-- Планировать только без выполнения, если проверять выбранный lookup
EXPLAIN SELECT id FROM reestr_contract_44_fz WHERE contract_number = '…' LIMIT 1;
```

Проверенные файлы кода на S7:

* `/opt/tendermonitor/database_work/daily_status_migration.py` — ежедневная оркестрация, predicate, INSERT/DELETE для стадий.
* `/opt/tendermonitor/database_work/registry_tables.py` — отображение стадий 44/223 и порядок поиска.
* `/opt/tendermonitor/database_work/contract_registry_locator.py` — terminal-first поиск по `contract_number`, identity lookup.
* `/opt/tendermonitor/database_work/contract_location.py` — модель текущей таблицы/ID.
* `/opt/tendermonitor/database_work/contract_awarded_promoter.py` — отдельное promotion в awarded.
* `/opt/tendermonitor/database_work/contracts_migration.py` — дополнительные процедуры переноса/архивации.
* `/opt/tendermonitor/database_work/database_connection.py`, `/opt/tendermonitor/database_work/database_operations.py`, `/opt/tendermonitor/parsing_xml/xml_parser.py`, `/opt/tendermonitor/main.py` — подключение и путь загрузки/обновления.
* `/etc/systemd/system/tendermonitor-daily-status-migration.service` и `.timer`; `/etc/systemd/system/tendermonitor-eis-parser.service`; `/etc/systemd/system/tendermonitor-eis-parser-backward.service`; `/etc/systemd/system/eis-archive-retention.timer`.

Проверка служб была только чтением `systemctl show/cat/list-timers`; журнал — `journalctl -u tendermonitor-daily-status-migration.service`. Производительные проверки ограничены статистикой PostgreSQL и каталогами; тяжёлые сканы и `EXPLAIN ANALYZE` не выполнялись.

| Таблица | Оценка строк (`n_live_tup`) | Физический размер |
|---|---:|---:|
### Полный инвентарь `tender_monitor.public` (все пользовательские таблицы)

| Таблица | Оценка строк (`n_live_tup`) | Физический размер |
|---|---:|---:|
| `achievements` | 0 | 64 kB |
| `ai_analysis_logs` | 0 | 120 kB |
| `ai_quality_metrics` | 0 | 24 kB |
| `ai_validation_reports` | 0 | 24 kB |
| `analytics_snapshots` | 0 | 64 kB |
| `application_forms` | 0 | 88 kB |
| `application_templates` | 0 | 48 kB |
| `audit_enrichment_backfill_backup` | 0 | 16 kB |
| `audit_logs` | 0 | 192 kB |
| `audit_no_links_requeue_backup` | 0 | 24 kB |
| `audit_partial_pdf_backup_group1` | 0 | 40 kB |
| `audit_partial_pdf_backup_group1_r2` | 0 | 24 kB |
| `audit_today_error_requeue_backup` | 0 | 16 kB |
| `audit_unclear_mis_migrate_223_backup_20260722_101045` | 0 | 2088 kB |
| `audit_unclear_mis_migrate_backup_20260722_101045` | 0 | 264 kB |
| `backup_20260809_133807_cohort_medians` | 0 | 8192 bytes |
| `backup_20260809_133807_okpd_route_profiles` | 0 | 8192 bytes |
| `backup_20260809_133807_procurement_ai_assessments` | 0 | 264 kB |
| `backup_20260809_133807_queue_policy_shadow_results` | 0 | 520 kB |
| `backup_20260809_133807_queue_policy_shadow_runs` | 0 | 16 kB |
| `backup_20260809_133828_cohort_medians` | 0 | 8192 bytes |
| `backup_20260809_133828_okpd_route_profiles` | 0 | 8192 bytes |
| `backup_20260809_133828_procurement_ai_assessments` | 0 | 264 kB |
| `backup_20260809_133828_queue_policy_shadow_results` | 0 | 520 kB |
| `backup_20260809_133828_queue_policy_shadow_runs` | 0 | 16 kB |
| `backup_doc_stop_superuser_20260729` | 0 | 16 kB |
| `backup_stop_words_superuser_20260729` | 0 | 40 kB |
| `backup_uss_superuser_20260729` | 0 | 8192 bytes |
| `calendar_settings` | 0 | 24 kB |
| `calibration_metrics` | 0 | 24 kB |
| `calibration_weights` | 0 | 32 kB |
| `challenges` | 0 | 104 kB |
| `checklist_items` | 0 | 64 kB |
| `cohort_medians` | 0 | 24 kB |
| `collection_codes_okpd` | 0 | 1120 kB |
| `competitors` | 0 | 120 kB |
| `consultations` | 0 | 72 kB |
| `contact` | 0 | 16 kB |
| `contact_link` | 0 | 48 kB |
| `contract_category_scores` | 0 | 1680 kB |
| `contract_registry_identity` | 124178 | 32 MB |
| `contractor` | 116463 | 51 MB |
| `contractor_role` | 0 | 5384 kB |
| `crm_docs_priority_hints` | 0 | 32 kB |
| `crm_object_type_classifications` | 0 | 72 kB |
| `crm_priority_feedback` | 0 | 32 kB |
| `crm_tender_match_cache` | 0 | 224 kB |
| `crm_unified_object_links` | 0 | 24 kB |
| `crm_unified_objects` | 0 | 24 kB |
| `crm_unified_signals` | 0 | 24 kB |
| `customer` | 389 | 37 MB |
| `customer_role` | 0 | 4048 kB |
| `customers` | 0 | 112 kB |
| `daily_quests` | 0 | 72 kB |
| `dates` | 0 | 8192 bytes |
| `deadline_events` | 0 | 184 kB |
| `deal_chat` | 0 | 80 kB |
| `deal_item` | 0 | 40 kB |
| `document_stop_phrases` | 0 | 32 kB |
| `dpq_error_reclass_backup_20260723` | 0 | 320 kB |
| `expertise_tender_window_score` | 0 | 27 MB |
| `file_names_xml` | 1871974 | 8720 MB |
| `integrations` | 0 | 96 kB |
| `invoices` | 0 | 48 kB |
| `key_words_names` | 0 | 32 kB |
| `key_words_names_documentations` | 0 | 72 kB |
| `learning_materials` | 0 | 136 kB |
| `links_documentation_223_fz` | 96816 | 280 MB |
| `links_documentation_223_fz_archive` | 0 | 32 kB |
| `links_documentation_44_fz` | 254848 | 2491 MB |
| `links_documentation_44_fz_archive` | 0 | 7960 kB |
| `links_documentation_615_pp` | 13096 | 2944 kB |
| `links_documentation_615_pp_commission_work` | 0 | 24 kB |
| `mfa_backup_codes` | 0 | 56 kB |
| `mfa_devices` | 0 | 56 kB |
| `migration_history` | 0 | 40 kB |
| `miss_cn` | 0 | 136 kB |
| `notifications` | 0 | 96 kB |
| `okpd_categories` | 0 | 64 kB |
| `okpd_from_users` | 0 | 128 kB |
| `okpd_registry_revisions` | 0 | 8192 bytes |
| `okpd_route_profiles` | 0 | 32 kB |
| `okpd_route_registry_audit` | 0 | 16 kB |
| `onboarding_progress` | 0 | 40 kB |
| `parser_logs` | 0 | 96 kB |
| `participation_status_history` | 0 | 64 kB |
| `payments` | 0 | 80 kB |
| `processed_documents` | 0 | 5336 kB |
| `processed_files` | 0 | 48 kB |
| `processed_tenders` | 0 | 64 kB |
| `procurement_ai_assessments` | 0 | 13 MB |
| `push_subscriptions` | 0 | 48 kB |
| `queue_policy_shadow_results` | 0 | 3792 kB |
| `queue_policy_shadow_runs` | 0 | 64 kB |
| `reestr_contract_223_fz` | 10308 | 118 MB |
| `reestr_contract_223_fz_awarded` | 32118 | 46 MB |
| `reestr_contract_223_fz_commission_work` | 5937 | 63 MB |
| `reestr_contract_223_fz_completed` | 65435 | 55 MB |
| `reestr_contract_223_fz_nodates` | 27820 | 26 MB |
| `reestr_contract_223_fz_unclear` | 29384 | 72 MB |
| `reestr_contract_44_fz` | 156953 | 276 MB |
| `reestr_contract_44_fz_awarded` | 160624 | 150 MB |
| `reestr_contract_44_fz_bad` | 0 | 40 kB |
| `reestr_contract_44_fz_commission_work` | 27 | 34 MB |
| `reestr_contract_44_fz_completed` | 304254 | 215 MB |
| `reestr_contract_44_fz_nodates` | 43045 | 22 MB |
| `reestr_contract_44_fz_unclear` | 0 | 379 MB |
| `reestr_contract_44_fz_unknown` | 0 | 40 kB |
| `reestr_contract_615_pp` | 203 | 7016 kB |
| `reestr_contract_615_pp_commission_work` | 0 | 48 kB |
| `reestr_contract_615_pp_nspd_match` | 0 | 96 kB |
| `region` | 0 | 48 kB |
| `rgk_contract_unresolved` | 7583275 | 6914 MB |
| `route_history` | 0 | 48 kB |
| `sales_deals` | 0 | 40 kB |
| `sales_pipeline_stages` | 0 | 48 kB |
| `saved_searches` | 0 | 40 kB |
| `server_metrics` | 0 | 7440 kB |
| `setting_options_from_users` | 0 | 32 kB |
| `silk_profile` | 0 | 32 kB |
| `silk_profile_queries` | 0 | 32 kB |
| `silk_request` | 0 | 688 kB |
| `silk_response` | 0 | 3208 kB |
| `silk_sqlquery` | 0 | 512 kB |
| `source_archive_manifest` | 320328 | 143 MB |
| `source_xml_manifest` | 16249778 | 9681 MB |
| `stop_words_names` | 0 | 208 kB |
| `subscriptions` | 0 | 80 kB |
| `team_members` | 0 | 48 kB |
| `teams` | 0 | 24 kB |
| `tender_document_match_details` | 0 | 626 MB |
| `tender_document_matches` | 2249 | 2592 kB |
| `tender_plan_2020` | 0 | 320 MB |
| `tender_plan_2020_position` | 0 | 332 MB |
| `tender_plan_2020_progress` | 0 | 3320 kB |
| `tender_statuses` | 0 | 48 kB |
| `tenders` | 0 | 480 kB |
| `token_blacklist_blacklistedtoken` | 0 | 16 kB |
| `token_blacklist_outstandingtoken` | 0 | 40 kB |
| `trading_platform` | 0 | 64 kB |
| `training_examples` | 0 | 32 kB |
| `user_achievements` | 0 | 48 kB |
| `user_challenges` | 0 | 72 kB |
| `user_credentials` | 0 | 40 kB |
| `user_learning_progress` | 0 | 72 kB |
| `user_locations` | 0 | 32 kB |
| `user_search_settings` | 0 | 40 kB |
| `users` | 0 | 288 kB |
| `users_blogpost` | 0 | 56 kB |
| `users_groups` | 0 | 32 kB |
| `users_user_permissions` | 0 | 32 kB |
| `webinar_registrations` | 0 | 64 kB |
| `webinars` | 0 | 112 kB |
| `xp_transactions` | 0 | 64 kB |
