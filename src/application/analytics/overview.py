"""Overview KPIs and sidebar filter metadata."""

from __future__ import annotations

from datetime import date
from typing import Any

import pandas as pd

from src.application.analytics.filters import FilterParams, build_filter_sql
from src.domain.metrics import CORE_METRICS
from src.infrastructure.duckdb_store import DuckDBStore


class OverviewQueries:
    """Date bounds, filter options, and core KPI aggregates."""

    def __init__(self, store: DuckDBStore) -> None:
        """Initialize with a warehouse store."""
        self._store = store

    def date_bounds(self) -> tuple[date | None, date | None]:
        """Return min/max event dates in the warehouse."""
        row = self._store.query_df(
            """
            SELECT
                MIN(CAST(event_timestamp AS DATE)) AS min_date,
                MAX(CAST(event_timestamp AS DATE)) AS max_date
            FROM events
            """
        )
        if row.empty or pd.isna(row.loc[0, "min_date"]):
            return None, None
        min_date = pd.to_datetime(row.loc[0, "min_date"]).date()
        max_date = pd.to_datetime(row.loc[0, "max_date"]).date()
        return min_date, max_date

    def filter_options(self) -> dict[str, list[str]]:
        """Return distinct practice and level values for sidebar filters."""
        practices = self._store.query_df("SELECT DISTINCT practice FROM employees ORDER BY 1")[
            "practice"
        ].tolist()
        levels = self._store.query_df("SELECT DISTINCT level FROM employees ORDER BY 1")[
            "level"
        ].tolist()
        return {"practices": practices, "levels": levels}

    def overview_kpis(self, filters: FilterParams) -> dict[str, Any]:
        """Compute core KPIs aligned with ``CORE_METRICS`` contract keys."""
        where, params = build_filter_sql("s", filters, date_column="session_start")
        sql = f"""
            SELECT
                COUNT(DISTINCT s.user_email) AS active_users,
                COUNT(*) AS session_count,
                COALESCE(SUM(s.total_cost_usd), 0) AS total_cost_usd,
                COALESCE(SUM(s.input_tokens + s.output_tokens), 0) AS total_tokens,
                COALESCE(AVG(s.total_cost_usd), 0) AS avg_session_cost,
                COALESCE(AVG(s.prompt_count), 0) AS avg_prompts_per_session,
                COALESCE(AVG(s.duration_seconds), 0) AS avg_session_duration_seconds
            FROM v_sessions s
            WHERE {where}
        """
        row = self._store.query_df(sql, params).iloc[0].to_dict()

        tool_where, tool_params = build_filter_sql(
            "ev",
            filters,
            practice_alias="emp",
            level_alias="emp",
        )
        tool_sql = f"""
            SELECT
                COUNT(*) FILTER (WHERE ev.event_type = 'claude_code.tool_decision') AS decisions,
                COUNT(*) FILTER (
                    WHERE ev.event_type = 'claude_code.tool_decision' AND ev.decision = 'accept'
                ) AS accepts,
                COUNT(*) FILTER (WHERE ev.event_type = 'claude_code.api_request') AS api_requests,
                COUNT(*) FILTER (WHERE ev.event_type = 'claude_code.api_error') AS api_errors,
                COALESCE(SUM(ev.cache_read_tokens), 0) AS cache_read,
                COALESCE(SUM(ev.cache_creation_tokens), 0) AS cache_create,
                COALESCE(SUM(ev.input_tokens), 0) AS input_tokens
            FROM events ev
            LEFT JOIN employees emp ON ev.user_email = emp.email
            WHERE {tool_where}
        """
        tool_row = self._store.query_df(tool_sql, tool_params).iloc[0]
        decisions = int(tool_row["decisions"] or 0)
        accepts = int(tool_row["accepts"] or 0)
        api_requests = int(tool_row["api_requests"] or 0)
        api_errors = int(tool_row["api_errors"] or 0)
        cache_denom = (
            float(tool_row["cache_read"] or 0)
            + float(tool_row["cache_create"] or 0)
            + float(tool_row["input_tokens"] or 0)
        )

        row["tool_accept_rate"] = (accepts / decisions) if decisions else 0.0
        row["api_error_rate"] = (
            api_errors / (api_requests + api_errors) if (api_requests + api_errors) else 0.0
        )
        row["cache_read_ratio"] = (
            float(tool_row["cache_read"] or 0) / cache_denom if cache_denom else 0.0
        )

        core_keys = {metric.name for metric in CORE_METRICS}
        missing = core_keys - set(row)
        if missing:
            raise RuntimeError(f"overview_kpis missing CORE_METRICS keys: {sorted(missing)}")
        return {key: row[key] for key in core_keys} | {
            k: v for k, v in row.items() if k not in core_keys
        }
