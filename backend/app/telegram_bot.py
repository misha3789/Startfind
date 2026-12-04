"""Обработчики команд Telegram-бота Startfind через webhook."""
from __future__ import annotations

import hashlib
import hmac
import logging
from typing import Any

import httpx
from fastapi import APIRouter, Header, HTTPException, Request

from .config import Settings

logger = logging.getLogger(__name__)
router = APIRouter(tags=["telegram-bot"])

APP_URL = "https://startfind.mishakakavasaka.workers.dev"
TELEGRAM_API = "https://api.telegram.org"


def webhook_secret(bot_token: str) -> str:
    """Стабильный секрет webhook, который не нужно хранить отдельно."""
    return hmac.new(
        bot_token.encode("utf-8"),
        b"startfind:telegram:webhook",
        hashlib.sha256,
    ).hexdigest()


async def register_telegram_webhook(settings: Settings) -> None:
    """Регистрирует webhook при запуске, если задан публичный URL."""
    if not settings.telegram_webhook_url:
        return

    url = f"{TELEGRAM_API}/bot{settings.bot_token}/setWebhook"
    payload = {
        "url": settings.telegram_webhook_url,
        "secret_token": webhook_secret(settings.bot_token),
        "allowed_updates": ["message"],
        "drop_pending_updates": False,
    }
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.post(url, json=payload)
        response.raise_for_status()
        result = response.json()
    if not result.get("ok"):
        raise RuntimeError("Telegram не подтвердил регистрацию webhook")


async def send_telegram_message(
    bot_token: str,
    chat_id: int,
    text: str,
    reply_markup: dict[str, Any] | None = None,
) -> None:
    """Отправляет сообщение через официальный Telegram Bot API."""
    url = f"{TELEGRAM_API}/bot{bot_token}/sendMessage"
    payload: dict[str, Any] = {"chat_id": chat_id, "text": text}
    if reply_markup is not None:
        payload["reply_markup"] = reply_markup

    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.post(url, json=payload)
        response.raise_for_status()
        result = response.json()
    if not result.get("ok"):
        logger.warning("Telegram не принял сообщение бота")


def app_button() -> dict[str, Any]:
    return {
        "inline_keyboard": [
            [{"text": "🚀 Открыть Startfind", "web_app": {"url": APP_URL}}],
        ],
    }


async def process_telegram_update(update: dict[str, Any], bot_token: str) -> None:
    """Обрабатывает текстовые команды; обычные сообщения пока не пересылаются."""
    message = update.get("message")
    if not isinstance(message, dict):
        return

    chat = message.get("chat")
    chat_id = chat.get("id") if isinstance(chat, dict) else None
    text = message.get("text")
    if not isinstance(chat_id, int) or not isinstance(text, str):
        return

    parts = text.strip().split(maxsplit=1)
    if not parts or not parts[0].startswith("/"):
        return
    command = parts[0].split("@", maxsplit=1)[0].lower()

    if command == "/start":
        reply = (
            "👋 Привет! Добро пожаловать в Startfind!\n\n"
            "Здесь ты можешь:\n"
            "🔎 находить интересные проекты;\n"
            "🤝 искать единомышленников и команду;\n"
            "💡 делиться собственными идеями;\n"
            "🌱 развивать проекты вместе с другими.\n\n"
            "Неважно, есть ли у тебя готовая идея или ты только ищешь вдохновение — "
            "Startfind поможет сделать первый шаг!\n\n"
            "Нажми кнопку ниже, чтобы начать 👇"
        )
        await send_telegram_message(bot_token, chat_id, reply, app_button())
        return

    if command == "/app":
        await send_telegram_message(
            bot_token,
            chat_id,
            "🚀 Открывай Startfind и находи проекты, людей и возможности для сотрудничества!",
            app_button(),
        )
        return

    if command == "/help":
        reply = (
            "❓ Помощь по Startfind\n\n"
            "/start — запустить бота и увидеть приветствие\n"
            "/app — открыть приложение\n"
            "/help — показать список команд\n"
            "/about — узнать о Startfind\n"
            "/support — получить информацию о поддержке\n\n"
            "Выбери команду в меню или нажми кнопку «Открыть Startfind»."
        )
        await send_telegram_message(bot_token, chat_id, reply)
        return

    if command == "/about":
        reply = (
            "🚀 О Startfind\n\n"
            "Startfind помогает людям находить интересные проекты, "
            "знакомиться с единомышленниками, искать участников в команду "
            "и вместе воплощать идеи в жизнь.\n\n"
            "Находи людей. Создавай проекты. Развивай идеи!"
        )
        await send_telegram_message(bot_token, chat_id, reply)
        return

    if command == "/support":
        reply = (
            "💬 Поддержка Startfind\n\n"
            "Опиши проблему или предложение одним сообщением. "
            "Пока автоматическая пересылка обращений оператору не подключена, "
            "поэтому не отправляй сюда пароли, коды входа или другие секретные данные.\n\n"
            "Список возможностей и подсказки доступны по команде /help."
        )
        await send_telegram_message(bot_token, chat_id, reply)
        return

    await send_telegram_message(
        bot_token,
        chat_id,
        "Я пока не знаю такую команду. Посмотри доступные команды: /help",
    )


@router.post("/telegram/webhook")
async def telegram_webhook(
    request: Request,
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
) -> dict[str, bool]:
    settings: Settings = request.app.state.settings
    expected = webhook_secret(settings.bot_token)
    supplied = x_telegram_bot_api_secret_token or ""
    if not hmac.compare_digest(supplied, expected):
        raise HTTPException(status_code=403, detail="Недействительный секрет webhook")

    update = await request.json()
    if isinstance(update, dict):
        await process_telegram_update(update, settings.bot_token)
    return {"ok": True}
