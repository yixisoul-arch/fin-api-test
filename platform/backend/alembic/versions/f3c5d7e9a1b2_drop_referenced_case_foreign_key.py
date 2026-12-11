"""remove the database foreign key from case-node interface-case references

`referenced_case_id` is an application-level reference. REST, MCP, and project
deletion paths validate it; the database should store the ID without enforcing
a foreign key.

Revision ID: f3c5d7e9a1b2
Revises: f2b4c6d8e0a1
Create Date: 2026-12-11
"""
from alembic import op
import sqlalchemy as sa

revision = "f3c5d7e9a1b2"
down_revision = "f2b4c6d8e0a1"
branch_labels = None
depends_on = None

TABLE = "case_node_configs"
COLUMN = "referenced_case_id"
REFERENCED_TABLE = "test_cases"
CONSTRAINT_NAME = "fk_case_node_configs_referenced_case_id_test_cases"
SQLITE_NAMING_CONVENTION = {
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
}


def _reference_foreign_keys(bind):
    return [fk for fk in sa.inspect(bind).get_foreign_keys(TABLE)
            if fk.get("constrained_columns") == [COLUMN]
            and fk.get("referred_table") == REFERENCED_TABLE
            and fk.get("referred_columns") == ["id"]]


def upgrade() -> None:
    bind = op.get_bind()
    foreign_keys = _reference_foreign_keys(bind)
    if not foreign_keys:
        return

    if bind.dialect.name == "sqlite":
        # SQLite reflects legacy unnamed constraints as name=None. Assign a
        # temporary deterministic name so batch mode can rebuild the table.
        with op.batch_alter_table(TABLE, naming_convention=SQLITE_NAMING_CONVENTION) as batch_op:
            batch_op.drop_constraint(CONSTRAINT_NAME, type_="foreignkey")
        return

    for foreign_key in foreign_keys:
        name = foreign_key.get("name")
        if not name:
            raise RuntimeError(f"Cannot determine the database constraint name for {TABLE}.{COLUMN}")
        op.drop_constraint(name, TABLE, type_="foreignkey")


def downgrade() -> None:
    bind = op.get_bind()
    if _reference_foreign_keys(bind):
        return

    if bind.dialect.name == "sqlite":
        with op.batch_alter_table(TABLE, naming_convention=SQLITE_NAMING_CONVENTION) as batch_op:
            batch_op.create_foreign_key(CONSTRAINT_NAME, REFERENCED_TABLE, [COLUMN], ["id"])
        return

    op.create_foreign_key(CONSTRAINT_NAME, TABLE, REFERENCED_TABLE, [COLUMN], ["id"])
