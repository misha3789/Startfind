"""Public specialist discovery for startup founders."""
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..access import get_session, require_role
from ..errors import NotFoundError
from ..models import PortfolioItem, Skill, SpecialistProfile, SpecialistSkill, User

router = APIRouter(prefix="/catalog/specialists", tags=["specialists"])


class SkillPublicOut(BaseModel):
    id: int
    name: str
    direction: str
    level: str


class SpecialistPublicOut(BaseModel):
    profile_id: int
    name: str
    direction: str | None
    hours_per_week: int
    portfolio: str | None
    skills: list[SkillPublicOut]
    portfolio_items: list[dict]


def _specialist_out(session: Session, profile: SpecialistProfile, user: User) -> SpecialistPublicOut:
    rows = session.execute(
        select(SpecialistSkill, Skill)
        .join(Skill, Skill.id == SpecialistSkill.skill_id)
        .where(SpecialistSkill.profile_id == profile.id)
        .order_by(Skill.direction, Skill.name)
    )
    return SpecialistPublicOut(
        profile_id=profile.id,
        name=user.name,
        direction=profile.direction,
        hours_per_week=profile.hours_per_week,
        portfolio=profile.portfolio,
        portfolio_items=[
            {
                "id": item.id,
                "title": item.title,
                "description": item.description,
                "url": item.url,
                "category": item.category,
            }
            for item in session.scalars(
                select(PortfolioItem)
                .where(PortfolioItem.specialist_profile_id == profile.id)
                .order_by(PortfolioItem.created_at.desc(), PortfolioItem.id.desc())
            )
        ],
        skills=[
            SkillPublicOut(
                id=relation.skill_id,
                name=skill.name,
                direction=skill.direction,
                level=relation.level,
            )
            for relation, skill in rows
        ],
    )


def _pattern(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


@router.get("", response_model=list[SpecialistPublicOut])
def list_specialists(
    query: Annotated[str | None, Query(max_length=100)] = None,
    direction: Annotated[str | None, Query(max_length=255)] = None,
    skill_id: Annotated[int | None, Query(ge=1)] = None,
    min_hours: Annotated[int | None, Query(ge=0, le=40)] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
    user: User = Depends(require_role("founder")),
    session: Session = Depends(get_session),
) -> list[SpecialistPublicOut]:
    """Search active specialist profiles without exposing Telegram identifiers."""
    statement = select(SpecialistProfile, User).join(User, User.id == SpecialistProfile.user_id)
    if direction and direction.strip():
        statement = statement.where(SpecialistProfile.direction.ilike(
            f"%{_pattern(direction.strip())}%", escape="\\"
        ))
    if min_hours is not None:
        statement = statement.where(SpecialistProfile.hours_per_week >= min_hours)
    if skill_id is not None:
        skill_exists = (
            select(SpecialistSkill.id)
            .where(
                SpecialistSkill.profile_id == SpecialistProfile.id,
                SpecialistSkill.skill_id == skill_id,
            )
            .exists()
        )
        statement = statement.where(skill_exists)
    if query and query.strip():
        pattern = f"%{_pattern(query.strip())}%"
        skill_match = (
            select(SpecialistSkill.id)
            .join(Skill, Skill.id == SpecialistSkill.skill_id)
            .where(
                SpecialistSkill.profile_id == SpecialistProfile.id,
                Skill.name.ilike(pattern, escape="\\"),
            )
            .exists()
        )
        statement = statement.where(
            or_(
                User.name.ilike(pattern, escape="\\"),
                SpecialistProfile.direction.ilike(pattern, escape="\\"),
                skill_match,
            )
        )
    rows = session.execute(
        statement.order_by(SpecialistProfile.updated_at.desc(), SpecialistProfile.id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
    ).all()
    return [_specialist_out(session, profile, candidate) for profile, candidate in rows]


@router.get("/{profile_id}", response_model=SpecialistPublicOut)
def get_specialist(
    profile_id: int,
    user: User = Depends(require_role("founder")),
    session: Session = Depends(get_session),
) -> SpecialistPublicOut:
    row = session.execute(
        select(SpecialistProfile, User)
        .join(User, User.id == SpecialistProfile.user_id)
        .where(SpecialistProfile.id == profile_id)
    ).first()
    if row is None:
        raise NotFoundError()
    profile, candidate = row
    return _specialist_out(session, profile, candidate)
