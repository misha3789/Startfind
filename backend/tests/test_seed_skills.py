"""Seed справочника навыков: загрузка, идемпотентность, регистронезависимые дубли."""
from collections import Counter
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.config import Settings
from app.main import create_app
from tests.helpers import BOT_TOKEN
from app.models import Skill
from scripts.seed_skills import DEFAULT_CSV, SeedError, main, read_rows, seed, validate_catalog


def count(session):
    session.expire_all()
    return session.scalar(select(func.count()).select_from(Skill))


def write_csv(tmp_path, text):
    p = tmp_path / "skills.csv"
    p.write_text(text, encoding="utf-8")
    return p


def test_seed_loads_skills(session):
    result = seed(session, [("Python", "Разработка"), ("Figma", "Дизайн")])
    assert result == {"added": 2, "existing": 0} and count(session) == 2


def test_seed_is_idempotent(session):
    rows = [("Python", "Разработка"), ("Figma", "Дизайн")]
    seed(session, rows)
    result = seed(session, rows)
    assert result == {"added": 0, "existing": 2} and count(session) == 2


def test_seed_does_not_duplicate_by_case(session):
    seed(session, [("Python", "Разработка")])
    result = seed(session, [("python", "Разработка"), ("PYTHON", "Разработка")])
    assert result["added"] == 0 and count(session) == 1


def test_dry_run_writes_nothing(session):
    seed(session, [("Python", "Разработка")], dry_run=True)
    assert count(session) == 0


def test_real_skills_csv_is_valid():
    rows = read_rows(DEFAULT_CSV)
    assert rows
    assert len({direction for _, direction in rows}) == 4


def test_default_csv_is_packaged_inside_backend_for_render():
    backend_dir = Path(__file__).resolve().parents[1]
    packaged_csv = backend_dir / "data" / "skills.csv"
    repository_csv = backend_dir.parent / "docs" / "skills.csv"

    assert DEFAULT_CSV == packaged_csv
    assert packaged_csv.is_file()
    assert read_rows(packaged_csv) == read_rows(repository_csv)


def test_real_skills_csv_has_mvp_count_per_direction():
    rows = read_rows(DEFAULT_CSV)
    counts = Counter(direction for _, direction in rows)
    expected_directions = {"Разработка", "Дизайн", "Маркетинг", "Аналитика"}

    assert set(counts) == expected_directions
    assert all(10 <= count <= 15 for count in counts.values())
    assert len(rows) == len({name.casefold() for name, _ in rows})
    validate_catalog(rows)


def test_catalog_rejects_direction_with_too_few_skills():
    rows = [
        (f"Skill {i}", direction)
        for direction in ("Разработка", "Дизайн", "Маркетинг")
        for i in range(10)
    ]
    rows += [(f"Analytics {i}", "Аналитика") for i in range(9)]

    with pytest.raises(SeedError, match="10–15"):
        validate_catalog(rows)


def test_catalog_rejects_unknown_direction():
    rows = [
        (f"Skill {i}", direction)
        for direction in ("Разработка", "Дизайн", "Маркетинг", "Аналитика")
        for i in range(10)
    ]
    rows.append(("Extra", "Другое"))

    with pytest.raises(SeedError, match="неверный список направлений"):
        validate_catalog(rows)


def test_csv_duplicates_rejected(tmp_path):
    p = write_csv(tmp_path, "name,direction\nPython,Разработка\npython,Разработка\n")
    with pytest.raises(SeedError):
        read_rows(p)


def test_csv_requires_columns_and_values(tmp_path):
    with pytest.raises(SeedError):
        read_rows(write_csv(tmp_path, "title,dir\nPython,Разработка\n"))
    with pytest.raises(SeedError):
        read_rows(write_csv(tmp_path, "name,direction\nPython,\n"))


def test_existing_skill_direction_is_not_overwritten(session, capsys):
    seed(session, [("Python", "Разработка")])

    result = seed(session, [("python", "Аналитика")])

    stored = session.scalar(select(Skill).where(func.lower(Skill.name) == "python"))
    assert result == {"added": 0, "existing": 1}
    assert stored.direction == "Разработка"
    assert "не меняю" in capsys.readouterr().out


def test_read_rows_strips_bom_and_surrounding_whitespace(tmp_path):
    path = tmp_path / "skills.csv"
    path.write_text(
        "name,direction\n Python , Разработка \n",
        encoding="utf-8-sig",
    )

    assert read_rows(path) == [("Python", "Разработка")]


def test_read_rows_rejects_empty_catalog(tmp_path):
    with pytest.raises(SeedError, match="не содержит навыков"):
        read_rows(write_csv(tmp_path, "name,direction\n"))


def test_main_returns_nonzero_for_missing_csv(tmp_path, capsys):
    missing = tmp_path / "missing.csv"

    assert main(["--csv", str(missing)]) == 1

    captured = capsys.readouterr()
    assert "Ошибка:" in captured.err
    assert "файл не найден" in captured.err


def test_application_startup_populates_public_catalog_idempotently(engine, session):
    database_url = engine.url.render_as_string(hide_password=False)

    # Two independent app starts model Render restarts/deploys against the same DB.
    for _ in range(2):
        app = create_app(Settings(bot_token=BOT_TOKEN, database_url=database_url))
        with TestClient(app) as startup_client:
            directions = startup_client.get("/directions")
            assert directions.status_code == 200
            assert directions.json() == ["Аналитика", "Дизайн", "Маркетинг", "Разработка"]

            search = startup_client.get("/skills", params={"query": "Python"})
            assert search.status_code == 200
            assert any(
                item["name"] == "Python" and item["direction"] == "Разработка"
                for item in search.json()
            )

    assert count(session) == 48
