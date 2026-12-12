import re
from pathlib import Path

import app.models  # noqa: F401  registers every table
from app.core.database import Base

SCHEMA_SQL = Path(__file__).parents[3] / "dbms" / "sankalp.sql"
NOT_A_COLUMN = ("PRIMARY", "UNIQUE", "CONSTRAINT", "FOREIGN")


def tables_in_sql() -> dict[str, dict[str, bool]]:
    """{table: {column: nullable}} parsed from the CREATE TABLE statements."""
    sql = SCHEMA_SQL.read_text()
    tables = {}
    for name, body in re.findall(r"CREATE TABLE (\w+) \((.*?)\n\) ENGINE", sql, re.S):
        columns = [line.strip().rstrip(",") for line in body.strip().splitlines()]
        tables[name] = {
            col.split()[0]: "NOT NULL" not in col for col in columns if not col.startswith(NOT_A_COLUMN)
        }
    return tables


def tables_in_models() -> dict[str, dict[str, bool]]:
    return {t.name: {c.name: c.nullable for c in t.columns} for t in Base.metadata.sorted_tables}


def test_schema_sql_matches_the_models():
    assert tables_in_sql() == tables_in_models()


def test_schema_sql_declares_every_named_constraint_and_index():
    sql = SCHEMA_SQL.read_text()
    for table in Base.metadata.sorted_tables:
        names = {c.name for c in table.constraints if c.name} | {i.name for i in table.indexes}
        for name in names:
            assert name in sql, f"{table.name}.{name} is missing from {SCHEMA_SQL.name}"
