# Правило рефакторинга

## Важно: актуальная ветка разработки / Active development branch

**`main` — исторический снимок, не текущий код проекта.** Каноническая рабочая ветка: [`wip-8.4-live-cohort-pipeline`](https://github.com/wanga1712/construction-opportunity-intelligence/tree/wip-8.4-live-cohort-pipeline).

Перед анализом кода, аудитом, подготовкой WIP или изменениями обязательно получи актуальный HEAD этой ветки. Для GitHub-инструментов указывай `ref=wip-8.4-live-cohort-pipeline` (или проверенный полный SHA), а не ref по умолчанию. Читай [AGENTS.md](https://github.com/wanga1712/construction-opportunity-intelligence/tree/wip-8.4-live-cohort-pipeline/AGENTS.md), [docs/CURRENT_WIP.md](https://github.com/wanga1712/construction-opportunity-intelligence/tree/wip-8.4-live-cohort-pipeline/docs/CURRENT_WIP.md) и [docs/PROJECT_OPERATING_RULES.md](https://github.com/wanga1712/construction-opportunity-intelligence/tree/wip-8.4-live-cohort-pipeline/docs/PROJECT_OPERATING_RULES.md) именно в рабочей ветке. Если инструмент не поддерживает выбор ветки, сообщи об ограничении и не выдавай этот снимок за актуальную систему.

Канонический checkout разработки: S13, `/opt/construction-opportunity-intelligence`. Перед изменениями проверь фактическую ветку, HEAD, remote и рабочее дерево; не затирай чужие изменения. Не переключай сервер, не сливай ветки и не развёртывай код без отдельного разрешения. GitHub HEAD не является доказательством deployed production SHA. Этот указатель не разрешает работу вне текущего WIP.

---

Перед изменением архитектуры прочитай `docs/REFACTORING_PLAN.md`. Работай только над текущим этапом, после каждого изменения запускай относящиеся к нему проверки и сразу обновляй в плане статусы, результаты и отклонения. Не начинай следующий этап без явного запроса пользователя. Для рабочих Python-модулей: до 300 строк — желательно; 300–450 допустимо при цельности; свыше 450 требуется записанное объяснение или декомпозиция.

# Инфраструктура и доступ

Единственный источник истины для хостов, операторов, SSH identities, DB roles,
service identities и порядка доступа — `docs/PROJECT_OPERATING_RULES.md`.
Перед любой инфраструктурной операцией прочитай его полностью. Не угадывай
пользователей, роли, хосты, владельцев, ключи или credentials. Если authority
не найдена после предписанной проверки, остановись с
`IDENTITY_AUTHORITY_MISSING`.

