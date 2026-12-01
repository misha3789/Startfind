# Тестировщик — статус на 01.12.2026

**Основная ветка:** `main`, текущий известный коммит `7f33e16`.  
**Рабочая ветка для нового набора:** `misha`, создана от `main`; изменения предлагаются отдельным Draft PR.  
**Важно:** `main` защищена; прямые изменения в неё не вносятся.

## Состояние PR и CI

- [PR #8](https://github.com/misha3789/Startfind/pull/8) влит в `main` 30.11.2026 в 16:23 UTC; merge commit `3117041290ac227cbd4243100a6c72bd4883bb24`. В PR нет опубликованных GitHub Reviews.
- [PR #20](https://github.com/misha3789/Startfind/pull/20) влит 01.12.2026 в 10:31 UTC; merge commit `7f33e16dc728778ba82bed709bc1a49f46757cdc`. В PR также нет опубликованных GitHub Reviews.
- [CI run #62](https://github.com/misha3789/Startfind/actions/runs/46626458643) завершился успешно на PR #20; [CI run #66](https://github.com/misha3789/Startfind/actions/runs/46675799935) прошёл на предыдущем срезе ветки `misha`: 198 passed, 8 skipped, 2 xfailed, 1 warning; Ruff, миграции, frontend build и security jobs успешны.
- [CI run #72](https://github.com/misha3789/Startfind/actions/runs/46679730133) выявил нестабильность существующего `test_is01_invalid_signature_gives_401`: тест заменял последние два символа подписи фиксированным `00`, что иногда совпадало с исходной подписью. Тест исправлен: теперь гарантированно меняется первый hex-символ HMAC.
- [CI run #85](https://github.com/misha3789/Startfind/actions/runs/46681678102) успешно завершился на актуальном head ветки `misha`: 202 passed, 8 skipped, 2 xfailed, 1 warning; Ruff, Alembic round-trip, PostgreSQL pytest, frontend build, Bandit, pip-audit и clean-install job прошли.
- Clean-install job клонировал проверяемую ветку, собрал Docker Compose, запустил PostgreSQL/backend, получил `/health` → `{"status":"ok"}`, выполнил backend pytest и очистил контейнеры/тома. Время — 41 секунда при допустимом пороге 900 секунд.
- Промежуточный CI #82 выявил отсутствие системного Git внутри минимального backend-образа для трёх offline-тестов. Добавлен условный skip только когда Git/Bash действительно отсутствуют; run #85 подтвердил исправление.
- Отсутствие опубликованных Reviews означает, что независимое ревью PR #8 и PR #20 не подтверждено. Успешный CI не заменяет ревью.

## Выполнено и находится в main

| Задача | Где |
|---|---|
| Шаблоны Issue/PR, CODEOWNERS, CONTRIBUTING, TEAM, README и журнал AI-использования | `.github/`, `docs/` |
| Критерии приёмки и Definition of Done | `docs/testing/acceptance-criteria.md`, `docs/testing/definition-of-done.md` |
| Backend: FastAPI, health-check, конфигурация и обработчики ошибок | `backend/app/` |
| Вход Telegram, роли и общий контроль доступа | `backend/app/api/auth.py`, `backend/app/access.py` |
| Тесты каталога навыков и профиля | `backend/tests/test_skills_profile_api.py`, `backend/tests/test_seed_skills.py` |
| Удаление аккаунта и каскадные связи | `backend/tests/test_skills_profile_api.py` |
| Фикстура специалиста с профилем | `backend/tests/conftest.py::specialist_with_profile` |
| Тестовые фабрики Project / ProjectRole / RoleSkill | `backend/tests/project_builders.py`, `backend/tests/test_project_builders.py` |
| Усиленный CI и security scanning | `.github/workflows/ci.yml`; последний успешный run — #62 |
| Локальная часть checklist стенда | `backend/scripts/stand_checklist.sh`, `backend/tests/test_stand_checklist.py` |
| Issues по несогласованностям требований | Открытые Issues [#14](https://github.com/misha3789/Startfind/issues/14)–[#18](https://github.com/misha3789/Startfind/issues/18) |

## Текущая работа в ветке misha

| Задача | Реализация |
|---|---|
| `seed_demo.py`: 20 профилей и 5 проектов | `backend/scripts/seed_demo.py`: 20 пользователей со specialist-профилями, первые пять дополнительно founder; пять активных проектов с открытым набором и тремя ролями в каждом |
| Разнообразие демоданных | Четыре направления из каталога, разные навыки и уровни `basic/confident/advanced`, часы 4–24, часть портфолио заполнена демо-ссылками, часть — `null` |
| Маркировка и безопасная идемпотентность | Имя `[ДЕМО]`, зарезервированный отрицательный диапазон `telegram_id`; конфликт с записью без маркера останавливает транзакцию. Обновляются только записи этого диапазона и проекты с демо-названием, принадлежащие демо-владельцам |
| Тесты демоданных | `backend/tests/test_seed_demo.py`: создание 20/5, идемпотентность, dry-run для новых и существующих данных, конфликт зарезервированного ID, защита владельца, откат при конфликте ProjectRole и дубле демо-проекта, сохранность обычных проектов, связь навыков с направлением профиля/роли |
| Актуализация статуса и матрицы | Этот файл, `docs/testing/must-test-matrix-2026-11-30.md`, `docs/testing/project-test-cases-draft.md`; добавлена [матрица тестов для решений участников](testing/pending-decisions-test-matrix.md) |

### Запуск демоданных

Из каталога `backend`, при настроенных `BOT_TOKEN` и `DATABASE_URL`:

```bash
python -m scripts.seed_skills
python -m scripts.seed_demo --dry-run
python -m scripts.seed_demo
```

Первая команда нужна, если в целевой базе ещё нет каталога навыков. `--dry-run` выполняет те же проверки и формирует план изменений, но откатывает транзакцию. Обычный запуск создаёт или обновляет принадлежащие скрипту демозаписи. В проектной схеме пока нет `is_demo`; для перехода на это поле условие маркировки сосредоточено в функции `is_demo_user()` в `seed_demo.py`.

**Статус текущей ветки:** [Draft PR #21](https://github.com/misha3789/Startfind/pull/21) ожидает независимого ревью. CI #66 успешно прошёл на предыдущем срезе; после него добавлены дополнительные rollback/dry-run/integrity-тесты и handoff-документы, поэтому результат CI нужно сверять с текущим head PR, а не считать run #66 проверкой этих новых тестов. Новые демоданные не добавляются в `main`, пока PR не будет одобрен и влит.

## Открытые вопросы и блокировки

| Issue / задача | Что требуется |
|---|---|
| [#14](https://github.com/misha3789/Startfind/issues/14) — диапазон `hours_per_week` | Архитектор и менеджер утверждают min/max, допустимость 0 и область действия для профиля/роли; тестовая матрица границ уже подготовлена в `testing/pending-decisions-test-matrix.md` |
| [#15](https://github.com/misha3789/Startfind/issues/15) — `portfolio` | Утвердить URL/текст, разрешённые схемы, trim, длину, пустую строку/null; тестовая матрица готова в `testing/pending-decisions-test-matrix.md` |
| [#16](https://github.com/misha3789/Startfind/issues/16) — пробельное направление | XFAIL для пробелов уже есть; подготовлены кейсы для trim, канонического и неизвестного направления. Архитектор должен утвердить whitelist и нормализацию |
| [#17](https://github.com/misha3789/Startfind/issues/17) — поля FR-06 | Согласовать тематику проекта, число мест роли, типы/ограничения и отображение; тест-кейсы и decision matrix подготовлены |
| [#18](https://github.com/misha3789/Startfind/issues/18) — каталог навыков | Менеджер утверждает направления и список 10–15 навыков на направление; тест загрузки/идемпотентности и XFAIL по объёму уже есть |
| Project API и интеграционные тесты | В `main` пока нет project router/endpoints; тестовые ORM-фабрики не заменяют HTTP API |
| Frozen time ИС-15–17 | Нужны согласованная политика 13/14/15 дней и реальная точка времени в проектной логике |
| Реальный smoke стенда | Нужны HTTPS `STAND_URL` и, для проверки авторизации, `SMOKE_INIT_DATA` |
| Приёмка этапов 3–4 | Помимо CI нужны независимое ревью и проверка на реальном стенде |

## Подготовлено без ожидания внешних решений

- Усилены тесты демо-seed: проверяются откат при конфликте чужого владельца, атомарный rollback после позднего конфликта ProjectRole и дубликата проекта, dry-run поверх уже существующих записей, сохранность обычных проектов, диапазон demo ID, точный набор ролей и соответствие направлений навыков.
- Устранена флаки-логика негативного теста Telegram Init Data: теперь тест гарантированно портит подпись, а не случайным образом меняет последние два символа на уже существующее значение.
- Усилен `clean_install_check.sh`: он принимает branch/tag и клонирует конкретный проверяемый ref; отдельный CI job clean-install успешно прошёл fresh clone, Docker Compose, health-check, backend pytest и cleanup.
- Три offline-теста `stand_checklist.sh` используют системные git/bash; они явно skip только если эти бинарники отсутствуют в минимальном runtime image. В обычном CI runner с git/bash они продолжают выполняться; это подтверждено общим CI run #85.
- Уточнён срез черновика проектных тестов и устранена ссылка на старую рабочую ветку тестовой инфраструктуры.
- Создана [матрица тестов ожидающих решений](testing/pending-decisions-test-matrix.md) для Issues #14–18: вопросы к владельцам, граничные значения и сценарии, которые можно превратить в исполняемые тесты сразу после согласования.
- Ни одна из этих подготовительных работ не объявляет нерешённое требование утверждённым и не меняет продуктовый контракт.

## Известные ограничения

- Текущий контракт профиля допускает `hours_per_week >= 0`; верхняя граница не согласована.
- Уровни навыков: `basic`, `confident`, `advanced`.
- `portfolio` допускает `null`; окончательные правила формата ещё не утверждены.
- В контракте нет полей тематики проекта и числа мест роли. Не записывать их в `description` или другие поля без решения менеджера/архитектора.
- Ожидаемые xfail по Issues #16 и #18 — известные незакрытые несоответствия, а не пройденные тесты.
