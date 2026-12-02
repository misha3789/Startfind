# Матрица Must → тесты по реализованному функционалу

**Актуальность:** 02.12.2026.  
**main:** `09fe679ae45b510a6ed52abfd0bb46dc46684b94`; PR #21 и #22 влиты.  
**Текущая ветка аудита:** `codex/fix-tester-audit-2026-12-02`; изменения ниже включают решения #14/#15/#17 и остаются в Draft PR [#24](https://github.com/misha3789/Startfind/pull/24). На момент обновления GitHub не создал workflow runs/checks для PR #24.

## Покрытие по основным областям

| Область | Проверки в репозитории | Статус |
|---|---|---|
| Контракт данных и схема БД | `test_data_contract.py`, `test_schema_matches_er.py`, `test_db_constraints.py`, `test_project_db_constraints.py` | Добавлены проверки версии контракта, часов, portfolio и FR-06-ограничений; CI PR #24 ожидается |
| Health и единый формат ошибок | `test_health.py`, `test_errors.py`, `test_not_found.py` | Базовый контракт проходил до PR #24; добавлены коды/маппинг диапазонов |
| Telegram Init Data, вход и роли | `test_init_data.py`, `test_auth_roles.py` | Подпись, срок действия, вход, повторный вход и назначение ролей покрыты |
| Доступ и владение | `test_security_access.py`, `test_projects_api.py` | Общий механизм и owner checks Project API покрыты |
| Навыки и профиль | `test_skills_profile_api.py`, `test_seed_skills.py` | Поиск, case-insensitive навыки, уровни, profile API, удаление аккаунта; добавлены range/portfolio/direction tests |
| Demo seed | `test_seed_demo.py` | Количество пользователей/профилей/проектов/ролей, идемпотентность, dry-run, rollback и защита чужих записей; PR #24 добавляет topic/timestamp/видимость |
| Создание проекта | `test_projects_api.py` | Создание, поля, роли/навыки, неизвестные и повторные навыки, атомарность |
| Редактирование проекта | `test_projects_api.py` | PR #24 проверяет сохранение ID роли, откликов и участников, защиту удаления связанных ролей |
| Публикация и видимость проекта | `test_projects_api.py` | Обязательные поля и навыки, owner-only операции, публикация, confirmation и freshness |
| Возраст проекта | `test_projects_api.py` | Проверки 13/14/15 дней; PR #24 добавляет ±1 секунду у порогов |
| Карточка проекта / FR-06 | `docs/project-card.md`, `test_projects_api.py`, `test_project_db_constraints.py` | Спецификация и ограничения подготовлены в PR #24: description ≤4000, tasks ≤2000, topic/stage ≤255, places 1–100 |
| Отклики и набор в команду | ORM constraints проверяются; прикладные HTTP-сценарии Applications и команды отсутствуют | Отдельный Application API/workflow не обнаружен |
| Frontend | React/Vite build | Сборка проверяется; полноценные экраны профиля, project discovery, project detail/create и E2E-приёмка не подтверждены |
| Стенд и Telegram Mini App | `stand_checklist.sh`, `tests/smoke/test_stand.py` | Реальный сетевой smoke требует `STAND_URL` и `SMOKE_INIT_DATA` |

## Решения по Issues

| Issue | Принятое правило / остаток |
|---|---|
| [#14](https://github.com/misha3789/Startfind/issues/14) | Профиль специалиста: 0–40 часов; роль проекта: 1–40 часов. Реализация, миграция и тесты в PR #24 |
| [#15](https://github.com/misha3789/Startfind/issues/15) | Необязательное portfolio: HTTPS URL, до 2048 символов, blank → null. Реализация и тесты в PR #24 |
| [#16](https://github.com/misha3789/Startfind/issues/16) | direction trim; whitespace-only отклоняется. Fix в PR #24 |
| [#17](https://github.com/misha3789/Startfind/issues/17) | Полная спецификация `docs/project-card.md`, ограничения и migration 0005 в PR #24 |
| [#18](https://github.com/misha3789/Startfind/issues/18) | Оставлено невыполненным: 12 навыков всего вместо 40–60 |
| [#23](https://github.com/misha3789/Startfind/issues/23) | Открыт: ещё не утверждён whitelist `direction` по `GET /directions` |

## Результаты CI до этой ветки

- PR #21, CI [#92](https://github.com/misha3789/Startfind/actions/runs/46683108409): 202 passed, 8 skipped, 2 xfailed, 1 warning; tests, Ruff, миграции, frontend build, security и clean-install jobs успешны.
- PR #22, CI [#93](https://github.com/misha3789/Startfind/actions/runs/46853257337): 201 passed, 8 skipped, 2 xfailed, 1 warning; jobs tests и security проверены. Полный clean-install в этом run не подтверждён.
- На финальном merge SHA `09fe679...` интегрированный прогон всех jobs отдельно не подтверждён.
- На текущем head PR #24 CI workflow runs/checks не обнаружены. Поэтому новые тесты и migration 0005 не считаются прошедшими до появления зелёного CI.

## Definition of Done

- Не считать задачу закрытой только по наличию кода: нужны независимое review, зелёный интегрированный CI на PR и актуальные acceptance tests.
- Ручная приёмка frontend/Telegram Mini App и реальный smoke стенда остаются отдельными проверками.
- Issue #18 не закрывается до расширения каталога и теста количества/уникальности навыков.
