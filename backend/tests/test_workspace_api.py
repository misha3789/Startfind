"""Role dashboards, specialist discovery and project-team controls."""
from app.models import Skill


def _create_published(client, login, session, tg_id=83001, places=2):
    skill = Skill(name=f"React {tg_id}", direction="Разработка")
    session.add(skill)
    session.commit()
    owner = login(tg_id=tg_id, name="Основатель Startfind")
    assert client.post("/me/roles", headers=owner, json={"role": "founder"}).status_code == 200
    created = client.post(
        "/projects",
        headers=owner,
        json={
            "title": f"Продуктовая команда {tg_id}",
            "description": "Создаём цифровой продукт и собираем небольшую команду.",
            "topic": "EdTech",
            "stage": "MVP",
            "roles": [{
                "title": "Frontend-разработчик",
                "tasks": "Интерфейс и интеграция с API",
                "hours_per_week": 8,
                "places": places,
                "skills": [{"skill_id": skill.id, "required_level": "confident"}],
            }],
        },
    )
    assert created.status_code == 201, created.text
    published = client.post(f"/projects/{created.json()['id']}/publish", headers=owner)
    assert published.status_code == 200, published.text
    return owner, published.json(), skill


def _make_specialist(client, login, skill, tg_id=83002, name="Алексей Разработчик"):
    headers = login(tg_id=tg_id, name=name)
    assert client.post("/me/roles", headers=headers, json={"role": "specialist"}).status_code == 200
    response = client.put(
        "/me/profile",
        headers=headers,
        json={
            "direction": "Разработка",
            "skills": [{"skill_id": skill.id, "level": "advanced"}],
            "hours_per_week": 16,
            "portfolio": "https://example.com/alex",
        },
    )
    assert response.status_code == 200, response.text
    return headers


def test_founder_can_discover_specialists_without_private_telegram_fields(client, login, session):
    _, _, skill = _create_published(client, login, session, tg_id=83011)
    specialist = _make_specialist(client, login, skill, tg_id=83012, name="Анна Frontend")

    forbidden = client.get("/catalog/specialists", headers=specialist)
    assert forbidden.status_code == 403

    founder = login(tg_id=83013, name="Поиск команды")
    assert client.post("/me/roles", headers=founder, json={"role": "founder"}).status_code == 200
    found = client.get("/catalog/specialists?query=React", headers=founder)
    assert found.status_code == 200
    assert len(found.json()) == 1
    item = found.json()[0]
    assert item["name"] == "Анна Frontend"
    assert item["direction"] == "Разработка"
    assert item["skills"][0]["name"] == skill.name
    assert "telegram_id" not in item
    assert "user_id" not in item

    detail = client.get(f"/catalog/specialists/{item['profile_id']}", headers=founder)
    assert detail.status_code == 200
    assert detail.json()["profile_id"] == item["profile_id"]
    assert client.get("/catalog/specialists/999999", headers=founder).status_code == 404


def test_founder_dashboard_shows_real_project_and_application_counters(client, login, session):
    owner, project, skill = _create_published(client, login, session, tg_id=83021)
    specialist = _make_specialist(client, login, skill, tg_id=83022)
    role_id = project["roles"][0]["id"]
    applied = client.post(
        f"/roles/{role_id}/applications",
        headers=specialist,
        json={"motivation": "Хочу помочь команде развивать интерфейс.", "confirmed_hours": 12},
    )
    assert applied.status_code == 201, applied.text

    dashboard = client.get("/me/dashboard?role=founder", headers=owner)
    assert dashboard.status_code == 200, dashboard.text
    data = dashboard.json()
    assert data["stats"]["projects_total"] == 1
    assert data["stats"]["projects_active"] == 1
    assert data["stats"]["pending_applications"] == 1
    assert data["stats"]["open_roles"] == 1
    assert data["recent_projects"][0]["id"] == project["id"]
    assert data["recent_applications"][0]["candidate_name"] == "Алексей Разработчик"
    inbox = client.get("/me/applications/inbox", headers=owner)
    assert inbox.status_code == 200
    assert len(inbox.json()) == 1
    assert inbox.json()[0]["project_title"] == project["title"]

    specialist_dashboard = client.get("/me/dashboard?role=specialist", headers=specialist)
    assert specialist_dashboard.status_code == 200
    assert specialist_dashboard.json()["stats"]["profile_complete"] is True
    assert specialist_dashboard.json()["stats"]["applications_pending"] == 1
    assert specialist_dashboard.json()["recommended_projects"][0]["id"] == project["id"]


