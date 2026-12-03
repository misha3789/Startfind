"""MVP specialist profile and account deletion endpoints."""
from typing import Literal
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import delete, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ..access import current_user, get_session, require_role
from ..errors import RuleError, SystemAppError, ValidationAppError
from ..models import Skill, SpecialistProfile, SpecialistSkill, User

router = APIRouter()
SkillLevel = Literal["basic", "confident", "advanced"]


class ProfileSkill(BaseModel):
    skill_id: int
    level: SkillLevel


class ProfileSkillOut(ProfileSkill):
    name: str


class ProfileData(BaseModel):
    direction: str = Field(min_length=1)
    skills: list[ProfileSkill] = Field(min_length=1)
    hours_per_week: int = Field(ge=0, le=40)
    portfolio: str | None = Field(default=None, max_length=2048)

    @field_validator("portfolio", mode="before")
    @classmethod
    def normalize_portfolio(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not isinstance(value, str):
            return value
        value = value.strip()
        return value or None

    @field_validator("portfolio")
    @classmethod
    def require_https_portfolio_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        parsed = urlsplit(value)
        try:
            _ = parsed.port
        except ValueError as exc:
            raise ValueError("portfolio must be a valid HTTPS URL") from exc
        if (
            parsed.scheme.lower() != "https"
            or not parsed.hostname
            or any(character.isspace() for character in value)
            or parsed.username is not None
            or parsed.password is not None
        ):
            raise ValueError("portfolio must be a valid HTTPS URL")
        return value

    @field_validator("direction")
    @classmethod
    def normalize_direction(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("direction must contain non-whitespace characters")
        return value


class ProfileDataOut(BaseModel):
    direction: str
    skills: list[ProfileSkillOut]
    hours_per_week: int
    portfolio: str | None



def _profile(session: Session, user_id: int) -> SpecialistProfile | None:
    return session.scalar(select(SpecialistProfile).where(SpecialistProfile.user_id == user_id))


def _profile_out(session: Session, profile: SpecialistProfile) -> ProfileDataOut:
    statement = (
        select(SpecialistSkill, Skill.name)
        .join(Skill, SpecialistSkill.skill_id == Skill.id)
        .where(SpecialistSkill.profile_id == profile.id)
        .order_by(SpecialistSkill.skill_id)
    )
    skills = [
        ProfileSkillOut(skill_id=item.skill_id, level=item.level, name=name)
        for item, name in session.execute(statement)
    ]
    return ProfileDataOut(
        direction=profile.direction or "",
        skills=skills,
        hours_per_week=profile.hours_per_week,
        portfolio=profile.portfolio,
    )


@router.put("/me/profile", response_model=ProfileDataOut)
def save_profile(
    body: ProfileData,
    user: User = Depends(require_role("specialist")),
    session: Session = Depends(get_session),
) -> ProfileDataOut:
    catalog_directions = list(
        session.scalars(select(Skill.direction).distinct().order_by(Skill.direction))
    )
    canonical_direction = next(
        (direction for direction in catalog_directions if direction.casefold() == body.direction.casefold()),
        None,
    )
    if canonical_direction is None:
        raise ValidationAppError(
            "VAL_FILTER",
            fields=[{"field": "direction", "issue": "not_in_catalog"}],
        )
    body.direction = canonical_direction

    skill_ids = [item.skill_id for item in body.skills]
    if len(skill_ids) != len(set(skill_ids)):
        raise ValidationAppError(fields=[{"field": "skills", "issue": "duplicate_skill"}])

    existing_skill_ids = set(session.scalars(select(Skill.id).where(Skill.id.in_(skill_ids))))
    missing = sorted(set(skill_ids) - existing_skill_ids)
    if missing:
        raise ValidationAppError(
            "VAL_SKILL_NOT_IN_CATALOG",
            fields=[{"field": "skills", "issue": "unknown_skill", "skill_ids": missing}],
        )

    try:
        profile = _profile(session, user.id)
        if profile is None:
            profile = SpecialistProfile(user_id=user.id)
            session.add(profile)
            session.flush()

        profile.direction = body.direction
        profile.hours_per_week = body.hours_per_week
        profile.portfolio = body.portfolio
        session.execute(delete(SpecialistSkill).where(SpecialistSkill.profile_id == profile.id))
        session.add_all(
            SpecialistSkill(profile_id=profile.id, skill_id=item.skill_id, level=item.level)
            for item in body.skills
        )
        session.commit()
    except SQLAlchemyError:
        session.rollback()
        raise SystemAppError("SYS_TRANSACTION_FAILED") from None

    return _profile_out(session, profile)


@router.get("/me/profile", response_model=ProfileDataOut)
def get_profile(
    user: User = Depends(require_role("specialist")),
    session: Session = Depends(get_session),
) -> ProfileDataOut:
    profile = _profile(session, user.id)
    if profile is None:
        raise RuleError("RULE_PROFILE_REQUIRED")
    return _profile_out(session, profile)


@router.delete("/me", status_code=204)
def delete_me(
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> Response:
    try:
        session.delete(user)
        session.commit()
    except SQLAlchemyError:
        session.rollback()
        raise SystemAppError("SYS_TRANSACTION_FAILED") from None
    return Response(status_code=204)
