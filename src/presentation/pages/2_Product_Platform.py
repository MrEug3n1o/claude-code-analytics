"""Product / Platform persona dashboard."""

from __future__ import annotations

import streamlit as st

from src.presentation.components import (
    bar_chart,
    get_service,
    insight_box,
    kpi_row,
    pie_chart,
    render_sidebar_filters,
)

st.set_page_config(page_title="Product / Platform", layout="wide")
st.title("Product / Platform")
st.caption("Model mix, tool behavior, reliability, and cache efficiency.")

service = get_service()
filters = render_sidebar_filters(service)

kpis = service.overview_kpis(filters)
kpi_row(kpis)
insight_box(service.insight_bullets(filters))

models = service.model_mix(filters)
tools = service.tool_stats(filters)
errors = service.error_stats(filters)

c1, c2 = st.columns(2)
with c1:
    pie_chart(models, "model", "request_count", "API requests by model")
with c2:
    if not models.empty:
        models = models.copy()
        denom = (
            models["cache_read_tokens"]
            + models["input_tokens"].clip(lower=0)
            + 1
        )
        models["cache_efficiency"] = models["cache_read_tokens"] / denom
        bar_chart(models, "model", "cache_efficiency", "Cache read share by model")

st.subheader("Tool decisions")
if not tools.empty:
    tools_view = tools.copy()
    tools_view["accept_rate"] = tools_view.apply(
        lambda r: (r["accepts"] / r["decisions"]) if r["decisions"] else 0.0,
        axis=1,
    )
    bar_chart(tools_view, "tool_name", "decisions", "Tool usage volume")
    bar_chart(tools_view, "tool_name", "accept_rate", "Tool accept rate")
    st.dataframe(tools_view, use_container_width=True, hide_index=True)

st.subheader("API errors")
if errors.empty:
    st.success("No API errors in the selected period.")
else:
    bar_chart(errors.head(12), "error_message", "error_count", "Top error messages")
    st.dataframe(errors, use_container_width=True, hide_index=True)
