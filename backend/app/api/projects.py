"""MVP project creation, editing, publication and freshness endpoints."""
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, StringConstraints, field_validator
from sqlalchemy import delete, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from ..access import current_user, get_session, require_owner, require_role
from ..errors import NotFoundError, RuleError, SystemAppError, ValidationAppError
from ..models import Application, Project, ProjectRole, RoleSkill, Skill, TeamMember, User

router = APIRouter()
SkillLevel = Literal["basic", "confident", "advanced"]
RequiredName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=255)]
ProjectDescription = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)
]
RoleTasks = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
FRESH_FOR = timedelta(days=14)
VISIBLE_FOR = timedelta(days=15)
PROJECT_GRAPH_OPTIONS = (
    selectinload(Project.roles)
    .selectinload(ProjectRole.role_skills)
    .joinedload(RoleSkill.skill),
)


def utc_now() -> datetime:
    """Clock dependency overridden by boundary tests."""
    return datetime.now(UTC)


class RoleSkillData(BaseModel):
    skill_id: int
    required_level: SkillLevel


class ProjectRoleData(BaseModel):
    title: RequiredName
    tasks: RoleTasks | None = None
    hours_per_week: int = Field(ge=1, le=40)
    places: int = Field(ge=1, le=100)
    skills: list[RoleSkillData] = Field(default_factory=list)


class ProjectRolePatchData(ProjectRoleData):
    """PATCH input; id preserves the identity of an existing role."""

    id: int | None = Field(default=None, gt=0)


class ProjectCreate(BaseModel):
    title: RequiredName
    description: ProjectDescription | None = None
    topic: ShortText | None = None
    stage: ShortText | None = None
    roles: list[ProjectRoleData] = Field(default_factory=list)


