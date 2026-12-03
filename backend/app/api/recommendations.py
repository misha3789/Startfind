"""Role-aware recommendations for specialists and startup founders."""
from collections import Counter

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..access import current_user, get_session
from ..errors import AccessError
from ..models import (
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
from .projects import _is_visible, utc_now

router = APIRouter(prefix="/me/recommendations", tags=["recommendations"])

_LEVEL = {"basic": 1, "confident": 2, "advanced": 3}
_LEVEL_WEIGHT = {"basic": 1, "confident": 2, "advanced": 3}


class ProjectRecommendation(BaseModel):
    project_id: int
    title: str
    description: str | None
    topic: str | None
    stage: str | None
    role_id: int
    role_title: str
    match_score: int
    matched_skills: list[str]
    missing_skills: list[str]
    hours_needed: int
    available_places: int


class SpecialistRecommendation(BaseModel):
    profile_id: int
    name: str
    direction: str | None
    hours_per_week: int
    portfolio: str | None
    match_score: int
    matched_skills: list[str]
    missing_skills: list[str]
    project_id: int
    project_title: str
    role_id: int
    role_title: str
    hours_needed: int


def _match(required: list[tuple[str, str]], candidate: dict[str, str], available_hours: int, needed_hours: int):
    if not required:
        return 0, [], []
    total_weight = sum(_LEVEL_WEIGHT[level] for _, level in required)
    earned = 0.0
    matched: list[str] = []
    missing: list[str] = []
    for name, required_level in required:
        candidate_level = candidate.get(name)
        if candidate_level is None:
            missing.append(name)
            continue
        required_rank = _LEVEL[required_level]
        candidate_rank = _LEVEL[candidate_level]
        earned += _LEVEL_WEIGHT[required_level] * min(candidate_rank / required_rank, 1.0)
        if candidate_rank >= required_rank:
            matched.append(name)
        else:
            missing.append(name)
    skill_score = earned / total_weight
    time_score = min(available_hours / needed_hours, 1.0) if needed_hours else 1.0
    return round(skill_score * 85 + time_score * 15), matched, missing


def _skills_by_profile(session: Session, profile_ids: list[int]) -> dict[int, dict[str, str]]:
    if not profile_ids:
        return {}
    rows = session.execute(
        select(SpecialistSkill.profile_id, Skill.name, SpecialistSkill.level)
        .join(Skill, Skill.id == SpecialistSkill.skill_id)
        .where(SpecialistSkill.profile_id.in_(profile_ids))
    ).all()
    result: dict[int, dict[str, str]] = {}
    for profile_id, name, level in rows:
        result.setdefault(profile_id, {})[name] = level
    return result


def _required_by_role(session: Session, role_ids: list[int]) -> dict[int, list[tuple[str, str]]]:
    if not role_ids:
        return {}
    rows = session.execute(
        select(RoleSkill.project_role_id, Skill.name, RoleSkill.required_level)
        .join(Skill, Skill.id == RoleSkill.skill_id)
        .where(RoleSkill.project_role_id.in_(role_ids))
    ).all()
    result: dict[int, list[tuple[str, str]]] = {}
    for role_id, name, level in rows:
        result.setdefault(role_id, []).append((name, level))
    return result


def _active_member_counts(session: Session, role_ids: list[int]) -> Counter:
    if not role_ids:
        return Counter()
    rows = session.execute(
        select(TeamMember.project_role_id, TeamMember.id)
        .where(TeamMember.project_role_id.in_(role_ids), TeamMember.status == "active")
    ).all()
    return Counter(role_id for role_id, _ in rows)


@router.get("/projects", response_model=list[ProjectRecommendation])
def recommend_projects(
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
    now=Depends(utc_now),
) -> list[ProjectRecommendation]:
    """Rank open project roles for the current specialist by skills and weekly availability."""
    if "specialist" not in set(session.scalars(select(UserRole.role).where(UserRole.user_id == user.id))):
        raise AccessError("ACCESS_ROLE_REQUIRED")
    profile = session.scalar(select(SpecialistProfile).where(SpecialistProfile.user_id == user.id))
    if profile is None:
        return []
    candidate_skills = _skills_by_profile(session, [profile.id]).get(profile.id, {})
    if not candidate_skills or profile.hours_per_week <= 0:
        return []

    rows = session.execute(
        select(Project, ProjectRole)
        .join(ProjectRole, ProjectRole.project_id == Project.id)
        .where(
            Project.status == "active",
            Project.recruitment_status == "open",
            Project.owner_id != user.id,
            ProjectRole.status == "open",
        )
        .order_by(Project.last_activity_confirmation.desc(), Project.id.desc())
        .limit(500)
    ).all()
    visible_rows = [(project, role) for project, role in rows if _is_visible(project, now)]
    role_ids = [role.id for _, role in visible_rows]
    required = _required_by_role(session, role_ids)
    member_counts = _active_member_counts(session, role_ids)

    best_by_project: dict[int, ProjectRecommendation] = {}
    for project, role in visible_rows:
        needed = required.get(role.id, [])
        if not needed:
            continue
        available_places = max(role.places - member_counts[role.id], 0)
        if available_places <= 0:
            continue
        score, matched, missing = _match(needed, candidate_skills, profile.hours_per_week, role.hours_per_week)
        if not matched:
            continue
        item = ProjectRecommendation(
            project_id=project.id,
            title=project.title,
            description=project.description,
            topic=project.topic,
            stage=project.stage,
            role_id=role.id,
            role_title=role.title,
            match_score=score,
            matched_skills=matched,
            missing_skills=missing,
            hours_needed=role.hours_per_week,
            available_places=available_places,
        )
        current = best_by_project.get(project.id)
        if current is None or item.match_score > current.match_score:
            best_by_project[project.id] = item
    return sorted(best_by_project.values(), key=lambda item: (-item.match_score, item.project_id))[:20]


@router.get("/specialists", response_model=list[SpecialistRecommendation])
def recommend_specialists(
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
    now=Depends(utc_now),
) -> list[SpecialistRecommendation]:
    """Recommend specialists for the founder's currently open roles."""
    if "founder" not in set(session.scalars(select(UserRole.role).where(UserRole.user_id == user.id))):
        raise AccessError("ACCESS_ROLE_REQUIRED")

    projects = list(
        session.scalars(
            select(Project).where(
                Project.owner_id == user.id,
                Project.status == "active",
                Project.recruitment_status == "open",
            )
        )
    )
    visible_projects = [project for project in projects if _is_visible(project, now)]
    project_by_id = {project.id: project for project in visible_projects}
    if not project_by_id:
        return []

    roles = list(
        session.scalars(
            select(ProjectRole).where(
                ProjectRole.project_id.in_(project_by_id),
                ProjectRole.status == "open",
            )
        )
    )
    if not roles:
        return []
    role_ids = [role.id for role in roles]
    required = _required_by_role(session, role_ids)
    member_counts = _active_member_counts(session, role_ids)
    role_by_id = {role.id: role for role in roles}

    profile_rows = session.execute(
        select(SpecialistProfile, User)
        .join(User, User.id == SpecialistProfile.user_id)
        .join(UserRole, UserRole.user_id == User.id)
        .where(UserRole.role == "specialist", User.status == "active", User.id != user.id)
        .order_by(SpecialistProfile.updated_at.desc())
        .limit(500)
    ).all()
    profiles = [profile for profile, _ in profile_rows]
    skills_by_profile = _skills_by_profile(session, [profile.id for profile in profiles])

    best_by_profile: dict[int, SpecialistRecommendation] = {}
    for profile, candidate in profile_rows:
        candidate_skills = skills_by_profile.get(profile.id, {})
        if not candidate_skills or profile.hours_per_week <= 0:
            continue
        for role in roles:
            needed = required.get(role.id, [])
            if not needed or max(role.places - member_counts[role.id], 0) <= 0:
                continue
            score, matched, missing = _match(needed, candidate_skills, profile.hours_per_week, role.hours_per_week)
            if not matched:
                continue
            project = project_by_id[role.project_id]
            item = SpecialistRecommendation(
                profile_id=profile.id,
                name=candidate.name,
                direction=profile.direction,
                hours_per_week=profile.hours_per_week,
                portfolio=profile.portfolio,
                match_score=score,
                matched_skills=matched,
                missing_skills=missing,
                project_id=project.id,
                project_title=project.title,
                role_id=role.id,
                role_title=role.title,
                hours_needed=role.hours_per_week,
            )
            current = best_by_profile.get(profile.id)
            if current is None or item.match_score > current.match_score:
                best_by_profile[profile.id] = item
    return sorted(best_by_profile.values(), key=lambda item: (-item.match_score, item.profile_id))[:20]
