# Матрица Must → тесты по реализованному функционалу

**Актуальность:** 02.12.2026.  
**main:** PR #21, #22 и #24 влиты; PR #24 — merge commit `f0c4b4de65e8daa92e2617a796f1edee89df40a3`.  
**CI:** run #95 успешен на предыдущем SHA до PR #24 и не проверяет миграцию 0005. Workflow обновлён так, чтобы проверять единственный Alembic head `0005`; свежий run на текущем main требуется проверить отдельно.

## Покрытие по основным областям

| Область | Проверки в репозитории | Статус |
|---|---|---|
| Контракт данных и схема БД | `test_data_contract.py`, `test_schema_matches_er.py`, `test_db_constraints.py`, `test_project_db_constraints.py` | Проверки часов, portfolio и FR-06 ограничений влиты PR #24; migration 0005 должна пройти свежий CI round-trip |
| Health и единый формат ошибок | `test_health.py`, `test_errors.py`, `test_not_found.py` | Базовый контракт проходил до PR #24; добавлены коды/маппинг диапазонов |
| Telegram Init Data, вход и роли | `test_init_data.py`, `test_auth_roles.py` | Подпись, срок действия, вход, повторный вход и назначение ролей покрыты |
| Доступ и владение | `test_security_access.py`, `test_projects_api.py` | Общий механизм и owner checks Project API покрыты |
| Навыки и профиль | `test_skills_profile_api.py`, `test_seed_skills.py` | Поиск, case-insensitive навыки, уровни, profile API, удаление аккаунта; добавлены range/portfolio/direction tests |
| Demo seed | `test_seed_demo.py` | Количество пользователей/профилей/проектов/ролей, идемпотентность, dry-run, rollback и защита чужих записей; PR #24 добавляет topic/timestamp/видимость |
| Создание проекта | `test_projects_api.py` | Создание, поля, роли/навыки, неизвестные и повторные навыки, атомарность |
| Редактирование проекта | `test_projects_api.py` | PR #24 влит: сохранение ID роли, откликов и участников; защита удаления связанных ролей |
| Публикация и видимость проекта | `test_projects_api.py` | Обязательные поля и навыки, owner-only операции, публикация, confirmation и freshness |
| Возраст проекта | `test_projects_api.py` | Проверки 13/14/15 дней; PR #24 влит: добавлены границы ±1 секунда у порогов |
| Карточка проекта / FR-06 | `docs/project-card.md`, `test_projects_api.py`, `test_project_db_constraints.py` | Спецификация и ограничения влиты в main PR #24: description ≤4000, tasks ≤2000, topic/stage ≤255, places 1–100 |
| Отклики и набор в команду | ORM constraints проверяются; прикладные HTTP-сценарии Applications и команды отсутствуют | Отдельный Application API/workflow не обнаружен |
| Frontend | React/Vite build | Сборка проверяется; полноценные экраны профиля, project discovery, project detail/create и E2E-приёмка не подтверждены |
| Стенд и Telegram Mini App | `stand_checklist.sh`, `tests/smoke/test_stand.py` | Реальный сетевой smoke требует `STAND_URL` и `SMOKE_INIT_DATA` |

## Решения по Issues

| Issue | Принятое правило / остаток |
|---|---|
| [#14](https://github.com/misha3789/Startfind/issues/14) | Профиль специалиста: 0–40 часов; роль проекта: 1–40 часов. Реализация, миграция и тесты в main; Issue закрыта |
| [#15](https://github.com/misha3789/Startfind/issues/15) | Необязательное portfolio: HTTPS URL, до 2048 символов, blank → null. Реализация и тесты в main; Issue закрыта |
| [#16](https://github.com/misha3789/Startfind/issues/16) | direction trim; whitespace-only отклоняется. Fix в main; Issue закрыта |
| [#17](https://github.com/misha3789/Startfind/issues/17) | Полная спецификация `docs/project-card.md`, ограничения и migration 0005 в PR #24 |
| [#18](https://github.com/misha3789/Startfind/issues/18) | Оставлено невыполненным: 12 навыков всего вместо 40–60 |
| [#23](https://github.com/misha3789/Startfind/issues/23) | Открыт: ещё не утверждён whitelist `direction` по `GET /directions` |

## Результат последнего подтверждённого CI до merge PR #24

- PR #21, CI [#92](https://github.com/misha3789/Startfind/actions/runs/46683108409): 202 passed, 8 skipped, 2 xfailed, 1 warning; tests, Ruff, миграции, frontend build, security и clean-install jobs успешны.
- PR #22, CI [#93](https://github.com/misha3789/Startfind/actions/runs/46853257337): 201 passed, 8 skipped, 2 xfailed, 1 warning; jobs tests и security проверены. Полный clean-install в этом run не подтверждён.
- Run #95 относится к старому SHA `09fe679...` и был запущен до merge PR #24; он не подтверждает код после PR #24.
- Для merge SHA PR #24 свежий CI в run #95 отсутствует; миграция 0005 не считается проверенной этим запуском. Новый workflow явно проверяет head/current 0005.

## Обновление 03.12.2026

- Последний подтверждённый CI: [run 46979548792](https://github.com/misha3789/Startfind/actions/runs/46979548792) на head PR #27 (`39ca8b0`): `tests`, `security`, `clean-install` — success. Head содержит код PR #24 и миграцию 0005.
- Project API, `topic`/`places`, правила часов, портфолио и карточки проекта реализованы и покрыты автотестами (по описаниям PR #22 и #24); пункты матрицы по проектам перевести из «ожидает API» в «покрыто автотестами».
- Остаются без подтверждения: реальный smoke стенда, ручной E2E (`docs/testing/e2e-checklist-2026-12-03.md`), независимое ревью, публичный список проектов и отклики (этапы 5–6).
- Открытые дефекты и решения: Д-07, Д-08 (frontend, форма проекта), Д-09 (статусы набора), Issue #23 (`direction`).

## Definition of Done

- Не считать задачу закрытой только по наличию кода: нужны независимое post-merge review, зелёный CI на актуальном main (включая migration 0005) и актуальные acceptance tests.
- Ручная приёмка frontend/Telegram Mini App и реальный smoke стенда остаются отдельными проверками.
- Issue #18 не закрывается до расширения каталога и теста количества/уникальности навыков.
