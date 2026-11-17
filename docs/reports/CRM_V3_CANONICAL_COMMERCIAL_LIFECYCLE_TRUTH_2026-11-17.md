# CRM V3: фактический коммерческий lifecycle

**Снимок:** 17 ноября 2026, 08:45 MSK
**Режим:** read-only; production database и services не изменялись.

## Краткий вывод

- В `crm_procurements` есть **1 745 уникальных карточек**, связанных хотя бы с одной возможностью `status='CURRENT'`.
- В таблице возможностей найдено **2 027 уникальных `procurement_id`** со статусом `CURRENT`. У **282** из них нет строки `crm_procurements`; это orphan IDs, не карточки CRM.
- Production read-model страницы «Категории» показывает **410 уникальных карточек** в режиме «Все»: **345** пересекаются с текущей коммерческой выборкой, **65** добавлены как evidence/factual-only. При включённом по умолчанию «Только актуальные» остаётся **378**: **313** коммерческих и **65** evidence-only.
- Из 1 745 существующих текущих коммерческих карточек **1 400 не попадают в read-model «Категории»**. Ещё 32 карточки из пересечения с read-model скрываются его временным фильтром `Только актуальные`.
- **10 прямых поставок после award** остались `status=CURRENT`, `commercial_state=ACTIVE` и видны в «Только актуальные».
- У всех 1 745 карточек `commercial_window_state IS NULL`. Текущие данные не позволяют установить, открыт ли объектный window, обнаружен ли поставщик и закрыто ли коммерческое окно.

Следовательно, число коммерческих возможностей, число существующих CRM-карточек и число карточек на экране сейчас различаются. Полного соответствия между коммерческой authority и manager read-model нет.

## Источник карточек и production path

Основная менеджерская страница — `Категории`, runtime entrypoint `render_analytics_table_workspace_page` в `src/ui/analytics_table_workspace_page.py`. Её read-model — `load_workspace_rows` в `src/services/analytics_table_workspace_service.py`; UI группирует строки по `procurement_id`.

Основной SQL read-model выбирает `o.status='CURRENT'`, но дополнительно требует:

```sql
o.opportunity_track = 'DIRECT_SUPPLY'
OR vf.procurement_id IS NOT NULL
```

Затем включённый по умолчанию `only_active=True` применяет temporal-фильтры. Поэтому один `status='CURRENT'` не гарантирует, что карточка появится на экране.

Фактический production intake/lifecycle path:

```text
S7 tender_monitor
  → crm-procurement-sync.timer
  → scripts/run_crm_sync.py
  → V3 projection_writer / source admission
  → crm_procurements (crm_stage, award_status)
  → AI assessment / initial pass
  → crm_procurement_category_opportunities (status=CURRENT)
  → manager read-model «Категории»
```

`crm-procurement-sync.timer` включён; последний запуск перед снимком — 06:50 MSK. Журнал подтверждает V3 projection writer и `LEGACY_SYNC_ALL_PROCESSED_PRODUCTION_PATH=False`.

Релевантные runtime-функции:

- `scripts/run_crm_sync.py:main` запускает `run_v3_projection_sync`.
- `src/services/commercial_routing_v3/projection_writer.py:_crm_stage_for` вместе с `source_lifecycle.lifecycle_crm_stage_status` определяет `crm_stage` и `award_status`.
- `src/services/crm_ai_assessment_runner.py:_run_initial_pass_deterministic` и путь `process_item` проводят assessment и вызывают persistence возможностей.
- `src/services/commercial_routing_v3/opportunity_persistence.py:persist_category_opportunities` сохраняет возможности.
- `src/services/analytics_table_workspace_service.py:load_workspace_rows` строит менеджерский список и применяет экранные фильтры.

`sync_opportunities_lifecycle` вызывается только из старого `sync_all_processed` за feature flag `COMMERCIAL_ROUTING_V3_LIFECYCLE_SYNC_ENABLED` (кодовый default `0`). Текущий production runner явно объявляет legacy path выключенным. Это согласуется с обнаруженными ниже незавершёнными переходами `commercial_state`.

## Взаимоисключающее состояние текущей commercial authority

Единица — уникальный `procurement_id` с существующей строкой `crm_procurements` и хотя бы одной возможностью `status='CURRENT'`.

| Состояние | Карточек | Разбивка режима / persisted state |
|---|---:|---|
| Торги (`crm_stage=torgi`) | **283** | 165 direct, 113 object, 5 unknown mode |
| └ Подача открыта (`submission_open`) | 153 | 135 direct, 15 object, 3 unknown mode |
| └ Подача завершена, ждём результата (`submission_closed_waiting_award`) | 123 | 26 direct, 95 object, 2 unknown mode |
| └ Срок неизвестен / иной статус торгов | 7 | 4 direct, 3 object; все семь — `deadline_unknown` |
| Комиссия (`crm_stage=commission`) | **5** | 4 `award_status=commission`; 1 имеет `submission_closed_waiting_award` |
| Awarded object mode | **1 439** | 972 `FOLLOW_UP_AWARDED`; 467 остались `ACTIVE` |
| Awarded direct goods / direct supply | **10** | Все 10 `ACTIVE` и `CURRENT`; ни одна не закрыта |
| Awarded, режим неизвестен | **8** | 5 `ACTIVE`; 3 `FOLLOW_UP_AWARDED` |
| **Всего существующих коммерческих карточек** | **1 745** | Сумма строк выше |

