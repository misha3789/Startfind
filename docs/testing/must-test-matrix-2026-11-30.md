# Матрица Must → тесты по реализованному функционалу

**Срез репозитория:** ветка `misha`, коммит `d3aeb7c` (30.11.2026).  
**Назначение:** показать, какие Must-критерии подтверждаются автоматическими тестами в текущей реализации, а какие нельзя считать принятыми только по результатам backend CI.

## Матрица покрытия

| Must / область | Что проверяется | Автоматические проверки | Статус |
|---|---|---|---|
| Контракт данных и схема БД | Состав 11 таблиц, колонки, FK, уникальности, канонические статусы и поля профиля | [test_data_contract.py](../../backend/tests/test_data_contract.py), [test_schema_matches_er.py](../../backend/tests/test_schema_matches_er.py) | **Покрыто** на уровне контракта и ORM-схемы |
| Ограничения БД | Уникальность Telegram ID и ролей, регистр имени навыка, часы ≥ 0, FK, допустимые статусы, уникальность связей и активных откликов | [test_db_constraints.py](../../backend/tests/test_db_constraints.py), [test_application_constraints.py](../../backend/tests/test_application_constraints.py) | **Покрыто** на уровне PostgreSQL/SQLAlchemy constraints |
| FastAPI и health-check | Приложение создаётся с настройками; `GET /health` возвращает 200 и `{"status":"ok"}` | [test_health.py](../../backend/tests/test_health.py), [test_db.py](../../backend/tests/test_db.py) | **Покрыто** |
| Единый формат ошибок | Каталог из 27 кодов, структура ответа, отсутствие traceback в ответе, request_id, обработка ошибок валидации и неизвестного маршрута | [test_errors.py](../../backend/tests/test_errors.py), [test_not_found.py](../../backend/tests/test_not_found.py) | **Покрыто** для существующего обработчика ошибок |
| Telegram Init Data и вход | Подпись, срок действия, обязательные поля, чужой токен, отсутствие/повреждение заголовка; создание пользователя при первом входе и повторное использование записи | [test_init_data.py](../../backend/tests/test_init_data.py), [test_auth_roles.py](../../backend/tests/test_auth_roles.py) | **Покрыто** |
| Выбор ролей | Роли `specialist` и `founder`, повторный выбор без дубля, добавление второй роли, запрет самостоятельной выдачи `admin`, доступ к действиям по роли | [test_auth_roles.py](../../backend/tests/test_auth_roles.py) | **Покрыто** |
| Проверка владения и границы доступа | Запрос без авторизации, чужой ресурс, одинаковый ответ для чужого и несуществующего ID, отсутствие утечки данных | [test_security_access.py](../../backend/tests/test_security_access.py) | **Покрыто для общего механизма `require_owner`**; project-specific endpoint ещё не существует |
| Справочник навыков ИС-08/09 | Поиск от 3 символов, trim, пустая выдача, лимит, регистр, буквальная обработка спецсимволов, уникальность `Python`/`python`, направления | [test_skills_profile_api.py](../../backend/tests/test_skills_profile_api.py), [test_db_constraints.py](../../backend/tests/test_db_constraints.py), [test_seed_skills.py](../../backend/tests/test_seed_skills.py) | **Покрыто** |
| Профиль ИС-07/10/29 | Создание/чтение/обновление, обязательные поля, часы 0 и отрицательное значение, все три уровня, nullable portfolio, неизвестный и повторный навык, сохранение прежнего профиля при невалидном запросе | [test_skills_profile_api.py](../../backend/tests/test_skills_profile_api.py) | **Покрыто** на уровне API-валидации и сценариев чтения/записи |
| Удаление аккаунта ИС-04/44 | Каскадное удаление связанных сущностей, повторный DELETE, недоступность профиля после удаления | [test_skills_profile_api.py](../../backend/tests/test_skills_profile_api.py), фикстура [specialist_with_profile](../../backend/tests/conftest.py) | **Покрыто** |
| CI и защита main | Ruff + pytest на PostgreSQL 16; обязательный status check `tests` для защищённой `main` | [ci.yml](../../.github/workflows/ci.yml), [GitHub Actions run #53](https://github.com/misha3789/Startfind/actions/runs/46454909855) | **Подтверждено** последним известным CI: ruff passed; 182 passed, 8 skipped, 1 warning |
| Чистая установка и миграции | Docker Compose, запуск backend и health-check, pytest; отдельная проверка downgrade/upgrade | [clean_install_check.sh](../../backend/scripts/clean_install_check.sh) | **Частично**: скрипт чистой установки есть; текущий CI workflow сам по себе не показывает отдельный прогон `alembic downgrade base` и повторного `upgrade head` |
| Frontend Must | Вход, выбор роли, форма профиля/SkillPicker; ручной обход на телефоне | Автоматизированного E2E-покрытия этих экранов в текущем наборе backend pytest нет | **Не подтверждено этой матрицей**; нужен ручной обход интерфейса по критериям приёмки |
| Реальный стенд и smoke | HTTPS-адрес, Mini App из Telegram, `stand_checklist.sh`, `test_stand.py` | [test_stand.py](../../backend/tests/smoke/test_stand.py) | **Заблокировано**: для smoke необходимы `STAND_URL` и `SMOKE_INIT_DATA`; пропущенный smoke не считается пройденным |
| Проекты и карточка проекта | Создание/редактирование/публикация, карточка, роли и навыки роли, права автора, скрытие снятого с публикации проекта | Project API/router и соответствующие endpoint-тесты в ветке отсутствуют | **Заблокировано реализацией**; подготовлены отдельные черновые кейсы в [project-test-cases-draft.md](project-test-cases-draft.md) |

## Как читать результаты

- **Покрыто** означает, что в репозитории есть автоматические тесты для перечисленных сценариев. Это не заменяет ревью другого участника и приёмку по Definition of Done.
- **Частично** означает, что часть критерия имеет тест/скрипт, но отдельное требование не подтверждено текущим CI.
- **Не подтверждено** и **Заблокировано** не следует записывать как «пройдено».
- Последний известный успешный прогон для среза `d3aeb7c` — CI run #53. Восемь skipped-тестов не являются успешным прогоном smoke или отсутствующей проектной логики.

## Итог

Автоматическое покрытие текущего backend-MVP сосредоточено на контракте/БД, health и обработке ошибок, Telegram Auth, ролях и доступе, каталоге навыков, профиле и удалении аккаунта. Проектный блок, frontend-приёмка и реальный smoke стенда в эту область подтверждённого покрытия не входят. Формальная приёмка этапа 3 также остаётся отдельным процессом: независимое ревью, одобрение PR и проверка на реальном стенде.
