"""MVP Skills/Profile API and account deletion scenarios."""
from sqlalchemy import func, select

from app.api.catalog import SKILL_SEARCH_LIMIT
from app.models import (
    Application,
    Notification,
    Project,
    ProjectRole,
    RoleSkill,
    Skill,
    SpecialistProfile,
    SpecialistSkill,
    TeamMember,
    User,
    UserRole,
)


def add_skills(session, *rows):
    skills = [Skill(name=name, direction=direction) for name, direction in rows]
    session.add_all(skills)
    session.commit()
    return skills


def specialist(client, login):
    headers = login()
    assert client.post("/me/roles", json={"role": "specialist"}, headers=headers).status_code == 200
    return headers


def profile_body(selected_skills, **overrides):
    body = {
        "direction": "Разработка",
        "skills": [
            {"skill_id": skill.id, "level": "confident", "name": skill.name}
            for skill in selected_skills
        ],
        "hours_per_week": 10,
        "portfolio": "https://example.com/portfolio",
    }
    body.update(overrides)
    return body


def count(session, model):
    session.expire_all()
    return session.scalar(select(func.count()).select_from(model))


def test_skills_search_is_case_insensitive_and_literal(client, session):
    add_skills(session, ("Python", "Разработка"), ("TypeScript", "Разработка"), ("100% QA", "Тестирование"))
    response = client.get("/skills", params={"query": "pYt"})
    assert response.status_code == 200
    assert response.json() == [{"id": response.json()[0]["id"], "name": "Python", "direction": "Разработка"}]
    assert client.get("/skills", params={"query": "100%"}).json()[0]["name"] == "100% QA"


def test_skills_search_requires_three_non_space_characters(client):
    for query in ("", "ab", "   "):
        response = client.get("/skills", params={"query": query})
        assert response.status_code == 422
        assert response.json()["code"] == "VAL_FILTER"


def test_skills_search_is_limited(client, session):
    add_skills(session, *((f"Skill {number:02d}", "Разработка") for number in range(SKILL_SEARCH_LIMIT + 5)))
    response = client.get("/skills", params={"query": "Skill"})
    assert response.status_code == 200
    assert len(response.json()) == SKILL_SEARCH_LIMIT


def test_directions_are_unique_and_sorted(client, session):
    add_skills(
        session,
        ("Python", "Разработка"),
        ("Figma", "Дизайн"),
        ("FastAPI", "Разработка"),
    )
    assert client.get("/directions").json() == ["Дизайн", "Разработка"]


def test_profile_create_read_and_update(client, login, session):
    python, fastapi, figma = add_skills(
        session,
        ("Python", "Разработка"),
        ("FastAPI", "Разработка"),
        ("Figma", "Дизайн"),
    )
    headers = specialist(client, login)
    first = profile_body([python, fastapi])
    response = client.put("/me/profile", json=first, headers=headers)
    assert response.status_code == 200 and response.json() == first
    assert client.get("/me/profile", headers=headers).json() == first

    updated = profile_body(
        [figma],
        direction="Дизайн",
        hours_per_week=0,
        portfolio=None,
        skills=[{"skill_id": figma.id, "level": "advanced", "name": figma.name}],
    )
    response = client.put("/me/profile", json=updated, headers=headers)
    assert response.status_code == 200 and response.json() == updated
    assert count(session, SpecialistProfile) == 1
    assert count(session, SpecialistSkill) == 1


def test_profile_update_is_atomic_when_skill_is_unknown(client, login, session):
    python = add_skills(session, ("Python", "Разработка"))[0]
    headers = specialist(client, login)
    original = profile_body([python])
    assert client.put("/me/profile", json=original, headers=headers).status_code == 200

    invalid = profile_body([python], direction="Разработка", skills=[{"skill_id": 999999, "level": "basic"}])
    response = client.put("/me/profile", json=invalid, headers=headers)
    assert response.status_code == 422
    assert response.json()["code"] == "VAL_SKILL_NOT_IN_CATALOG"
    assert client.get("/me/profile", headers=headers).json() == original


def test_profile_rejects_invalid_level_and_missing_role(client, login, session):
    python = add_skills(session, ("Python", "Разработка"))[0]
    headers = login()
    body = profile_body([python])
    assert client.put("/me/profile", json=body, headers=headers).status_code == 403
    specialist(client, lambda: headers)
    body["skills"][0]["level"] = "expert"
    response = client.put("/me/profile", json=body, headers=headers)
    assert response.status_code == 422
    assert response.json()["code"] == "VAL_REQUIRED_FIELDS"


def test_missing_profile_uses_existing_rule_error(client, login):
    headers = specialist(client, login)
    response = client.get("/me/profile", headers=headers)
    assert response.status_code == 409
    assert response.json()["code"] == "RULE_PROFILE_REQUIRED"


