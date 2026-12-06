"""Initial M24 PostgreSQL schema (10 tables, triggers, indexes, cold-start priors).

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-05
"""
from collections.abc import Sequence
from pathlib import Path

from alembic import op

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCHEMA_SQL_PATH = Path(__file__).resolve().parents[2] / "db" / "schema.sql"


def upgrade() -> None:
    sql_script = SCHEMA_SQL_PATH.read_text(encoding="utf-8")
    op.execute(sql_script)


def downgrade() -> None:
    op.execute(
        """
        DROP TABLE IF EXISTS benchmarks CASCADE;
        DROP TABLE IF EXISTS memory_stats CASCADE;
        DROP TABLE IF EXISTS review_events CASCADE;
        DROP TABLE IF EXISTS action_events CASCADE;
        DROP TABLE IF EXISTS boxes CASCADE;
        DROP TABLE IF EXISTS annotation_versions CASCADE;
        DROP TABLE IF EXISTS job_items CASCADE;
        DROP TABLE IF EXISTS jobs CASCADE;
        DROP TABLE IF EXISTS images CASCADE;
        DROP TABLE IF EXISTS datasets CASCADE;
        DROP FUNCTION IF EXISTS prevent_baseline_box_mutation() CASCADE;
        DROP FUNCTION IF EXISTS prevent_baseline_version_mutation() CASCADE;
        DROP FUNCTION IF EXISTS set_updated_at() CASCADE;
        """
    )
