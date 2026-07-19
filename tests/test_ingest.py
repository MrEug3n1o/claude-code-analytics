"""Ingest pipeline smoke tests."""

from __future__ import annotations

from src.application.ingest import IngestPipeline
from src.config import Settings
from src.infrastructure.duckdb_store import DuckDBStore


def test_ingest_pipeline_idempotent(settings: Settings) -> None:
    first = IngestPipeline(settings).run()
    second = IngestPipeline(settings).run()

    assert first.events_valid == second.events_valid == 3
    assert first.events_invalid == 1
    assert first.employees_loaded == 1

    with DuckDBStore(
        settings.warehouse_path,
        settings.schema_sql_path,
        settings.views_sql_path,
    ) as store:
        count = int(store.query_df("SELECT COUNT(*) AS n FROM events").iloc[0]["n"])
        assert count == 3
        sessions = int(store.query_df("SELECT COUNT(*) AS n FROM v_sessions").iloc[0]["n"])
        assert sessions == 1
