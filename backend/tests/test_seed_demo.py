"""Idempotency, diversity, and ownership tests for the demo data seed."""
from datetime import UTC, datetime

import pytest
from sqlalchemy import func, select

from app.models import (
    Project,
    ProjectRole,
    RoleSkill,
    Skill,
    SpecialistProfile,
    SpecialistSkill,
    User,
    UserRole,
)
from scripts.seed_demo import (
    DEMO_DIRECTIONS,
    DEMO_NAME_PREFIX,
    DEMO_PROJECTS,
    DEMO_TELEGRAM_ID_END,
    DEMO_TELEGRAM_ID_START,
    PROFILE_HOURS,
    SKILL_LEVELS,
    SeedDemoError,
    is_demo_user,
    seed_demo,
)


def add_catalog(session):
    rows = (
        ("Python", "Разработка"),
        ("JavaScript", "Разработка"),
        ("SQL", "Разработка"),
        ("Figma", "Дизайн"),
        ("UI/UX-дизайн", "Дизайн"),
        ("Прототипирование", "Дизайн"),
        ("SMM", "Маркетинг"),
        ("Контент-маркетинг", "Маркетинг"),
        ("SEO", "Маркетинг"),
        ("Excel", "Аналитика"),
        ("Продуктовая аналитика", "Аналитика"),
        ("Метрики продукта", "Аналитика"),
    )
    session.add_all(Skill(name=name, direction=direction) for name, direction in rows)
    session.commit()


def count(session, model):
    session.expire_all()
    return session.scalar(select(func.count()).select_from(model))


def test_seed_demo_creates_20_profiles_and_5_projects(session):
    add_catalog(session)

    result = seed_demo(session)

    assert result["users_created"] == 20
    assert result["profiles_created"] == 20
    assert result["projects_created"] == 5
    assert result["project_roles_created"] == 15
    assert result["specialist_skills_written"] == 40
    assert result["role_skills_written"] == 30
    assert count(session, User) == 20
    assert count(session, SpecialistProfile) == 20
    assert count(session, SpecialistSkill) == 40
    assert count(session, UserRole) == 25
    assert count(session, Project) == 5
    assert count(session, ProjectRole) == 15
    assert count(session, RoleSkill) == 30

    users = list(session.scalars(select(User).order_by(User.telegram_id)))
    assert all(is_demo_user(user) for user in users)
    assert all(user.name.startswith(f"{DEMO_NAME_PREFIX} ") for user in users)
    assert [user.telegram_id for user in users] == list(
        range(DEMO_TELEGRAM_ID_START, DEMO_TELEGRAM_ID_END + 1)
    )
    for index, user in enumerate(users):
        roles = set(
            session.scalars(select(UserRole.role).where(UserRole.user_id == user.id))
        )
        expected_roles = {"specialist", "founder"} if index < 5 else {"specialist"}
        assert roles == expected_roles

    profiles = list(session.scalars(select(SpecialistProfile)))
    assert {profile.direction for profile in profiles} == set(DEMO_DIRECTIONS)
    assert {profile.hours_per_week for profile in profiles} == set(PROFILE_HOURS)
    assert {item.level for item in session.scalars(select(SpecialistSkill))} == set(SKILL_LEVELS)
    assert any(profile.portfolio is None for profile in profiles)
    assert any(profile.portfolio is not None for profile in profiles)
    for profile in profiles:
        links = list(
            session.scalars(
                select(SpecialistSkill).where(SpecialistSkill.profile_id == profile.id)
            )
        )
        assert len(links) == 2
        profile_skills = [session.get(Skill, link.skill_id) for link in links]
        assert all(skill.direction == profile.direction for skill in profile_skills)

    projects = list(session.scalars(select(Project)))
    assert all(project.title.startswith(f"{DEMO_NAME_PREFIX} ") for project in projects)
    assert all(project.status == "active" for project in projects)
    assert all(project.recruitment_status == "open" for project in projects)
    seeded_at = datetime.now(UTC)
    for project in projects:
        assert project.topic and project.topic.strip()
        assert project.last_activity_confirmation is not None
        confirmation = project.last_activity_confirmation
        if confirmation.tzinfo is None:
            confirmation = confirmation.replace(tzinfo=UTC)
        assert abs((seeded_at - confirmation).total_seconds()) < 10


