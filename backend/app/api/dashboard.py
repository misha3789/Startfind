"""Role-specific dashboard summaries backed by live database data."""
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..access import current_user, get_session, get_roles
from ..errors import AccessError
from ..models import (
    Application,
    Project,
    ProjectRole,
    SpecialistProfile,
    TeamMember,
    SpecialistSkill,
    User,
)
from .applications import _application_out
from .projects import PROJECT_GRAPH_OPTIONS, ProjectOut, _is_visible, _project_out, utc_now
from .team import _team_out

router = APIRouter(tags=["dashboard"])


class DashboardOut(BaseModel):
    role: str
    stats: dict[str, int | bool]
    recent_projects: list[ProjectOut] = Field(default_factory=list)
    recommended_projects: list[ProjectOut] = Field(default_factory=list)
    recent_applications: list[dict] = Field(default_factory=list)
    my_teams: list[dict] = Field(default_factory=list)


@router.get("/me/dashboard", response_model=DashboardOut)
def get_dashboard(
    role: Literal["founder", "specialist"] = Query(),
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
    now: datetime = Depends(utc_now),
) -> DashboardOut:
    if role not in get_roles(session, user.id):
        raise AccessError("ACCESS_ROLE_REQUIRED")

    if role == "founder":
        base_projects = select(Project).where(Project.owner_id == user.id)
        total_projects = session.scalar(select(func.count(Project.id)).where(Project.owner_id == user.id)) or 0
        active_projects = session.scalar(
            select(func.count(Project.id)).where(
                Project.owner_id == user.id,
                Project.status == "active",
                Project.recruitment_status == "open",
            )
        ) or 0
        draft_projects = session.scalar(
            select(func.count(Project.id)).where(Project.owner_id == user.id, Project.status == "draft")
        ) or 0
        open_roles = session.scalar(
            select(func.count(ProjectRole.id))
            .join(Project, Project.id == ProjectRole.project_id)
            .where(
                Project.owner_id == user.id,
                ProjectRole.status == "open",
                Project.recruitment_status == "open",
            )
        ) or 0
        pending_applications = session.scalar(
            select(func.count(Application.id))
            .join(ProjectRole, ProjectRole.id == Application.project_role_id)
            .join(Project, Project.id == ProjectRole.project_id)
            .where(
                Project.owner_id == user.id,
                Application.status.in_(("sent", "viewed", "postponed")),
            )
        ) or 0
        team_count = session.scalar(
            select(func.count(TeamMember.id))
            .join(Project, Project.id == TeamMember.project_id)
            .where(Project.owner_id == user.id, TeamMember.status == "active")
        ) or 0
        projects = session.scalars(
            base_projects
            .options(*PROJECT_GRAPH_OPTIONS)
            .order_by(Project.updated_at.desc(), Project.id.desc())
            .limit(3)
        ).all()

        app_rows = session.execute(
            select(Application, ProjectRole, Project, SpecialistProfile, User)
            .join(ProjectRole, ProjectRole.id == Application.project_role_id)
            .join(Project, Project.id == ProjectRole.project_id)
            .join(SpecialistProfile, SpecialistProfile.id == Application.specialist_profile_id)
            .join(User, User.id == SpecialistProfile.user_id)
            .where(Project.owner_id == user.id)
            .order_by(Application.created_at.desc(), Application.id.desc())
            .limit(5)
        ).all()
        recent = [
            _application_out(session, application, project_role, project, profile, candidate).model_dump()
            for application, project_role, project, profile, candidate in app_rows
        ]
        return DashboardOut(
            role=role,
            stats={
                "projects_total": total_projects,
                "projects_active": active_projects,
                "projects_draft": draft_projects,
                "open_roles": open_roles,
                "pending_applications": pending_applications,
                "team_members": team_count,
            },
            recent_projects=[_project_out(project, now) for project in projects],
            recent_applications=recent,
        )

    profile = session.scalar(select(SpecialistProfile).where(SpecialistProfile.user_id == user.id))
    profile_complete = bool(
        profile
        and profile.direction
        and session.scalar(
            select(func.count()).select_from(SpecialistSkill).where(SpecialistSkill.profile_id == profile.id)
        )
    )
    if profile is None:
        profile_id = None
    else:
        profile_id = profile.id

    applications_total = session.scalar(
        select(func.count(Application.id)).where(Application.specialist_profile_id == profile_id)
    ) if profile_id else 0
    applications_pending = session.scalar(
        select(func.count(Application.id)).where(
            Application.specialist_profile_id == profile_id,
            Application.status.in_(("sent", "viewed", "postponed")),
        )
    ) if profile_id else 0
    applications_accepted = session.scalar(
        select(func.count(Application.id)).where(
            Application.specialist_profile_id == profile_id,
            Application.status == "accepted",
        )
    ) if profile_id else 0
    active_teams = session.execute(
        select(TeamMember, Project, ProjectRole, SpecialistProfile, User)
        .join(Project, Project.id == TeamMember.project_id)
        .join(ProjectRole, ProjectRole.id == TeamMember.project_role_id)
        .join(SpecialistProfile, SpecialistProfile.id == TeamMember.specialist_profile_id)
        .join(User, User.id == SpecialistProfile.user_id)
        .where(TeamMember.status == "active", SpecialistProfile.user_id == user.id)
        .order_by(TeamMember.joined_at.desc())
        .limit(3)
    ).all()
    teams = [
        _team_out(member, project, project_role, item_profile, candidate).model_dump()
        for member, project, project_role, item_profile, candidate in active_teams
    ]
    suggested = session.scalars(
        select(Project)
        .where(Project.status == "active", Project.recruitment_status == "open")
        .options(*PROJECT_GRAPH_OPTIONS)
        .order_by(Project.last_activity_confirmation.desc(), Project.id.desc())
        .limit(30)
    ).all()
    suggested = [item for item in suggested if _is_visible(item, now)][:3]

    if profile_id:
        app_rows = session.execute(
            select(Application, ProjectRole, Project, SpecialistProfile, User)
            .join(ProjectRole, ProjectRole.id == Application.project_role_id)
            .join(Project, Project.id == ProjectRole.project_id)
            .join(SpecialistProfile, SpecialistProfile.id == Application.specialist_profile_id)
            .join(User, User.id == SpecialistProfile.user_id)
            .where(Application.specialist_profile_id == profile_id)
            .order_by(Application.created_at.desc(), Application.id.desc())
            .limit(5)
        ).all()
        recent = [
            _application_out(session, application, project_role, project, item_profile, candidate).model_dump()
            for application, project_role, project, item_profile, candidate in app_rows
        ]
    else:
        recent = []
    return DashboardOut(
        role=role,
        stats={
            "profile_complete": profile_complete,
            "applications_total": int(applications_total or 0),
            "applications_pending": int(applications_pending or 0),
            "applications_accepted": int(applications_accepted or 0),
            "team_members": len(teams),
        },
        recommended_projects=[_project_out(item, now) for item in suggested],
        recent_applications=recent,
        my_teams=teams,
    )
