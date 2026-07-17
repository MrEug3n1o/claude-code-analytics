"""Engineering Manager persona dashboard."""

from __future__ import annotations

import streamlit as st

from src.presentation.components import (
    bar_chart,
    get_service,
    insight_box,
    kpi_row,
    render_sidebar_filters,
)

st.set_page_config(page_title="Engineering Manager", layout="wide")
st.title("Engineering Manager")
st.caption("Adoption, session depth, and who is driving Claude Code usage.")

service = get_service()
filters = render_sidebar_filters(service)

kpis = service.overview_kpis(filters)
kpi_row(kpis)
insight_box(service.insight_bullets(filters)[:3])

by_practice = service.adoption_by_practice(filters)
by_level = service.adoption_by_level(filters)
top_users = service.top_users(filters)

c1, c2 = st.columns(2)
with c1:
    bar_chart(by_practice, "practice", "sessions", "Sessions by practice")
with c2:
    bar_chart(by_level, "level", "active_users", "Active users by level")

st.subheader("Session depth by practice")
if not by_practice.empty:
    bar_chart(by_practice, "practice", "avg_prompts", "Avg prompts per session")

st.subheader("Top users by cost")
st.dataframe(
    top_users.rename(
        columns={
            "user_email": "Email",
            "full_name": "Name",
            "practice": "Practice",
            "level": "Level",
            "sessions": "Sessions",
            "total_cost_usd": "Cost (USD)",
            "prompts": "Prompts",
            "avg_duration_seconds": "Avg duration (s)",
        }
    ),
    use_container_width=True,
    hide_index=True,
)
