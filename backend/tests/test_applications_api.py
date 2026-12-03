"""Application lifecycle, access-control and team-capacity integration tests."""
from sqlalchemy import func, select

from app.models import Application, Skill, TeamMember


def _setup_project(client, login, session, founder_id=82001):
    skill = Skill(name=f"Python {founder_id}", direction="Разработка")
    session.add(skill)
    session.commit()

    founder_headers = login(tg_id=founder_id, name="Основатель")
    assert client.post("/me/roles", json={"role": "founder"}, headers=founder_headers).status_code == 200
    body = {
        "title": "Команда для продукта",
        "description": "Создаём полезный цифровой продукт вместе.",
        "topic": "EdTech",
        "stage": "MVP",
        "roles": [{
            "title": "Backend-разработчик",
            "tasks": "API и база данных",
            "hours_per_week": 8,
            "places": 1,
            "skills": [{"skill_id": skill.id, "required_level": "confident"}],
        }],
    }
    created = client.post("/projects", json=body, headers=founder_headers)
    assert created.status_code == 201, created.text
    published = client.post(f"/projects/{created.json()['id']}/publish", headers=founder_headers)
    assert published.status_code == 200, published.text
    return founder_headers, published.json()["id"], published.json()["roles"][0]["id"], skill


def _setup_specialist(client, login, skill, tg_id=82002):
    headers = login(tg_id=tg_id, name="Специалист")
    assert client.post("/me/roles", json={"role": "specialist"}, headers=headers).status_code == 200
    profile = client.put(
        "/me/profile",
        headers=headers,
        json={
            "direction": "Разработка",
            "skills": [{"skill_id": skill.id, "level": "advanced"}],
            "hours_per_week": 12,
            "portfolio": "https://example.com/portfolio",
        },
    )
    assert profile.status_code == 200, profile.text
    return headers


def test_specialist_applies_and_founder_accepts_into_team(client, login, session):
    founder_headers, project_id, role_id, skill = _setup_project(client, login, session)
    specialist_headers = _setup_specialist(client, login, skill)

    submitted = client.post(
        f"/roles/{role_id}/applications",
        headers=specialist_headers,
        json={"motivation": "Хочу помочь создать продукт и развивать backend.", "confirmed_hours": 10},
    )
    assert submitted.status_code == 201, submitted.text
    assert submitted.json()["status"] == "sent"
    assert submitted.json()["candidate_name"] == "Специалист"
    assert submitted.json()["candidate_skills"][0]["name"] == skill.name

    received = client.get(f"/projects/{project_id}/applications", headers=founder_headers)
    assert received.status_code == 200
    assert len(received.json()) == 1
    application_id = received.json()[0]["id"]

    accepted = client.patch(
        f"/applications/{application_id}",
        headers=founder_headers,
        json={"status": "accepted"},
    )
    assert accepted.status_code == 200, accepted.text
    assert accepted.json()["status"] == "accepted"
    assert client.get("/me/applications", headers=specialist_headers).json()[0]["status"] == "accepted"
    assert session.scalar(select(func.count()).select_from(TeamMember)) == 1
    assert session.scalar(select(func.count()).select_from(Application).where(Application.status == "accepted")) == 1


def test_duplicate_is_blocked_and_rejected_application_can_be_resubmitted(client, login, session):
    founder_headers, project_id, role_id, skill = _setup_project(client, login, session, founder_id=82003)
    specialist_headers = _setup_specialist(client, login, skill, tg_id=82004)
    body = {"motivation": "Есть подходящий опыт и время на проект.", "confirmed_hours": 8}

    first = client.post(f"/roles/{role_id}/applications", headers=specialist_headers, json=body)
    assert first.status_code == 201
    duplicate = client.post(f"/roles/{role_id}/applications", headers=specialist_headers, json=body)
    assert duplicate.status_code == 409
    assert duplicate.json()["code"] == "RULE_DUPLICATE_APPLICATION"

    rejected = client.patch(
        f"/applications/{first.json()['id']}",
        headers=founder_headers,
        json={"status": "rejected", "rejection_reason": "Сейчас ищем другой опыт."},
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"

    again = client.post(f"/roles/{role_id}/applications", headers=specialist_headers, json=body)
    assert again.status_code == 201
    assert again.json()["status"] == "sent"
    assert len(client.get(f"/projects/{project_id}/applications", headers=founder_headers).json()) == 2


def test_only_project_owner_can_review_applications_and_capacity_is_enforced(client, login, session):
    founder_headers, project_id, role_id, skill = _setup_project(client, login, session, founder_id=82005)
    specialist_one = _setup_specialist(client, login, skill, tg_id=82006)
    first = client.post(
        f"/roles/{role_id}/applications",
        headers=specialist_one,
        json={"motivation": "Готов участвовать в проекте.", "confirmed_hours": 8},
    )
    assert first.status_code == 201
    specialist_two = _setup_specialist(client, login, skill, tg_id=82008)
    second = client.post(
        f"/roles/{role_id}/applications",
        headers=specialist_two,
        json={"motivation": "Есть время и опыт для команды.", "confirmed_hours": 8},
    )
    assert second.status_code == 201

    another_founder = login(tg_id=82007, name="Другой основатель")
    assert client.post("/me/roles", json={"role": "founder"}, headers=another_founder).status_code == 200
    forbidden = client.get(f"/projects/{project_id}/applications", headers=another_founder)
    assert forbidden.status_code == 403

    accepted = client.patch(
        f"/applications/{first.json()['id']}",
        headers=founder_headers,
        json={"status": "accepted"},
    )
    assert accepted.status_code == 200
    assert accepted.json()["role_status"] == "closed"

    cannot_revoke = client.patch(
        f"/applications/{first.json()['id']}",
        headers=founder_headers,
        json={"status": "rejected"},
    )
    assert cannot_revoke.status_code == 409
    assert cannot_revoke.json()["code"] == "RULE_INVALID_STATUS_TRANSITION"
    assert session.scalar(select(func.count()).select_from(TeamMember)) == 1

    full_role = client.patch(
        f"/applications/{second.json()['id']}",
        headers=founder_headers,
        json={"status": "accepted"},
    )
    assert full_role.status_code == 409
    assert full_role.json()["code"] == "RULE_ROLE_CLOSED"

    assert client.post(
        f"/roles/{role_id}/applications",
        headers=specialist_one,
        json={"motivation": "Повторная заявка.", "confirmed_hours": 8},
    ).status_code == 409
