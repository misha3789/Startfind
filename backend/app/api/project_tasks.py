"""Shared task board for project owners and active team members."""
from datetime import date, datetime
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from typing import Annotated

from ..access import current_user, get_session, require_owner, require_role
from ..errors import AccessError, NotFoundError, RuleError, SystemAppError, ValidationAppError
from ..models import Notification, Project, ProjectTask, SpecialistProfile, TeamMember, User

router = APIRouter(tags=["project-tasks"])
TaskTitle = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
TaskDescription = Annotated[str, StringConstraints(strip_whitespace=True, max_length=1500)]


class TaskCreate(BaseModel):
    title: TaskTitle
    description: TaskDescription | None = None
    assigned_member_id: int | None = Field(default=None, gt=0)
    due_date: date | None = None


class TaskPatch(BaseModel):
    title: TaskTitle | None = None
    description: TaskDescription | None = None
    status: Literal["todo", "in_progress", "done"] | None = None
    assigned_member_id: int | None = Field(default=None, gt=0)
    due_date: date | None = None


class TaskOut(BaseModel):
    id: int
    project_id: int
    title: str
    description: str | None
    status: Literal["todo", "in_progress", "done"]
    due_date: date | None
    assigned_member_id: int | None
    assigned_name: str | None
    created_at: datetime
    updated_at: datetime


def _member_for_user(session: Session, project_id: int, user_id: int) -> TeamMember | None:
    return session.scalar(
        select(TeamMember)
        .join(SpecialistProfile, SpecialistProfile.id == TeamMember.specialist_profile_id)
        .where(
            TeamMember.project_id == project_id,
            TeamMember.status == "active",
            SpecialistProfile.user_id == user_id,
        )
    )


def _project_access(session: Session, project_id: int, user: User) -> tuple[Project, TeamMember | None]:
    project = session.get(Project, project_id)
    if project is None:
        raise NotFoundError()
    if project.owner_id == user.id:
        return project, None
    member = _member_for_user(session, project_id, user.id)
    if member is None:
        raise NotFoundError()
    return project, member


def _assigned_member(session: Session, project_id: int, member_id: int | None) -> tuple[TeamMember | None, User | None]:
    if member_id is None:
        return None, None
    row = session.execute(
        select(TeamMember, User)
        .join(SpecialistProfile, SpecialistProfile.id == TeamMember.specialist_profile_id)
        .join(User, User.id == SpecialistProfile.user_id)
        .where(
            TeamMember.id == member_id,
            TeamMember.project_id == project_id,
            TeamMember.status == "active",
        )
    ).first()
    if row is None:
        raise ValidationAppError(fields=[{"field": "assigned_member_id", "issue": "not_active_project_member"}])
    return row


def _task_out(session: Session, task: ProjectTask) -> TaskOut:
    assigned_name = None
    if task.assigned_member_id is not None:
        row = session.execute(
            select(User.name)
            .join(SpecialistProfile, SpecialistProfile.user_id == User.id)
            .join(TeamMember, TeamMember.specialist_profile_id == SpecialistProfile.id)
            .where(TeamMember.id == task.assigned_member_id)
        ).first()
        assigned_name = row[0] if row else None
    return TaskOut(
        id=task.id,
        project_id=task.project_id,
        title=task.title,
        description=task.description,
        status=task.status,
        due_date=task.due_date,
        assigned_member_id=task.assigned_member_id,
        assigned_name=assigned_name,
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


@router.get("/projects/{project_id}/tasks", response_model=list[TaskOut])
def list_project_tasks(
    project_id: int,
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> list[TaskOut]:
    _project_access(session, project_id, user)
    tasks = session.scalars(
        select(ProjectTask).where(ProjectTask.project_id == project_id)
        .order_by(ProjectTask.status, ProjectTask.due_date.asc().nulls_last(), ProjectTask.id.desc())
    )
    return [_task_out(session, task) for task in tasks]


@router.post("/projects/{project_id}/tasks", response_model=TaskOut, status_code=201)
def create_project_task(
    project_id: int,
    body: TaskCreate,
    user: User = Depends(require_role("founder")),
    session: Session = Depends(get_session),
) -> TaskOut:
    project = session.get(Project, project_id)
    if project is None:
        raise NotFoundError()
    require_owner(project.owner_id, user)
    assigned = _assigned_member(session, project_id, body.assigned_member_id)
    task = ProjectTask(
        project_id=project_id,
        created_by=user.id,
        title=body.title,
        description=body.description,
        assigned_member_id=body.assigned_member_id,
        due_date=body.due_date,
    )
    session.add(task)
    if assigned is not None:
        _, assignee = assigned
        session.add(Notification(
            user_id=assignee.id,
            project_id=project_id,
            type="task_assigned",
            message=f"Вам назначена задача «{body.title}» в проекте «{project.title}».",
        ))
    try:
        session.commit()
        session.refresh(task)
    except SQLAlchemyError:
        session.rollback()
        raise SystemAppError("SYS_TRANSACTION_FAILED") from None
    return _task_out(session, task)


@router.patch("/projects/{project_id}/tasks/{task_id}", response_model=TaskOut)
def update_project_task(
    project_id: int,
    task_id: int,
    body: TaskPatch,
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> TaskOut:
    project, member = _project_access(session, project_id, user)
    task = session.scalar(
        select(ProjectTask).where(ProjectTask.id == task_id, ProjectTask.project_id == project_id)
    )
    if task is None:
        raise NotFoundError()

    if project.owner_id == user.id:
        if body.assigned_member_id is not None:
            _assigned_member(session, project_id, body.assigned_member_id)
        for field in ("title", "description", "status", "assigned_member_id", "due_date"):
            if field in body.model_fields_set:
                setattr(task, field, getattr(body, field))
    else:
        if member is None or task.assigned_member_id != member.id:
            raise AccessError("ACCESS_NOT_OWNER")
        if set(body.model_fields_set) != {"status"} or body.status is None:
            raise AccessError("ACCESS_NOT_OWNER")
        task.status = body.status

    try:
        session.commit()
        session.refresh(task)
    except SQLAlchemyError:
        session.rollback()
        raise SystemAppError("SYS_TRANSACTION_FAILED") from None
    return _task_out(session, task)


@router.delete("/projects/{project_id}/tasks/{task_id}", status_code=204)
def delete_project_task(
    project_id: int,
    task_id: int,
    user: User = Depends(require_role("founder")),
    session: Session = Depends(get_session),
):
    project = session.get(Project, project_id)
    if project is None:
        raise NotFoundError()
    require_owner(project.owner_id, user)
    task = session.scalar(
        select(ProjectTask).where(ProjectTask.id == task_id, ProjectTask.project_id == project_id)
    )
    if task is None:
        raise NotFoundError()
    try:
        session.delete(task)
        session.commit()
    except SQLAlchemyError:
        session.rollback()
        raise SystemAppError("SYS_TRANSACTION_FAILED") from None
    return None
