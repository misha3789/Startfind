"""Specialist applications and founder decisions."""
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from ..access import get_session, require_owner, require_role
from ..errors import NotFoundError, RuleError, SystemAppError
from ..models import (
    ACTIVE_APPLICATION_STATUSES,
    Application,
    Project,
    ProjectRole,
    SpecialistProfile,
    SpecialistSkill,
    Skill,
    Notification,
    TeamMember,
    User,
)
from .projects import _is_visible, utc_now

router = APIRouter(tags=["applications"])
Motivation = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class ApplicationCreate(BaseModel):
    motivation: Motivation
    confirmed_hours: int = Field(ge=0, le=40)


class ApplicationDecision(BaseModel):
    status: Literal["accepted", "rejected"]
    rejection_reason: str | None = Field(default=None, max_length=500)


class ApplicationSkillOut(BaseModel):
    skill_id: int
    name: str
    direction: str
    level: str


class ApplicationOut(BaseModel):
    id: int
    project_id: int
    project_title: str
    role_id: int
    role_title: str
    role_status: str
    status: str
    motivation: str | None
    confirmed_hours: int
    rejection_reason: str | None
    created_at: datetime
    candidate_name: str
    candidate_direction: str | None
    candidate_hours_per_week: int
    candidate_portfolio: str | None
    candidate_skills: list[ApplicationSkillOut]


def _profile(session: Session, user_id: int) -> SpecialistProfile | None:
    return session.scalar(select(SpecialistProfile).where(SpecialistProfile.user_id == user_id))


def _candidate_skills(session: Session, profile_id: int) -> list[ApplicationSkillOut]:
    rows = session.execute(
        select(SpecialistSkill, Skill)
        .join(Skill, Skill.id == SpecialistSkill.skill_id)
        .where(SpecialistSkill.profile_id == profile_id)
        .order_by(Skill.direction, Skill.name)
    )
    return [
        ApplicationSkillOut(
            skill_id=relation.skill_id,
            name=skill.name,
            direction=skill.direction,
            level=relation.level,
        )
        for relation, skill in rows
    ]


def _application_out(
    session: Session,
    application: Application,
    role: ProjectRole,
    project: Project,
    profile: SpecialistProfile,
    candidate: User,
) -> ApplicationOut:
    return ApplicationOut(
        id=application.id,
        project_id=project.id,
        project_title=project.title,
        role_id=role.id,
        role_title=role.title,
        role_status=role.status,
        status=application.status,
        motivation=application.motivation,
        confirmed_hours=application.confirmed_hours,
        rejection_reason=application.rejection_reason,
        created_at=application.created_at,
        candidate_name=candidate.name,
        candidate_direction=profile.direction,
        candidate_hours_per_week=profile.hours_per_week,
        candidate_portfolio=profile.portfolio,
        candidate_skills=_candidate_skills(session, profile.id),
    )


def _application_rows(session: Session, *, project_id: int | None = None, profile_id: int | None = None):
    statement = (
        select(Application, ProjectRole, Project, SpecialistProfile, User)
        .join(ProjectRole, ProjectRole.id == Application.project_role_id)
        .join(Project, Project.id == ProjectRole.project_id)
        .join(SpecialistProfile, SpecialistProfile.id == Application.specialist_profile_id)
        .join(User, User.id == SpecialistProfile.user_id)
    )
    if project_id is not None:
        statement = statement.where(Project.id == project_id)
    if profile_id is not None:
        statement = statement.where(Application.specialist_profile_id == profile_id)
    return session.execute(statement.order_by(Application.created_at.desc(), Application.id.desc())).all()


