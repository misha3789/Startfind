"""Smoke-проверка опубликованного стенда.

Запуск: STAND_URL=https://... pytest tests/smoke -q
Для проверки входа задайте SMOKE_INIT_DATA — актуальные данные запуска Mini App.
Без STAND_URL все проверки пропускаются, чтобы не ломать обычный прогон pytest.
"""
import os
import time

import pytest

httpx = pytest.importorskip("httpx")
STAND = os.environ.get("STAND_URL", "").rstrip("/")
pytestmark = [pytest.mark.smoke, pytest.mark.skipif(not STAND, reason="STAND_URL не задан")]


@pytest.fixture(scope="module")
def http():
    with httpx.Client(base_url=STAND, timeout=10, follow_redirects=False) as client:
        yield client


def test_stand_uses_https():
    assert STAND.startswith("https://"), "Mini App в Telegram открывается только по HTTPS"


def test_health_ok_and_fast(http):
    started = time.perf_counter()
    response = http.get("/health")
    assert response.status_code == 200 and response.json() == {"status": "ok"}
    assert time.perf_counter() - started < 2


def test_skills_catalog_is_seeded_and_searchable(http):
    directions_response = http.get("/directions")
    assert directions_response.status_code == 200
    directions = directions_response.json()
    assert set(directions) == {"Разработка", "Дизайн", "Маркетинг", "Аналитика"}, (
        "Справочник направлений пуст или не соответствует MVP. "
        "Проверьте однократное выполнение scripts.seed_skills."
    )

    skills_response = http.get("/skills", params={"query": "Python"})
    assert skills_response.status_code == 200
    skills = skills_response.json()
    assert any(item["name"] == "Python" and item["direction"] == "Разработка" for item in skills), (
        "Навык Python отсутствует в production-справочнике."
    )


def test_protected_endpoint_without_token_gives_401_in_unified_format(http):
    response = http.get("/me")
    assert response.status_code == 401
    assert response.json()["code"] == "AUTH_INVALID_INIT_DATA"
    assert "Traceback" not in response.text


def test_forged_init_data_rejected(http):
    response = http.get("/me", headers={"Authorization": "tma auth_date=1&hash=00"})
    assert response.status_code == 401


def test_http_redirects_or_closed():
    if STAND.startswith("https://"):
        plain = "http://" + STAND[len("https://"):]
        try:
            response = httpx.get(plain + "/health", timeout=5, follow_redirects=False)
        except httpx.HTTPError:
            return  # Порт 80 закрыт — допустимо.
        assert response.status_code in (301, 302, 307, 308), "по HTTP сервис не должен отвечать данными"


@pytest.mark.skipif(not os.environ.get("SMOKE_INIT_DATA"), reason="SMOKE_INIT_DATA не задан")
def test_login_works_and_is_idempotent(http):
    headers = {"Authorization": "tma " + os.environ["SMOKE_INIT_DATA"]}
    first = http.post("/auth/telegram", headers=headers)
    second = http.post("/auth/telegram", headers=headers)
    assert first.status_code == 200 and second.status_code == 200
    assert first.json()["id"] == second.json()["id"]
