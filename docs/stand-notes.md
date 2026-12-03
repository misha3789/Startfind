# Запуск и проверка Telegram Mini App

## Локальный запуск

1. Скопируйте `.env.example` в `.env`.
2. В `.env` обязательно укажите настоящий `BOT_TOKEN`, полученный в BotFather. Пустое значение теперь приводит к ошибке Compose вместо запуска с известной тестовой заглушкой.
3. Поднимите базу и API:

   ```bash
   docker compose up --build -d
   docker compose exec backend python -m scripts.seed_skills
   curl http://localhost:8000/health
   ```

4. Запустите фронтенд:

   ```bash
   cd frontend
   npm ci
   npm run dev
   ```

5. Для открытия из Telegram поднимите HTTPS-туннель к `http://localhost:5173` (например, Cloudflare Tunnel или ngrok). Укажите полученный HTTPS URL в BotFather в настройке Mini App / menu button и откройте бота.

Vite отдаёт frontend и проксирует `/auth`, `/me`, `/skills`, `/directions`, `/projects` и `/health` на `http://localhost:8000`. Поэтому Telegram WebView обращается к API через тот же HTTPS origin; backend не нужно публиковать в Интернет.

В `frontend/vite.config.js` уже разрешены стандартные домены `.trycloudflare.com`, `.ngrok-free.app` и `.ngrok.io`. Для другого провайдера добавьте только конкретный домен туннеля в `server.allowedHosts`. Не включайте `allowedHosts: true` без необходимости.

## Безопасность

- `BOT_TOKEN` хранится только в `.env` на компьютере/сервере; файл не коммитится. Без токена Compose не запустит backend.
- В `docker-compose.yml` порты PostgreSQL `5432` и backend `8000` привязаны к `127.0.0.1`.
- Пароль PostgreSQL по умолчанию в Compose (`startfind`) предназначен только для локальной разработки. Для настоящего удалённого стенда замените его сильным секретом, синхронно обновите строку подключения и не открывайте порт `5432` наружу.
- Для внешнего стенда используйте HTTPS reverse proxy; токены, пароли и `window.Telegram.WebApp.initData` не помещайте в Git, Issues или общедоступные сообщения.
- Перед обновлением удалённой базы делайте резервную копию `pg_dump`; миграцию 0005 сначала проверяйте на копии данных.
