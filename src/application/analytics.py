"""Analytics service: named metrics backed by warehouse views."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

import pandas as pd

from src.config import Settings, get_settings
from src.infrastructure.duckdb_store import DuckDBStore


@dataclass(frozen=True)
class FilterParams:
    """Shared dashboard / query filters."""

    start_date: date | None = None
    end_date: date | None = None
    practice: str | None = None
    level: str | None = None


class AnalyticsService:
    """Read-model queries for product insights. Presentation depends only on this."""

    def __init__(
        self,
        store: DuckDBStore | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self._owned_store = store is None
        self.store = store or DuckDBStore(
            self.settings.warehouse_path,
            self.settings.schema_sql_path,
            self.settings.views_sql_path,
        )

    def close(self) -> None:
        if self._owned_store:
            self.store.close()

    def __enter__(self) -> AnalyticsService:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def _filter_sql(
        self,
        alias: str,
        filters: FilterParams,
        *,
        date_column: str = "event_timestamp",
        include_practice: bool = True,
        include_level: bool = True,
    ) -> tuple[str, list[Any]]:
        clauses: list[str] = ["1=1"]
        params: list[Any] = []

        if filters.start_date is not None:
            clauses.append(f"CAST({alias}.{date_column} AS DATE) >= ?")
            params.append(filters.start_date)
        if filters.end_date is not None:
            clauses.append(f"CAST({alias}.{date_column} AS DATE) <= ?")
            params.append(filters.end_date)
        if include_practice and filters.practice:
            clauses.append(f"{alias}.practice = ?")
            params.append(filters.practice)
        if include_level and filters.level:
            clauses.append(f"{alias}.level = ?")
            params.append(filters.level)

        return " AND ".join(clauses), params

    def date_bounds(self) -> tuple[date | None, date | None]:
        row = self.store.query_df(
            """
            SELECT
                MIN(CAST(event_timestamp AS DATE)) AS min_date,
                MAX(CAST(event_timestamp AS DATE)) AS max_date
            FROM events
            """
        )
        if row.empty or pd.isna(row.loc[0, "min_date"]):
            return None, None
        return row.loc[0, "min_date"], row.loc[0, "max_date"]

    def filter_options(self) -> dict[str, list[str]]:
        practices = self.store.query_df(
            "SELECT DISTINCT practice FROM employees ORDER BY 1"
        )["practice"].tolist()
        levels = self.store.query_df(
            "SELECT DISTINCT level FROM employees ORDER BY 1"
        )["level"].tolist()
        return {"practices": practices, "levels": levels}

    def overview_kpis(self, filters: FilterParams) -> dict[str, Any]:
        where, params = self._filter_sql("s", filters, date_column="session_start")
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
        row = self.store.query_df(sql, params).iloc[0].to_dict()

        tool_where, tool_params = self._filter_sql(
            "ev", filters, include_practice=False, include_level=False
        )
        # Enrich with employee filters via join when needed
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
        if filters.practice:
            tool_sql += " AND emp.practice = ?"
            tool_params.append(filters.practice)
        if filters.level:
            tool_sql += " AND emp.level = ?"
            tool_params.append(filters.level)

        tool_row = self.store.query_df(tool_sql, tool_params).iloc[0]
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
        return row

    def adoption_by_practice(self, filters: FilterParams) -> pd.DataFrame:
        where, params = self._filter_sql(
            "s", filters, date_column="session_start", include_practice=False
        )
        return self.store.query_df(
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
        where, params = self._filter_sql(
            "s", filters, date_column="session_start", include_level=False
        )
        return self.store.query_df(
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
        where, params = self._filter_sql("s", filters, date_column="session_start")
        params.append(limit)
        return self.store.query_df(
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

    def daily_usage(self, filters: FilterParams) -> pd.DataFrame:
        where, params = self._filter_sql("d", filters, date_column="usage_date")
        return self.store.query_df(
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

    def model_mix(self, filters: FilterParams) -> pd.DataFrame:
        # Filter via events join for date accuracy (v_model_stats is practice-grain).
        clauses = ["ev.event_type = 'claude_code.api_request'", "ev.model IS NOT NULL"]
        params: list[Any] = []
        if filters.start_date is not None:
            clauses.append("CAST(ev.event_timestamp AS DATE) >= ?")
            params.append(filters.start_date)
        if filters.end_date is not None:
            clauses.append("CAST(ev.event_timestamp AS DATE) <= ?")
            params.append(filters.end_date)
        if filters.practice:
            clauses.append("emp.practice = ?")
            params.append(filters.practice)
        if filters.level:
            clauses.append("emp.level = ?")
            params.append(filters.level)
        where = " AND ".join(clauses)
        return self.store.query_df(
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
        clauses = [
            "ev.event_type IN ('claude_code.tool_decision', 'claude_code.tool_result')"
        ]
        params: list[Any] = []
        if filters.start_date is not None:
            clauses.append("CAST(ev.event_timestamp AS DATE) >= ?")
            params.append(filters.start_date)
        if filters.end_date is not None:
            clauses.append("CAST(ev.event_timestamp AS DATE) <= ?")
            params.append(filters.end_date)
        if filters.practice:
            clauses.append("emp.practice = ?")
            params.append(filters.practice)
        if filters.level:
            clauses.append("emp.level = ?")
            params.append(filters.level)
        where = " AND ".join(clauses)
        return self.store.query_df(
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
        clauses = ["ev.event_type = 'claude_code.api_error'"]
        params: list[Any] = []
        if filters.start_date is not None:
            clauses.append("CAST(ev.event_timestamp AS DATE) >= ?")
            params.append(filters.start_date)
        if filters.end_date is not None:
            clauses.append("CAST(ev.event_timestamp AS DATE) <= ?")
            params.append(filters.end_date)
        if filters.practice:
            clauses.append("emp.practice = ?")
            params.append(filters.practice)
        if filters.level:
            clauses.append("emp.level = ?")
            params.append(filters.level)
        where = " AND ".join(clauses)
        return self.store.query_df(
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

    def cost_by_model(self, filters: FilterParams) -> pd.DataFrame:
        return self.model_mix(filters)

    def cost_anomalies(self, filters: FilterParams, z_threshold: float = 2.0) -> pd.DataFrame:
        """Flag daily total cost outliers using a simple z-score."""
        daily = self.daily_usage(filters)
        if daily.empty or len(daily) < 3:
            return pd.DataFrame(
                columns=["usage_date", "total_cost_usd", "z_score", "is_anomaly"]
            )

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

    def insight_bullets(self, filters: FilterParams) -> list[str]:
        """Short actionable callouts for dashboard personas."""
        kpis = self.overview_kpis(filters)
        models = self.model_mix(filters)
        tools = self.tool_stats(filters)
        bullets: list[str] = []

        bullets.append(
            f"{int(kpis['active_users'])} active users ran "
            f"{int(kpis['session_count'])} sessions "
            f"(${float(kpis['total_cost_usd']):.2f} total cost)."
        )

        if not models.empty:
            top = models.iloc[0]
            share = (
                float(top["request_count"]) / float(models["request_count"].sum())
                if models["request_count"].sum()
                else 0
            )
            bullets.append(
                f"Top model by volume: {top['model']} "
                f"({share:.0%} of API requests, ${float(top['total_cost_usd']):.2f})."
            )

        if not tools.empty and tools["decisions"].sum() > 0:
            accept_rate = float(tools["accepts"].sum()) / float(tools["decisions"].sum())
            top_tool = tools.iloc[0]["tool_name"]
            bullets.append(
                f"Tool accept rate is {accept_rate:.0%}; most used tool is {top_tool}."
            )

        bullets.append(
            f"API error rate: {float(kpis['api_error_rate']):.2%}; "
            f"cache read ratio: {float(kpis['cache_read_ratio']):.0%}."
        )

        anomalies = self.cost_anomalies(filters)
        flagged = anomalies[anomalies["is_anomaly"]] if not anomalies.empty else anomalies
        if not flagged.empty:
            day = flagged.iloc[0]["usage_date"]
            bullets.append(
                f"Cost anomaly detected on {day} "
                f"(z={float(flagged.iloc[0]['z_score']):.1f})."
            )

        return bullets
