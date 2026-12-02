# Тестировщик — актуальный статус на 02.12.2026

**Основная ветка:** main, HEAD 09fe679ae45b510a6ed52abfd0bb46dc46684b94.  
**Рабочая ветка аудита:** codex/fix-tester-audit-2026-12-02; изменения предлагаются отдельным Draft PR, без прямых изменений main.

## Состояние интеграции и CI

- PR [#21](https://github.com/misha3789/Startfind/pull/21) влит с merge commit 23ef92be76890f50716df789534294be51496be3.
- PR [#22](https://github.com/misha3789/Startfind/pull/22) влит с merge commit 09fe679ae45b510a6ed52abfd0bb46dc46684b94.
- На PR #21 CI run [#92](https://github.com/misha3789/Startfind/actions/runs/46683108409) прошёл: 202 passed, 8 skipped, 2 xfailed, 1 warning; PostgreSQL tests, Ruff, Alembic round-trip, frontend build, Bandit, pip-audit и clean-install успешны.
- На PR #22 CI run [#93](https://github.com/misha3789/Startfind/actions/runs/46853257337) прошёл: 201 passed, 8 skipped, 2 xfailed, 1 warning; видны jobs tests и security, clean-install отдельно не подтверждён.
- Полный интегрированный прогон на итоговом merge SHA 09fe679... ранее не был подтверждён. Новый Draft PR должен проверить объединённый код.
- Для PR #21 и #22 опубликованные GitHub Reviews не обнаружены. CI не заменяет независимую проверку другого участника.

## Что уже находится в main из работы тестировщика

- backend/scripts/seed_demo.py: 20 демо-пользователей/профилей, 5 проектов, 15 ролей; защита reserved Telegram ID, транзакционность, dry-run, идемпотентность и проверки связей навыков.
- Детерминированный негативный тест Telegram Init Data: подпись гарантированно меняется, вместо потенциально совпадающей замены суффикса.
- Отдельный clean-install CI job: fresh clone выбранного ref, Docker Compose, health-check, backend tests и cleanup.
- Ruff, PostgreSQL pytest, миграционный round-trip, frontend build, Bandit и pip-audit в CI.
- Матрицы тестов и открытых решений в docs/testing/.

## Итог аудита и исправления в текущей ветке

1. **Потеря откликов и состава команды при PATCH ролей.** Старый _replace_roles() удалял все ProjectRole и создавал заново, а FK applications.project_role_id и team_members.project_role_id имеют ON DELETE CASCADE. В этой ветке роли обновляются по ID; для старых клиентов без ID сохраняется совместимость через сопоставление по порядку. Удаление роли с участниками или откликами отклоняется отдельными кодами ошибок. Добавлены интеграционные проверки сохранности ссылок и атомарного отказа удаления.
2. **Несовместимые демо-проекты после добавления FR-06-полей.** Seed теперь записывает непустую topic и устанавливает last_activity_confirmation только если timestamp отсутствует. Повторный запуск не продлевает срок видимости старого проекта. Добавлены проверки данных и публичной видимости.
3. **Пробельное направление профиля.** direction нормализуется через trim; пустая/пробельная строка отклоняется. XFAIL снят и превращён в обычный регрессионный тест. Решение о whitelist допустимых направлений вынесено отдельно в Issue #23.
4. **Решения #14/#15/#17.** В PR #24 зафиксированы профиль 0–40 и роль 1–40 часов; optional HTTPS portfolio до 2048 символов; спецификация карточки проекта и ограничения description/tasks/places; migration 0005 выполняет preflight и не переписывает несовместимые старые данные.
4. **Границы актуальности проекта.** Добавлены проверки за секунду до, точно на границе и через секунду после 14/15 дней.
5. **Актуализация тестовой документации.** Матрица Must, статус тестировщика, проектные кейсы и pending-decisions обновлены с учётом PR #21/#22 и текущего Project API.

## Открытые Issues

| Issue | Что осталось |
|---|---|
| [#14](https://github.com/misha3789/Startfind/issues/14) — часы в неделю | Профиль 0–40, роль 1–40; код, migration 0005 и тесты подготовлены в PR #24. Оставить открытой до CI/review/merge. |
| [#15](https://github.com/misha3789/Startfind/issues/15) — portfolio | Необязательный HTTPS URL до 2048 символов, null/blank → null; код и тесты подготовлены в PR #24. Оставить открытой до CI/review/merge. |
| [#16](https://github.com/misha3789/Startfind/issues/16) — whitespace-only direction | Исправление trim/пустой строки в PR #24; закроется автоматически после merge. Whitelist отдельно в Issue #23. |
| [#17](https://github.com/misha3789/Startfind/issues/17) — поля FR-06 | `docs/project-card.md`, лимиты, data contract v1.2, migration 0005 и тесты подготовлены в PR #24. Оставить открытой до CI/review/merge. |
| [#18](https://github.com/misha3789/Startfind/issues/18) — каталог навыков | Намеренно оставлено невыполненным: 12 навыков всего, план требует 10–15 на каждое направление. |
| [#23](https://github.com/misha3789/Startfind/issues/23) — whitelist направлений | Открыта: требуется решение о whitelist `GET /directions` и обработке неизвестных направлений. |

Исторические Issues #9–#13 оформлялись как дефекты, уже исправленные до этого аудита; повторно закрывать их не требуется.

## Что ещё нужно от тестировщика

- Проверить новый Draft PR #24 по зелёному CI: pytest/PostgreSQL, Ruff, Alembic round-trip (включая migration 0005), frontend build, security и clean-install.
- Убедиться, что тесты подтверждают сохранность Application и TeamMember, а не только успешный HTTP-ответ.
- После решения по Issue #23 добавить тесты на известное/неизвестное направление.
- Попросить независимого участника сделать review PR #21/#22 и текущего Draft PR; отсутствие review нельзя заменить сообщением об успешном CI.

## Ограничения, которые нельзя объявлять выполненными

- Реальный smoke на стенде требует HTTPS STAND_URL и, для авторизации, SMOKE_INIT_DATA.
- BotFather, URL Telegram Mini App, deploy, ежедневный pg_dump и frontend-экраны не доказываются только кодом репозитория.
- Менеджерские задачи — backlog 19 Must, MVP scope, проектная карточка, каталог навыков и интерфейсы — остаются его зоной ответственности.
- Demo seed не запускался на production/реальной БД; сначала проверить --dry-run на отдельной тестовой БД.
- Миграция 0005 намеренно останавливается, если в БД найдены старые значения за новыми пределами; перед обновлением реального стенда проверить preflight и согласованно исправить записи.
