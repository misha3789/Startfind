"""Public project-catalog visibility and filter tests."""
from datetime import UTC, datetime, timedelta

from app.api.projects import utc_now
from app.models import Skill


def _published_project(client, login, session, tg_id=81001, title="Startfind Demo", topic="EdTech"):
    skill = Skill(name=f"Python {tg_id}", direction="Разработка")
    session.add(skill)
    session.commit()
    headers = login(tg_id=tg_id, name="Автор проекта")
    assert client.post("/me/roles", json={"role": "founder"}, headers=headers).status_code == 200
    body = {
        "title": title,
        "description": "Сервис помогает людям находить команды для новых проектов.",
        "topic": topic,
        "stage": "MVP",
        "roles": [{
            "title": "Python-разработчик",
            "tasks": "Разработка API",
            "hours_per_week": 8,
            "places": 2,
            "skills": [{"skill_id": skill.id, "required_level": "confident"}],
        }],
    }
    created = client.post("/projects", json=body, headers=headers)
    assert created.status_code == 201, created.text
    published = client.post(f"/projects/{created.json()['id']}/publish", headers=headers)
    assert published.status_code == 200, published.text
    return headers, published.json(), skill


def test_catalog_lists_only_published_projects_and_supports_details(client, login, session):
    owner, project, _ = _published_project(client, login, session)
    visitor = login(tg_id=81002, name="Специалист")

    draft = client.post("/projects", json={"title": "Скрытый черновик"}, headers=owner)
    assert draft.status_code == 201

    response = client.get("/catalog/projects", headers=visitor)
    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [project["id"]]

    details = client.get(f"/catalog/projects/{project['id']}", headers=visitor)
    assert details.status_code == 200
    assert details.json()["title"] == project["title"]
    assert details.json()["roles"][0]["skills"][0]["name"] == "Python 81001"


def test_catalog_filters_by_text_topic_and_skill(client, login, session):
    _, project, skill = _published_project(client, login, session, tg_id=81003)
    visitor = login(tg_id=81004, name="Искатель")

    by_text = client.get("/catalog/projects?query=Startfind", headers=visitor)
    assert [item["id"] for item in by_text.json()] == [project["id"]]
    by_topic = client.get("/catalog/projects?topic=EdTech", headers=visitor)
    assert [item["id"] for item in by_topic.json()] == [project["id"]]
    by_skill = client.get(f"/catalog/projects?skill_id={skill.id}", headers=visitor)
    assert [item["id"] for item in by_skill.json()] == [project["id"]]
    assert client.get("/catalog/projects?limit=0", headers=visitor).status_code == 422


def test_catalog_hides_projects_after_visibility_window(client, login, session, app):
    fixed = datetime(2026, 12, 1, 12, tzinfo=UTC)
    app.dependency_overrides[utc_now] = lambda: fixed
    _, project, _ = _published_project(client, login, session, tg_id=81005)
    visitor = login(tg_id=81006, name="Посетитель")

    app.dependency_overrides[utc_now] = lambda: fixed + timedelta(days=14, hours=23)
    still_visible = client.get("/catalog/projects", headers=visitor)
    assert project["id"] in [item["id"] for item in still_visible.json()]

    app.dependency_overrides[utc_now] = lambda: fixed + timedelta(days=15)
    hidden = client.get("/catalog/projects", headers=visitor)
    assert project["id"] not in [item["id"] for item in hidden.json()]
    assert client.get(f"/catalog/projects/{project['id']}", headers=visitor).status_code == 404


def test_catalog_hides_project_when_all_roles_are_closed(client, login, session):
    owner, project, _ = _published_project(client, login, session, tg_id=81007)
    visitor = login(tg_id=81008, name="Посетитель")
    role_id = project["roles"][0]["id"]

    closed = client.patch(
        f"/projects/{project['id']}/roles/{role_id}/status",
        json={"status": "closed"},
        headers=owner,
    )
    assert closed.status_code == 200, closed.text

    response = client.get("/catalog/projects", headers=visitor)
    assert response.status_code == 200
    assert project["id"] not in [item["id"] for item in response.json()]
    assert client.get(f"/catalog/projects/{project['id']}", headers=visitor).status_code == 404
