"""Model, tool, and error platform metrics."""

from __future__ import annotations

import pandas as pd

from src.application.analytics.filters import FilterParams, build_filter_sql
from src.infrastructure.duckdb_store import DuckDBStore


class PlatformQueries:
    """API model mix, tool usage, and error breakdowns."""

    def __init__(self, store: DuckDBStore) -> None:
        """Initialize with a warehouse store."""
        self._store = store

    def model_mix(self, filters: FilterParams) -> pd.DataFrame:
        """Return API request mix and cost by model."""
        where, params = build_filter_sql(
            "ev",
            filters,
            practice_alias="emp",
            level_alias="emp",
            extra_clauses=[
                "ev.event_type = 'claude_code.api_request'",
                "ev.model IS NOT NULL",
            ],
        )
        return self._store.query_df(
            f"""
            SELECT
                ev.model,
                COUNT(*) AS request_count,
                COALESCE(SUM(ev.cost_usd), 0) AS total_cost_usd,
                COALESCE(AVG(ev.cost_usd), 0) AS avg_cost_usd,
                COALESCE(AVG(ev.duration_ms), 0) AS avg_duration_ms,
                COALESCE(SUM(ev.cache_read_tokens), 0) AS cache_read_tokens,
                COALESCE(SUM(ev.input_tokens), 0) AS input_tokens,
                COALESCE(SUM(ev.output_tokens), 0) AS output_tokens
            FROM events ev
            LEFT JOIN employees emp ON ev.user_email = emp.email
            WHERE {where}
            GROUP BY 1
            ORDER BY request_count DESC
            """,
            params,
        )

    def tool_stats(self, filters: FilterParams) -> pd.DataFrame:
        """Return tool decision/result aggregates by tool name."""
        where, params = build_filter_sql(
            "ev",
            filters,
            practice_alias="emp",
            level_alias="emp",
            extra_clauses=[
                "ev.event_type IN ('claude_code.tool_decision', 'claude_code.tool_result')"
            ],
        )
        return self._store.query_df(
            f"""
            SELECT
                COALESCE(ev.tool_name, 'unknown') AS tool_name,
                COUNT(*) FILTER (WHERE ev.event_type = 'claude_code.tool_decision') AS decisions,
                COUNT(*) FILTER (
                    WHERE ev.event_type = 'claude_code.tool_decision' AND ev.decision = 'accept'
                ) AS accepts,
                COUNT(*) FILTER (
                    WHERE ev.event_type = 'claude_code.tool_decision' AND ev.decision = 'reject'
                ) AS rejects,
                COUNT(*) FILTER (WHERE ev.event_type = 'claude_code.tool_result') AS results,
                COUNT(*) FILTER (
                    WHERE ev.event_type = 'claude_code.tool_result' AND ev.success = TRUE
                ) AS successes,
                COALESCE(AVG(ev.duration_ms) FILTER (
                    WHERE ev.event_type = 'claude_code.tool_result'
                ), 0) AS avg_result_duration_ms
            FROM events ev
            LEFT JOIN employees emp ON ev.user_email = emp.email
            WHERE {where}
            GROUP BY 1
            ORDER BY decisions DESC
            """,
            params,
        )

    def error_stats(self, filters: FilterParams) -> pd.DataFrame:
        """Return API error counts by model, message, and status code."""
        where, params = build_filter_sql(
            "ev",
            filters,
            practice_alias="emp",
            level_alias="emp",
            extra_clauses=["ev.event_type = 'claude_code.api_error'"],
        )
        return self._store.query_df(
            f"""
            SELECT
                COALESCE(ev.model, 'unknown') AS model,
                COALESCE(ev.error_message, 'unknown') AS error_message,
                COALESCE(ev.status_code, 'unknown') AS status_code,
                COUNT(*) AS error_count,
                COALESCE(AVG(ev.attempt), 0) AS avg_attempt
            FROM events ev
            LEFT JOIN employees emp ON ev.user_email = emp.email
            WHERE {where}
            GROUP BY 1, 2, 3
            ORDER BY error_count DESC
            """,
            params,
        )