def test_seed_demo_is_idempotent(session):
    add_catalog(session)

    first = seed_demo(session)
    first_ids = set(session.scalars(select(User.id)))
    first_project_ids = set(session.scalars(select(Project.id)))
    first_confirmations = {
        project.id: project.last_activity_confirmation
        for project in session.scalars(select(Project))
    }
    second = seed_demo(session)

    assert first["users_created"] == 20
    assert second["users_created"] == 0
    assert second["users_updated"] == 20
    assert second["profiles_created"] == 0
    assert second["profiles_updated"] == 20
    assert second["projects_created"] == 0
    assert second["projects_updated"] == 5
    assert second["project_roles_created"] == 0
    assert second["project_roles_updated"] == 15
    assert set(session.scalars(select(User.id))) == first_ids
    assert set(session.scalars(select(Project.id))) == first_project_ids
    assert {
        project.id: project.last_activity_confirmation
        for project in session.scalars(select(Project))
    } == first_confirmations
    assert count(session, User) == 20
    assert count(session, SpecialistProfile) == 20
    assert count(session, SpecialistSkill) == 40
    assert count(session, Project) == 5
    assert count(session, ProjectRole) == 15
    assert count(session, RoleSkill) == 30


def test_seed_demo_dry_run_rolls_back_everything(session):
    add_catalog(session)

    result = seed_demo(session, dry_run=True)

    assert result["users_created"] == 20
    assert result["projects_created"] == 5
    assert count(session, User) == 0
    assert count(session, SpecialistProfile) == 0
    assert count(session, Project) == 0



def test_seeded_project_is_visible_to_a_non_owner(client, login, session):
    add_catalog(session)
    seed_demo(session)
    project = session.scalar(select(Project).order_by(Project.id))

    viewer = login(tg_id=777777, name="Обычный специалист")
    response = client.get(f"/projects/{project.id}", headers=viewer)

    assert response.status_code == 200, response.text
    assert response.json()["topic"] == project.topic
    assert response.json()["last_activity_confirmation"] is not None


def test_seed_demo_refuses_reserved_id_collision_without_writes(session):
    add_catalog(session)
    collision = User(
        telegram_id=DEMO_TELEGRAM_ID_START,
        name="Обычный пользователь",
        status="active",
    )
    session.add(collision)
    session.commit()

    with pytest.raises(SeedDemoError, match="зарезервированный telegram_id"):
        seed_demo(session)

    assert count(session, User) == 1
    assert count(session, SpecialistProfile) == 0
    assert count(session, Project) == 0
    assert session.get(User, collision.id).name == "Обычный пользователь"


def test_seed_demo_does_not_change_unrelated_users_or_projects(session):
    add_catalog(session)
    regular = User(telegram_id=123456789, name="Обычный пользователь", status="active")
    session.add(regular)
    session.flush()
    regular_project = Project(
        owner_id=regular.id,
        title="Обычный проект",
        description="Не менять",
        stage="Черновик",
        status="draft",
        recruitment_status="closed",
    )
    session.add(regular_project)
    session.commit()
    regular_id = regular.id
    regular_project_id = regular_project.id

    seed_demo(session)

    unchanged = session.get(User, regular_id)
    unchanged_project = session.get(Project, regular_project_id)
    assert unchanged is not None
    assert unchanged.name == "Обычный пользователь"
    assert unchanged.telegram_id == 123456789
    assert unchanged_project is not None
    assert unchanged_project.title == "Обычный проект"
    assert unchanged_project.description == "Не менять"
    assert unchanged_project.status == "draft"
    assert unchanged_project.recruitment_status == "closed"
    assert count(session, User) == 21
    assert count(session, Project) == 6


def test_seed_demo_requires_existing_skills_catalog(session):
    with pytest.raises(SeedDemoError, match="как минимум два навыка"):
        seed_demo(session)

    assert count(session, User) == 0
    assert count(session, Project) == 0


def test_demo_projects_have_roles_with_catalog_skills_and_founder_owners(session):
    add_catalog(session)
    seed_demo(session)

    projects = list(session.scalars(select(Project)))
    users = {user.id: user for user in session.scalars(select(User))}
    expected_role_directions = {
        f"{DEMO_NAME_PREFIX} {project.title}": {
            role.title: role.direction for role in project.roles
        }
        for project in DEMO_PROJECTS
    }
    for project in projects:
        owner = users[project.owner_id]
        owner_roles = set(
            session.scalars(select(UserRole.role).where(UserRole.user_id == owner.id))
        )
        assert is_demo_user(owner)
        assert {"specialist", "founder"} <= owner_roles

        roles = list(
            session.scalars(select(ProjectRole).where(ProjectRole.project_id == project.id))
        )
        assert len(roles) == 3
        for role in roles:
            links = list(
                session.scalars(select(RoleSkill).where(RoleSkill.project_role_id == role.id))
            )
            assert len(links) == 2
            assert all(link.required_level in SKILL_LEVELS for link in links)
            linked_skills = [session.get(Skill, link.skill_id) for link in links]
            assert all(skill is not None for skill in linked_skills)
            assert {skill.direction for skill in linked_skills} == {
                expected_role_directions[project.title][role.title]
            }



