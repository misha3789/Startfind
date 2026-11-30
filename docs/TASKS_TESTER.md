# Тестировщик — Безруков М. А.: статус на 30.11.2026

Рабочая ветка: `misha`. Текущие изменения направлены в [Draft PR #8](https://github.com/misha3789/Startfind/pull/8), слияние в `main` не выполнялось.

## Сделано / подтверждено

| Задача | Как и где |
|---|---|
| Шаблоны Issue/PR, CODEOWNERS, CONTRIBUTING, TEAM, README, ai-usage, .mailmap | `.github/`, `docs/`, `.mailmap` |
| Критерии приёмки Must-задач и шаблон тест-кейса | `docs/testing/acceptance-criteria.md` |
| FastAPI, `/health`, конфигурация и обработчики ошибок | `backend/app/main.py`, `config.py`, `errors.py`; тесты каркаса |
| CI: ruff + pytest + PostgreSQL 16 | [CI run #50](https://github.com/misha3789/Startfind/actions/runs/46454100219): ruff — passed; pytest — 182 passed, 8 skipped, 1 warning |
| Тесты моделей и контрактов | `test_schema_matches_er.py`, `test_db_constraints.py`, `test_data_contract.py` |
| Приёмка этапа 1: Definition of Done и static review | `docs/testing/definition-of-done.md`, `docs/testing/static-review.md` |
| Вход, роли и безопасность | `backend/app/access.py`, `backend/app/api/auth.py`, `test_auth_roles.py`, `test_security_access.py` |
| Справочник ИС-08/09 | `backend/tests/test_skills_profile_api.py`, `test_seed_skills.py`: поиск, лимит, направления, спецсимволы, регистр и уникальный индекс |
| Профиль ИС-07/10/29 | `backend/tests/test_skills_profile_api.py`: часы 0 и отрицательное значение, обязательные поля, уровни, неизвестный и повторный навык, атомарность |
| Фикстура специалиста с профилем | `backend/tests/conftest.py::specialist_with_profile` |
| Удаление и повторный DELETE | `test_skills_profile_api.py::test_delete_me_cascades_related_data_and_is_repeatable`; проверка потери роли после удаления |
| Сквозной вход → роль → профиль → чтение | `test_login_role_profile_read_integration` |
| Д-01…Д-05 | Исторические Issues [#9](https://github.com/misha3789/Startfind/issues/9)–[#13](https://github.com/misha3789/Startfind/issues/13), закрыты; метки `defect` и `sev-*` |
| Д-05: единый формат 404 | `backend/app/api/not_found.py`, `backend/tests/test_not_found.py` |
| Защита main | Включена; обязательная проверка `tests`, enforcement для non-admins |

## Регрессия и приёмка

Протокол: [`docs/testing/regression-2026-11-30.md`](testing/regression-2026-11-30.md).

- Автоматическая backend-регрессия имеющихся API прошла CI на PostgreSQL 16.
- Автоматическая функциональная часть этапа 3 (Auth, Skills, Profile, удаление и интеграция) прошла CI.
- Формальная приёмка этапа 3 остаётся незавершённой до независимого ревью, слияния PR и реального smoke стенда по Definition of Done.
- Реальный smoke не выполнен: нужны `STAND_URL` и, для входа, `SMOKE_INIT_DATA`.
- Отсутствие project API блокирует следующий проектный блок (ИС-11–17, FR-06, ИС-13/34), а не пройденные тесты профиля.

## Осталось / заблокировано

| Задача | Статус / зависимость |
|---|---|
| Issues по дефектам | Исторические карточки Д-01…Д-05 созданы и закрыты: #9–#13 |
| Реальный smoke стенда | Нужен адрес и доступы менеджера |
| Проекты: ИС-11–17, FR-06, ИС-13/34 | В текущей ветке нет project API; требуется реализация архитектора |
| Frozen time ИС-15–17 и `seed_demo.py` | Зависят от project API и согласованных правил активности |
| Регресс и приёмка этапа 4 | Требуются project workflows и доступный стенд |

## Примечание по контракту

Границы профиля сверяются с `docs/architecture/ADR-001-data-contract.md` и `data-contract.json`: минимум часов — 0; уровни — `basic`, `confident`, `advanced`; поле портфолио допускает `null`. Верхний предел часов и строгий формат URL контрактом не заданы, поэтому произвольные ограничения в тесты не добавлялись.
