"""Streamlit entrypoint — overview home for Claude Code analytics."""

from __future__ import annotations

import streamlit as st

from src.presentation.components import (
    get_service,
    insight_box,
    kpi_row,
    line_chart,
    render_sidebar_filters,
)

st.set_page_config(
    page_title="Claude Code Analytics",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("Claude Code Usage Analytics")
st.caption(
    "Interactive insights from Claude Code telemetry — "
    "use the sidebar pages for Engineering Manager, Product/Platform, and FinOps views."
)

service = get_service()
filters = render_sidebar_filters(service)

try:
    kpis = service.overview_kpis(filters)
    daily = service.daily_usage(filters)
    bullets = service.insight_bullets(filters)
except Exception as exc:  # noqa: BLE001 - UI boundary
    st.error(
        f"Could not load analytics. Ensure the warehouse exists "
        f"(`python -m src.application.ingest`). Details: {exc}"
    )
    st.stop()

kpi_row(kpis)
insight_box(bullets)

left, right = st.columns(2)
with left:
    line_chart(daily, "usage_date", "total_cost_usd", "Daily cost (USD)")
with right:
    line_chart(daily, "usage_date", "session_count", "Daily sessions")

st.markdown("#### Persona dashboards")
st.markdown(
    """
- **Engineering Manager** — adoption by practice/level, power users, session depth  
- **Product / Platform** — model mix, tools, errors, cache efficiency  
- **FinOps** — cost trends, cost drivers, daily anomalies  
"""
)
