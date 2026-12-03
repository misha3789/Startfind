# Реестр дефектов

Серьёзность: low — косметика/формат, med — ломает сценарий с обходом, high — блокирует сценарий.

| ID | Что | Где | Серьёзность | Владелец | Статус |
|---|---|---|---|---|---|
| [Д-01](https://github.com/misha3789/Startfind/issues/9) | `test_auth_roles.py` ожидал `first_name` вместо `name` | тесты | low | тестировщик | исправлен; Issue закрыт |
| [Д-02](https://github.com/misha3789/Startfind/issues/10) | В тестах отсутствовал `app.access` (CI красный на PR #4) | `app/access.py` | high | тестировщик | исправлен (8e9eb4d); Issue закрыт |
| [Д-03](https://github.com/misha3789/Startfind/issues/11) | `clean_install_check.sh` и `stand_checklist.sh` с CRLF не запускались | `backend/scripts` | low | тестировщик | исправлен; Issue закрыт |
| [Д-04](https://github.com/misha3789/Startfind/issues/12) | Пароль PostgreSQL скрыт в `str(engine.url)`, тесты не подключались | `conftest.py` | med | тестировщик | исправлен; Issue закрыт |
| [Д-05](https://github.com/misha3789/Startfind/issues/13) | Неизвестный маршрут отвечал `{"detail":"Not Found"}`, а не единым форматом ошибок | `app/api/not_found.py` | low | архитектор | исправлен; регрессионный тест `test_not_found.py`; Issue закрыт |
| [Д-06](https://github.com/misha3789/Startfind/issues/16) | Профиль принимал направление из пробелов | `app/api/profile.py` | med | архитектор | исправлен в PR #24; Issue закрыт |
| Д-07 | Форма создания проекта при возврате на шаг 1 и повторном «Далее» создаёт второй черновик | `frontend/src/screens/ProjectForm.jsx` | med | менеджер | открыт (Issue: вписать номер) |
| Д-08 | Публикация проекта падает с ошибкой валидации, если у роли не заполнены задачи (форма отправляет `""`, API требует минимум 1 символ или `null`) | `frontend/src/screens/ProjectForm.jsx` | med | менеджер | открыт (Issue: вписать номер) |
| Д-09 | Нет операций смены статуса набора («приостановлен», «команда собрана»): есть только публикация и подтверждение | `app/api/projects.py`, frontend | low | архитектор / менеджер | открыт (Issue: вписать номер) |
