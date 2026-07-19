"""DuckDB warehouse repository."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd

from src.domain.models import Employee, TelemetryEvent

logger = logging.getLogger(__name__)


class DuckDBStore:
    """Persistence adapter for analytics warehouse tables and views."""

    def __init__(self, warehouse_path: Path, schema_sql: Path, views_sql: Path) -> None:
        """Open (or create) a DuckDB warehouse at ``warehouse_path``."""
        self.warehouse_path = warehouse_path
        self.schema_sql = schema_sql
        self.views_sql = views_sql
        self.warehouse_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = duckdb.connect(str(self.warehouse_path))

    def close(self) -> None:
        """Close the underlying DuckDB connection."""
        self._conn.close()

    def __enter__(self) -> DuckDBStore:
        """Enter the context manager."""
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: object,
    ) -> None:
        """Exit the context manager and close the connection."""
        self.close()

    def reset_tables(self) -> None:
        """Idempotent rebuild of base tables."""
        self._conn.execute("DROP TABLE IF EXISTS events")
        self._conn.execute("DROP TABLE IF EXISTS employees")
        self._conn.execute(self.schema_sql.read_text(encoding="utf-8"))

    def apply_views(self) -> None:
        """Create or replace analytical views from ``views.sql``."""
        self._conn.execute(self.views_sql.read_text(encoding="utf-8"))

    def replace_employees(self, employees: list[Employee]) -> int:
        """Replace the employees dimension table and return the row count."""
        if not employees:
            self._conn.execute("DELETE FROM employees")
            return 0

        frame = pd.DataFrame([e.model_dump() for e in employees])
        self._conn.execute("DELETE FROM employees")
        self._conn.register("employees_df", frame)
        self._conn.execute(
            """
            INSERT INTO employees
            SELECT email, full_name, practice, level, location
            FROM employees_df
            """
        )
        self._conn.unregister("employees_df")
        return len(employees)

    def replace_events(self, events: list[TelemetryEvent]) -> int:
        """Replace the events fact table and return the row count."""
        if not events:
            self._conn.execute("DELETE FROM events")
            return 0

        rows = []
        for event in events:
            data = event.model_dump(exclude={"raw_attributes"})
            data["event_type"] = event.event_type.value
            rows.append(data)

        frame = pd.DataFrame(rows)
        self._conn.execute("DELETE FROM events")
        self._conn.register("events_df", frame)
        columns = [
            "event_id",
            "event_type",
            "event_name",
            "event_timestamp",
            "session_id",
            "user_email",
            "user_id",
            "organization_id",
            "account_uuid",
            "terminal_type",
            "os_type",
            "host_name",
            "service_version",
            "model",
            "input_tokens",
            "output_tokens",
            "cache_read_tokens",
            "cache_creation_tokens",
            "cost_usd",
            "duration_ms",
            "tool_name",
            "decision",
            "decision_source",
            "success",
            "prompt_length",
            "error_message",
            "status_code",
            "attempt",
            "tool_result_size_bytes",
            "year",
            "month",
            "day",
        ]
        col_list = ", ".join(columns)
        self._conn.execute(
            f"""
            INSERT INTO events ({col_list})
            SELECT {col_list}
            FROM events_df
            """
        )
        self._conn.unregister("events_df")
        return len(events)

    def query_df(self, sql: str, params: list[Any] | None = None) -> pd.DataFrame:
        """Execute SQL and return results as a DataFrame."""
        if params:
            return self._conn.execute(sql, params).fetchdf()
        return self._conn.execute(sql).fetchdf()
