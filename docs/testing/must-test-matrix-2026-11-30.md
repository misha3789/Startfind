# Матрица Must → тесты по реализованному функционалу

**Срез репозитория:** ветка `qa/tester-independent-2026-12-01`, базовый коммит `8166cd9` (01.12.2026); изменения этой ветки ожидают ревью и не входят в `main`.  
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
| Справочник навыков ИС-08/09 | Поиск от 3 символов, trim, пустая выдача, лимит, регистр, буквальная обработка спецсимволов, уникальность `Python`/`python`, направления, идемпотентность seed | [test_skills_profile_api.py](../../backend/tests/test_skills_profile_api.py), [test_db_constraints.py](../../backend/tests/test_db_constraints.py), [test_seed_skills.py](../../backend/tests/test_seed_skills.py) | **Покрыто для текущего набора; норматив 10–15 навыков на каждое направление пока не выполнен** (ожидаемый xfail, Issue #18) |
| Профиль ИС-07/10/29 | Создание/чтение/обновление, обязательные поля, часы 0 и отрицательное значение, все три уровня, nullable portfolio, неизвестный и повторный навык, сохранение прежнего профиля при невалидном запросе | [test_skills_profile_api.py](../../backend/tests/test_skills_profile_api.py) | **Покрыто с известным дефектом**: направление из пробелов проходит валидацию; ожидаемый xfail, Issue #16 |
| Удаление аккаунта ИС-04/44 | Каскадное удаление связанных сущностей, повторный DELETE, недоступность профиля после удаления | [test_skills_profile_api.py](../../backend/tests/test_skills_profile_api.py), фикстура [specialist_with_profile](../../backend/tests/conftest.py) | **Покрыто** |
| CI и защита main | Ruff, Alembic round-trip на отдельной БД, pytest на PostgreSQL 16, `npm ci` и сборка frontend; обязательный status check `tests` для защищённой `main` | [ci.yml](../../.github/workflows/ci.yml), [GitHub Actions run #62](https://github.com/misha3789/Startfind/actions/runs/46626458643) | **Подтверждено** успешным run #62 на PR-ветке: Ruff, Alembic round-trip, pytest PostgreSQL, frontend build и security job прошли |
| Чистая установка и миграции | Docker Compose, запуск backend и health-check, pytest; отдельная проверка downgrade/upgrade | [clean_install_check.sh](../../backend/scripts/clean_install_check.sh), [ci.yml](../../.github/workflows/ci.yml) | **Частично**: round-trip миграций теперь проверяется в CI; полный clean install через Docker Compose отдельно не подтверждён |
| Frontend Must | Вход, выбор роли, форма профиля/SkillPicker; ручной обход на телефоне | Автоматизированного E2E-покрытия этих экранов в текущем наборе backend pytest нет | **Не подтверждено этой матрицей**; нужен ручной обход интерфейса по критериям приёмки |
| Реальный стенд и smoke | HTTPS-адрес, Mini App из Telegram, `stand_checklist.sh`, `test_stand.py` | [stand_checklist.sh](../../backend/scripts/stand_checklist.sh), [test_stand.py](../../backend/tests/smoke/test_stand.py), [test_stand_checklist.py](../../backend/tests/test_stand_checklist.py) | **Частично**: локальные проверки репозитория можно запускать без стенда; сетевой smoke остаётся заблокирован без `STAND_URL` и `SMOKE_INIT_DATA` |
| Проекты и карточка проекта | Создание/редактирование/публикация, карточка, роли и навыки роли, права автора, скрытие снятого с публикации проекта | Project API/router и соответствующие endpoint-тесты в ветке отсутствуют | **Заблокировано реализацией**; подготовлены отдельные черновые кейсы в [project-test-cases-draft.md](project-test-cases-draft.md) |
| Security scanning | Bandit для `backend/app` и `backend/scripts`; pip-audit для `backend/requirements.txt` | [ci.yml](../../.github/workflows/ci.yml) | **Успешно** в [CI #62](https://github.com/misha3789/Startfind/actions/runs/46626458643): Bandit и pip-audit завершились без ошибок |

## Как читать результаты

- **Покрыто** означает, что в репозитории есть автоматические тесты для перечисленных сценариев. Это не заменяет ревью другого участника и приёмку по Definition of Done.
- **Частично** означает, что часть критерия имеет тест/скрипт, но отдельное требование не подтверждено текущим CI.
- **Не подтверждено** и **Заблокировано** не следует записывать как «пройдено».
- **XFAIL** — тест намеренно фиксирует известное несоответствие и не считается успешно пройденным; после исправления соответствующего Issue маркер нужно удалить и добиться обычного PASS.
- Для раннего среза `d3aeb7c` известен CI run #53; для PR-ветки `qa/tester-independent-2026-12-01` последний успешный run #62. Восемь skipped-тестов не являются успешным прогоном smoke или отсутствующей проектной логики.

## Итог

Автоматическое покрытие текущего backend-MVP сосредоточено на контракте/БД, health и обработке ошибок, Telegram Auth, ролях и доступе, каталоге навыков, профиле и удалении аккаунта. Проектный блок, frontend-приёмка и реальный smoke стенда в эту область подтверждённого покрытия не входят. Формальная приёмка этапа 3 также остаётся отдельным процессом: независимое ревью, одобрение PR и проверка на реальном стенде.
