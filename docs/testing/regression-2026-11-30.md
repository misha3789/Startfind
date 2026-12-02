# Регрессия и статус приёмки — 30.11.2026

## Область

Выполнена автоматическая регрессия backend на pull request [#8](https://github.com/misha3789/Startfind/pull/8), ветка `misha`, commit `f445fc91bafffe1f1e75ae2c347bfd37b5dd4669`.

GitHub Actions:
- Workflow run: [CI #50](https://github.com/misha3789/Startfind/actions/runs/46454100219)
- PostgreSQL: 16.16
- Static analysis: `ruff check .` — `All checks passed!`
- Pytest: **182 passed, 8 skipped, 1 warning in 10.23s**
- Итог обязательной проверки `tests`: **success**

## Что подтверждено автоматической регрессией

| Область | Проверки | Результат |
|---|---|---|
| Каркас API | `/health`, формат ошибок, request id, неизвестный маршрут | Прошло |
| Вход | подпись Telegram initData, срок действия, повторный вход, ошибки авторизации | Прошло |
| Роли и безопасность | выдача и повтор роли, запрет admin, доступ по роли и владельцу, отсутствие утечки чужих данных | Прошло |
| Каталог навыков | поиск без учёта регистра, минимальная длина, ограничение, направления, буквальный поиск спецсимволов | Прошло |
| Профиль специалиста | создание/чтение/обновление, допустимые уровни, 0 и отрицательные часы, неизвестные и повторные навыки, атомарность | Прошло |
| Удаление аккаунта | каскадные связи, повторный DELETE, потеря прав после удаления | Прошло |
| Контракт и БД | схема, FK, CHECK, уникальные и частичные индексы на PostgreSQL | Прошло |

## Что не принято / заблокировано на дату исходного прогона

1. **Реальный smoke стенда не выполнен.** Для него нужны `STAND_URL` и, для проверки авторизации, `SMOKE_INIT_DATA`. Пропуски сетевых smoke-тестов в CI не являются доказательством работы стенда.
2. **Формальная приёмка этапа 3 не завершена.** Автоматическая часть регрессии Auth, Skills и Profile API прошла. Для DoD требуется независимое ревью.
3. **Следующий блок — проекты:** в репозитории нет Project API (роутера проектов и его интеграционных тестов). Поэтому нельзя проверить публикацию проекта, карточки FR-06, доступ к проектам ИС-13/34 и отклики.
4. **ИС-15–17 с frozen time** и `backend/scripts/seed_demo.py` зависят от реализации Project API и согласованных правил расчёта активности.
5. **Этап 4** не принимается до появления необходимых project workflows и реальных стендовых проверок.

## Дефекты Д-01…Д-05

Исторические записи заведены в GitHub Issues и закрыты, поскольку в `docs/testing/defects.md` для них уже указано исправление:

| Дефект | GitHub Issue | Критичность | Состояние |
|---|---|---|---|
| Д-01 — поле `name` в тесте входа | [#9](https://github.com/misha3789/Startfind/issues/9) | low | Closed |
| Д-02 — отсутствовал `app.access` | [#10](https://github.com/misha3789/Startfind/issues/10) | high | Closed |
| Д-03 — окончания строк CRLF в скриптах | [#11](https://github.com/misha3789/Startfind/issues/11) | low | Closed |
| Д-04 — маскирование пароля DB URL | [#12](https://github.com/misha3789/Startfind/issues/12) | med | Closed |
| Д-05 — стандартный ответ 404 | [#13](https://github.com/misha3789/Startfind/issues/13) | low | Closed |

## Обновление 01.12.2026 — состояние после слияния PR #8

- [PR #8](https://github.com/misha3789/Startfind/pull/8) влит в `main` 30.11.2026 в 16:23:04 UTC.
- Merge commit: `3117041290ac227cbd4243100a6c72bd4883bb24`.
- В PR #8 не опубликованы GitHub Reviews. Слияние состоялось без зафиксированного независимого ревью; это остаётся незакрытым пунктом DoD. Рекомендуется провести отдельное post-merge review и зафиксировать результат.
- [CI run #56](https://github.com/misha3789/Startfind/actions/runs/46461259011) на merge commit завершился со статусом **success**. В нём прошли текущие шаги `ruff` и `pytest`; этот workflow пока не включает frontend build и полный цикл Alembic migration round-trip.
- Восемь skipped-тестов в подробном прогоне [CI #55](https://github.com/misha3789/Startfind/actions/runs/46458097252) не подтверждают реальный smoke стенда или отсутствующий Project API.
- Ветка `main` защищена. Текущий код основной ветки соответствует merge commit выше.

## Итог

**Автоматическая backend-регрессия имеющихся API пройдена.** CI #56 после слияния успешен. Формальная приёмка этапа 3 остаётся незавершённой до post-merge review и реального smoke стенда. Проектные сценарии вынесены в следующий блок работ; этап 4 пока не принимается.


## Обновление 02.12.2026 — после PR #21 и #22

- PR [#21](https://github.com/misha3789/Startfind/pull/21) влит: тестировщик добавил demo seed и clean-install job. CI [#92](https://github.com/misha3789/Startfind/actions/runs/46683108409) завершился success: 202 passed, 8 skipped, 2 xfailed, 1 warning.
- PR [#22](https://github.com/misha3789/Startfind/pull/22) влит: архитектор добавил Project API и поля `topic`/`places`. CI [#93](https://github.com/misha3789/Startfind/actions/runs/46853257337) завершился success: 201 passed, 8 skipped, 2 xfailed, 1 warning.
- Поэтому исторические пункты выше «Project API отсутствует» и «seed зависит от отсутствующего Project API» больше не являются текущим состоянием. Сейчас есть создание, редактирование, публикация, чтение по ID, список проектов владельца и подтверждение актуальности; публичный endpoint discovery и HTTP Application workflow по-прежнему не найдены.
- PR [#24](https://github.com/misha3789/Startfind/pull/24) содержит дополнительные исправления целостности ролей/demo seed и принятые в этой ветке решения по Issues #14/#15/#17. Он остаётся Draft; на актуальном head GitHub не показывает workflow runs/checks. Результаты CI для PR #24 не заявляются.
- Issue #18 (каталог навыков) остаётся открытой: 12 навыков всего вместо 10–15 на каждое направление. Реальный smoke стенда по-прежнему ждёт HTTPS `STAND_URL` и, для авторизации, `SMOKE_INIT_DATA`.


## Обновление 02.12.2026 — merge PR #24 и состояние приёмки

- PR [#24](https://github.com/misha3789/Startfind/pull/24) влит в `main`, merge commit `f0c4b4de65e8daa92e2617a796f1edee89df40a3`.
- В main включены безопасное обновление ProjectRole без потери связей Application/TeamMember, исправление demo seed, trim/валидация direction, решения Issues #14/#15/#17, миграция 0005, спецификация карточки и регрессионные тесты.
- Issues #14, #15, #16 и #17 автоматически закрыты при merge PR #24. Issue #18 намеренно оставлена открытой и невыполненной; Issue #23 остаётся открытой до решения whitelist направлений.
- Последний ранее подтверждённый CI [#95](https://github.com/misha3789/Startfind/actions/runs/46932442692) имел head SHA `09fe679ae45b510a6ed52abfd0bb46dc46684b94` и был завершён до merge PR #24. Несмотря на success, он не проверял merge commit PR #24 и не запускал migration 0005.
- CI workflow дополнен проверкой, что единственная Alembic head revision равна `0005`, и проверкой текущей ревизии после полного upgrade / downgrade / upgrade. Свежий запуск на новом main commit нужен для подтверждения.
- Независимое post-merge review PR #24 не найдено. Реальный smoke стенда не выполнен: требуются HTTPS `STAND_URL` и, для входа, `SMOKE_INIT_DATA`.


- В CI PR #24 run [#101](https://github.com/misha3789/Startfind/actions/runs/46941608947) job `tests` завершился ошибкой Ruff: две строки SQL CHECK превысили 120 символов и тестовая lambda не связывала переменную цикла. Исправления внесены непосредственно в `main` после merge PR #24; свежий run на исправленном commit требуется для окончательной проверки.
