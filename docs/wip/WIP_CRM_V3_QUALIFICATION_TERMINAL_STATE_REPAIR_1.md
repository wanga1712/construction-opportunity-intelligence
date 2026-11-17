# WIP=CRM-V3-QUALIFICATION-TERMINAL-STATE-REPAIR-1

## Scope

Этап 1 master plan `CRM-V3-COMMERCIAL-RECOVERY-MASTER-PLAN` בלבד: новые assessment results должны завершаться однозначным commercial qualification outcome либо явным retry/review состоянием. Lifecycle, manager read-model, документы, kiosk и production DB не менялись.

## Live diagnosis (read-only)

Снимок S13 CRM, 2026-11-17:

```text
RECEIVED=38
AI_COMPLETED=36
ACCEPTED (CURRENT opportunity)=5
REJECTED (qualification_state=out_of_profile)=5
QUALIFICATION_UNRESOLVED=28
```

Все 28 unresolved: `qualification_state=unassessed`; из них 26 уже имели `ai_assessment_status=COMPLETED`, а 2 оставались `UNASSESSED`. У 26 `COMPLETED` строк проверены текущие assessment details:

```text
business_scope_status=UNKNOWN                 26/26
proposed_route_profile=UNASSESSED              26/26
assessment_stability=UNSTABLE                  26/26
ai_routing_attempt_count=1                     26/26
expert_lock                                  0/26
CRM_V3_QWEN_SHADOW_MODE                       unset (runtime default OFF)
```

`effective_relevance_from_scope(UNKNOWN)` намеренно не выдумывает положительный допуск. Но runner сохранял этот результат как `qualification_state='unassessed'` вместе с `ai_assessment_status='COMPLETED'`; тот же fingerprint затем не попадал в claim predicate, поэтому retry не происходил.

## Локальное изменение

- При `UNKNOWN` qualification runner теперь сохраняет `FAILED` + `QUALIFICATION_SCOPE_UNKNOWN` как retryable result; после `CRM_V3_ROUTING_MAX_ATTEMPTS` (default 3) он завершает карточку как `NEEDS_REVIEW` + `manual_review`. Неоднозначный результат возвращает failure и не продвигает category opportunities в `CURRENT`.
- Shadow/expert-locked результат без ранее установленной qualification больше не записывается как обычный `COMPLETED`: он попадает в `NEEDS_REVIEW` с точным error class и `manual_review`. Уже установленное решение сохраняется.
- Deterministic rejection использует разрешённый `qualification_state='out_of_profile'`, а не отсутствующий в DB CHECK `no_commercial_entry`.
- Новые error classes добавлены в `routing_runtime_config.py`; они остаются retryable по текущему routing eligibility, пока retry budget не исчерпан.

Целевое отображение состояний:

```text
candidate          → ACCEPTED
out_of_profile     → REJECTED
FAILED + UNKNOWN   → PENDING_RETRY (backoff + bounded attempts)
NEEDS_REVIEW       → ERROR / требует решения
```

## Проверки и ограничения

```text
PY_COMPILE=PASS
AUTOMATED_TESTS=NOT_RUN (repo instructions: no tests unless explicitly requested)
PRODUCTION_DB_CHANGED=NO
PRODUCTION_DEPLOYED=NO
LIVE_26_ROWS_RECLASSIFIED=NO
```

Производственный snapshot остаётся `AI_COMPLETED_BUT_QUALIFICATION_UNRESOLVED=26` до отдельного релиза и controlled repair. До этого момента нельзя заявлять, что production gate исправлен.

## Статус

Локальный fix готов и компилируется. Дальнейшие этапы master plan не начинались. Production release / data transition требуют отдельного подтверждённого release path и canary.
