"""Shared Streamlit UI helpers. Presentation only — no SQL."""

from __future__ import annotations

from datetime import date
from typing import Any

import pandas as pd
import plotly.express as px
import streamlit as st

from src.application.analytics import AnalyticsService, FilterParams

CHART_COLOR = "#1F4E79"
COLORWAY = ["#1F4E79", "#C45C26", "#2F6F4E", "#5B4B8A", "#8B4513", "#3D7EA6"]


def get_service() -> AnalyticsService:
    """Return a process-scoped ``AnalyticsService`` from Streamlit session state."""
    if "analytics_service" not in st.session_state:
        st.session_state.analytics_service = AnalyticsService()
    return st.session_state.analytics_service


def render_sidebar_filters(service: AnalyticsService) -> FilterParams:
    """Render sidebar date/practice/level filters and return ``FilterParams``."""
    min_date, max_date = service.date_bounds()
    options = service.filter_options()

    st.sidebar.header("Filters")
    if min_date is None or max_date is None:
        st.sidebar.warning("No data loaded. Run ingest first.")
        return FilterParams()

    start_default = min_date if isinstance(min_date, date) else pd.to_datetime(min_date).date()
    end_default = max_date if isinstance(max_date, date) else pd.to_datetime(max_date).date()

    date_range = st.sidebar.date_input(
        "Date range",
        value=(start_default, end_default),
        min_value=start_default,
        max_value=end_default,
    )
    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_date, end_date = date_range
    else:
        start_date, end_date = start_default, end_default

    practice = st.sidebar.selectbox(
        "Practice",
        options=["All"] + options["practices"],
    )
    level = st.sidebar.selectbox(
        "Level",
        options=["All"] + options["levels"],
    )

    return FilterParams(
        start_date=start_date,
        end_date=end_date,
        practice=None if practice == "All" else practice,
        level=None if level == "All" else level,
    )


def kpi_row(kpis: dict[str, Any]) -> None:
    """Render the standard eight-KPI metric strip."""
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Active users", f"{int(kpis['active_users']):,}")
    c2.metric("Sessions", f"{int(kpis['session_count']):,}")
    c3.metric("Total cost", f"${float(kpis['total_cost_usd']):,.2f}")
    c4.metric("Avg session cost", f"${float(kpis['avg_session_cost']):,.3f}")

    c5, c6, c7, c8 = st.columns(4)
    c5.metric("Total tokens", f"{int(kpis['total_tokens']):,}")
    c6.metric("Tool accept rate", f"{float(kpis['tool_accept_rate']):.1%}")
    c7.metric("API error rate", f"{float(kpis['api_error_rate']):.2%}")
    c8.metric("Cache read ratio", f"{float(kpis['cache_read_ratio']):.1%}")


def insight_box(bullets: list[str]) -> None:
    """Render a markdown bullet list of insight callouts."""
    st.markdown("### Insights")
    for bullet in bullets:
        st.markdown(f"- {bullet}")


def line_chart(df: pd.DataFrame, x: str, y: str, title: str) -> None:
    """Render a Plotly line chart, or an empty-state message."""
    if df.empty:
        st.info("No data for the selected filters.")
        return
    fig = px.line(df, x=x, y=y, title=title, color_discrete_sequence=[CHART_COLOR])
    fig.update_layout(margin=dict(l=10, r=10, t=40, b=10), height=360)
    st.plotly_chart(fig, use_container_width=True)


def bar_chart(df: pd.DataFrame, x: str, y: str, title: str, color: str | None = None) -> None:
    """Render a Plotly bar chart, or an empty-state message."""
    if df.empty:
        st.info("No data for the selected filters.")
        return
    fig = px.bar(
        df,
        x=x,
        y=y,
        title=title,
        color=color,
        color_discrete_sequence=COLORWAY if color else [CHART_COLOR],
    )
    fig.update_layout(margin=dict(l=10, r=10, t=40, b=10), height=360)
    st.plotly_chart(fig, use_container_width=True)


def pie_chart(df: pd.DataFrame, names: str, values: str, title: str) -> None:
    """Render a Plotly pie chart, or an empty-state message."""
    if df.empty:
        st.info("No data for the selected filters.")
        return
    fig = px.pie(df, names=names, values=values, title=title, color_discrete_sequence=COLORWAY)
    fig.update_layout(margin=dict(l=10, r=10, t=40, b=10), height=360)
    st.plotly_chart(fig, use_container_width=True)