def test_delete_me_cascades_related_data_and_is_repeatable(client, login, session):
    skill = add_skills(session, ("Python", "Разработка"))[0]
    headers = specialist(client, login)
    assert client.put("/me/profile", json=profile_body([skill]), headers=headers).status_code == 200

    user = session.scalar(select(User).where(User.telegram_id == 1001))
    profile = session.scalar(select(SpecialistProfile).where(SpecialistProfile.user_id == user.id))
    project = Project(owner_id=user.id, title="Startfind")
    session.add_all([project, Notification(user_id=user.id, type="test", message="test")])
    session.flush()
    role = ProjectRole(project_id=project.id, title="Backend")
    session.add(role)
    session.flush()
    session.add_all(
        [
            RoleSkill(project_role_id=role.id, skill_id=skill.id),
            Application(specialist_profile_id=profile.id, project_role_id=role.id),
            TeamMember(project_id=project.id, project_role_id=role.id, specialist_profile_id=profile.id),
        ]
    )
    session.commit()

    assert client.delete("/me", headers=headers).status_code == 204
    for model in (
        User,
        UserRole,
        SpecialistProfile,
        SpecialistSkill,
        Project,
        ProjectRole,
        RoleSkill,
        Application,
        TeamMember,
        Notification,
    ):
        assert count(session, model) == 0
    assert count(session, Skill) == 1
    assert client.delete("/me", headers=headers).status_code == 204
    assert count(session, User) == 0


def test_skills_search_treats_sql_wildcards_as_literal(client, session):
    add_skills(
        session,
        ("C++_QA", "Тестирование"),
        ("CXXQA", "Тестирование"),
        ("Path\\\\Tools", "Разработка"),
    )

    underscore = client.get("/skills", params={"query": "++_"})
    assert underscore.status_code == 200
    assert [item["name"] for item in underscore.json()] == ["C++_QA"]

    backslash = client.get("/skills", params={"query": "Path\\\\"})
    assert backslash.status_code == 200
    assert [item["name"] for item in backslash.json()] == ["Path\\\\Tools"]


def test_skills_search_trims_query_and_returns_empty_for_no_match(client, session):
    add_skills(session, ("Python", "Разработка"))
    trimmed = client.get("/skills", params={"query": "  Pyt  "})
    assert trimmed.status_code == 200
    assert [item["name"] for item in trimmed.json()] == ["Python"]

    missing = client.get("/skills", params={"query": "Unknown"})
    assert missing.status_code == 200
    assert missing.json() == []


def test_skill_names_are_unique_ignoring_case(session):
    import pytest
    from sqlalchemy.exc import IntegrityError

    add_skills(session, ("Python", "Разработка"))
    session.add(Skill(name="python", direction="Разработка"))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()
    assert count(session, Skill) == 1


def test_profile_accepts_every_contract_level_and_zero_hours(client, login, session):
    skill = add_skills(session, ("Python", "Разработка"))[0]
    headers = specialist(client, login)

    for level in ("basic", "confident", "advanced"):
        body = profile_body(
            [skill],
            hours_per_week=0,
            skills=[{"skill_id": skill.id, "level": level, "name": skill.name}],
        )
        response = client.put("/me/profile", json=body, headers=headers)
        assert response.status_code == 200
        assert response.json() == body


def test_profile_rejects_negative_hours_and_empty_required_fields(client, login, session):
    skill = add_skills(session, ("Python", "Разработка"))[0]
    headers = specialist(client, login)
    valid = profile_body([skill])

    response = client.put("/me/profile", json={**valid, "hours_per_week": -1}, headers=headers)
    assert response.status_code == 422
    assert response.json()["code"] == "VAL_OUT_OF_RANGE"

    for invalid in (
        {**valid, "direction": ""},
        {**valid, "skills": []},
    ):
        response = client.put("/me/profile", json=invalid, headers=headers)
        assert response.status_code == 422
        assert response.json()["code"] == "VAL_REQUIRED_FIELDS"



def test_profile_hours_range_is_zero_to_forty(client, login, session):
    skill = add_skills(session, ("Python", "Разработка"))[0]
    headers = specialist(client, login)

    for hours in (0, 1, 40):
        body = profile_body([skill], hours_per_week=hours)
        response = client.put("/me/profile", json=body, headers=headers)
        assert response.status_code == 200
        assert response.json()["hours_per_week"] == hours

    for hours in (-1, 41):
        response = client.put(
            "/me/profile",
            json=profile_body([skill], hours_per_week=hours),
            headers=headers,
        )
        assert response.status_code == 422
        assert response.json()["code"] == "VAL_OUT_OF_RANGE"


