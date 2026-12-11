"""Migration regression: referenced interface cases are application-level links."""
import importlib.util
from pathlib import Path

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import inspect, text


MIGRATION = (Path(__file__).resolve().parents[1] / "alembic" / "versions"
             / "f3c5d7e9a1b2_drop_referenced_case_foreign_key.py")


def test_upgrade_drops_only_referenced_case_foreign_key(make_sqlite_engine, monkeypatch):
    engine = make_sqlite_engine()
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE test_cases (id INTEGER PRIMARY KEY)"))
        connection.execute(text("CREATE TABLE api_definitions (id INTEGER PRIMARY KEY)"))
        connection.execute(text(
            "CREATE TABLE case_node_configs ("
            "id INTEGER PRIMARY KEY, "
            "case_id INTEGER REFERENCES test_cases(id), "
            "api_id INTEGER REFERENCES api_definitions(id), "
            "referenced_case_id INTEGER REFERENCES test_cases(id), "
            "node_id VARCHAR(100) NOT NULL)"))
        connection.execute(text(
            "CREATE INDEX ix_case_node_configs_referenced_case_id "
            "ON case_node_configs (referenced_case_id)"))
        connection.execute(text("INSERT INTO test_cases (id) VALUES (1), (2)"))
        connection.execute(text("INSERT INTO api_definitions (id) VALUES (10)"))
        connection.execute(text(
            "INSERT INTO case_node_configs (id, case_id, api_id, referenced_case_id, node_id) "
            "VALUES (100, 1, 10, 2, 'n1')"))

        spec = importlib.util.spec_from_file_location("drop_referenced_case_fk", MIGRATION)
        assert spec is not None and spec.loader is not None
        migration = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(migration)
        monkeypatch.setattr(migration, "op", Operations(MigrationContext.configure(connection)))

        migration.upgrade()

        foreign_keys = inspect(connection).get_foreign_keys("case_node_configs")
        assert not any(fk.get("constrained_columns") == ["referenced_case_id"]
                       for fk in foreign_keys)
        assert any(fk.get("constrained_columns") == ["case_id"] for fk in foreign_keys)
        assert any(fk.get("constrained_columns") == ["api_id"] for fk in foreign_keys)
        indexes = inspect(connection).get_indexes("case_node_configs")
        assert any(index["name"] == "ix_case_node_configs_referenced_case_id" for index in indexes)
        assert connection.execute(text(
            "SELECT case_id, referenced_case_id FROM case_node_configs WHERE id=100")).one() == (1, 2)

        # The database permits deleting a referenced case; application code is responsible for checking it.
        connection.execute(text("DELETE FROM test_cases WHERE id=2"))
        assert connection.execute(text(
            "SELECT referenced_case_id FROM case_node_configs WHERE id=100")).scalar_one() == 2

    engine.dispose()
