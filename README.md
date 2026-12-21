# Startfind
Telegram Mini App и бот для подбора специалистов в команды стартапов.

## Команда
- Аверченков П. И. — менеджер
- Лебедев А. О. — архитектор
- Безруков М. А. — тестировщик

## Стек
Python 3.12, FastAPI, SQLAlchemy, Alembic, PostgreSQL; React, Vite, Telegram WebApp SDK; pytest; Timeweb.

## Среда разработки
Поддерживается Python 3.12.x (`>=3.12,<3.13`). Команда проверила проект на
Python 3.12.3 и 3.12.16. Версии backend-зависимостей зафиксированы в
`backend/requirements.txt`.

## Быстрый старт и Telegram Mini App

1. Скопируйте `.env.example` в `.env` и заполните `BOT_TOKEN` настоящим токеном из BotFather. Compose больше не запускает backend с тестовой заглушкой.
2. Запустите PostgreSQL и backend: `docker compose up --build -d`.
3. Загрузите справочник: `docker compose exec backend python -m scripts.seed_skills`.
4. Проверьте backend: `curl http://localhost:8000/health`.
5. Запустите frontend: `cd frontend && npm ci && npm run dev` (Vite: `http://localhost:5173`).
6. Для Telegram создайте HTTPS-туннель на порт `5173`, укажите его адрес в BotFather как URL Mini App и откройте приложение из бота. Vite проксирует API на локальный backend, поэтому отдельный публичный адрес backend не нужен.

`BOT_TOKEN` не отправляйте в чаты и не добавляйте в Git. Порты PostgreSQL и backend в Compose привязаны к `127.0.0.1`; для внешнего стенда настройте отдельный HTTPS reverse proxy и секреты сервера.

Тесты backend: `cd backend && pip install -r requirements.txt && pytest`.

## Production-развёртывание

Инструкция по публикации на VPS с Docker Compose, Caddy/HTTPS, PostgreSQL, резервным копированием и подключением Telegram Mini App находится в [docs/production-deploy.md](docs/production-deploy.md).

Production-конфигурация: `docker-compose.prod.yml`, `Caddyfile`, `frontend/Dockerfile`, `frontend/nginx.conf`. Пример переменных окружения: `.env.production.example`.

## Структура
backend/ — серверная часть и тесты; frontend/ — Mini App; docs/ — документация и отчёты.

Канонический контракт данных MVP и принятые архитектурные решения описаны в
[`docs/architecture/ADR-001-data-contract.md`](docs/architecture/ADR-001-data-contract.md).

## Тесты
```
cd backend
pip install -r requirements.txt
pytest
```

## Документация
- [`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md) — ветки, коммиты, pull request, Definition of Done;
- [`docs/quality-engineering-4kt.md`](docs/quality-engineering-4kt.md) — CI/CD, замеры TTM, ИИ-ассистент и продуктовая аналитика;
- [`docs/TEAM.md`](docs/TEAM.md) — команда и области ответственности;
- [`docs/TASKS.md`](docs/TASKS.md) — задачи по ролям и дням плана;
- [`docs/ai-usage.md`](docs/ai-usage.md) — использование ИИ.