@router.post("/roles/{role_id}/applications", response_model=ApplicationOut, status_code=201)
def create_application(
    role_id: int,
    body: ApplicationCreate,
    user: User = Depends(require_role("specialist")),
    session: Session = Depends(get_session),
    now: datetime = Depends(utc_now),
) -> ApplicationOut:
    role = session.get(ProjectRole, role_id)
    if role is None:
        raise NotFoundError()
    project = session.get(Project, role.project_id)
    if project is None:
        raise NotFoundError()
    if project.owner_id == user.id:
        raise RuleError("RULE_SELF_APPLICATION")
    if not _is_visible(project, now):
        raise RuleError("RULE_PROJECT_NOT_ACTIVE")
    if role.status != "open":
        raise RuleError("RULE_ROLE_CLOSED")

    profile = _profile(session, user.id)
    if profile is None:
        raise RuleError("RULE_PROFILE_REQUIRED")

    if session.scalar(
        select(TeamMember.id).where(
            TeamMember.project_role_id == role.id,
            TeamMember.specialist_profile_id == profile.id,
            TeamMember.status == "active",
        )
    ) is not None:
        raise RuleError("RULE_ALREADY_MEMBER")

    existing = session.scalar(
        select(Application)
        .where(
            Application.project_role_id == role.id,
            Application.specialist_profile_id == profile.id,
            Application.status.in_(ACTIVE_APPLICATION_STATUSES),
        )
        .order_by(Application.id.desc())
    )
    if existing is not None:
        raise RuleError(
            "RULE_DUPLICATE_APPLICATION",
            message=f"Вы уже откликнулись на эту роль. Текущий статус: {existing.status}.",
        )

    occupied = session.scalar(
        select(func.count(TeamMember.id)).where(
            TeamMember.project_role_id == role.id,
            TeamMember.status == "active",
        )
    ) or 0
    if occupied >= role.places:
        raise RuleError("RULE_ROLE_CLOSED")

    application = Application(
        specialist_profile_id=profile.id,
        project_role_id=role.id,
        motivation=body.motivation,
        confirmed_hours=body.confirmed_hours,
        status="sent",
    )
    session.add(application)
    try:
        session.flush()
        session.add(
            Notification(
                user_id=project.owner_id,
                project_id=project.id,
                application_id=application.id,
                type="application_received",
                message=f"{user.name} откликнулся на роль «{role.title}» в проекте «{project.title}».",
            )
        )
        session.commit()
    except IntegrityError:
        session.rollback()
        raise RuleError("RULE_DUPLICATE_APPLICATION") from None
    except SQLAlchemyError:
        session.rollback()
        raise SystemAppError("SYS_TRANSACTION_FAILED") from None
    return _application_out(session, application, role, project, profile, user)


@router.get("/me/applications", response_model=list[ApplicationOut])
def get_my_applications(
    user: User = Depends(require_role("specialist")),
    session: Session = Depends(get_session),
) -> list[ApplicationOut]:
    profile = _profile(session, user.id)
    if profile is None:
        return []
    return [
        _application_out(session, application, role, project, applicant_profile, candidate)
        for application, role, project, applicant_profile, candidate
        in _application_rows(session, profile_id=profile.id)
    ]


@router.get("/projects/{project_id}/applications", response_model=list[ApplicationOut])
def get_project_applications(
    project_id: int,
    user: User = Depends(require_role("founder")),
    session: Session = Depends(get_session),
) -> list[ApplicationOut]:
    project = session.get(Project, project_id)
    if project is None:
        raise NotFoundError()
    require_owner(project.owner_id, user)
    return [
        _application_out(session, application, role, item_project, profile, candidate)
        for application, role, item_project, profile, candidate
        in _application_rows(session, project_id=project_id)
    ]


