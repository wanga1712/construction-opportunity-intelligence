# Правило рефакторинга

Перед изменением архитектуры прочитай `docs/REFACTORING_PLAN.md`. Работай только над текущим этапом, после каждого изменения запускай относящиеся к нему проверки и сразу обновляй в плане статусы, результаты и отклонения. Не начинай следующий этап без явного запроса пользователя. Для рабочих Python-модулей: до 300 строк — желательно; 300–450 допустимо при цельности; свыше 450 требуется записанное объяснение или декомпозиция.

# Инфраструктура и доступ

Единственный источник истины для хостов, операторов, SSH identities, DB roles,
service identities и порядка доступа — `docs/PROJECT_OPERATING_RULES.md`.
Перед любой инфраструктурной операцией прочитай его полностью. Не угадывай
пользователей, роли, хосты, владельцев, ключи или credentials. Если authority
не найдена после предписанной проверки, остановись с
`IDENTITY_AUTHORITY_MISSING`.

# Mandatory S13 development workflow (WIP-GIT-01)

- All construction-opportunity-intelligence development and source edits run on S13 under Linux.
- Windows is exclusively a connection client. Creating project checkouts, worktrees or working copies on Windows is prohibited. Existing Windows copies are recovery archives only.
- Canonical development checkout: `/opt/construction-opportunity-intelligence`.
- Production `/opt/CRM_Streamlit` and isolated staging `/opt/CRM_Streamlit_wip34_s2` are separate from development.
- Canonical GitHub: `https://github.com/wanga1712/construction-opportunity-intelligence.git`.
- Every completed WIP must be committed and pushed from S13. After push, verify the full remote branch SHA with `git ls-remote` against the local SHA.
- A local commit without a verified push is not a completed WIP.
- Never silently switch repository or working directory: announce the target path, branch and reason before switching.
- If write access is unavailable, report the WIP as incomplete; do not publish to another repository.
