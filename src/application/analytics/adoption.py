"""Adoption and engagement breakdowns by org dimensions."""

from __future__ import annotations

import pandas as pd

from src.application.analytics.filters import FilterParams, build_filter_sql
from src.infrastructure.duckdb_store import DuckDBStore


class AdoptionQueries:
    """Session adoption metrics by practice, level, and user."""

    def __init__(self, store: DuckDBStore) -> None:
        """Initialize with a warehouse store."""
        self._store = store

    def adoption_by_practice(self, filters: FilterParams) -> pd.DataFrame:
        """Aggregate sessions and cost by practice."""
        where, params = build_filter_sql(
            "s",
            filters,
            date_column="session_start",
            practice_column=None,
        )
        return self._store.query_df(
            f"""
            SELECT
                COALESCE(s.practice, 'Unknown') AS practice,
                COUNT(DISTINCT s.user_email) AS active_users,
                COUNT(*) AS sessions,
                COALESCE(SUM(s.total_cost_usd), 0) AS total_cost_usd,
                COALESCE(AVG(s.prompt_count), 0) AS avg_prompts,
                COALESCE(AVG(s.duration_seconds), 0) AS avg_duration_seconds
            FROM v_sessions s
            WHERE {where}
            GROUP BY 1
            ORDER BY sessions DESC
            """,
            params,
        )

    def adoption_by_level(self, filters: FilterParams) -> pd.DataFrame:
        """Aggregate sessions and cost by seniority level."""
        where, params = build_filter_sql(
            "s",
            filters,
            date_column="session_start",
            level_column=None,
        )
        return self._store.query_df(
            f"""
            SELECT
                COALESCE(s.level, 'Unknown') AS level,
                COUNT(DISTINCT s.user_email) AS active_users,
                COUNT(*) AS sessions,
                COALESCE(SUM(s.total_cost_usd), 0) AS total_cost_usd,
                COALESCE(AVG(s.prompt_count), 0) AS avg_prompts
            FROM v_sessions s
            WHERE {where}
            GROUP BY 1
            ORDER BY level
            """,
            params,
        )

    def top_users(self, filters: FilterParams, limit: int = 15) -> pd.DataFrame:
        """Return top users ranked by total spend.

        Args:
            filters: Active dashboard filters.
            limit: Maximum number of users to return.
        """
        where, params = build_filter_sql("s", filters, date_column="session_start")
        params.append(limit)
        return self._store.query_df(
            f"""
            SELECT
                s.user_email,
                s.full_name,
                s.practice,
                s.level,
                COUNT(*) AS sessions,
                COALESCE(SUM(s.total_cost_usd), 0) AS total_cost_usd,
                COALESCE(SUM(s.prompt_count), 0) AS prompts,
                COALESCE(AVG(s.duration_seconds), 0) AS avg_duration_seconds
            FROM v_sessions s
            WHERE {where}
            GROUP BY 1, 2, 3, 4
            ORDER BY total_cost_usd DESC
            LIMIT ?
            """,
            params,
        )
