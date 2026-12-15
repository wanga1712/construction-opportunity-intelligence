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
- Use the repository-specific S13 GitHub Deploy Key documented in `docs/PROJECT_OPERATING_RULES.md`; it must be restricted to the canonical repository and never copied off S13.
- A completed publication requires a push from S13 and full remote branch SHA verification with `git ls-remote` against the local SHA.
- If GitHub has not yet authorized the Deploy Key, keep commits local, maintain a verified Git bundle, and record `PUBLICATION_STATUS=PENDING_AUTHORIZATION`; do not use temporary OAuth tokens as permanent auth.
- Never silently switch repository or working directory: announce the target path, branch and reason before switching.
- If write access is unavailable, report publication as pending; do not publish to another repository.
