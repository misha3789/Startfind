# Тестировщик — Безруков М. А.: статус на 01.12.2026

Текущая рабочая ветка: `qa/tester-independent-2026-12-01`, создана от `misha` (базовый коммит `8166cd9`). Изменения предлагаются через отдельный Draft PR в `main`; прямых изменений `main` нет.

## Сделано / подтверждено

| Задача | Как и где |
|---|---|
| Шаблоны Issue/PR, CODEOWNERS, CONTRIBUTING, TEAM, README, ai-usage, .mailmap | `.github/`, `docs/`, `.mailmap` |
| Критерии приёмки Must-задач и шаблон тест-кейса | `docs/testing/acceptance-criteria.md` |
| FastAPI, `/health`, конфигурация и обработчики ошибок | `backend/app/main.py`, `config.py`, `errors.py` |
| CI на PostgreSQL 16: ruff + pytest | [CI #56](https://github.com/misha3789/Startfind/actions/runs/46461259011) — success; подробный прогон перед слиянием [CI #55](https://github.com/misha3789/Startfind/actions/runs/46458097252): 182 passed, 8 skipped, 1 warning |
| Тесты моделей и контрактов | `test_schema_matches_er.py`, `test_db_constraints.py`, `test_data_contract.py` |
| Приёмка этапа 1: Definition of Done и static review | `docs/testing/definition-of-done.md`, `docs/testing/static-review.md` |
| Вход, роли и безопасность | `backend/app/access.py`, `backend/app/api/auth.py`, `test_auth_roles.py`, `test_security_access.py` |
| Справочник ИС-08/09 | `backend/tests/test_skills_profile_api.py`, `test_seed_skills.py`: поиск, лимит, направления, спецсимволы, регистр и уникальный индекс |
| Профиль ИС-07/10/29 | `backend/tests/test_skills_profile_api.py`: часы 0 и отрицательное значение, обязательные поля, уровни, неизвестный и повторный навык, атомарность |
| Фикстура специалиста с профилем | `backend/tests/conftest.py::specialist_with_profile` |
| Удаление и повторный DELETE | `test_skills_profile_api.py::test_delete_me_cascades_related_data_and_is_repeatable`; проверка потери роли после удаления |
| Сквозной вход → роль → профиль → чтение | `test_login_role_profile_read_integration` |
| Д-01…Д-05 | Исторические Issues [#9](https://github.com/misha3789/Startfind/issues/9)–[#13](https://github.com/misha3789/Startfind/issues/13), закрыты |
| Матрица Must → тест и черновые проектные кейсы | `docs/testing/must-test-matrix-2026-11-30.md`, `docs/testing/project-test-cases-draft.md` |
| Защита main | Включена; ветка `main` защищена, обязательная проверка `tests` настроена |

## PR #8 и приёмка этапа 3

- [PR #8](https://github.com/misha3789/Startfind/pull/8) влит в `main` 30.11.2026 в 16:23 UTC; merge commit `3117041290ac227cbd4243100a6c72bd4883bb24`.
- В PR #8 нет опубликованных GitHub Reviews. Слияние состоялось без зафиксированного независимого ревью; это отклонение от Definition of Done, его нельзя задним числом считать выполненным.
- CI после слияния: [run #56](https://github.com/misha3789/Startfind/actions/runs/46461259011) — success.
- Формальная приёмка этапа 3 всё ещё требует независимого post-merge review и реального smoke стенда.
- Реальный smoke не выполнен: нужны `STAND_URL` и, для входа, `SMOKE_INIT_DATA`.

## Выполняется в текущей ветке

| Задача | Результат |
|---|---|
| Актуализировать статус тестировщика и протокол регрессии после merge PR #8 | Документы обновлены в этой ветке |
| Усилить CI | Добавлены сборка frontend и цикл Alembic `upgrade → downgrade base → upgrade` на PostgreSQL |
| Подготовить Issues по несогласованностям требований | Созданы открытые Issues #14–#18 |
| Подготовить тестовую инфраструктуру проекта | Добавлены фабрики Project / ProjectRole / RoleSkill, фикстура основателя и проверка фабрик; Project API тестами не имитируется |

## Новые Issues

| Issue | Тема |
|---|---|
| [#14](https://github.com/misha3789/Startfind/issues/14) | Согласовать допустимый диапазон `hours_per_week` |
| [#15](https://github.com/misha3789/Startfind/issues/15) | Определить формат и валидацию `portfolio` |
| [#16](https://github.com/misha3789/Startfind/issues/16) | Пробельное значение `direction` проходит минимальную проверку длины |
| [#17](https://github.com/misha3789/Startfind/issues/17) | Согласовать тематику проекта и число мест роли по FR-06 |
| [#18](https://github.com/misha3789/Startfind/issues/18) | Расширить каталог навыков до размера из плана |

## Осталось / заблокировано

| Задача | Статус / зависимость |
|---|---|
| Реальный smoke стенда | Нужен HTTPS-адрес, доступ менеджера и `STAND_URL`; для auth — `SMOKE_INIT_DATA` |
| Проекты: ИС-11–17, FR-06, ИС-13/34 | В `main` нет Project API; интеграционные тесты запускаются после появления endpoint-ов |
| Frozen time ИС-15–17 | Нужны согласованная политика 13/14/15 дней и точка времени в проектной логике; не добавлена фиктивная заглушка |
| `seed_demo.py` | Нужны Project API/модели в окончательном виде и согласованная демо-маркировка |
| Регресс и приёмка этапа 4 | Нужны project workflows и доступный стенд |

## Примечание по контракту профиля

Текущий контракт допускает минимум часов 0; уровни — `basic`, `confident`, `advanced`; `portfolio` допускает `null`. Противоречия по диапазону часов и URL вынесены в Issues #14–#15. До согласования решения поведение не меняем.


## Автономные задачи тестировщика — 01.12.2026

| Задача | Результат |
|---|---|
| Актуализировать Must → test matrix | Матрица обновлена по результатам CI #62; отдельно отмечены ограничения проектного блока, frontend/стенда и новые ожидаемые xfail |
| Регрессия пробельного направления профиля | Добавлен ожидаемый xfail для Issue #16; тест ожидает 422 и `VAL_REQUIRED_FIELDS`, текущая реализация принимает только проверку `min_length=1` |
| Проверка нормы каталога по направлениям | Добавлен ожидаемый xfail для Issue #18: 10–15 навыков на каждое из четырёх направлений; текущий CSV содержит 3 навыка на направление |
| Дополнительные тесты `seed_skills.py` | Проверяются сохранение существующего направления при несовпадении CSV, предупреждение, BOM/пробелы, пустой CSV и ненулевой код при отсутствующем файле |
| Локальная часть checklist стенда | `stand_checklist.sh` выполняет проверки Git/.env без `STAND_URL`; сетевые проверки явно пропускаются. Offline-тесты прошли в CI #62 |
| Анализ безопасности | CI #62: Bandit и pip-audit завершились успешно |

**CI:** [run #62](https://github.com/misha3789/Startfind/actions/runs/46626458643) — success: Ruff, Alembic round-trip, backend pytest, frontend build, Bandit и pip-audit прошли.\n\n**Важно:** два ожидаемых xfail отображаются как известные незакрытые дефекты/требования, а не как пройденные тесты. Полноценный smoke стенда по-прежнему требует доступных `STAND_URL` и `SMOKE_INIT_DATA`.
