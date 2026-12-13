"""MVP project workflow and 13/14/15-day freshness rules."""
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select

from app.api.projects import utc_now
from app.models import (
    Application,
    Favorite,
    Notification,
    Project,
    ProjectMessage,
    ProjectTask,
    ProjectRole,
    RoleSkill,
    Skill,
    SpecialistProfile,
    TeamMember,
    User,
)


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
    assert {item["name"] for item in project["roles"][0]["skills"]} == {
        skills[0].name,
        skills[1].name,
    }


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


def test_update_own_project_updates_roles_in_place(client, login, session):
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
    assert response.json()["roles"][0]["id"] == project["roles"][0]["id"]
    assert session.scalar(select(func.count()).select_from(ProjectRole)) == 1
    assert session.scalar(select(func.count()).select_from(RoleSkill)) == 1




def test_update_adds_new_role_without_replacing_existing_role(client, login, session):
    skills = add_skills(session)
    owner = founder(client, login)
    project = create(client, owner, complete_project(skills))
    existing_role_id = project["roles"][0]["id"]

    response = client.patch(
        f"/projects/{project['id']}",
        json={
            "roles": [
                {
                    "id": existing_role_id,
                    "title": "Backend-разработчик",
                    "tasks": "API и база данных",
                    "hours_per_week": 10,
                    "places": 2,
                    "skills": [{"skill_id": skills[0].id, "required_level": "advanced"}],
                },
                {
                    "title": "Дизайнер",
                    "tasks": "Интерфейс и макеты",
                    "hours_per_week": 6,
                    "places": 1,
                    "skills": [{"skill_id": skills[1].id, "required_level": "confident"}],
                },
            ]
        },
        headers=owner,
    )

    assert response.status_code == 200, response.text
    roles = response.json()["roles"]
    assert len(roles) == 2
    assert roles[0]["id"] == existing_role_id
    assert roles[1]["id"] != existing_role_id
    assert roles[1]["title"] == "Дизайнер"


def test_role_update_preserves_applications_and_team_members_and_blocks_deletion(
    client, login, session
):
    skills = add_skills(session)
    owner = founder(client, login)
    project = create(client, owner, complete_project(skills))
    role_id = project["roles"][0]["id"]

    specialist_user = User(telegram_id=3003, name="Specialist", status="active")
    session.add(specialist_user)
    session.flush()
    profile = SpecialistProfile(user_id=specialist_user.id, direction="Разработка", hours_per_week=5)
    session.add(profile)
    session.flush()
    application = Application(specialist_profile_id=profile.id, project_role_id=role_id)
    member = TeamMember(
        project_id=project["id"],
        project_role_id=role_id,
        specialist_profile_id=profile.id,
    )
    session.add_all([application, member])
    session.commit()
    application_id = application.id
    member_id = member.id

    # Legacy clients omit role IDs; matching by order must still preserve the row.
    response = client.patch(
        f"/projects/{project['id']}",
        json={
            "title": "Сохранённый проект",
            "roles": [{
                "title": "Ведущий backend-разработчик",
                "tasks": "Поддерживать API",
                "hours_per_week": 12,
                "places": 2,
                "skills": [{"skill_id": skills[0].id, "required_level": "advanced"}],
            }],
        },
        headers=owner,
    )
    assert response.status_code == 200, response.text
    assert response.json()["roles"][0]["id"] == role_id
    session.expire_all()
    assert session.get(Application, application_id) is not None
    assert session.get(TeamMember, member_id) is not None

    # Deletion with active members is rejected and the whole PATCH rolls back.
    blocked_members = client.patch(
        f"/projects/{project['id']}",
        json={"title": "Не должно сохраниться", "roles": []},
        headers=owner,
    )
    assert blocked_members.status_code == 409
    assert blocked_members.json()["code"] == "RULE_ROLE_HAS_MEMBERS"
    session.expire_all()
    assert session.get(Project, project["id"]).title == "Сохранённый проект"
    assert session.get(Application, application_id) is not None
    assert session.get(TeamMember, member_id) is not None

    session.delete(session.get(TeamMember, member_id))
    session.commit()
    blocked_applications = client.patch(
        f"/projects/{project['id']}",
        json={"roles": []},
        headers=owner,
    )
    assert blocked_applications.status_code == 409
    assert blocked_applications.json()["code"] == "RULE_ROLE_HAS_APPLICATIONS"
    session.expire_all()
    assert session.get(Application, application_id) is not None
    assert session.get(ProjectRole, role_id) is not None


def test_freshness_exact_second_boundaries(client, login, session, app):
    skills = add_skills(session)
    owner = founder(client, login)
    viewer = login(tg_id=4004, name="Viewer")
    app.dependency_overrides[utc_now] = lambda: BASE_TIME
    project = create(client, owner, complete_project(skills))
    publish(client, owner, project["id"])

    checks = (
        (timedelta(days=14) - timedelta(seconds=1), 200, False),
        (timedelta(days=14), 200, True),
        (timedelta(days=14) + timedelta(seconds=1), 200, True),
        (timedelta(days=15) - timedelta(seconds=1), 200, True),
        (timedelta(days=15), 404, None),
        (timedelta(days=15) + timedelta(seconds=1), 404, None),
    )
    for offset, expected_status, expected_confirmation in checks:
        fixed_now = BASE_TIME + offset
        app.dependency_overrides[utc_now] = lambda fixed_now=fixed_now: fixed_now
        response = client.get(f"/projects/{project['id']}", headers=viewer)
        assert response.status_code == expected_status
        if expected_status == 200:
            assert response.json()["confirmation_required"] is expected_confirmation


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