def test_team_roster_and_role_recruitment_controls(client, login, session, app):
    owner, project, skill = _create_published(client, login, session, tg_id=83031, places=2)
    specialist = _make_specialist(client, login, skill, tg_id=83032)
    role_id = project["roles"][0]["id"]
    application = client.post(
        f"/roles/{role_id}/applications",
        headers=specialist,
        json={"motivation": "Хочу работать с вашей командой.", "confirmed_hours": 8},
    )
    assert application.status_code == 201

    accepted = client.patch(
        f"/applications/{application.json()['id']}",
        headers=owner,
        json={"status": "accepted"},
    )
    assert accepted.status_code == 200

    owner_roster = client.get(f"/projects/{project['id']}/team", headers=owner)
    assert owner_roster.status_code == 200
    assert len(owner_roster.json()) == 1
    assert owner_roster.json()[0]["member_name"] == "Алексей Разработчик"
    assert owner_roster.json()[0]["role_title"] == "Frontend-разработчик"

    specialist_teams = client.get("/me/team", headers=specialist)
    assert specialist_teams.status_code == 200
    assert specialist_teams.json()[0]["project_id"] == project["id"]

    # The founder can pause a role and reopen it while capacity is still available.
    role_status = client.patch(
        f"/projects/{project['id']}/roles/{role_id}/status",
        headers=owner,
        json={"status": "closed"},
    )
    assert role_status.status_code == 200
    assert role_status.json()["status"] == "closed"
    role_status = client.patch(
        f"/projects/{project['id']}/roles/{role_id}/status",
        headers=owner,
        json={"status": "open"},
    )
    assert role_status.status_code == 200
    assert role_status.json()["status"] == "open"

    closed_project = client.patch(
        f"/projects/{project['id']}/recruitment",
        headers=owner,
        json={"status": "closed"},
    )
    assert closed_project.status_code == 200
    assert closed_project.json()["status"] == "closed"

    reopened_project = client.patch(
        f"/projects/{project['id']}/recruitment",
        headers=owner,
        json={"status": "open"},
    )
    assert reopened_project.status_code == 200
    assert reopened_project.json()["status"] == "open"

    # The specialist still sees their accepted team assignment after the project is reopened.
    assert len(client.get("/me/team", headers=specialist).json()) == 1


def test_specialist_can_leave_team_and_reopen_filled_role(client, login, session):
    owner, project, skill = _create_published(client, login, session, tg_id=83041, places=1)
    specialist = _make_specialist(client, login, skill, tg_id=83042)
    role_id = project["roles"][0]["id"]
    submitted = client.post(
        f"/roles/{role_id}/applications",
        headers=specialist,
        json={"motivation": "Готов участвовать в проекте.", "confirmed_hours": 8},
    )
    assert submitted.status_code == 201
    accepted = client.patch(
        f"/applications/{submitted.json()['id']}",
        headers=owner,
        json={"status": "accepted"},
    )
    assert accepted.status_code == 200
    assert accepted.json()["role_status"] == "closed"

    membership = client.get("/me/team", headers=specialist).json()[0]
    left = client.delete(f"/me/team/{membership['id']}", headers=specialist)
    assert left.status_code == 200
    assert left.json()["status"] == "left"
    assert left.json()["role_status"] == "open"
    assert client.get("/me/team", headers=specialist).json() == []
    project_after = client.get(f"/projects/{project['id']}", headers=owner).json()
    assert project_after["roles"][0]["status"] == "open"


def test_founder_can_remove_a_team_member(client, login, session):
    owner, project, skill = _create_published(client, login, session, tg_id=83051, places=1)
    specialist = _make_specialist(client, login, skill, tg_id=83052)
    role_id = project["roles"][0]["id"]
    submitted = client.post(
        f"/roles/{role_id}/applications",
        headers=specialist,
        json={"motivation": "Хочу помочь команде.", "confirmed_hours": 8},
    )
    assert submitted.status_code == 201
    accepted = client.patch(
        f"/applications/{submitted.json()['id']}",
        headers=owner,
        json={"status": "accepted"},
    )
    assert accepted.status_code == 200

    membership = client.get(f"/projects/{project['id']}/team", headers=owner).json()[0]
    removed = client.delete(f"/projects/{project['id']}/team/{membership['id']}", headers=owner)
    assert removed.status_code == 200
    assert removed.json()["status"] == "left"
    assert removed.json()["role_status"] == "open"
    assert client.get(f"/projects/{project['id']}/team", headers=owner).json() == []
    assert client.get(f"/projects/{project['id']}/team", headers=specialist).json() == []
