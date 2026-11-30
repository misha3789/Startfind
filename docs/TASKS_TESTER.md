# Тестировщик — Безруков М. А.: статус на 30.11.2026

Рабочая ветка: `misha`. Все изменения этого этапа внесены только в неё; `main` не изменялась.

## Сделано / подтверждено в ветке

| Задача | Как и где |
|---|---|
| Шаблоны Issue/PR, CODEOWNERS, CONTRIBUTING, TEAM, README, ai-usage, .mailmap | `.github/`, `docs/`, `.mailmap` |
| Критерии приёмки Must-задач и шаблон тест-кейса | `docs/testing/acceptance-criteria.md` |
| FastAPI, `/health`, конфигурация и обработчики ошибок | `backend/app/main.py`, `config.py`, `errors.py`; тесты каркаса |
| CI: ruff + pytest + PostgreSQL 16 | `.github/workflows/ci.yml`; запуск CI для текущих изменений пока не подтверждён |
| Тесты моделей и контрактов | `test_schema_matches_er.py`, `test_db_constraints.py`, `test_data_contract.py` |
| Приёмка этапа 1: Definition of Done и static review | `docs/testing/definition-of-done.md`, `docs/testing/static-review.md` |
| Вход, роли и безопасность | `backend/app/access.py`, `backend/app/api/auth.py`, `test_auth_roles.py`, `test_security_access.py` |
| Справочник ИС-08/09 | `backend/tests/test_skills_profile_api.py`, `test_seed_skills.py`: поиск, лимит, направления, спецсимволы, регистр и уникальный индекс |
| Профиль ИС-07/10/29 | `backend/tests/test_skills_profile_api.py`: часы 0 и отрицательное значение, обязательные поля, уровни, неизвестный и повторный навык, атомарность |
| Фикстура специалиста с профилем | `backend/tests/conftest.py::specialist_with_profile` |
| Удаление и повторный DELETE | `test_skills_profile_api.py::test_delete_me_cascades_related_data_and_is_repeatable`; проверка потери роли после удаления |
| Сквозной вход → роль → профиль → чтение | `test_login_role_profile_read_integration` |
| Д-05: единый формат 404 | `backend/app/api/not_found.py`, `backend/tests/test_not_found.py`; реестр дефектов обновлён |
| Защита main | Проверено через GitHub: защита включена, обязательная проверка `tests`, enforcement для non-admins |

## Осталось / заблокировано

| Задача | Статус / зависимость |
|---|---|
| Issues по Д-01…Д-05 | Реестр есть; отдельные GitHub Issues ещё не созданы |
| CI для изменений ветки `misha` | Нужен PR в `main` или разрешённый запуск workflow; тесты здесь не объявляются зелёными без фактического прогона |
| Smoke на реальном стенде | Нужны `STAND_URL` и при необходимости `SMOKE_INIT_DATA` от менеджера |
| Регресс и приёмка этапа 3 | После подтверждённого CI и доступности стенда |
| Проекты: ИС-11–17, FR-06, ИС-13/34 | В ветке нет API проектов; сначала нужна реализация архитектора |
| Frozen time ИС-15–17 и `seed_demo.py` | Зависят от реализации проектного API и правил активности |
| Регресс этапов 2–4 и приёмка этапа 4 | После API проектов, тестов и стенда |

## Примечание по контракту

Границы профиля сверяются с `docs/architecture/ADR-001-data-contract.md` и `data-contract.json`: минимум часов — 0; уровни — `basic`, `confident`, `advanced`; поле портфолио допускает `null`. Верхний предел часов и строгий формат URL контрактом не заданы, поэтому произвольные ограничения в тесты не добавлялись.
