"""Pydantic-based validation for raw telemetry payloads."""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from typing import Any

from pydantic import ValidationError

from src.domain.models import Employee, EventType, TelemetryEvent

logger = logging.getLogger(__name__)


def _as_int(value: Any) -> int | None:
    """Coerce a raw attribute value to int, or None if empty/invalid."""
    if value is None or value == "":
        return None
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def _as_float(value: Any) -> float | None:
    """Coerce a raw attribute value to float, or None if empty/invalid."""
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _as_bool(value: Any) -> bool | None:
    """Coerce a raw attribute value to bool, or None if empty/invalid."""
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"true", "1", "yes"}


def parse_employee_row(row: dict[str, str]) -> Employee | None:
    """Validate one employees CSV row; return None when invalid."""
    try:
        return Employee.model_validate(row)
    except ValidationError as exc:
        logger.warning("Invalid employee row skipped: %s (%s)", row, exc)
        return None


def parse_log_event(
    log_event: dict[str, Any],
    *,
    year: int | None = None,
    month: int | None = None,
    day: int | None = None,
) -> TelemetryEvent | None:
    """Validate and normalize a single CloudWatch ``logEvents`` entry."""
    try:
        message = log_event.get("message")
        if isinstance(message, str):
            payload = json.loads(message)
        elif isinstance(message, dict):
            payload = message
        else:
            raise ValueError("missing message")

        body = payload.get("body")
        if body not in {e.value for e in EventType}:
            raise ValueError(f"unsupported event type: {body}")

        attrs = payload.get("attributes") or {}
        resource = payload.get("resource") or {}

        event_id = str(log_event.get("id") or "")
        if not event_id:
            raise ValueError("missing event id")

        ts = attrs.get("event.timestamp")
        if not ts and log_event.get("timestamp") is not None:
            ts = datetime.fromtimestamp(int(log_event["timestamp"]) / 1000, tz=UTC)

        decision = attrs.get("decision") or attrs.get("decision_type")
        decision_source = attrs.get("source") or attrs.get("decision_source")

        event = TelemetryEvent(
            event_id=event_id,
            event_type=EventType(body),
            event_name=str(attrs.get("event.name") or body.split(".")[-1]),
            event_timestamp=ts,
            session_id=str(attrs.get("session.id") or ""),
            user_email=str(attrs.get("user.email") or ""),
            user_id=attrs.get("user.id"),
            organization_id=attrs.get("organization.id"),
            account_uuid=attrs.get("user.account_uuid"),
            terminal_type=attrs.get("terminal.type"),
            os_type=resource.get("os.type"),
            host_name=resource.get("host.name"),
            service_version=resource.get("service.version"),
            model=attrs.get("model"),
            input_tokens=_as_int(attrs.get("input_tokens")),
            output_tokens=_as_int(attrs.get("output_tokens")),
            cache_read_tokens=_as_int(attrs.get("cache_read_tokens")),
            cache_creation_tokens=_as_int(attrs.get("cache_creation_tokens")),
            cost_usd=_as_float(attrs.get("cost_usd")),
            duration_ms=_as_int(attrs.get("duration_ms")),
            tool_name=attrs.get("tool_name"),
            decision=decision,
            decision_source=decision_source,
            success=_as_bool(attrs.get("success")),
            prompt_length=_as_int(attrs.get("prompt_length")),
            error_message=attrs.get("error"),
            status_code=(
                str(attrs["status_code"]) if attrs.get("status_code") is not None else None
            ),
            attempt=_as_int(attrs.get("attempt")),
            tool_result_size_bytes=_as_int(attrs.get("tool_result_size_bytes")),
            year=year,
            month=month,
            day=day,
            raw_attributes=dict(attrs),
        )

        if not event.session_id or not event.user_email:
            raise ValueError("session.id and user.email are required")

        return event
    except (ValidationError, ValueError, TypeError, json.JSONDecodeError, KeyError) as exc:
        logger.debug("Invalid log event skipped: %s", exc)
        return None