def test_portfolio_is_optional_https_url_with_normalized_blank(client, login, session):
    skill = add_skills(session, ("Python", "Разработка"))[0]
    headers = specialist(client, login)

    valid_url = "https://example.com/my-portfolio"
    accepted = client.put(
        "/me/profile",
        json=profile_body([skill], portfolio=valid_url),
        headers=headers,
    )
    assert accepted.status_code == 200
    assert accepted.json()["portfolio"] == valid_url

    prefix = "https://example.com/"
    exact_limit_url = prefix + ("x" * (2048 - len(prefix)))
    exact_limit = client.put(
        "/me/profile",
        json=profile_body([skill], portfolio=exact_limit_url),
        headers=headers,
    )
    assert exact_limit.status_code == 200
    assert len(exact_limit.json()["portfolio"]) == 2048

    for blank in (None, "", "   "):
        response = client.put(
            "/me/profile",
            json=profile_body([skill], portfolio=blank),
            headers=headers,
        )
        assert response.status_code == 200
        assert response.json()["portfolio"] is None

    for invalid in ("portfolio text", "http://example.com", "ftp://example.com", "https:///missing-host"):
        response = client.put(
            "/me/profile",
            json=profile_body([skill], portfolio=invalid),
            headers=headers,
        )
        assert response.status_code == 422
        assert response.json()["code"] == "VAL_OUT_OF_RANGE"

    too_long = "https://example.com/" + ("x" * 2048)
    response = client.put(
        "/me/profile",
        json=profile_body([skill], portfolio=too_long),
        headers=headers,
    )
    assert response.status_code == 422
    assert response.json()["code"] == "VAL_OUT_OF_RANGE"


def test_profile_rejects_duplicate_skill_ids_without_changing_saved_profile(client, login, session):
    python, figma = add_skills(
        session,
        ("Python", "Разработка"),
        ("Figma", "Дизайн"),
    )
    headers = specialist(client, login)
    original = profile_body([python])
    assert client.put("/me/profile", json=original, headers=headers).status_code == 200

    duplicate = profile_body(
        [python],
        direction="Дизайн",
        skills=[
            {"skill_id": figma.id, "level": "advanced"},
            {"skill_id": figma.id, "level": "basic"},
        ],
    )
    response = client.put("/me/profile", json=duplicate, headers=headers)
    assert response.status_code == 422
    assert client.get("/me/profile", headers=headers).json() == original


def test_login_role_profile_read_integration(client, specialist_with_profile):
    headers = specialist_with_profile["headers"]

    me = client.get("/me", headers=headers)
    profile = client.get("/me/profile", headers=headers)

    assert me.status_code == 200
    assert me.json()["roles"] == ["specialist"]
    assert profile.status_code == 200
    assert profile.json() == specialist_with_profile["body"]


def test_deleted_account_profile_is_not_readable(client, specialist_with_profile):
    headers = specialist_with_profile["headers"]
    assert client.delete("/me", headers=headers).status_code == 204

    response = client.get("/me/profile", headers=headers)
    assert response.status_code == 403
    assert response.json()["code"] == "ACCESS_ROLE_REQUIRED"




def test_profile_trims_direction_before_saving(client, login, session):
    skill = add_skills(session, ("Python", "Разработка"))[0]
    headers = specialist(client, login)

    response = client.put(
        "/me/profile",
        json=profile_body([skill], direction="  Разработка  "),
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["direction"] == "Разработка"


def test_profile_direction_uses_catalog_and_returns_skill_names(client, login, session):
    python, figma = add_skills(
        session,
        ("Python", "Разработка"),
        ("Figma", "Дизайн"),
    )
    headers = specialist(client, login)

    normalized = client.put(
        "/me/profile",
        json=profile_body([figma], direction="  дизайн  "),
        headers=headers,
    )
    assert normalized.status_code == 200
    assert normalized.json()["direction"] == "Дизайн"
    assert normalized.json()["skills"] == [
        {"skill_id": figma.id, "level": "confident", "name": "Figma"}
    ]
    assert client.get("/me/profile", headers=headers).json()["skills"][0]["name"] == "Figma"

    invalid = client.put(
        "/me/profile",
        json=profile_body([python], direction="Неизвестное направление"),
        headers=headers,
    )
    assert invalid.status_code == 422
    assert invalid.json()["code"] == "VAL_FILTER"
    assert client.get("/me/profile", headers=headers).json()["direction"] == "Дизайн"


def test_profile_rejects_whitespace_only_direction(client, login, session):
    skill = add_skills(session, ("Python", "Разработка"))[0]
    headers = specialist(client, login)

    response = client.put(
        "/me/profile",
        json=profile_body([skill], direction="   "),
        headers=headers,
    )

    assert response.status_code == 422
    assert response.json()["code"] == "VAL_REQUIRED_FIELDS"