В текущей выборке `award_not_found=0`. Дополнительно к 1 745 карточкам остаются **282 CURRENT ID без `crm_procurements`**; они вынесены за пределы карточного denominator и учтены отдельно как broken links.

Распределение persisted `commercial_state` по 1 745 карточкам: **770 `ACTIVE`**, **975 `FOLLOW_UP_AWARDED`**. Это поле не заменяет подстатусы окна поставки. `commercial_window_state` пуст у **1 745 из 1 745**.

### Торги и комиссия — разные состояния

`submission_closed_waiting_award` — торги, в которых подача закончилась, а результат ещё не установлен; production normalizer оставляет их в `crm_stage='torgi'`.

`commission` — отдельный `crm_stage`, соответствующий комиссионному источнику / `WAITING_SOURCE_OUTCOME`. В снимке таких карточек пять. Четыре имеют `award_status='commission'`, одна — `submission_closed_waiting_award`; последняя сочетает stage и award status разных семантик и требует внимания.

### Award и коммерческое окно

Код `_compute_decision` предусматривает `FOLLOW_UP_AWARDED` для объектного режима и `CLOSED` для award прямой поставки с формой `DIRECT_GOODS_PURCHASE`. Однако runtime lifecycle sync находится на legacy пути, не используемом текущим V3 production runner. Поэтому текущее persisted состояние не соответствует ожидаемому переходу:

- 467 awarded object карточек имеют `commercial_state='ACTIVE'`, хотя стадия закупки уже `razygranye`.
- Все 10 direct goods после award имеют `commercial_state='ACTIVE'`, а не `CLOSED`, и остаются видимыми в активном менеджерском списке.
- `commercial_window_state` не заполнен ни у одной текущей карточки; значения `contractor_selected_supply_open`, `supplier_detected`, `supplier_selected`, `commercial_window_closed` в этом поле посчитать нельзя.

У всех десяти direct-award карточек opportunity track — `DIRECT_SUPPLY`, форма — `DIRECT_GOODS_PURCHASE`, но `procurement_scope_authority.procurement_scope_type` указан как `WORKS_WITH_EMBEDDED_PRODUCTS`. Это дополнительное противоречие классификации.

## Числа 2 027 и 144

Счётчик, дающий около **2 026**, — запрос вида:

```sql
SELECT COUNT(DISTINCT procurement_id)
FROM crm_procurement_category_opportunities
WHERE status = 'CURRENT';
```

На снимке 17 ноября он возвращает **2 027 уникальных ID**. Это не число реальных отображаемых карточек: 282 ID не имеют строки `crm_procurements`, а менеджерский read-model возвращает 410 карточек всех типов.

Число **144** соответствует документному actionable-подмножеству: текущая возможность + `crm_stage='torgi'` + `award_status='submission_open'` + `end_date >= current_date + 2 days`. Это техническое условие исследования документов, а не коммерческий lifecycle и не число живых коммерческих карточек.

## Cohort за 17 ноября

Когорта определена по `crm_procurements.crm_created_at::date = current_date`:

| Состояние | Карточек |
|---|---:|
| Получено | **38** |
| Текущая коммерческая возможность | **5** |
| └ Direct supply | 4 |
| └ Unknown mode | 1 |
| `qualification_state=out_of_profile` | **5** |
| `qualification_state=unassessed` | **28** |
| Сейчас в AI processing/running | **0** |

У 36 из 38 стоит `ai_assessment_status=COMPLETED`, у двух — `UNASSESSED`. Завершённый технический assessment не равен коммерческому допуску: 28 карточек остаются `qualification_state=unassessed`.

## Reconciliation

Для существующей коммерческой выборки:

```text
283 TORGI
+ 5 COMMISSION
+ 1 439 AWARDED_OBJECT
+ 10 AWARDED_DIRECT_SUPPLY (lifecycle defect; still ACTIVE)
+ 8 AWARDED_UNKNOWN_MODE
= 1 745 existing cards
```

Для всех уникальных CURRENT ID в таблице возможностей:

```text
1 745 IDs with crm_procurements
+ 282 IDs without crm_procurements
= 2 027 distinct CURRENT opportunity IDs
```

Менеджерский read-model:

```text
345 current-commercial cards visible
+ 65 evidence/factual-only cards
= 410 cards in «Все»
```

При `Только актуальные`:

```text
313 current-commercial cards
+ 65 evidence/factual-only cards
= 378 cards
```

## Дефекты, подтверждённые снимком

1. **1 400** существующих CURRENT-коммерческих карточек отсутствуют в read-model «Категории»; **32** дополнительные карточки скрыты его temporal-фильтром.
2. **282** CURRENT opportunity IDs не имеют строки `crm_procurements`.
3. **10** прямых поставок после award остаются `CURRENT / ACTIVE` и видны при «Только актуальные».
4. **467** awarded object карточек сохраняют `commercial_state=ACTIVE`; детальные подстатусы коммерческого окна отсутствуют у всех 1 745.
5. **8** awarded карточек имеют неизвестный mode; среди пяти `commission` одна одновременно помечена `submission_closed_waiting_award`.

**Результат:** FAIL для полного канонического lifecycle truth. Коммерческий snapshot по существующим карточкам сводится в 1 745, но он не совпадает с менеджерским экраном; 282 CURRENT ID не являются карточками, direct supply после award не закрывается, а object supply window не материализован.
