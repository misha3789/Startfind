"""In-app notification lifecycle and access-control tests."""
from app.models import Skill


def _setup_project(client, login, session):
    skill = Skill(name="Notifications Backend Skill", direction="Разработка")
    session.add(skill)
    session.commit()

    owner = login(tg_id=85001, name="Основатель")
    assert client.post("/me/roles", headers=owner, json={"role": "founder"}).status_code == 200
    created = client.post(
        "/projects",
        headers=owner,
        json={
            "title": "Проект с уведомлениями",
            "description": "Собираем команду и обсуждаем продукт.",
            "topic": "EdTech",
            "stage": "MVP",
            "roles": [{
                "title": "Backend-разработчик",
                "tasks": "API и база данных",
                "hours_per_week": 8,
                "places": 1,
                "skills": [{"skill_id": skill.id, "required_level": "confident"}],
            }],
        },
    )
    assert created.status_code == 201, created.text
    published = client.post(f"/projects/{created.json()['id']}/publish", headers=owner)
    assert published.status_code == 200, published.text
    return owner, published.json()["id"], published.json()["roles"][0]["id"], skill


def _setup_specialist(client, login, skill):
    specialist = login(tg_id=85002, name="Специалист")
    assert client.post("/me/roles", headers=specialist, json={"role": "specialist"}).status_code == 200
    profile = client.put(
        "/me/profile",
        headers=specialist,
        json={
            "direction": "Разработка",
            "skills": [{"skill_id": skill.id, "level": "advanced"}],
            "hours_per_week": 12,
            "portfolio": "https://example.com/notifications-profile",
        },
    )
    assert profile.status_code == 200, profile.text
    return specialist


def test_application_decision_and_chat_create_private_notifications(client, login, session):
    owner, project_id, role_id, skill = _setup_project(client, login, session)
    specialist = _setup_specialist(client, login, skill)
    outsider = login(tg_id=85003, name="Посторонний")

    empty = client.get("/me/notifications", headers=specialist)
    assert empty.status_code == 200
    assert empty.json() == {"items": [], "unread_count": 0, "has_more": False}

    submitted = client.post(
        f"/roles/{role_id}/applications",
        headers=specialist,
        json={"motivation": "Хочу помочь команде сделать хороший продукт.", "confirmed_hours": 10},
    )
    assert submitted.status_code == 201, submitted.text

    founder_page = client.get("/me/notifications", headers=owner)
    assert founder_page.status_code == 200, founder_page.text
    assert founder_page.json()["unread_count"] == 1
    received = founder_page.json()["items"][0]
    assert received["type"] == "application_received"
    assert received["project_id"] == project_id
    assert received["application_id"] == submitted.json()["id"]
    assert received["project_title"] == "Проект с уведомлениями"
    assert received["read_at"] is None

    hidden = client.patch(
        f"/me/notifications/{received['id']}/read",
        headers=outsider,
    )
    assert hidden.status_code == 404

    marked = client.patch(
        f"/me/notifications/{received['id']}/read",
        headers=owner,
    )
    assert marked.status_code == 200
    assert marked.json()["read_at"] is not None
    assert client.get("/me/notifications", headers=owner).json()["unread_count"] == 0

    accepted = client.patch(
        f"/applications/{submitted.json()['id']}",
        headers=owner,
        json={"status": "accepted"},
    )
    assert accepted.status_code == 200, accepted.text
    specialist_page = client.get("/me/notifications", headers=specialist)
    assert specialist_page.status_code == 200
    assert specialist_page.json()["unread_count"] == 1
    decision_notice = specialist_page.json()["items"][0]
    assert decision_notice["type"] == "application_accepted"
    assert decision_notice["application_id"] == submitted.json()["id"]

    sent = client.post(
        f"/projects/{project_id}/messages",
        headers=specialist,
        json={"body": "Всем привет! Посмотрел описание задач."},
    )
    assert sent.status_code == 201
    founder_after_chat = client.get("/me/notifications", headers=owner)
    assert founder_after_chat.status_code == 200
    assert founder_after_chat.json()["unread_count"] == 1
    message_notice = founder_after_chat.json()["items"][0]
    assert message_notice["type"] == "project_message"
    assert message_notice["project_id"] == project_id
    assert "Специалист написал" in message_notice["message"]

    read_all = client.post("/me/notifications/read-all", headers=owner)
    assert read_all.status_code == 200
    assert read_all.json()["updated"] == 1
    assert client.get("/me/notifications", headers=owner).json()["unread_count"] == 0


def test_notification_pagination_and_read_all_are_user_scoped(client, login, session):
    owner, project_id, role_id, skill = _setup_project(client, login, session)
    specialist = _setup_specialist(client, login, skill)

    for index in range(3):
        applicant_id = 85100 + index
        applicant = login(tg_id=applicant_id, name=f"Кандидат {index + 1}")
        assert client.post(
            "/me/roles",
            headers=applicant,
            json={"role": "specialist"},
        ).status_code == 200
        assert client.put(
            "/me/profile",
            headers=applicant,
            json={
                "direction": "Разработка",
                "skills": [{"skill_id": skill.id, "level": "confident"}],
                "hours_per_week": 8,
                "portfolio": None,
            },
        ).status_code == 200
        response = client.post(
            f"/roles/{role_id}/applications",
            headers=applicant,
            json={"motivation": f"Заявка номер {index + 1}.", "confirmed_hours": 8},
        )
        assert response.status_code in (201, 409)

    page = client.get("/me/notifications?limit=2", headers=owner)
    assert page.status_code == 200
    assert len(page.json()["items"]) == 2
    assert page.json()["has_more"] is True
    next_page = client.get(
        f"/me/notifications?limit=2&before_id={page.json()['items'][-1]['id']}",
        headers=owner,
    )
    assert next_page.status_code == 200
    assert len(next_page.json()["items"]) >= 1

    # Notifications belonging to the owner must not be visible to a different account.
    specialist_page = client.get("/me/notifications", headers=specialist)
    assert specialist_page.status_code == 200
    assert specialist_page.json()["items"] == []