def test_seed_demo_refuses_project_owned_by_another_user_and_rolls_back(session):
    add_catalog(session)
    regular = User(
        telegram_id=123456789,
        name="Обычный пользователь",
        status="active",
    )
    session.add(regular)
    session.flush()
    collision = Project(
        owner_id=regular.id,
        title=f"{DEMO_NAME_PREFIX} {DEMO_PROJECTS[0].title}",
        description="Не менять",
        stage="Черновик",
        status="draft",
        recruitment_status="draft",
    )
    session.add(collision)
    session.commit()
    collision_id = collision.id

    with pytest.raises(SeedDemoError, match="принадлежит другому пользователю"):
        seed_demo(session)

    assert count(session, User) == 1
    assert count(session, UserRole) == 0
    assert count(session, SpecialistProfile) == 0
    assert count(session, SpecialistSkill) == 0
    assert count(session, Project) == 1
    assert count(session, ProjectRole) == 0
    assert count(session, RoleSkill) == 0
    unchanged = session.get(Project, collision_id)
    assert unchanged is not None
    assert unchanged.owner_id == regular.id
    assert unchanged.description == "Не менять"


def test_seed_demo_rolls_back_partial_refresh_when_duplicate_role_is_found(session):
    add_catalog(session)
    seed_demo(session)

    project_title = f"{DEMO_NAME_PREFIX} {DEMO_PROJECTS[0].title}"
    project = session.scalar(select(Project).where(Project.title == project_title))
    profile = session.scalar(
        select(SpecialistProfile)
        .join(User, SpecialistProfile.user_id == User.id)
        .where(User.telegram_id == DEMO_TELEGRAM_ID_START)
    )
    assert project is not None and profile is not None

    project.description = "Сохранённое пользовательское описание"
    profile.hours_per_week = 7
    session.add(
        ProjectRole(
            project_id=project.id,
            title=DEMO_PROJECTS[0].roles[0].title,
            tasks="Дублирующая запись",
            hours_per_week=1,
            status="open",
        )
    )
    session.commit()
    project_id = project.id
    profile_id = profile.id

    with pytest.raises(SeedDemoError, match="несколько ролей"):
        seed_demo(session)

    session.expire_all()
    unchanged_project = session.get(Project, project_id)
    unchanged_profile = session.get(SpecialistProfile, profile_id)
    assert unchanged_project.description == "Сохранённое пользовательское описание"
    assert unchanged_profile.hours_per_week == 7
    assert count(session, User) == 20
    assert count(session, SpecialistProfile) == 20
    assert count(session, Project) == 5
    assert count(session, ProjectRole) == 16


def test_seed_demo_dry_run_does_not_refresh_existing_records(session):
    add_catalog(session)
    seed_demo(session)

    user = session.scalar(
        select(User).where(User.telegram_id == DEMO_TELEGRAM_ID_START)
    )
    profile = session.scalar(
        select(SpecialistProfile).where(SpecialistProfile.user_id == user.id)
    )
    project = session.scalar(
        select(Project).where(
            Project.title == f"{DEMO_NAME_PREFIX} {DEMO_PROJECTS[0].title}"
        )
    )
    profile.hours_per_week = 7
    project.description = "Сохранить это значение"
    session.commit()

    result = seed_demo(session, dry_run=True)

    assert result["users_updated"] == 20
    assert result["profiles_updated"] == 20
    assert result["projects_updated"] == 5
    session.expire_all()
    assert session.get(SpecialistProfile, profile.id).hours_per_week == 7
    assert session.get(Project, project.id).description == "Сохранить это значение"
    assert count(session, User) == 20
    assert count(session, SpecialistProfile) == 20
    assert count(session, Project) == 5
    assert count(session, ProjectRole) == 15



def test_seed_demo_refuses_duplicate_project_title_and_rolls_back_refresh(session):
    add_catalog(session)
    seed_demo(session)

    title = f"{DEMO_NAME_PREFIX} {DEMO_PROJECTS[0].title}"
    original_project = session.scalar(select(Project).where(Project.title == title))
    profile = session.scalar(
        select(SpecialistProfile)
        .join(User, SpecialistProfile.user_id == User.id)
        .where(User.telegram_id == DEMO_TELEGRAM_ID_START)
    )
    assert original_project is not None and profile is not None

    original_project.description = "Описание до конфликтного запуска"
    profile.hours_per_week = 7
    session.add(
        Project(
            owner_id=original_project.owner_id,
            title=title,
            description="Дублирующая демо-запись",
            stage="Черновик",
            status="draft",
            recruitment_status="draft",
        )
    )
    session.commit()
    project_id = original_project.id
    profile_id = profile.id

    with pytest.raises(SeedDemoError, match="несколько демо-проектов"):
        seed_demo(session)

    session.expire_all()
    assert session.get(Project, project_id).description == "Описание до конфликтного запуска"
    assert session.get(SpecialistProfile, profile_id).hours_per_week == 7
    assert count(session, User) == 20
    assert count(session, SpecialistProfile) == 20
    assert count(session, Project) == 6
    assert count(session, ProjectRole) == 15
