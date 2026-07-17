"""AnalyticsService metric tests against fixture warehouse."""

from __future__ import annotations

from datetime import date

from src.application.analytics import AnalyticsService, FilterParams
from src.config import Settings
from src.infrastructure.duckdb_store import DuckDBStore


def test_overview_kpis(settings: Settings, ingested_store: DuckDBStore) -> None:
    service = AnalyticsService(store=ingested_store, settings=settings)
    kpis = service.overview_kpis(FilterParams())

    assert int(kpis["active_users"]) == 1
    assert int(kpis["session_count"]) == 1
    assert float(kpis["total_cost_usd"]) == 0.01
    assert int(kpis["total_tokens"]) == 150
    assert float(kpis["tool_accept_rate"]) == 1.0


def test_model_mix_and_tools(settings: Settings, ingested_store: DuckDBStore) -> None:
    service = AnalyticsService(store=ingested_store, settings=settings)
    filters = FilterParams(start_date=date(2026, 1, 1), end_date=date(2026, 1, 31))

    models = service.model_mix(filters)
    assert len(models) == 1
    assert models.iloc[0]["model"] == "claude-haiku-4-5-20251001"

    tools = service.tool_stats(filters)
    assert tools.iloc[0]["tool_name"] == "Read"
    assert int(tools.iloc[0]["accepts"]) == 1


def test_insight_bullets_non_empty(settings: Settings, ingested_store: DuckDBStore) -> None:
    service = AnalyticsService(store=ingested_store, settings=settings)
    bullets = service.insight_bullets(FilterParams())
    assert len(bullets) >= 2
