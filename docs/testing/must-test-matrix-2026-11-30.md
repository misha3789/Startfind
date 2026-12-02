# Матрица Must → тесты по реализованному функционалу

**Актуальность:** 02.12.2026.  
**main:** 09fe679ae45b510a6ed52abfd0bb46dc46684b94; PR #21 и #22 влиты.  
**Эта ветка аудита:** codex/fix-tester-audit-2026-12-02; изменения ещё не в main и будут проверяться отдельным Draft PR.

## Покрытие по основным областям

| Область | Проверки в репозитории | Статус |
|---|---|---|
| Контракт данных и схема БД | test_data_contract.py, test_schema_matches_er.py, test_db_constraints.py, test_application_constraints.py | Покрыты ORM/DDL и основные ограничения |
| Health и единый формат ошибок | test_health.py, test_errors.py, test_not_found.py | Покрыто; каталог расширен для отказа от удаления роли с откликами |
| Telegram Init Data, вход и роли | test_init_data.py, test_auth_roles.py | Подпись, срок действия, вход, повторный вход и назначение ролей покрыты |
| Доступ и владение | test_security_access.py, test_projects_api.py | Общий механизм и owner checks Project API покрыты |
| Навыки и профиль | test_skills_profile_api.py, test_seed_skills.py | Поиск, trim, дубликаты, уровни навыков, профиль, удаление аккаунта; Issue #16 whitespace-ошибка исправляется в текущей ветке |
| Demo seed | test_seed_demo.py | Количество пользователей/профилей/проектов/ролей, идемпотентность, dry-run, rollback и защита чужих записей покрыты; в этой ветке добавлены topic, timestamp, видимость и сохранение timestamp |
| Создание проекта | test_projects_api.py | Создание, поля, несколько ролей/навыков, неизвестные и повторные навыки, атомарность |
| Редактирование проекта | test_projects_api.py | Owner-only PATCH; в этой ветке проверяется сохранение ID роли, откликов и участников при редактировании, блокировка опасного удаления |
| Публикация и видимость проекта | test_projects_api.py | Обязательные поля и навыки, активный набор, чтение владельцем/специалистом, подтверждение активности |
| Возраст проекта | test_projects_api.py | Существующие проверки 13/14/15 дней; текущая ветка добавляет проверки ±1 секунду у порогов 14 и 15 дней |
| Отклики и набор в команду | ORM constraints проверяются; прикладные HTTP-сценарии Applications и команды отсутствуют | Частично: отдельный Application API/workflow не обнаружен |
| Frontend | React/Vite build | Сборка проверяется; полноценные экраны профиля, проектного каталога, создания/редактирования и E2E приёмка не подтверждены |
| Стенд и Telegram Mini App | stand_checklist.sh, tests/smoke/test_stand.py | Реальный сетевой smoke невозможен без STAND_URL и SMOKE_INIT_DATA |

## Результаты CI до этой ветки

- PR #21, CI [#92](https://github.com/misha3789/Startfind/actions/runs/46683108409): 202 passed, 8 skipped, 2 xfailed, 1 warning; tests, Ruff, миграции, frontend build, security и clean-install jobs успешны.
- PR #22, CI [#93](https://github.com/misha3789/Startfind/actions/runs/46853257337): 201 passed, 8 skipped, 2 xfailed, 1 warning; jobs tests и security проверены. Полный clean-install в этом run не подтверждён.
- На финальном merge SHA 09fe679... интегрированный прогон всех jobs отдельно не подтверждён.
- XFAIL не означает успешное прохождение требования. После исправления Issue #16 соответствующий тест переводится в обычный assert; Issue #18 по объёму каталога остаётся незакрытым.

## Открытые решения

| Issue | Что требуется |
|---|---|
| [#14](https://github.com/misha3789/Startfind/issues/14) | Менеджер/архитектор утверждают min/max часов для профиля и роли, включая допустимость 0 |
| [#15](https://github.com/misha3789/Startfind/issues/15) | Утвердить формат, схемы, пустую строку/null и длину portfolio |
| [#17](https://github.com/misha3789/Startfind/issues/17) | Полный FR-06 и карточка проекта; поля topic и places уже реализованы PR #22, но документ согласования отсутствует |
| [#18](https://github.com/misha3789/Startfind/issues/18) | Утвердить 10–15 навыков в каждом из четырёх направлений |
| [#19](https://github.com/misha3789/Startfind/issues/19) | Утвердить, должен ли direction совпадать с каталогом GET /directions |

## Definition of Done

- Не считать задачу закрытой только по наличию кода: нужны независимое review, зелёный интегрированный CI на PR и актуальные acceptance tests.
- Ручная приёмка frontend/Telegram Mini App и реальный smoke стенда остаются отдельными проверками.
- Эта матрица отражает автоматизированное покрытие; она не утверждает, что менеджерские задачи или внешняя настройка BotFather/стенда завершены.
