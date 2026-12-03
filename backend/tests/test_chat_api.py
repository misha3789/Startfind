"""Private project chat access, history, and validation tests."""
from app.models import Skill


def _chat_project(client, login, session):
    skill = Skill(name="Project Chat Skill", direction="Разработка")
    session.add(skill)
    session.commit()

    owner = login(tg_id=84001, name="Основатель")
    assert client.post("/me/roles", headers=owner, json={"role": "founder"}).status_code == 200
    created = client.post(
        "/projects",
        headers=owner,
        json={
            "title": "Проект с командным чатом",
            "description": "Совместно создаём продукт и обсуждаем задачи команды.",
            "topic": "EdTech",
            "stage": "MVP",
            "roles": [{
                "title": "Frontend-разработчик",
                "tasks": "Интерфейс и коммуникация с командой",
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


def _chat_specialist(client, login, skill):
    specialist = login(tg_id=84002, name="Участник команды")
    assert client.post(
        "/me/roles", headers=specialist, json={"role": "specialist"}
    ).status_code == 200
    profile = client.put(
        "/me/profile",
        headers=specialist,
        json={
            "direction": "Разработка",
            "skills": [{"skill_id": skill.id, "level": "advanced"}],
            "hours_per_week": 12,
            "portfolio": "https://example.com/team-member",
        },
    )
    assert profile.status_code == 200, profile.text
    return specialist


def test_only_founder_and_active_team_member_can_chat(client, login, session):
    owner, project_id, role_id, skill = _chat_project(client, login, session)
    specialist = _chat_specialist(client, login, skill)
    outsider = login(tg_id=84003, name="Посторонний")

    # An applicant is not a team member until the founder accepts the application.
    denied_before_accept = client.get(
        f"/projects/{project_id}/messages",
        headers=specialist,
    )
    assert denied_before_accept.status_code == 404

    application = client.post(
        f"/roles/{role_id}/applications",
        headers=specialist,
        json={"motivation": "Хочу работать с командой.", "confirmed_hours": 10},
    )
    assert application.status_code == 201

    accepted = client.patch(
        f"/applications/{application.json()['id']}",
        headers=owner,
        json={"status": "accepted"},
    )
    assert accepted.status_code == 200

    owner_message = client.post(
        f"/projects/{project_id}/messages",
        headers=owner,
        json={"body": "Добро пожаловать! Давайте обсудим первый спринт."},
    )
    assert owner_message.status_code == 201, owner_message.text
    assert owner_message.json()["sender_name"] == "Основатель"
    assert owner_message.json()["is_mine"] is True
    assert "telegram_id" not in owner_message.json()

    specialist_message = client.post(
        f"/projects/{project_id}/messages",
        headers=specialist,
        json={"body": "Спасибо! Посмотрю задачи и подготовлю вопросы."},
    )
    assert specialist_message.status_code == 201
    assert specialist_message.json()["is_mine"] is True

    history_for_founder = client.get(
        f"/projects/{project_id}/messages",
        headers=owner,
    )
    assert history_for_founder.status_code == 200
    assert [item["body"] for item in history_for_founder.json()] == [
        "Добро пожаловать! Давайте обсудим первый спринт.",
        "Спасибо! Посмотрю задачи и подготовлю вопросы.",
    ]
    assert history_for_founder.json()[0]["is_mine"] is True
    assert history_for_founder.json()[1]["is_mine"] is False

    history_for_specialist = client.get(
        f"/projects/{project_id}/messages",
        headers=specialist,
    )
    assert history_for_specialist.status_code == 200
    assert history_for_specialist.json()[0]["is_mine"] is False
    assert history_for_specialist.json()[1]["is_mine"] is True

    denied_outsider = client.get(f"/projects/{project_id}/messages", headers=outsider)
    assert denied_outsider.status_code == 404
    denied_send = client.post(
        f"/projects/{project_id}/messages",
        headers=outsider,
        json={"body": "Проверка доступа"},
    )
    assert denied_send.status_code == 404


def test_chat_validation_and_older_message_pagination(client, login, session):
    owner, project_id, role_id, skill = _chat_project(client, login, session)
    specialist = _chat_specialist(client, login, skill)
    application = client.post(
        f"/roles/{role_id}/applications",
        headers=specialist,
        json={"motivation": "Готов помочь проекту.", "confirmed_hours": 8},
    )
    assert application.status_code == 201
    assert client.patch(
        f"/applications/{application.json()['id']}",
        headers=owner,
        json={"status": "accepted"},
    ).status_code == 200

    empty = client.post(
        f"/projects/{project_id}/messages",
        headers=owner,
        json={"body": "   "},
    )
    assert empty.status_code == 422
    too_long = client.post(
        f"/projects/{project_id}/messages",
        headers=owner,
        json={"body": "x" * 2001},
    )
    assert too_long.status_code == 422

    first = client.post(
        f"/projects/{project_id}/messages",
        headers=owner,
        json={"body": "Первое сообщение."},
    )
    second = client.post(
        f"/projects/{project_id}/messages",
        headers=owner,
        json={"body": "Второе сообщение."},
    )
    third = client.post(
        f"/projects/{project_id}/messages",
        headers=owner,
        json={"body": "Третье сообщение."},
    )
    assert all(item.status_code == 201 for item in (first, second, third))

    latest = client.get(
        f"/projects/{project_id}/messages?limit=2",
        headers=owner,
    )
    assert [item["body"] for item in latest.json()] == [
        "Второе сообщение.",
        "Третье сообщение.",
    ]
    older = client.get(
        f"/projects/{project_id}/messages?limit=2&before_id={second.json()['id']}",
        headers=owner,
    )
    assert [item["body"] for item in older.json()] == ["Первое сообщение."]
