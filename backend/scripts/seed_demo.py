"""Seed predictable demo users, specialist profiles, and projects.

Run from the backend directory after loading the skills catalog:
    python -m scripts.seed_skills
    python -m scripts.seed_demo --dry-run
    python -m scripts.seed_demo

The script owns only users in a reserved negative telegram_id range whose names
carry the [ДЕМО] prefix, plus projects whose [ДЕМО]-prefixed names belong to
those users. It never deletes unrelated users or projects.
"""
from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import delete, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import make_engine, make_session_factory
from app.models import Project, ProjectRole, RoleSkill, Skill, SpecialistProfile, SpecialistSkill, User, UserRole

DEMO_NAME_PREFIX = "[ДЕМО]"
# Telegram user IDs are positive in production. This reserved negative range
# cannot collide with real Telegram accounts and is checked before any writes.
DEMO_TELEGRAM_ID_START = -900_000_000_000_020
DEMO_USER_COUNT = 20
DEMO_TELEGRAM_ID_END = DEMO_TELEGRAM_ID_START + DEMO_USER_COUNT - 1
DEMO_DIRECTIONS = ("Разработка", "Дизайн", "Маркетинг", "Аналитика")
SKILL_LEVELS = ("basic", "confident", "advanced")
PROFILE_HOURS = (4, 8, 12, 16, 20, 6, 10, 14, 18, 24, 4, 12, 16, 8, 20, 10, 14, 18, 6, 24)

DEMO_PEOPLE = (
    "Анна Кузнецова",
    "Илья Смирнов",
    "София Волкова",
    "Максим Орлов",
    "Ева Морозова",
    "Артём Соколов",
    "Дарья Павлова",
    "Марк Фёдоров",
    "Алиса Никитина",
    "Тимур Егоров",
    "Полина Захарова",
    "Лев Андреев",
    "Вера Романова",
    "Кирилл Михайлов",
    "Мила Фролова",
    "Никита Васильев",
    "Елизавета Белова",
    "Глеб Новиков",
    "Ксения Тарасова",
    "Роман Ковалёв",
)


@dataclass(frozen=True)
class DemoRoleSpec:
    title: str
    tasks: str
    direction: str
    hours_per_week: int


@dataclass(frozen=True)
class DemoProjectSpec:
    title: str
    description: str
    topic: str
    stage: str
    roles: tuple[DemoRoleSpec, ...]


DEMO_PROJECTS = (
    DemoProjectSpec(
        title="Сервис образовательных мероприятий",
        description="Демо-проект для планирования и публикации небольших образовательных событий.",
        topic="Образование и мероприятия",
        stage="MVP",
        roles=(
            DemoRoleSpec("Backend-разработчик", "Подготовить API и структуру хранения событий.", "Разработка", 12),
            DemoRoleSpec("UI/UX-дизайнер", "Проработать пользовательские сценарии и макеты.", "Дизайн", 8),
            DemoRoleSpec("Контент-менеджер", "Подготовить описания и карточки мероприятий.", "Маркетинг", 6),
        ),
    ),
    DemoProjectSpec(
        title="Планировщик командных задач",
        description="Демо-проект для распределения задач и отслеживания командного прогресса.",
        topic="Управление задачами и продуктивность",
        stage="Прототип",
        roles=(
            DemoRoleSpec("Frontend-разработчик", "Собрать интерфейс доски задач.", "Разработка", 12),
            DemoRoleSpec("Продуктовый аналитик", "Описать метрики и события продукта.", "Аналитика", 8),
            DemoRoleSpec("SMM-специалист", "Подготовить план информационного запуска.", "Маркетинг", 6),
        ),
    ),
    DemoProjectSpec(
        title="Платформа обмена книгами",
        description="Демо-проект каталога книг и сообщества читателей.",
        topic="Книги и культура чтения",
        stage="Пилот",
        roles=(
            DemoRoleSpec("Продуктовый дизайнер", "Продумать навигацию каталога и карточку книги.", "Дизайн", 10),
            DemoRoleSpec("Интеграционный разработчик", "Реализовать обмен данными между сервисами.", "Разработка", 16),
            DemoRoleSpec("Маркетинговый аналитик", "Исследовать интерес к категориям каталога.", "Аналитика", 8),
        ),
    ),
    DemoProjectSpec(
        title="Каталог городских инициатив",
        description="Демо-проект для сбора и представления общественных инициатив.",
        topic="Городские и общественные инициативы",
        stage="Развитие",
        roles=(
            DemoRoleSpec("SEO-специалист", "Подготовить структуру и поисковые описания страниц.", "Маркетинг", 8),
            DemoRoleSpec("Аналитик данных", "Сформировать отчёты по активности каталога.", "Аналитика", 12),
            DemoRoleSpec("QA-инженер", "Составить проверки пользовательских сценариев.", "Разработка", 10),
        ),
    ),
    DemoProjectSpec(
        title="Сервис бронирования мастер-классов",
        description="Демо-проект для поиска мастер-классов и управления расписанием.",
        topic="Обучение и мастер-классы",
        stage="MVP",
        roles=(
            DemoRoleSpec("UX-исследователь", "Проверить понятность поиска и бронирования.", "Дизайн", 8),
            DemoRoleSpec("Специалист по продвижению", "Подготовить кампанию для тестового запуска.", "Маркетинг", 10),
            DemoRoleSpec(
                "Автоматизатор тестирования",
                "Подготовить набор проверок ключевых сценариев.",
                "Разработка",
                12,
            ),
        ),
    ),
)


