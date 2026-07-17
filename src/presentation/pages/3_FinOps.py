"""FinOps persona dashboard."""

from __future__ import annotations

import streamlit as st

from src.presentation.components import (
    bar_chart,
    get_service,
    insight_box,
    kpi_row,
    line_chart,
    render_sidebar_filters,
)

st.set_page_config(page_title="FinOps", layout="wide")
st.title("FinOps")
st.caption("Cost trends, model spend drivers, and daily cost anomalies.")

service = get_service()
filters = render_sidebar_filters(service)

kpis = service.overview_kpis(filters)
kpi_row(kpis)
insight_box(service.insight_bullets(filters))

daily = service.daily_usage(filters)
models = service.cost_by_model(filters)
anomalies = service.cost_anomalies(filters)
by_practice = service.adoption_by_practice(filters)

line_chart(daily, "usage_date", "total_cost_usd", "Daily spend (USD)")

c1, c2 = st.columns(2)
with c1:
    bar_chart(models, "model", "total_cost_usd", "Spend by model")
with c2:
    bar_chart(by_practice, "practice", "total_cost_usd", "Spend by practice")

st.subheader("Cost per session by practice")
if not by_practice.empty:
    practice_cost = by_practice.copy()
    practice_cost["cost_per_session"] = practice_cost.apply(
        lambda r: (r["total_cost_usd"] / r["sessions"]) if r["sessions"] else 0.0,
        axis=1,
    )
    bar_chart(practice_cost, "practice", "cost_per_session", "Avg cost per session")

st.subheader("Daily cost anomalies (z-score ≥ 2)")
flagged = anomalies[anomalies["is_anomaly"]] if not anomalies.empty else anomalies
if flagged.empty:
    st.info("No cost anomalies detected for the selected filters.")
else:
    st.dataframe(
        flagged.rename(
            columns={
                "usage_date": "Date",
                "total_cost_usd": "Cost (USD)",
                "z_score": "Z-score",
                "is_anomaly": "Anomaly",
            }
        ),
        use_container_width=True,
        hide_index=True,
    )

with st.expander("Full daily z-score series"):
    st.dataframe(anomalies, use_container_width=True, hide_index=True)
