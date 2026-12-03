"""Project team roster and recruitment controls."""
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ..access import current_user, get_session, require_owner, require_role
from ..errors import NotFoundError, RuleError, SystemAppError
from ..models import Project, ProjectRole, SpecialistProfile, TeamMember, User
from .projects import _is_visible, utc_now

router = APIRouter(tags=["team"])


class TeamOut(BaseModel):
    id: int
    project_id: int
    project_title: str
    role_id: int
    role_title: str
    member_name: str
    direction: str | None
    portfolio: str | None
    hours_per_week: int
    joined_at: datetime


class StatusIn(BaseModel):
    status: Literal["open", "closed"]


class RecruitmentIn(BaseModel):
    status: Literal["open", "closed"]


def _team_rows(session: Session, *, project_id: int | None = None, profile_user_id: int | None = None):
    statement = (
        select(TeamMember, Project, ProjectRole, SpecialistProfile, User)
        .join(Project, Project.id == TeamMember.project_id)
        .join(ProjectRole, ProjectRole.id == TeamMember.project_role_id)
        .join(SpecialistProfile, SpecialistProfile.id == TeamMember.specialist_profile_id)
        .join(User, User.id == SpecialistProfile.user_id)
        .where(TeamMember.status == "active")
    )
    if project_id is not None:
        statement = statement.where(TeamMember.project_id == project_id)
    if profile_user_id is not None:
        statement = statement.where(SpecialistProfile.user_id == profile_user_id)
    return session.execute(statement.order_by(TeamMember.joined_at.desc(), TeamMember.id.desc())).all()


def _team_out(member: TeamMember, project: Project, role: ProjectRole, profile: SpecialistProfile, user: User):
    return TeamOut(
        id=member.id,
        project_id=project.id,
        project_title=project.title,
        role_id=role.id,
        role_title=role.title,
        member_name=user.name,
        direction=profile.direction,
        portfolio=profile.portfolio,
        hours_per_week=profile.hours_per_week,
        joined_at=member.joined_at,
    )


@router.get("/me/team", response_model=list[TeamOut])
def get_my_teams(
    user: User = Depends(require_role("specialist")),
    session: Session = Depends(get_session),
) -> list[TeamOut]:
    return [
        _team_out(member, project, role, profile, candidate)
        for member, project, role, profile, candidate in _team_rows(session, profile_user_id=user.id)
    ]


@router.get("/projects/{project_id}/team", response_model=list[TeamOut])
def get_project_team(
    project_id: int,
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
    now: datetime = Depends(utc_now),
) -> list[TeamOut]:
    project = session.get(Project, project_id)
    if project is None:
        raise NotFoundError()
    if project.owner_id != user.id and not _is_visible(project, now):
        raise NotFoundError()
    return [
        _team_out(member, item_project, role, profile, candidate)
        for member, item_project, role, profile, candidate in _team_rows(session, project_id=project_id)
    ]


@router.patch("/projects/{project_id}/roles/{role_id}/status")
def update_role_status(
    project_id: int,
    role_id: int,
    body: StatusIn,
    user: User = Depends(require_role("founder")),
    session: Session = Depends(get_session),
    now: datetime = Depends(utc_now),
) -> dict:
    project = session.get(Project, project_id)
    if project is None:
        raise NotFoundError()
    require_owner(project.owner_id, user)
    role = session.scalar(
        select(ProjectRole).where(ProjectRole.id == role_id, ProjectRole.project_id == project_id)
    )
    if role is None:
        raise NotFoundError()
    if body.status == "open":
        if project.status != "active" or project.recruitment_status != "open" or not _is_visible(project, now):
            raise RuleError("RULE_PROJECT_NOT_ACTIVE")
        occupied = session.scalar(
            select(func.count(TeamMember.id)).where(
                TeamMember.project_role_id == role.id,
                TeamMember.status == "active",
            )
        ) or 0
        if occupied >= role.places:
            raise RuleError("RULE_ROLE_CLOSED")
    role.status = body.status
    try:
        session.commit()
    except SQLAlchemyError:
        session.rollback()
        raise SystemAppError("SYS_TRANSACTION_FAILED") from None
    return {"role_id": role.id, "status": role.status}


