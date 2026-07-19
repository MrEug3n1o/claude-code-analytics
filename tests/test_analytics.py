"""AnalyticsService metric tests against fixture warehouse."""

from __future__ import annotations

from datetime import date

from src.application.analytics import AnalyticsService, FilterParams
from src.config import Settings
from src.domain.metrics import CORE_METRICS
from src.infrastructure.duckdb_store import DuckDBStore


def test_facade_reexports() -> None:
    assert AnalyticsService is not None
    assert FilterParams is not None


def test_overview_kpis(settings: Settings, ingested_store: DuckDBStore) -> None:
    service = AnalyticsService(store=ingested_store, settings=settings)
    kpis = service.overview_kpis(FilterParams())

    assert int(kpis["active_users"]) == 1
    assert int(kpis["session_count"]) == 1
    assert float(kpis["total_cost_usd"]) == 0.01
    assert int(kpis["total_tokens"]) == 150
    assert float(kpis["tool_accept_rate"]) == 1.0
    for metric in CORE_METRICS:
        assert metric.name in kpis


def test_date_bounds_and_filter_options(settings: Settings, ingested_store: DuckDBStore) -> None:
    service = AnalyticsService(store=ingested_store, settings=settings)
    min_date, max_date = service.date_bounds()
    assert min_date == date(2026, 1, 15)
    assert max_date == date(2026, 1, 15)

    options = service.filter_options()
    assert options["practices"] == ["Platform"]
    assert options["levels"] == ["L5"]


def test_adoption_and_top_users(settings: Settings, ingested_store: DuckDBStore) -> None:
    service = AnalyticsService(store=ingested_store, settings=settings)
    filters = FilterParams()

    by_practice = service.adoption_by_practice(filters)
    assert len(by_practice) == 1
    assert by_practice.iloc[0]["practice"] == "Platform"
    assert int(by_practice.iloc[0]["sessions"]) == 1

    by_level = service.adoption_by_level(filters)
    assert by_level.iloc[0]["level"] == "L5"

    users = service.top_users(filters, limit=5)
    assert len(users) == 1
    assert users.iloc[0]["user_email"] == "ada.lovelace@example.com"


def test_daily_usage_and_anomalies(settings: Settings, ingested_store: DuckDBStore) -> None:
    service = AnalyticsService(store=ingested_store, settings=settings)
    daily = service.daily_usage(FilterParams())
    assert len(daily) == 1
    assert float(daily.iloc[0]["total_cost_usd"]) == 0.01

    anomalies = service.cost_anomalies(FilterParams())
    # Single-day series is too short for z-score anomalies.
    assert anomalies.empty or not anomalies["is_anomaly"].any()


def test_model_mix_tools_and_errors(settings: Settings, ingested_store: DuckDBStore) -> None:
    service = AnalyticsService(store=ingested_store, settings=settings)
    filters = FilterParams(start_date=date(2026, 1, 1), end_date=date(2026, 1, 31))

    models = service.model_mix(filters)
    assert len(models) == 1
    assert models.iloc[0]["model"] == "claude-haiku-4-5-20251001"

    tools = service.tool_stats(filters)
    assert tools.iloc[0]["tool_name"] == "Read"
    assert int(tools.iloc[0]["accepts"]) == 1

    errors = service.error_stats(filters)
    assert errors.empty


def test_insight_bullets_non_empty(settings: Settings, ingested_store: DuckDBStore) -> None:
    service = AnalyticsService(store=ingested_store, settings=settings)
    bullets = service.insight_bullets(FilterParams())
    assert len(bullets) >= 2
