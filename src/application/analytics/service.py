"""Thin AnalyticsService facade over focused query modules."""

from __future__ import annotations

from datetime import date
from typing import Any

import pandas as pd

from src.application.analytics.adoption import AdoptionQueries
from src.application.analytics.cost import CostQueries
from src.application.analytics.filters import FilterParams
from src.application.analytics.insights import InsightBuilder
from src.application.analytics.overview import OverviewQueries
from src.application.analytics.platform import PlatformQueries
from src.config import Settings, get_settings
from src.infrastructure.duckdb_store import DuckDBStore


class AnalyticsService:
    """Read-model queries for product insights. Presentation depends only on this."""

    def __init__(
        self,
        store: DuckDBStore | None = None,
        settings: Settings | None = None,
    ) -> None:
        """Create the facade, optionally injecting store and settings for tests."""
        self.settings = settings or get_settings()
        self._owned_store = store is None
        self.store = store or DuckDBStore(
            self.settings.warehouse_path,
            self.settings.schema_sql_path,
            self.settings.views_sql_path,
        )
        self._overview = OverviewQueries(self.store)
        self._adoption = AdoptionQueries(self.store)
        self._platform = PlatformQueries(self.store)
        self._cost = CostQueries(self.store)
        self._insights = InsightBuilder(self._overview, self._platform, self._cost)

    def close(self) -> None:
        """Close the warehouse connection when this service owns it."""
        if self._owned_store:
            self.store.close()

    def __enter__(self) -> AnalyticsService:
        """Enter the context manager."""
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: object,
    ) -> None:
        """Exit the context manager and close owned resources."""
        self.close()

    def date_bounds(self) -> tuple[date | None, date | None]:
        """Return min/max event dates in the warehouse."""
        return self._overview.date_bounds()

    def filter_options(self) -> dict[str, list[str]]:
        """Return distinct practice and level values for sidebar filters."""
        return self._overview.filter_options()

    def overview_kpis(self, filters: FilterParams) -> dict[str, Any]:
        """Compute core KPIs for the selected filters."""
        return self._overview.overview_kpis(filters)

    def adoption_by_practice(self, filters: FilterParams) -> pd.DataFrame:
        """Aggregate sessions and cost by practice."""
        return self._adoption.adoption_by_practice(filters)

    def adoption_by_level(self, filters: FilterParams) -> pd.DataFrame:
        """Aggregate sessions and cost by seniority level."""
        return self._adoption.adoption_by_level(filters)

    def top_users(self, filters: FilterParams, limit: int = 15) -> pd.DataFrame:
        """Return top users ranked by total spend."""
        return self._adoption.top_users(filters, limit=limit)

    def daily_usage(self, filters: FilterParams) -> pd.DataFrame:
        """Return daily usage time series."""
        return self._cost.daily_usage(filters)

    def model_mix(self, filters: FilterParams) -> pd.DataFrame:
        """Return API request mix and cost by model."""
        return self._platform.model_mix(filters)

    def tool_stats(self, filters: FilterParams) -> pd.DataFrame:
        """Return tool decision/result aggregates by tool name."""
        return self._platform.tool_stats(filters)

    def error_stats(self, filters: FilterParams) -> pd.DataFrame:
        """Return API error counts by model, message, and status code."""
        return self._platform.error_stats(filters)

    def cost_anomalies(self, filters: FilterParams, z_threshold: float = 2.0) -> pd.DataFrame:
        """Flag daily total cost outliers using a simple z-score."""
        return self._cost.cost_anomalies(filters, z_threshold=z_threshold)

    def insight_bullets(self, filters: FilterParams) -> list[str]:
        """Return short actionable callouts for dashboard personas."""
        return self._insights.insight_bullets(filters)
