"""MVP project workflow and 13/14/15-day freshness rules."""
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select

from app.api.projects import utc_now
from app.models import Project, ProjectRole, RoleSkill, Skill


BASE_TIME = datetime(2026, 12, 1, 12, tzinfo=UTC)


def add_skills(session):
    skills = [
        Skill(name="Python", direction="Разработка"),
        Skill(name="Figma", direction="Дизайн"),
    ]
    session.add_all(skills)
    session.commit()
    return skills


def founder(client, login, tg_id=1001):
    headers = login(tg_id=tg_id, name=f"Founder {tg_id}")
    assert client.post("/me/roles", json={"role": "founder"}, headers=headers).status_code == 200
    return headers


def complete_project(skills):
    return {
        "title": "StartFind",
        "description": "Помогаем находить команды для проектов",
        "topic": "HR Tech",
        "stage": "MVP",
        "roles": [
            {
                "title": "Backend-разработчик",
                "tasks": "API и база данных",
                "hours_per_week": 10,
                "places": 2,
                "skills": [
                    {"skill_id": skills[0].id, "required_level": "advanced"},
                    {"skill_id": skills[1].id, "required_level": "basic"},
                ],
            }
        ],
    }


def create(client, headers, body):
    response = client.post("/projects", json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def publish(client, headers, project_id):
    response = client.post(f"/projects/{project_id}/publish", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def test_create_project_with_multiple_roles_and_skills(client, login, session):
    skills = add_skills(session)
    headers = founder(client, login)
    body = complete_project(skills)
    body["roles"].append(
        {
            "title": "Дизайнер",
            "hours_per_week": 5,
            "places": 1,
            "skills": [{"skill_id": skills[1].id, "required_level": "confident"}],
        }
    )

    project = create(client, headers, body)

    assert project["status"] == "draft"
    assert project["recruitment_status"] == "draft"
    assert project["topic"] == "HR Tech"
    assert len(project["roles"]) == 2
    assert project["roles"][0]["places"] == 2
    assert len(project["roles"][0]["skills"]) == 2


def test_create_is_atomic_and_rejects_unknown_or_duplicate_skill(client, login, session):
    skills = add_skills(session)
    headers = founder(client, login)
    body = complete_project(skills)
    body["roles"][0]["skills"][0]["skill_id"] = 999999
    response = client.post("/projects", json=body, headers=headers)
    assert response.status_code == 422
    assert response.json()["code"] == "VAL_SKILL_NOT_IN_CATALOG"
    assert session.scalar(select(func.count()).select_from(Project)) == 0

    body = complete_project(skills)
    body["roles"][0]["skills"].append(body["roles"][0]["skills"][0])
    response = client.post("/projects", json=body, headers=headers)
    assert response.status_code == 422
    assert session.scalar(select(func.count()).select_from(Project)) == 0

    response = client.post("/projects", json={"title": "   "}, headers=headers)
    assert response.status_code == 422
    assert session.scalar(select(func.count()).select_from(Project)) == 0


def test_update_own_project_replaces_roles_atomically(client, login, session):
    skills = add_skills(session)
    headers = founder(client, login)
    project = create(client, headers, complete_project(skills))
    response = client.patch(
        f"/projects/{project['id']}",
        json={
            "title": "Новый StartFind",
            "roles": [
                {
                    "title": "Дизайнер",
                    "hours_per_week": 8,
                    "places": 1,
                    "skills": [{"skill_id": skills[1].id, "required_level": "confident"}],
                }
            ],
        },
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["title"] == "Новый StartFind"
    assert [role["title"] for role in response.json()["roles"]] == ["Дизайнер"]
    assert session.scalar(select(func.count()).select_from(ProjectRole)) == 1
    assert session.scalar(select(func.count()).select_from(RoleSkill)) == 1


def test_update_foreign_and_missing_project_are_safe(client, login, session):
    skills = add_skills(session)
    owner = founder(client, login, 1001)
    stranger = founder(client, login, 2002)
    project = create(client, owner, complete_project(skills))
    response = client.patch(f"/projects/{project['id']}", json={"title": "Украден"}, headers=stranger)
    assert response.status_code == 403
    assert response.json()["code"] == "ACCESS_NOT_OWNER"
    response = client.patch("/projects/999999", json={"title": "Нет"}, headers=owner)
    assert response.status_code == 404
    assert response.json()["code"] == "NF_PROJECT"


def test_publish_validates_readiness_and_is_repeatable(client, login, session, app):
    skills = add_skills(session)
    headers = founder(client, login)
    app.dependency_overrides[utc_now] = lambda: BASE_TIME
    draft = create(client, headers, {"title": "Черновик"})
    response = client.post(f"/projects/{draft['id']}/publish", headers=headers)
    assert response.status_code == 422
    assert response.json()["code"] == "VAL_PROJECT_INCOMPLETE"

    no_skills = complete_project(skills)
    no_skills["roles"][0]["skills"] = []
    draft = create(client, headers, no_skills)
    response = client.post(f"/projects/{draft['id']}/publish", headers=headers)
    assert response.status_code == 422
    assert response.json()["code"] == "VAL_ROLE_WITHOUT_SKILLS"

    draft = create(client, headers, complete_project(skills))
    first = publish(client, headers, draft["id"])
    second = publish(client, headers, draft["id"])
    assert first["status"] == "active" and first["recruitment_status"] == "open"
    assert first["last_activity_confirmation"] == second["last_activity_confirmation"]


def test_draft_visibility_published_visibility_and_my_projects(client, login, session):
    skills = add_skills(session)
    owner = founder(client, login, 1001)
    stranger = login(tg_id=2002, name="Specialist")
    draft = create(client, owner, complete_project(skills))
    assert client.get(f"/projects/{draft['id']}", headers=owner).status_code == 200
    hidden = client.get(f"/projects/{draft['id']}", headers=stranger)
    assert hidden.status_code == 404 and hidden.json()["code"] == "NF_PROJECT"
    assert [item["id"] for item in client.get("/me/projects", headers=owner).json()] == [draft["id"]]
    publish(client, owner, draft["id"])
    assert client.get(f"/projects/{draft['id']}", headers=stranger).status_code == 200


def test_confirm_requires_owner_and_active_project(client, login, session, app):
    skills = add_skills(session)
    owner = founder(client, login, 1001)
    stranger = founder(client, login, 2002)
    app.dependency_overrides[utc_now] = lambda: BASE_TIME
    project = create(client, owner, complete_project(skills))
    assert client.post(f"/projects/{project['id']}/confirm", headers=owner).status_code == 409
    publish(client, owner, project["id"])
    response = client.post(f"/projects/{project['id']}/confirm", headers=stranger)
    assert response.status_code == 403 and response.json()["code"] == "ACCESS_NOT_OWNER"


def test_freshness_days_13_14_15_and_confirm_reset(client, login, session, app):
    skills = add_skills(session)
    owner = founder(client, login, 1001)
    viewer = login(tg_id=2002, name="Viewer")
    app.dependency_overrides[utc_now] = lambda: BASE_TIME
    project = create(client, owner, complete_project(skills))
    publish(client, owner, project["id"])

    for days, status, confirmation_required in ((13, 200, False), (14, 200, True), (15, 404, None)):
        app.dependency_overrides[utc_now] = lambda days=days: BASE_TIME + timedelta(days=days)
        response = client.get(f"/projects/{project['id']}", headers=viewer)
        assert response.status_code == status
        if status == 200:
            assert response.json()["confirmation_required"] is confirmation_required

    app.dependency_overrides[utc_now] = lambda: BASE_TIME + timedelta(days=15)
    confirmed = client.post(f"/projects/{project['id']}/confirm", headers=owner)
    assert confirmed.status_code == 200 and confirmed.json()["confirmation_required"] is False
    app.dependency_overrides[utc_now] = lambda: BASE_TIME + timedelta(days=29)
    assert client.get(f"/projects/{project['id']}", headers=viewer).status_code == 200