class SeedDemoError(Exception):
    """Raised when demo data cannot be seeded safely."""


def is_demo_user(user: User) -> bool:
    """Current demo marker; replace this predicate with user.is_demo after its migration."""
    return (
        DEMO_TELEGRAM_ID_START <= user.telegram_id <= DEMO_TELEGRAM_ID_END
        and user.name.startswith(f"{DEMO_NAME_PREFIX} ")
    )


def _skills_by_direction(session: Session) -> dict[str, list[Skill]]:
    skills = list(session.scalars(select(Skill).order_by(Skill.direction, Skill.name)))
    grouped: dict[str, list[Skill]] = {direction: [] for direction in DEMO_DIRECTIONS}
    for skill in skills:
        if skill.direction in grouped:
            grouped[skill.direction].append(skill)

    missing = [direction for direction, items in grouped.items() if len(items) < 2]
    if missing:
        formatted = ", ".join(missing)
        raise SeedDemoError(
            "для демо-профилей и ролей нужны как минимум два навыка в каждом направлении; "
            f"проверьте каталог: {formatted}"
        )
    return grouped


def _validate_reserved_users(session: Session) -> dict[int, User]:
    users = list(
        session.scalars(
            select(User).where(
                User.telegram_id.between(DEMO_TELEGRAM_ID_START, DEMO_TELEGRAM_ID_END)
            )
        )
    )
    for user in users:
        if not is_demo_user(user):
            raise SeedDemoError(
                "зарезервированный telegram_id уже занят записью без демо-маркера; "
                "ничего не изменено"
            )
    return {user.telegram_id: user for user in users}


def _ensure_user_role(session: Session, user: User, role: str, stats: dict[str, int]) -> None:
    existing = session.scalar(
        select(UserRole).where(UserRole.user_id == user.id, UserRole.role == role)
    )
    if existing is None:
        session.add(UserRole(user_id=user.id, role=role))
        stats["user_roles_created"] += 1


