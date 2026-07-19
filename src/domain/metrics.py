"""Metric contracts shared by analytics services and documentation."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MetricDefinition:
    """Named metric with a short product-facing description."""

    name: str
    description: str


CORE_METRICS: tuple[MetricDefinition, ...] = (
    MetricDefinition("active_users", "Distinct users with at least one event in the period"),
    MetricDefinition("session_count", "Distinct Claude Code sessions"),
    MetricDefinition("total_cost_usd", "Sum of api_request cost_usd"),
    MetricDefinition("total_tokens", "Sum of input + output tokens from api_request"),
    MetricDefinition("avg_session_cost", "Mean cost per session"),
    MetricDefinition("tool_accept_rate", "Accepted tool decisions / all tool decisions"),
    MetricDefinition("api_error_rate", "api_error events / (api_request + api_error)"),
    MetricDefinition("cache_read_ratio", "cache_read_tokens / (cache_read + cache_create + input)"),
)
