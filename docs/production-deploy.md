# Production-развёртывание Startfind на VPS

Эта конфигурация поднимает production-версию приложения через Docker Compose:

- Caddy принимает внешний HTTP/HTTPS-трафик и автоматически получает TLS-сертификат Let's Encrypt.
- Frontend собирается командой Vite и отдаётся Nginx как статические файлы.
- Caddy направляет API-запросы в FastAPI, остальные запросы — во frontend.
- PostgreSQL доступен только во внутренней Docker-сети; порт базы данных не публикуется наружу.
- Backend применяет миграции Alembic перед запуском и имеет health check.
- Данные PostgreSQL и сертификаты хранятся в Docker volumes.

## 1. Что потребуется

- VPS с Ubuntu 24.04 LTS (для небольшого тестового запуска желательно от 2 vCPU и 2–4 GB RAM).
- Домен или поддомен, например `app.example.com`.
- Доступ к DNS домена.
- Токен Telegram-бота из BotFather.
- SSH-доступ к серверу.

Для постоянной работы Mini App нужен публичный HTTPS-адрес. Локальный адрес, Vite dev server и временный Cloudflare/ngrok-туннель не подходят для production.

## 2. Подготовить сервер и DNS

1. Создайте VPS и подключитесь по SSH.
2. Создайте DNS A-запись `app` (или другой поддомен) на публичный IPv4 сервера. Если используете IPv6, добавьте корректную AAAA-запись.
3. Дождитесь обновления DNS.
4. Разрешите входящие подключения только к SSH, HTTP и HTTPS. Например, при включённом UFW:

```bash
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 443/udp
sudo ufw enable
```

Не открывайте наружу порты PostgreSQL 5432 и FastAPI 8000.

## 3. Установить Docker

Установите Docker Engine и Compose plugin по официальной инструкции Docker для Ubuntu:
https://docs.docker.com/engine/install/ubuntu/

Проверьте установку:

```bash
docker --version
docker compose version
```

Если пользователь добавлен в группу docker, повторно войдите в SSH-сессию. Помните, что доступ к Docker фактически даёт root-права.

## 4. Получить проект

```bash
git clone https://github.com/misha3789/Startfind.git
cd Startfind
```

Используйте ветку/коммит, который прошёл CI и был принят в main. Не запускайте production из незавершённой feature-ветки.

## 5. Настроить секреты

```bash
cp .env.production.example .env.production
nano .env.production
```

Заполните:

- `DOMAIN` — домен, который указывает DNS-записью на VPS.
- `BOT_TOKEN` — токен бота из BotFather.
- `POSTGRES_PASSWORD` — длинный случайный пароль. Сгенерируйте URL-safe пароль командой `openssl rand -hex 32`.
- `INIT_DATA_MAX_AGE` — допустимый возраст Telegram initData в секундах; обычно оставляют 86400, если это соответствует требованиям проекта.

Ограничьте доступ к файлу:

```bash
chmod 600 .env.production
```

Не отправляйте токен бота и пароль базы данных в чаты, не добавляйте `.env.production` в Git и не вставляйте секреты в скриншоты. Если токен случайно раскрыт, перевыпустите его через BotFather.

## 6. Запустить production

Убедитесь, что DNS уже указывает на VPS, а порты 80 и 443 доступны из интернета. Затем:

```bash
docker compose --env-file .env.production -f docker-compose.prod.yml up -d --build
```

Посмотреть состояние:

```bash
docker compose --env-file .env.production -f docker-compose.prod.yml ps
docker compose --env-file .env.production -f docker-compose.prod.yml logs -f backend
docker compose --env-file .env.production -f docker-compose.prod.yml logs -f caddy
```

Проверить HTTPS и API:

```bash
curl -I https://app.example.com
curl https://app.example.com/health
```

Замените домен на свой. В ответе health endpoint ожидается JSON со статусом `ok`. Первый запуск Caddy может занять некоторое время, пока он получает сертификат.

## 7. Подключить Telegram Mini App

1. Откройте @BotFather и выберите нужного бота.
2. Чтобы открыть приложение через кнопку меню чата, используйте команду `/setmenubutton` (или Bot Settings → Menu Button), укажите название кнопки и URL `https://app.example.com`.
3. Если нужна кнопка запуска приложения в профиле бота, настройте Main Mini App через BotFather.
4. Откройте Mini App из Telegram и проверьте вход, создание проекта, поиск специалистов, заявки и чат.

Не путайте `/setmenubutton` с настройками Telegram Login Widget: для запуска Mini App из меню используется именно Menu Button. Официальное описание вариантов запуска: https://core.telegram.org/bots/webapps

В production не задавайте `VITE_DEV_INIT_DATA`: авторизация должна использовать подписанный Telegram `initData`, который проверяет backend. Никогда не доверяйте Telegram user ID, переданному frontend отдельно.

## 8. Обновлять приложение

Перед обновлением сделайте резервную копию базы. Затем:

```bash
git pull --ff-only origin main
docker compose --env-file .env.production -f docker-compose.prod.yml up -d --build
docker compose --env-file .env.production -f docker-compose.prod.yml ps
```

Backend выполняет `alembic upgrade head` при старте. Перед миграциями с удалением или переименованием данных сначала проверьте совместимость и сделайте резервную копию.

## 9. Резервное копирование и восстановление

Создать backup:

```bash
chmod +x ops/backup-postgres.sh
./ops/backup-postgres.sh
```

Файл появится в `backups/`. Скопируйте его также за пределы VPS — например, в отдельное защищённое хранилище. Backup на том же сервере не защищает от потери самого сервера. Настройте расписание cron/systemd timer и регулярно проверяйте восстановление на отдельной тестовой базе.

Пример восстановления в остановленное/пустое окружение:

```bash
cat backups/startfind-YYYYMMDDTHHMMSSZ.dump | \
  docker compose --env-file .env.production -f docker-compose.prod.yml exec -T db \
  sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists'
```

Не выполняйте восстановление поверх рабочей базы без согласованного окна обслуживания и проверенной копии.

## 10. Эксплуатация и безопасность

- Следите за `docker compose ps` и логами backend/Caddy.
- Настройте мониторинг доступности HTTPS и /health.
- Обновляйте Ubuntu, Docker-образы и зависимости; обновления сначала проверяйте на тестовом окружении.
- Ограничьте SSH ключами и отключите вход по паролю после проверки доступа.
- Не публикуйте порты базы и backend напрямую.
- Храните backup отдельно и проверяйте процедуру восстановления.
- Для масштабирования нескольких backend workers понадобится общий механизм ограничений запросов и WebSocket fan-out; in-memory состояние одного процесса для этого не подходит.

## Ограничения текущей конфигурации

Этот deployment-файл отвечает за сборку и публикацию уже реализованного приложения. Он сам по себе не добавляет функции продукта: расширенные поля карточек стартапов, подбор по опыту/интересам, WebSocket-чат, расширенное портфолио, админ-модерацию и полноценный rate limiting нужно реализовать отдельными изменениями backend, frontend и миграций. Их нельзя считать готовыми только потому, что приложение запущено в production.
