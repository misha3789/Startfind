"""Compare the canonical entity model with additive product tables."""
import json
from pathlib import Path

from sqlalchemy import inspect

from app.models import EXPECTED_TABLES

CONTRACT_PATH = Path(__file__).parents[2] / "docs" / "architecture" / "data-contract.json"
TABLES = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))["tables"]
UNIQUES = {name: table["unique"] for name, table in TABLES.items() if table["unique"]}
FOREIGN_KEYS = {name: table["foreign_keys"] for name, table in TABLES.items() if table["foreign_keys"]}
EXTRA_TABLES = {
    "favorites": {
        "columns": {"id", "user_id", "target_type", "project_id", "specialist_profile_id", "created_at"},
        "foreign_keys": {
            "user_id": "users",
            "project_id": "projects",
            "specialist_profile_id": "specialist_profiles",
        },
    },
    "portfolio_items": {
        "columns": {"id", "specialist_profile_id", "title", "description", "url", "category", "created_at"},
        "foreign_keys": {"specialist_profile_id": "specialist_profiles"},
    },
    "project_tasks": {
        "columns": {
            "id", "project_id", "assigned_member_id", "created_by", "title",
            "description", "status", "due_date", "created_at", "updated_at",
        },
        "foreign_keys": {
            "project_id": "projects",
            "assigned_member_id": "team_members",
            "created_by": "users",
        },
    },
    "project_messages": {
        "columns": {"id", "project_id", "sender_id", "body", "created_at"},
        "foreign_keys": {"project_id": "projects", "sender_id": "users"},
    }
}
EXTRA_COLUMNS = {
    "notifications": {"read_at", "project_id", "application_id"},
}
EXTRA_FOREIGN_KEYS = {
    "notifications": {"project_id": "projects", "application_id": "applications"},
}


def test_canonical_entities_and_additive_product_tables_exist(engine):
    expected = set(TABLES) | set(EXTRA_TABLES)
    assert set(EXPECTED_TABLES) == expected
    assert set(inspect(engine).get_table_names()) == expected


def test_canonical_columns_match_contract(engine):
    insp = inspect(engine)
    for table_name, table in TABLES.items():
        actual = {column["name"] for column in insp.get_columns(table_name)}
        expected = set(table["columns"]) | EXTRA_COLUMNS.get(table_name, set())
        assert actual == expected, f"{table_name}: колонки не совпадают с ADR-001"


def test_additive_product_table_columns_match(engine):
    insp = inspect(engine)
    for table_name, table in EXTRA_TABLES.items():
        actual = {column["name"] for column in insp.get_columns(table_name)}
        assert actual == table["columns"], f"{table_name}: product columns mismatch"


def test_unique_constraints_present(engine):
    insp = inspect(engine)
    for table, expected in UNIQUES.items():
        found = [sorted(u["column_names"]) for u in insp.get_unique_constraints(table)]
        found += [sorted(i["column_names"]) for i in insp.get_indexes(table) if i.get("unique")]
        for cols in expected:
            assert sorted(cols) in found, f"{table}: нет UNIQUE{tuple(cols)}"


def test_foreign_keys_present(engine):
    insp = inspect(engine)
    expected_tables = {
        **FOREIGN_KEYS,
        **{name: table["foreign_keys"] for name, table in EXTRA_TABLES.items()},
        **EXTRA_FOREIGN_KEYS,
    }
    for table, expected in expected_tables.items():
        found = {fk["constrained_columns"][0]: fk["referred_table"] for fk in insp.get_foreign_keys(table)}
        for column, target in expected.items():
            assert found.get(column) == target, f"{table}.{column} → {target}: не найден внешний ключ"