@router.patch("/projects/{project_id}/recruitment")
def update_project_recruitment(
    project_id: int,
    body: RecruitmentIn,
    user: User = Depends(require_role("founder")),
    session: Session = Depends(get_session),
    now: datetime = Depends(utc_now),
) -> dict:
    project = session.get(Project, project_id)
    if project is None:
        raise NotFoundError()
    require_owner(project.owner_id, user)
    if body.status == "open":
        if project.status != "active":
            raise RuleError("RULE_PROJECT_NOT_ACTIVE")
        open_roles = session.scalar(
            select(func.count(ProjectRole.id)).where(
                ProjectRole.project_id == project_id,
                ProjectRole.status == "open",
            )
        ) or 0
        if open_roles == 0:
            raise RuleError("RULE_ROLE_CLOSED")
        project.last_activity_confirmation = now
    project.recruitment_status = body.status
    try:
        session.commit()
    except SQLAlchemyError:
        session.rollback()
        raise SystemAppError("SYS_TRANSACTION_FAILED") from None
    return {"project_id": project.id, "status": project.recruitment_status}

def _finish_membership(
    session: Session,
    member: TeamMember,
    project: Project,
    role: ProjectRole,
    now: datetime,
) -> dict:
    member.status = "left"
    remaining = session.scalar(
        select(func.count(TeamMember.id)).where(
            TeamMember.project_role_id == role.id,
            TeamMember.status == "active",
            TeamMember.id != member.id,
        )
    ) or 0
    if (
        remaining < role.places
        and project.status == "active"
        and project.recruitment_status == "open"
    ):
        role.status = "open"
    try:
        session.commit()
    except SQLAlchemyError:
        session.rollback()
        raise SystemAppError("SYS_TRANSACTION_FAILED") from None
    return {"member_id": member.id, "status": member.status, "role_status": role.status}


@router.delete("/projects/{project_id}/team/{member_id}")
def remove_team_member(
    project_id: int,
    member_id: int,
    user: User = Depends(require_role("founder")),
    session: Session = Depends(get_session),
    now: datetime = Depends(utc_now),
) -> dict:
    """A project owner can end an active membership and reopen a vacancy."""
    project = session.get(Project, project_id)
    if project is None:
        raise NotFoundError()
    require_owner(project.owner_id, user)
    member = session.scalar(
        select(TeamMember).where(
            TeamMember.id == member_id,
            TeamMember.project_id == project_id,
            TeamMember.status == "active",
        )
    )
    if member is None:
        raise NotFoundError()
    role = session.scalar(
        select(ProjectRole).where(ProjectRole.id == member.project_role_id).with_for_update()
    )
    if role is None:
        raise NotFoundError()
    return _finish_membership(session, member, project, role, now)


@router.delete("/me/team/{member_id}")
def leave_team(
    member_id: int,
    user: User = Depends(require_role("specialist")),
    session: Session = Depends(get_session),
    now: datetime = Depends(utc_now),
) -> dict:
    """A specialist can leave only their own active team membership."""
    row = session.execute(
        select(TeamMember, Project, ProjectRole)
        .join(Project, Project.id == TeamMember.project_id)
        .join(ProjectRole, ProjectRole.id == TeamMember.project_role_id)
        .join(SpecialistProfile, SpecialistProfile.id == TeamMember.specialist_profile_id)
        .where(
            TeamMember.id == member_id,
            TeamMember.status == "active",
            SpecialistProfile.user_id == user.id,
        )
        .with_for_update()
    ).first()
    if row is None:
        raise NotFoundError()
    member, project, role = row
    locked_role = session.scalar(
        select(ProjectRole).where(ProjectRole.id == role.id).with_for_update()
    )
    if locked_role is None:
        raise NotFoundError()
    return _finish_membership(session, member, project, locked_role, now)
