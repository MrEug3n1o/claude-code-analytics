"""Daily usage and cost anomaly detection."""

from __future__ import annotations

import pandas as pd

from src.application.analytics.filters import FilterParams, build_filter_sql
from src.infrastructure.duckdb_store import DuckDBStore


class CostQueries:
    """Daily spend series and simple cost anomaly flags."""

    def __init__(self, store: DuckDBStore) -> None:
        """Initialize with a warehouse store."""
        self._store = store

    def daily_usage(self, filters: FilterParams) -> pd.DataFrame:
        """Return daily active users, sessions, cost, tokens, and API counts."""
        where, params = build_filter_sql("d", filters, date_column="usage_date")
        return self._store.query_df(
            f"""
            SELECT
                d.usage_date,
                SUM(d.active_users) AS active_users,
                SUM(d.session_count) AS session_count,
                SUM(d.total_cost_usd) AS total_cost_usd,
                SUM(d.input_tokens + d.output_tokens) AS total_tokens,
                SUM(d.api_errors) AS api_errors,
                SUM(d.api_requests) AS api_requests
            FROM v_daily_usage d
            WHERE {where}
            GROUP BY 1
            ORDER BY 1
            """,
            params,
        )

    def cost_anomalies(self, filters: FilterParams, z_threshold: float = 2.0) -> pd.DataFrame:
        """Flag daily total cost outliers using a simple z-score.

        Args:
            filters: Active dashboard filters.
            z_threshold: Absolute z-score at or above which a day is anomalous.
        """
        daily = self.daily_usage(filters)
        if daily.empty or len(daily) < 3:
            return pd.DataFrame(columns=["usage_date", "total_cost_usd", "z_score", "is_anomaly"])

        mean = daily["total_cost_usd"].mean()
        std = daily["total_cost_usd"].std(ddof=0)
        if std == 0 or pd.isna(std):
            daily["z_score"] = 0.0
            daily["is_anomaly"] = False
            return daily[["usage_date", "total_cost_usd", "z_score", "is_anomaly"]]

        daily = daily.copy()
        daily["z_score"] = (daily["total_cost_usd"] - mean) / std
        daily["is_anomaly"] = daily["z_score"].abs() >= z_threshold
        return daily[["usage_date", "total_cost_usd", "z_score", "is_anomaly"]].sort_values(
            "z_score", ascending=False
        )