class ProjectPatch(BaseModel):
    title: RequiredName | None = None
    description: ProjectDescription | None = None
    topic: ShortText | None = None
    stage: ShortText | None = None
    roles: list[ProjectRolePatchData] | None = None

    @field_validator("title")
    @classmethod
    def title_cannot_be_null(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("title cannot be null")
        return value


class RoleSkillOut(RoleSkillData):
    name: str


class ProjectRoleOut(BaseModel):
    id: int
    title: str
    tasks: str | None
    hours_per_week: int
    places: int
    status: str
    skills: list[RoleSkillOut]


class ProjectOut(BaseModel):
    id: int
    owner_id: int
    title: str
    description: str | None
    topic: str | None
    stage: str | None
    status: str
    recruitment_status: str
    last_activity_confirmation: datetime | None
    confirmation_required: bool
    roles: list[ProjectRoleOut]


def _project(session: Session, project_id: int) -> Project:
    project = session.get(Project, project_id)
    if project is None:
        raise NotFoundError()
    return project


def _project_with_details(session: Session, project_id: int) -> Project:
    project = session.scalar(
        select(Project)
        .where(Project.id == project_id)
        .options(*PROJECT_GRAPH_OPTIONS)
        .execution_options(populate_existing=True)
    )
    if project is None:
        raise NotFoundError()
    return project


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def _is_visible(project: Project, now: datetime) -> bool:
    if project.status != "active" or project.recruitment_status != "open":
        return False
    confirmed = project.last_activity_confirmation
    return confirmed is not None and _as_utc(now) < _as_utc(confirmed) + VISIBLE_FOR


def _confirmation_required(project: Project, now: datetime) -> bool:
    confirmed = project.last_activity_confirmation
    return bool(confirmed and _as_utc(now) >= _as_utc(confirmed) + FRESH_FOR)


def _validate_roles(
    session: Session,
    roles: list[ProjectRoleData | ProjectRolePatchData],
) -> None:
    skill_ids: list[int] = []
    for index, role in enumerate(roles):
        role_skill_ids = [item.skill_id for item in role.skills]
        if len(role_skill_ids) != len(set(role_skill_ids)):
            raise ValidationAppError(
                fields=[{"field": f"roles.{index}.skills", "issue": "duplicate_skill"}]
            )
        skill_ids.extend(role_skill_ids)
    existing = set(session.scalars(select(Skill.id).where(Skill.id.in_(set(skill_ids))))) if skill_ids else set()
    missing = sorted(set(skill_ids) - existing)
    if missing:
        raise ValidationAppError(
            "VAL_SKILL_NOT_IN_CATALOG",
            fields=[{"field": "roles.skills", "issue": "unknown_skill", "skill_ids": missing}],
        )


def _replace_roles(
    session: Session,
    project: Project,
    roles: list[ProjectRoleData | ProjectRolePatchData],
) -> None:
    """Apply a complete role list without changing retained role IDs.

    Clients may send IDs for existing roles. A legacy payload without IDs is
    matched by current order for backwards compatibility; extra roles are
    created and only trailing roles are treated as removals.
    """
    existing_roles = list(
        session.scalars(
            select(ProjectRole).where(ProjectRole.project_id == project.id).order_by(ProjectRole.id)
        )
    )
    existing_by_id = {role.id: role for role in existing_roles}
    supplied_ids = [item.id for item in roles if getattr(item, "id", None) is not None]
    if len(supplied_ids) != len(set(supplied_ids)):
        raise ValidationAppError(
            fields=[{"field": "roles.id", "issue": "duplicate_role_id"}]
        )
    unknown_ids = sorted(set(supplied_ids) - set(existing_by_id))
    if unknown_ids:
        raise ValidationAppError(
            fields=[{"field": "roles.id", "issue": "role_not_in_project", "role_ids": unknown_ids}]
        )

    if supplied_ids:
        kept_ids = set(supplied_ids)
        planned_roles = [
            (existing_by_id[item.id] if item.id is not None else None, item)
            for item in roles
        ]
        removed_roles = [role for role in existing_roles if role.id not in kept_ids]
    else:
        planned_roles = [
            (existing_roles[index] if index < len(existing_roles) else None, item)
            for index, item in enumerate(roles)
        ]
        removed_roles = existing_roles[len(roles):]

    removed_ids = [role.id for role in removed_roles]
    if removed_ids:
        # Lock parent rows so a concurrent FK insert cannot race the
        # reference checks and turn the final DELETE into a cascading loss.
        session.scalars(
            select(ProjectRole.id)
            .where(ProjectRole.id.in_(removed_ids))
            .with_for_update()
        ).all()
        has_members = session.scalar(
            select(TeamMember.id).where(TeamMember.project_role_id.in_(removed_ids)).limit(1)
        )
        if has_members is not None:
            raise RuleError("RULE_ROLE_HAS_MEMBERS")
        has_applications = session.scalar(
            select(Application.id).where(Application.project_role_id.in_(removed_ids)).limit(1)
        )
        if has_applications is not None:
            raise RuleError("RULE_ROLE_HAS_APPLICATIONS")

    for role, item in planned_roles:
        if role is None:
            role = ProjectRole(
                project_id=project.id,
                title=item.title,
                tasks=item.tasks,
                hours_per_week=item.hours_per_week,
                places=item.places,
            )
            session.add(role)
            session.flush()
        else:
            role.title = item.title
            role.tasks = item.tasks
            role.hours_per_week = item.hours_per_week
            role.places = item.places
        session.execute(delete(RoleSkill).where(RoleSkill.project_role_id == role.id))
        session.add_all(
            RoleSkill(project_role_id=role.id, skill_id=skill.skill_id, required_level=skill.required_level)
            for skill in item.skills
        )

    for role in removed_roles:
        session.execute(delete(RoleSkill).where(RoleSkill.project_role_id == role.id))
        session.delete(role)


def _project_out(project: Project, now: datetime) -> ProjectOut:
    """Serialize an eagerly loaded project graph without issuing SQL per role."""
    role_outputs = []
    for role in project.roles:
        role_outputs.append(
            ProjectRoleOut(
                id=role.id,
                title=role.title,
                tasks=role.tasks,
                hours_per_week=role.hours_per_week,
                places=role.places,
                status=role.status,
                skills=[
                    RoleSkillOut(
                        skill_id=item.skill_id,
                        required_level=item.required_level,
                        name=item.skill.name,
                    )
                    for item in role.role_skills
                ],
            )
        )
    return ProjectOut(
        id=project.id,
        owner_id=project.owner_id,
        title=project.title,
        description=project.description,
        topic=project.topic,
        stage=project.stage,
        status=project.status,
        recruitment_status=project.recruitment_status,
        last_activity_confirmation=(
            _as_utc(project.last_activity_confirmation) if project.last_activity_confirmation else None
        ),
        confirmation_required=_confirmation_required(project, now),
        roles=role_outputs,
    )


def _save(session: Session) -> None:
    try:
        session.commit()
    except SQLAlchemyError:
        session.rollback()
        raise SystemAppError("SYS_TRANSACTION_FAILED") from None


@router.post("/projects", response_model=ProjectOut, status_code=201)
def create_project(
    body: ProjectCreate,
    user: User = Depends(require_role("founder")),
    session: Session = Depends(get_session),
    now: datetime = Depends(utc_now),
) -> ProjectOut:
    _validate_roles(session, body.roles)
    try:
        project = Project(
            owner_id=user.id,
            title=body.title,
            description=body.description,
            topic=body.topic,
            stage=body.stage,
        )
        session.add(project)
        session.flush()
        _replace_roles(session, project, body.roles)
        session.commit()
    except SQLAlchemyError:
        session.rollback()
        raise SystemAppError("SYS_TRANSACTION_FAILED") from None
    return _project_out(_project_with_details(session, project.id), now)


@router.patch("/projects/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int,
    body: ProjectPatch,
    user: User = Depends(require_role("founder")),
    session: Session = Depends(get_session),
    now: datetime = Depends(utc_now),
) -> ProjectOut:
    project = _project(session, project_id)
    require_owner(project.owner_id, user)
    if body.roles is not None:
        _validate_roles(session, body.roles)
    try:
        for field in ("title", "description", "topic", "stage"):
            if field in body.model_fields_set:
                setattr(project, field, getattr(body, field))
        if body.roles is not None:
            _replace_roles(session, project, body.roles)
        session.commit()
    except (RuleError, ValidationAppError):
        session.rollback()
        raise
    except SQLAlchemyError:
        session.rollback()
        raise SystemAppError("SYS_TRANSACTION_FAILED") from None
    return _project_out(_project_with_details(session, project.id), now)


def _ensure_publishable(session: Session, project: Project) -> None:
    roles = list(session.scalars(select(ProjectRole).where(ProjectRole.project_id == project.id)))
    required_text = (project.description, project.topic, project.stage)
    if any(not value or not value.strip() for value in required_text) or not roles:
        raise ValidationAppError("VAL_PROJECT_INCOMPLETE")
    role_ids = [role.id for role in roles]
    roles_with_skills = set(
        session.scalars(select(RoleSkill.project_role_id).where(RoleSkill.project_role_id.in_(role_ids)))
    )
    if any(role.id not in roles_with_skills for role in roles):
        raise ValidationAppError("VAL_ROLE_WITHOUT_SKILLS")


@router.post("/projects/{project_id}/publish", response_model=ProjectOut)
def publish_project(
    project_id: int,
    user: User = Depends(require_role("founder")),
    session: Session = Depends(get_session),
    now: datetime = Depends(utc_now),
) -> ProjectOut:
    project = _project(session, project_id)
    require_owner(project.owner_id, user)
    _ensure_publishable(session, project)
    if project.status == "draft":
        project.status = "active"
        project.recruitment_status = "open"
        project.last_activity_confirmation = now
        _save(session)
    elif project.status != "active" or project.recruitment_status != "open":
        raise RuleError("RULE_PROJECT_NOT_ACTIVE")
    return _project_out(_project_with_details(session, project.id), now)


@router.get("/projects/{project_id}", response_model=ProjectOut)
def get_project(
    project_id: int,
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
    now: datetime = Depends(utc_now),
) -> ProjectOut:
    project = _project(session, project_id)
    if project.owner_id != user.id and not _is_visible(project, now):
        raise NotFoundError()
    return _project_out(_project_with_details(session, project.id), now)


@router.get("/me/projects", response_model=list[ProjectOut])
def get_my_projects(
    user: User = Depends(require_role("founder")),
    session: Session = Depends(get_session),
    now: datetime = Depends(utc_now),
) -> list[ProjectOut]:
    projects = session.scalars(
        select(Project)
        .where(Project.owner_id == user.id)
        .options(*PROJECT_GRAPH_OPTIONS)
        .order_by(Project.id.desc())
    )
    return [_project_out(project, now) for project in projects]


@router.delete("/projects/{project_id}", status_code=204)
def delete_project(
    project_id: int,
    user: User = Depends(require_role("founder")),
    session: Session = Depends(get_session),
):
    """Delete a project owned by the current founder, including its related project data."""
    project = _project(session, project_id)
    require_owner(project.owner_id, user)
    try:
        session.delete(project)
        session.commit()
    except SQLAlchemyError:
        session.rollback()
        raise SystemAppError("SYS_TRANSACTION_FAILED") from None
    return None


@router.post("/projects/{project_id}/confirm", response_model=ProjectOut)
def confirm_project(
    project_id: int,
    user: User = Depends(require_role("founder")),
    session: Session = Depends(get_session),
    now: datetime = Depends(utc_now),
) -> ProjectOut:
    project = _project(session, project_id)
    require_owner(project.owner_id, user)
    if project.status != "active" or project.recruitment_status != "open":
        raise RuleError("RULE_PROJECT_NOT_ACTIVE")
    project.last_activity_confirmation = now
    _save(session)
    return _project_out(_project_with_details(session, project.id), now)