@router.patch("/applications/{application_id}", response_model=ApplicationOut)
def decide_application(
    application_id: int,
    body: ApplicationDecision,
    user: User = Depends(require_role("founder")),
    session: Session = Depends(get_session),
    now: datetime = Depends(utc_now),
) -> ApplicationOut:
    application = session.scalar(
        select(Application).where(Application.id == application_id).with_for_update()
    )
    if application is None:
        raise NotFoundError()
    role = session.get(ProjectRole, application.project_role_id)
    if role is None:
        raise NotFoundError()
    project = session.get(Project, role.project_id)
    if project is None:
        raise NotFoundError()
    require_owner(project.owner_id, user)

    profile = session.get(SpecialistProfile, application.specialist_profile_id)
    candidate = session.get(User, profile.user_id) if profile else None
    if profile is None or candidate is None:
        raise NotFoundError()

    if application.status == body.status:
        return _application_out(session, application, role, project, profile, candidate)
    if application.status not in ("sent", "viewed", "postponed"):
        raise RuleError(
            "RULE_INVALID_STATUS_TRANSITION",
            message=f"Отклик уже обработан (статус: {application.status}).",
        )

    try:
        if body.status == "accepted":
            role = session.scalar(
                select(ProjectRole).where(ProjectRole.id == role.id).with_for_update()
            )
            if role is None or role.status != "open" or not _is_visible(project, now):
                raise RuleError("RULE_ROLE_CLOSED")
            already_member = session.scalar(
                select(TeamMember.id).where(
                    TeamMember.project_role_id == role.id,
                    TeamMember.specialist_profile_id == profile.id,
                    TeamMember.status == "active",
                )
            )
            if already_member is not None:
                raise RuleError("RULE_ALREADY_MEMBER")
            occupied = session.scalar(
                select(func.count(TeamMember.id)).where(
                    TeamMember.project_role_id == role.id,
                    TeamMember.status == "active",
                )
            ) or 0
            if occupied >= role.places:
                raise RuleError("RULE_ROLE_CLOSED")
            session.add(
                TeamMember(
                    project_id=project.id,
                    project_role_id=role.id,
                    specialist_profile_id=profile.id,
                    status="active",
                )
            )
            if occupied + 1 >= role.places:
                role.status = "closed"
            application.status = "accepted"
            application.rejection_reason = None
        else:
            application.status = "rejected"
            application.rejection_reason = (body.rejection_reason or "").strip() or None
        notification_type = "application_accepted" if body.status == "accepted" else "application_rejected"
        notification_message = (
            f"Ваша заявка на роль «{role.title}» в проекте «{project.title}» принята."
            if body.status == "accepted"
            else f"Ваша заявка на роль «{role.title}» в проекте «{project.title}» отклонена."
        )
        session.add(
            Notification(
                user_id=candidate.id,
                project_id=project.id,
                application_id=application.id,
                type=notification_type,
                message=notification_message,
            )
        )
        session.commit()
    except RuleError:
        session.rollback()
        raise
    except SQLAlchemyError:
        session.rollback()
        raise SystemAppError("SYS_TRANSACTION_FAILED") from None

    return _application_out(session, application, role, project, profile, candidate)

@router.get("/me/applications/inbox", response_model=list[ApplicationOut])
def get_founder_inbox(
    status: Literal["sent", "viewed", "postponed", "accepted", "rejected"] | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=50),
    user: User = Depends(require_role("founder")),
    session: Session = Depends(get_session),
) -> list[ApplicationOut]:
    """All applications across projects owned by the current founder."""
    statement = (
        select(Application, ProjectRole, Project, SpecialistProfile, User)
        .join(ProjectRole, ProjectRole.id == Application.project_role_id)
        .join(Project, Project.id == ProjectRole.project_id)
        .join(SpecialistProfile, SpecialistProfile.id == Application.specialist_profile_id)
        .join(User, User.id == SpecialistProfile.user_id)
        .where(Project.owner_id == user.id)
    )
    if status is not None:
        statement = statement.where(Application.status == status)
    rows = session.execute(
        statement.order_by(Application.created_at.desc(), Application.id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
    ).all()
    return [
        _application_out(session, application, role, project, profile, candidate)
        for application, role, project, profile, candidate in rows
    ]
