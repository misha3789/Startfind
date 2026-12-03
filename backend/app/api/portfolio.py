"""CRUD and public read access for specialist work samples."""
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ..access import get_session, require_role
from ..errors import NotFoundError, RuleError, SystemAppError
from ..models import PortfolioItem, SpecialistProfile, User

router = APIRouter(tags=["portfolio"])


class PortfolioItemIn(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    url: str = Field(min_length=9, max_length=2048)
    category: str | None = Field(default=None, max_length=80)

    @field_validator("title", "url", mode="before")
    @classmethod
    def trim_required(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("description", "category", mode="before")
    @classmethod
    def trim_optional(cls, value):
        if isinstance(value, str):
            return value.strip() or None
        return value

    @field_validator("url")
    @classmethod
    def require_https(cls, value: str) -> str:
        parsed = urlsplit(value)
        try:
            _ = parsed.port
        except ValueError as exc:
            raise ValueError("url must be a valid HTTPS URL") from exc
        if (
            parsed.scheme.lower() != "https"
            or not parsed.hostname
            or any(character.isspace() for character in value)
            or parsed.username is not None
            or parsed.password is not None
        ):
            raise ValueError("url must be a valid HTTPS URL")
        return value


class PortfolioItemOut(BaseModel):
    id: int
    title: str
    description: str | None
    url: str
    category: str | None


def _profile(session: Session, user_id: int) -> SpecialistProfile:
    profile = session.scalar(select(SpecialistProfile).where(SpecialistProfile.user_id == user_id))
    if profile is None:
        raise RuleError("RULE_PROFILE_REQUIRED")
    return profile


def _items(session: Session, profile_id: int) -> list[PortfolioItem]:
    return list(
        session.scalars(
            select(PortfolioItem)
            .where(PortfolioItem.specialist_profile_id == profile_id)
            .order_by(PortfolioItem.created_at.desc(), PortfolioItem.id.desc())
        )
    )


@router.get("/me/portfolio", response_model=list[PortfolioItemOut])
def get_my_portfolio(
    user: User = Depends(require_role("specialist")),
    session: Session = Depends(get_session),
) -> list[PortfolioItemOut]:
    profile = _profile(session, user.id)
    return [PortfolioItemOut.model_validate(item, from_attributes=True) for item in _items(session, profile.id)]


@router.post("/me/portfolio", response_model=PortfolioItemOut, status_code=201)
def add_portfolio_item(
    body: PortfolioItemIn,
    user: User = Depends(require_role("specialist")),
    session: Session = Depends(get_session),
) -> PortfolioItemOut:
    profile = _profile(session, user.id)
    item_count = session.scalar(
        select(func.count(PortfolioItem.id)).where(PortfolioItem.specialist_profile_id == profile.id)
    ) or 0
    if item_count >= 20:
        raise RuleError("RULE_PORTFOLIO_LIMIT_REACHED")
    item = PortfolioItem(
        specialist_profile_id=profile.id,
        title=body.title,
        description=body.description,
        url=body.url,
        category=body.category,
    )
    session.add(item)
    try:
        session.commit()
        session.refresh(item)
    except SQLAlchemyError:
        session.rollback()
        raise SystemAppError("SYS_TRANSACTION_FAILED") from None
    return PortfolioItemOut.model_validate(item, from_attributes=True)


@router.delete("/me/portfolio/{item_id}", status_code=204)
def delete_portfolio_item(
    item_id: int,
    user: User = Depends(require_role("specialist")),
    session: Session = Depends(get_session),
):
    profile = _profile(session, user.id)
    item = session.scalar(
        select(PortfolioItem).where(
            PortfolioItem.id == item_id,
            PortfolioItem.specialist_profile_id == profile.id,
        )
    )
    if item is None:
        raise NotFoundError()
    try:
        session.delete(item)
        session.commit()
    except SQLAlchemyError:
        session.rollback()
        raise SystemAppError("SYS_TRANSACTION_FAILED") from None
    return None
