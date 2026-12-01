"""Reusable SQLAlchemy factories for project-domain integration tests.

These helpers create database entities only. They do not emulate or replace
the Project API; future endpoint tests should exercise the real HTTP routes.
"""
from collections.abc import Iterable
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models import Project, ProjectRole, RoleSkill, Skill, User


@dataclass(frozen=True)
class ProjectRoleSpec:
    """Input data for one project role in a test project graph."""

    title: str
    tasks: str | None = None
    hours_per_week: int = 0
    status: str = "open"
    skills: tuple[tuple[Skill, str], ...] = ()


def create_skill(session: Session, *, name: str = "Python", direction: str = "Разработка") -> Skill:
    """Persist a catalogue skill and return it without committing the test transaction."""
    skill = Skill(name=name, direction=direction)
    session.add(skill)
    session.flush()
    return skill


def create_project_role(
    session: Session,
    project: Project,
    *,
    title: str = "Backend-разработчик",
    tasks: str | None = "Разработка API",
    hours_per_week: int = 10,
    status: str = "open",
    skills: Iterable[tuple[Skill, str]] = (),
) -> ProjectRole:
    """Create one role and its required skill-level relations."""
    role = ProjectRole(
        project_id=project.id,
        title=title,
        tasks=tasks,
        hours_per_week=hours_per_week,
        status=status,
    )
    session.add(role)
    session.flush()

    for skill, required_level in skills:
        session.add(
            RoleSkill(
                project_role_id=role.id,
                skill_id=skill.id,
                required_level=required_level,
            )
        )
    session.flush()
    return role


def create_project(
    session: Session,
    owner: User,
    *,
    title: str = "Тестовый проект Startfind",
    description: str | None = "Описание проекта для интеграционных тестов",
    stage: str | None = "MVP",
    status: str = "draft",
    recruitment_status: str = "draft",
    roles: Iterable[ProjectRoleSpec] = (),
) -> Project:
    """Create a project with an optional role/skill graph; leave commit to the caller."""
    project = Project(
        owner_id=owner.id,
        title=title,
        description=description,
        stage=stage,
        status=status,
        recruitment_status=recruitment_status,
    )
    session.add(project)
    session.flush()

    for spec in roles:
        create_project_role(
            session,
            project,
            title=spec.title,
            tasks=spec.tasks,
            hours_per_week=spec.hours_per_week,
            status=spec.status,
            skills=spec.skills,
        )
    return project
