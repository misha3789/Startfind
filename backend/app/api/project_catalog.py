"""Public catalogue of published, currently recruiting projects."""
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..access import current_user, get_session
from ..errors import NotFoundError
from ..models import Project, ProjectRole, RoleSkill
from .projects import (
    PROJECT_GRAPH_OPTIONS,
    ProjectOut,
    _is_visible,
    _project,
    _project_out,
    _project_with_details,
    utc_now,
)

router = APIRouter(prefix="/catalog/projects", tags=["project-catalog"])


def _pattern(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


@router.get("", response_model=list[ProjectOut])
def list_projects(
    query: Annotated[str | None, Query(max_length=100)] = None,
    topic: Annotated[str | None, Query(max_length=255)] = None,
    stage: Annotated[str | None, Query(max_length=255)] = None,
    skill_id: Annotated[int | None, Query(ge=1)] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
    sort: Literal["recent", "title"] = "recent",
    user=Depends(current_user),
    session: Session = Depends(get_session),
    now=Depends(utc_now),
) -> list[ProjectOut]:
    """Return only projects that are published, open and inside the freshness window."""
    has_open_role = (
        select(ProjectRole.id)
        .where(ProjectRole.project_id == Project.id, ProjectRole.status == "open")
        .exists()
    )
    statement = select(Project).where(
        Project.status == "active",
        Project.recruitment_status == "open",
        Project.last_activity_confirmation.is_not(None),
        has_open_role,
    )
    if query and query.strip():
        pattern = f"%{_pattern(query.strip())}%"
        statement = statement.where(
            or_(
                Project.title.ilike(pattern, escape="\\"),
                Project.description.ilike(pattern, escape="\\"),
                Project.topic.ilike(pattern, escape="\\"),
            )
        )
    if topic and topic.strip():
        statement = statement.where(Project.topic.ilike(f"%{_pattern(topic.strip())}%", escape="\\"))
    if stage and stage.strip():
        statement = statement.where(Project.stage.ilike(f"%{_pattern(stage.strip())}%", escape="\\"))
    if skill_id is not None:
        matching_role = (
            select(ProjectRole.id)
            .join(RoleSkill, RoleSkill.project_role_id == ProjectRole.id)
            .where(ProjectRole.project_id == Project.id, RoleSkill.skill_id == skill_id)
            .exists()
        )
        statement = statement.where(matching_role)

    ordering = (
        (Project.title.asc(), Project.id.desc())
        if sort == "title"
        else (Project.last_activity_confirmation.desc(), Project.id.desc())
    )
    candidates = session.scalars(
        statement.options(*PROJECT_GRAPH_OPTIONS).order_by(*ordering)
    ).all()
    visible = [project for project in candidates if _is_visible(project, now)]
    start = (page - 1) * limit
    return [_project_out(project, now) for project in visible[start : start + limit]]


@router.get("/{project_id}", response_model=ProjectOut)
def get_catalog_project(
    project_id: int,
    user=Depends(current_user),
    session: Session = Depends(get_session),
    now=Depends(utc_now),
) -> ProjectOut:
    project = _project(session, project_id)
    has_open_role = session.scalar(
        select(ProjectRole.id)
        .where(ProjectRole.project_id == project.id, ProjectRole.status == "open")
        .limit(1)
    )
    if not _is_visible(project, now) or has_open_role is None:
        raise NotFoundError()
    return _project_out(_project_with_details(session, project.id), now)
