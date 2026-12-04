import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app import telegram_bot


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("/start", "Добро пожаловать в Startfind"),
        ("/app", "Открывай Startfind"),
        ("/help", "Помощь по Startfind"),
        ("/about", "О Startfind"),
        ("/support", "Поддержка Startfind"),
    ],
)
def test_bot_commands_send_russian_replies(monkeypatch, command, expected):
    sent = []

    async def fake_send(token, chat_id, text, reply_markup=None):
        sent.append((token, chat_id, text, reply_markup))

    monkeypatch.setattr(telegram_bot, "send_telegram_message", fake_send)
    settings = Settings(bot_token="test-token", database_url="sqlite://")
    app = create_app(settings)

    with TestClient(app) as client:
        response = client.post(
            "/telegram/webhook",
            headers={"X-Telegram-Bot-Api-Secret-Token": telegram_bot.webhook_secret("test-token")},
            json={"message": {"chat": {"id": 123}, "text": command}},
        )

    assert response.status_code == 200
    assert len(sent) == 1
    assert sent[0][0:2] == ("test-token", 123)
    assert expected in sent[0][2]
    if command in {"/start", "/app"}:
        assert sent[0][3]["inline_keyboard"][0][0]["web_app"]["url"] == telegram_bot.APP_URL


def test_webhook_rejects_wrong_secret():
    settings = Settings(bot_token="test-token", database_url="sqlite://")
    app = create_app(settings)

    with TestClient(app) as client:
        response = client.post(
            "/telegram/webhook",
            headers={"X-Telegram-Bot-Api-Secret-Token": "wrong-secret"},
            json={"message": {"chat": {"id": 123}, "text": "/start"}},
        )

    assert response.status_code == 403