def _upsert_profile(
    session: Session,
    user: User,
    index: int,
    skills_by_direction: dict[str, list[Skill]],
    stats: dict[str, int],
) -> SpecialistProfile:
    direction = DEMO_DIRECTIONS[index % len(DEMO_DIRECTIONS)]
    available = skills_by_direction[direction]
    offset = (index // len(DEMO_DIRECTIONS)) % len(available)
    selected = (available[offset], available[(offset + 1) % len(available)])

    profile = session.scalar(
        select(SpecialistProfile).where(SpecialistProfile.user_id == user.id)
    )
    if profile is None:
        profile = SpecialistProfile(user_id=user.id)
        session.add(profile)
        session.flush()
        stats["profiles_created"] += 1
    else:
        stats["profiles_updated"] += 1

    profile.direction = direction
    profile.hours_per_week = PROFILE_HOURS[index]
    profile.portfolio = (
        f"https://example.com/demo/portfolio-{index + 1:02d}"
        if index % 3 != 0
        else None
    )

    session.execute(delete(SpecialistSkill).where(SpecialistSkill.profile_id == profile.id))
    session.add_all(
        SpecialistSkill(
            profile_id=profile.id,
            skill_id=skill.id,
            level=SKILL_LEVELS[(index + skill_index) % len(SKILL_LEVELS)],
        )
        for skill_index, skill in enumerate(selected)
    )
    stats["specialist_skills_written"] += len(selected)
    return profile


def _upsert_project(
    session: Session,
    owner: User,
    project_spec: DemoProjectSpec,
    project_index: int,
    skills_by_direction: dict[str, list[Skill]],
    stats: dict[str, int],
) -> Project:
    title = f"{DEMO_NAME_PREFIX} {project_spec.title}"
    matches = list(session.scalars(select(Project).where(Project.title == title)))
    if len(matches) > 1:
        raise SeedDemoError(f"найдено несколько демо-проектов с названием «{title}»")
    project = matches[0] if matches else None

    if project is not None and project.owner_id != owner.id:
        raise SeedDemoError(
            f"демо-проект «{title}» принадлежит другому пользователю; "
            "скрипт не будет менять владельца"
        )
    if project is None:
        project = Project(owner_id=owner.id, title=title)
        session.add(project)
        stats["projects_created"] += 1
    else:
        stats["projects_updated"] += 1

    project.owner_id = owner.id
    project.title = title
    project.description = project_spec.description
    project.topic = project_spec.topic
    project.stage = project_spec.stage
    project.status = "active"
    project.recruitment_status = "open"
    # Set freshness only on first seed (or repair a legacy null); repeated runs
    # must not silently renew an old project's visibility window.
    if project.last_activity_confirmation is None:
        project.last_activity_confirmation = datetime.now(UTC)
    session.flush()

    for role_index, role_spec in enumerate(project_spec.roles):
        _upsert_project_role(
            session,
            project,
            role_spec,
            project_index,
            role_index,
            skills_by_direction,
            stats,
        )
    return project


def _upsert_project_role(
    session: Session,
    project: Project,
    role_spec: DemoRoleSpec,
    project_index: int,
    role_index: int,
    skills_by_direction: dict[str, list[Skill]],
    stats: dict[str, int],
) -> None:
    matches = list(
        session.scalars(
            select(ProjectRole).where(
                ProjectRole.project_id == project.id,
                ProjectRole.title == role_spec.title,
            )
        )
    )
    if len(matches) > 1:
        raise SeedDemoError(
            f"в демо-проекте «{project.title}» несколько ролей «{role_spec.title}»"
        )
    role = matches[0] if matches else None
    if role is None:
        role = ProjectRole(project_id=project.id, title=role_spec.title)
        session.add(role)
        stats["project_roles_created"] += 1
    else:
        stats["project_roles_updated"] += 1

    role.title = role_spec.title
    role.tasks = role_spec.tasks
    role.hours_per_week = role_spec.hours_per_week
    role.status = "open"
    session.flush()

    available = skills_by_direction[role_spec.direction]
    offset = (project_index + role_index) % len(available)
    selected = (available[offset], available[(offset + 1) % len(available)])
    session.execute(delete(RoleSkill).where(RoleSkill.project_role_id == role.id))
    session.add_all(
        RoleSkill(
            project_role_id=role.id,
            skill_id=skill.id,
            required_level=SKILL_LEVELS[(project_index + role_index + skill_index) % len(SKILL_LEVELS)],
        )
        for skill_index, skill in enumerate(selected)
    )
    stats["role_skills_written"] += len(selected)


def seed_demo(session: Session, *, dry_run: bool = False) -> dict[str, int]:
    """Create or refresh exactly 20 demo profiles and five demo projects.

    The caller must pass a Session whose current transaction is owned by this
    function. All records are written atomically; dry-run always rolls back.
    """
    stats = {
        "users_created": 0,
        "users_updated": 0,
        "user_roles_created": 0,
        "profiles_created": 0,
        "profiles_updated": 0,
        "specialist_skills_written": 0,
        "projects_created": 0,
        "projects_updated": 0,
        "project_roles_created": 0,
        "project_roles_updated": 0,
        "role_skills_written": 0,
    }
    try:
        skills_by_direction = _skills_by_direction(session)
        users_by_id = _validate_reserved_users(session)
        demo_users: list[User] = []

        for index, full_name in enumerate(DEMO_PEOPLE):
            telegram_id = DEMO_TELEGRAM_ID_START + index
            user = users_by_id.get(telegram_id)
            expected_name = f"{DEMO_NAME_PREFIX} {full_name}"
            if user is None:
                user = User(telegram_id=telegram_id, name=expected_name, status="active")
                session.add(user)
                session.flush()
                stats["users_created"] += 1
            else:
                stats["users_updated"] += 1

            user.name = expected_name
            user.status = "active"
            _ensure_user_role(session, user, "specialist", stats)
            if index < len(DEMO_PROJECTS):
                _ensure_user_role(session, user, "founder", stats)

            _upsert_profile(session, user, index, skills_by_direction, stats)
            demo_users.append(user)

        session.flush()
        for project_index, project_spec in enumerate(DEMO_PROJECTS):
            _upsert_project(
                session,
                demo_users[project_index],
                project_spec,
                project_index,
                skills_by_direction,
                stats,
            )

        if dry_run:
            session.rollback()
        else:
            session.commit()
    except Exception:
        session.rollback()
        raise

    return stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Создание демо-профилей и демо-проектов Startfind")
    parser.add_argument("--dry-run", action="store_true", help="показать объём изменений без записи в базу")
    args = parser.parse_args(argv)

    engine = None
    try:
        settings = get_settings()
        engine = make_engine(settings.database_url)
        with make_session_factory(engine)() as session:
            result = seed_demo(session, dry_run=args.dry_run)
    except (RuntimeError, SeedDemoError, SQLAlchemyError) as exc:
        print(f"Ошибка загрузки демо-данных: {exc}", file=sys.stderr)
        return 1
    finally:
        if engine is not None:
            engine.dispose()

    mode = " (dry-run: изменения отменены)" if args.dry_run else ""
    print(
        "Демо-данные: "
        + ", ".join(f"{key}={value}" for key, value in result.items())
        + mode
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