def test_project_role_hours_range_is_one_to_forty(client, login, session):
    skills = add_skills(session)
    owner = founder(client, login)

    for hours in (1, 40):
        body = complete_project(skills)
        body["roles"][0]["hours_per_week"] = hours
        response = client.post("/projects", json=body, headers=owner)
        assert response.status_code == 201, response.text

    for hours in (0, 41):
        body = complete_project(skills)
        body["roles"][0]["hours_per_week"] = hours
        response = client.post("/projects", json=body, headers=owner)
        assert response.status_code == 422
        assert response.json()["code"] == "VAL_OUT_OF_RANGE"


def test_project_card_field_limits(client, login, session):
    skills = add_skills(session)
    owner = founder(client, login)

    body = complete_project(skills)
    body["description"] = "D" * 4000
    body["roles"][0]["tasks"] = "T" * 2000
    body["roles"][0]["places"] = 100
    response = client.post("/projects", json=body, headers=owner)
    assert response.status_code == 201, response.text

    body = complete_project(skills)
    body["description"] = "D" * 4001
    response = client.post("/projects", json=body, headers=owner)
    assert response.status_code == 422

    body = complete_project(skills)
    body["roles"][0]["tasks"] = "T" * 2001
    response = client.post("/projects", json=body, headers=owner)
    assert response.status_code == 422

    body = complete_project(skills)
    body["roles"][0]["places"] = 101
    response = client.post("/projects", json=body, headers=owner)
    assert response.status_code == 422


def test_publish_requires_description(client, login, session):
    skills = add_skills(session)
    owner = founder(client, login)
    body = complete_project(skills)
    body["description"] = None
    project = create(client, owner, body)

    response = client.post(f"/projects/{project['id']}/publish", headers=owner)

    assert response.status_code == 422
    assert response.json()["code"] == "VAL_PROJECT_INCOMPLETE"


def test_publish_requires_at_least_one_role(client, login, session):
    skills = add_skills(session)
    owner = founder(client, login)
    body = complete_project(skills)
    body["roles"] = []
    project = create(client, owner, body)

    response = client.post(f"/projects/{project['id']}/publish", headers=owner)

    assert response.status_code == 422
    assert response.json()["code"] == "VAL_PROJECT_INCOMPLETE"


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



def test_owner_can_delete_published_project_and_database_cascades_related_rows(client, login, session):
    skills = add_skills(session)
    owner = founder(client, login, 1001)
    project = create(client, owner, complete_project(skills))
    owner_user = session.scalar(select(User).where(User.telegram_id == 1001))
    specialist_user = User(telegram_id=3003, name="Specialist", status="active")
    session.add(specialist_user)
    session.flush()
    profile = SpecialistProfile(user_id=specialist_user.id, direction="Разработка", hours_per_week=8)
    session.add(profile)
    session.flush()

    role_id = project["roles"][0]["id"]
    application = Application(specialist_profile_id=profile.id, project_role_id=role_id)
    member = TeamMember(
        project_id=project["id"],
        project_role_id=role_id,
        specialist_profile_id=profile.id,
    )
    session.add_all([application, member])
    session.flush()
    session.add_all([
        Favorite(user_id=owner_user.id, target_type="project", project_id=project["id"]),
        ProjectMessage(project_id=project["id"], sender_id=owner_user.id, body="Сообщение команды"),
        ProjectTask(
            project_id=project["id"],
            created_by=owner_user.id,
            assigned_member_id=member.id,
            title="Задача команды",
        ),
        Notification(
            user_id=specialist_user.id,
            project_id=project["id"],
            application_id=application.id,
            type="application_received",
            message="Новая заявка",
        ),
    ])
    session.commit()
    publish(client, owner, project["id"])

    response = client.delete(f"/projects/{project['id']}", headers=owner)

    assert response.status_code == 204
    session.expire_all()
    assert session.get(Project, project["id"]) is None
    for model in (ProjectRole, RoleSkill, Application, TeamMember, Favorite, ProjectMessage, ProjectTask):
        assert session.scalar(select(func.count()).select_from(model)) == 0
    notification = session.scalar(select(Notification))
    assert notification is not None
    assert notification.project_id is None
    assert notification.application_id is None


def test_only_project_owner_can_delete_drafts_or_published_projects(client, login, session):
    skills = add_skills(session)
    owner = founder(client, login, 1001)
    stranger = founder(client, login, 2002)
    project = create(client, owner, complete_project(skills))
    publish(client, owner, project["id"])

    forbidden = client.delete(f"/projects/{project['id']}", headers=stranger)
    assert forbidden.status_code == 403
    assert forbidden.json()["code"] == "ACCESS_NOT_OWNER"
    assert session.get(Project, project["id"]) is not None

    deleted = client.delete(f"/projects/{project['id']}", headers=owner)
    assert deleted.status_code == 204
    session.expire_all()
    assert session.get(Project, project["id"]) is None
