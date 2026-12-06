"""Идемпотентная загрузка справочника навыков из data/skills.csv (колонки name, direction).

Запуск из папки backend:
    python -m scripts.seed_skills [--csv путь] [--dry-run]

Совпадение навыков регистронезависимое (ADR-002, индекс uq_skills_name_lower): повторный запуск
ничего не дублирует. Уже существующий навык не перезаписывается, различия направления выводятся.
"""
from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import make_engine, make_session_factory
from app.models import Skill

# Основной файл лежит в backend/data, чтобы попадать в Docker-образ Render
# (его Root Directory = backend). Резервные пути нужны для старых локальных запусков
# и docker-compose, где верхнеуровневый docs смонтирован в /docs.
_BACKEND_ROOT = Path(__file__).resolve().parents[1]
_REPOSITORY_ROOT = _BACKEND_ROOT.parent
_CSV_CANDIDATES = (
    _BACKEND_ROOT / "data" / "skills.csv",
    _REPOSITORY_ROOT / "docs" / "skills.csv",
    Path("/docs/skills.csv"),
)
DEFAULT_CSV = next((candidate for candidate in _CSV_CANDIDATES if candidate.is_file()), _CSV_CANDIDATES[0])
REQUIRED_COLUMNS = ("name", "direction")
EXPECTED_DIRECTIONS = {"Разработка", "Дизайн", "Маркетинг", "Аналитика"}
MIN_SKILLS_PER_DIRECTION = 10
MAX_SKILLS_PER_DIRECTION = 15


class SeedError(Exception):
    pass


def read_rows(path: Path) -> list[tuple[str, str]]:
    """Читает и проверяет CSV: колонки, пустые значения, дубли без учёта регистра."""
    if not path.is_file():
        raise SeedError(f"файл не найден: {path}")
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None or any(c not in reader.fieldnames for c in REQUIRED_COLUMNS):
            raise SeedError(f"в {path} должны быть колонки {', '.join(REQUIRED_COLUMNS)}")
        rows, seen = [], {}
        for line_no, row in enumerate(reader, start=2):
            name = (row.get("name") or "").strip()
            direction = (row.get("direction") or "").strip()
            if not name or not direction:
                raise SeedError(f"строка {line_no}: name и direction обязательны")
            key = name.lower()
            if key in seen:
                raise SeedError(f"строка {line_no}: дубль навыка «{name}» (уже в строке {seen[key]})")
            seen[key] = line_no
            rows.append((name, direction))
    if not rows:
        raise SeedError(f"{path} не содержит навыков")
    return rows


def validate_catalog(rows: list[tuple[str, str]]) -> None:
    """Проверяет полный MVP-каталог: четыре направления и 10–15 навыков в каждом."""
    counts = Counter(direction for _, direction in rows)
    actual_directions = set(counts)
    if actual_directions != EXPECTED_DIRECTIONS:
        missing = sorted(EXPECTED_DIRECTIONS - actual_directions)
        unexpected = sorted(actual_directions - EXPECTED_DIRECTIONS)
        details = []
        if missing:
            details.append("отсутствуют: " + ", ".join(missing))
        if unexpected:
            details.append("неизвестные: " + ", ".join(unexpected))
        raise SeedError("неверный список направлений (" + "; ".join(details) + ")")
    invalid = {
        direction: count
        for direction, count in counts.items()
        if not MIN_SKILLS_PER_DIRECTION <= count <= MAX_SKILLS_PER_DIRECTION
    }
    if invalid:
        details = ", ".join(f"{direction}: {count}" for direction, count in sorted(invalid.items()))
        raise SeedError(
            f"в каждом направлении должно быть {MIN_SKILLS_PER_DIRECTION}–"
            f"{MAX_SKILLS_PER_DIRECTION} навыков; сейчас: {details}"
        )


def seed(session: Session, rows: list[tuple[str, str]], *, dry_run: bool = False) -> dict[str, int]:
    """Добавляет отсутствующие навыки. Возвращает счётчики added / existing."""
    added = existing = 0
    for name, direction in rows:
        found = session.scalar(select(Skill).where(func.lower(Skill.name) == name.lower()))
        if found is None:
            session.add(Skill(name=name, direction=direction))
            added += 1
        else:
            existing += 1
            if found.direction != direction:
                print(
                    f"внимание: «{found.name}» уже есть с направлением «{found.direction}», "
                    f"в CSV «{direction}» — не меняю"
                )
    if dry_run:
        session.rollback()
    else:
        session.commit()
    return {"added": added, "existing": existing}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Загрузка справочника навыков")
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--dry-run", action="store_true", help="проверить, ничего не записывая")
    args = parser.parse_args(argv)
    try:
        rows = read_rows(args.csv)
        validate_catalog(rows)
    except SeedError as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1
    engine = make_engine(get_settings().database_url)
    try:
        with make_session_factory(engine)() as session:
            result = seed(session, rows, dry_run=args.dry_run)
    finally:
        engine.dispose()
    mode = " (пробный запуск, без записи)" if args.dry_run else ""
    print(f"Навыки: добавлено {result['added']}, уже было {result['existing']}{mode}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
