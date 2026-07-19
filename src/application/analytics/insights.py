"""Narrative insight bullets composed from metric queries."""

from __future__ import annotations

from src.application.analytics.cost import CostQueries
from src.application.analytics.filters import FilterParams
from src.application.analytics.overview import OverviewQueries
from src.application.analytics.platform import PlatformQueries


class InsightBuilder:
    """Compose short actionable callouts for dashboard personas."""

    def __init__(
        self,
        overview: OverviewQueries,
        platform: PlatformQueries,
        cost: CostQueries,
    ) -> None:
        """Initialize with query collaborators used by insight composition."""
        self._overview = overview
        self._platform = platform
        self._cost = cost

    def insight_bullets(self, filters: FilterParams) -> list[str]:
        """Return short actionable callouts for dashboard personas."""
        kpis = self._overview.overview_kpis(filters)
        models = self._platform.model_mix(filters)
        tools = self._platform.tool_stats(filters)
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
            bullets.append(f"Tool accept rate is {accept_rate:.0%}; most used tool is {top_tool}.")

        bullets.append(
            f"API error rate: {float(kpis['api_error_rate']):.2%}; "
            f"cache read ratio: {float(kpis['cache_read_ratio']):.0%}."
        )

        anomalies = self._cost.cost_anomalies(filters)
        flagged = anomalies[anomalies["is_anomaly"]] if not anomalies.empty else anomalies
        if not flagged.empty:
            day = flagged.iloc[0]["usage_date"]
            bullets.append(
                f"Cost anomaly detected on {day} (z={float(flagged.iloc[0]['z_score']):.1f})."
            )

        return bullets
