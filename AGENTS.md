# Agent entrypoint — historical branch

## Важно: актуальная ветка разработки / Active development branch

**`main` — исторический снимок, не текущий код проекта.** Каноническая рабочая ветка: [`wip-8.4-live-cohort-pipeline`](https://github.com/wanga1712/construction-opportunity-intelligence/tree/wip-8.4-live-cohort-pipeline).

Перед анализом кода, аудитом, подготовкой WIP или изменениями обязательно получи актуальный HEAD этой ветки. Для GitHub-инструментов указывай `ref=wip-8.4-live-cohort-pipeline` (или проверенный полный SHA), а не ref по умолчанию. Читай [AGENTS.md](https://github.com/wanga1712/construction-opportunity-intelligence/tree/wip-8.4-live-cohort-pipeline/AGENTS.md), [docs/CURRENT_WIP.md](https://github.com/wanga1712/construction-opportunity-intelligence/tree/wip-8.4-live-cohort-pipeline/docs/CURRENT_WIP.md) и [docs/PROJECT_OPERATING_RULES.md](https://github.com/wanga1712/construction-opportunity-intelligence/tree/wip-8.4-live-cohort-pipeline/docs/PROJECT_OPERATING_RULES.md) именно в рабочей ветке. Если инструмент не поддерживает выбор ветки, сообщи об ограничении и не выдавай этот снимок за актуальную систему.

Канонический checkout разработки: S13, `/opt/construction-opportunity-intelligence`. Перед изменениями проверь фактическую ветку, HEAD, remote и рабочее дерево; не затирай чужие изменения. Не переключай сервер, не сливай ветки и не развёртывай код без отдельного разрешения. GitHub HEAD не является доказательством deployed production SHA. Этот указатель не разрешает работу вне текущего WIP.

The older files on `main`, including nested agent instructions, are retained for historical reference only. Use the root agent instructions and current WIP from the active development branch before relying on project rules or source code. Do not implement on `main` unless the user explicitly authorizes a historical-branch documentation change.
