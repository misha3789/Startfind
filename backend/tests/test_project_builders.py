from sqlalchemy import select

from app.models import Project, ProjectRole, RoleSkill, User
from tests.project_builders import ProjectRoleSpec, create_project, create_skill


def test_project_factory_builds_project_roles_and_skill_requirements(session):
    owner = User(telegram_id=91001, name="Тестовый основатель")
    session.add(owner)
    session.flush()
    python = create_skill(session, name="Python", direction="Разработка")
    figma = create_skill(session, name="Figma", direction="Дизайн")

    project = create_project(
        session,
        owner,
        title="Команда для MVP",
        roles=(
            ProjectRoleSpec(
                title="Backend",
                tasks="API и база данных",
                hours_per_week=12,
                skills=((python, "advanced"),),
            ),
            ProjectRoleSpec(
                title="Дизайнер",
                tasks="Прототипирование",
                hours_per_week=6,
                skills=((figma, "confident"),),
            ),
        ),
    )
    session.commit()

    stored_project = session.get(Project, project.id)
    roles = list(
        session.scalars(
            select(ProjectRole).where(ProjectRole.project_id == project.id).order_by(ProjectRole.id)
        )
    )
    requirements = list(
        session.scalars(
            select(RoleSkill)
            .where(RoleSkill.project_role_id.in_([role.id for role in roles]))
            .order_by(RoleSkill.project_role_id)
        )
    )

    assert stored_project is not None
    assert (stored_project.status, stored_project.recruitment_status) == ("draft", "draft")
    assert [role.title for role in roles] == ["Backend", "Дизайнер"]
    assert [role.hours_per_week for role in roles] == [12, 6]
    assert [item.required_level for item in requirements] == ["advanced", "confident"]
    assert [item.skill_id for item in requirements] == [python.id, figma.id]


def test_project_factory_can_create_project_without_roles(session):
    owner = User(telegram_id=91002, name="Владелец черновика")
    session.add(owner)
    session.flush()

    project = create_project(session, owner)

    assert project.id is not None
    assert project.status == "draft"
    assert project.recruitment_status == "draft"
    assert list(session.scalars(select(ProjectRole).where(ProjectRole.project_id == project.id))) == []
