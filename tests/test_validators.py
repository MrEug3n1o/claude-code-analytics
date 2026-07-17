"""Validator unit tests."""

from __future__ import annotations

import json

from src.domain.models import EventType
from src.infrastructure.validators import parse_employee_row, parse_log_event


def test_parse_employee_row_valid() -> None:
    employee = parse_employee_row(
        {
            "email": "a@example.com",
            "full_name": "A User",
            "practice": "Platform",
            "level": "L5",
            "location": "UK",
        }
    )
    assert employee is not None
    assert employee.email == "a@example.com"


def test_parse_employee_row_invalid() -> None:
    assert parse_employee_row({"email": "only"}) is None


def test_parse_log_event_api_request() -> None:
    message = {
        "body": "claude_code.api_request",
        "attributes": {
            "event.timestamp": "2026-01-15T10:00:00.000Z",
            "session.id": "s1",
            "user.email": "a@example.com",
            "event.name": "api_request",
            "model": "claude-haiku-4-5-20251001",
            "cost_usd": "0.02",
            "input_tokens": "10",
            "output_tokens": "5",
        },
        "resource": {"os.type": "darwin"},
    }
    event = parse_log_event(
        {"id": "99", "timestamp": 0, "message": json.dumps(message)},
        year=2026,
        month=1,
        day=15,
    )
    assert event is not None
    assert event.event_type == EventType.API_REQUEST
    assert event.cost_usd == 0.02
    assert event.input_tokens == 10


def test_parse_log_event_rejects_unknown_type() -> None:
    event = parse_log_event(
        {
            "id": "1",
            "message": json.dumps({"body": "nope", "attributes": {}}),
        }
    )
    assert event is None


def test_parse_log_event_requires_session_and_email() -> None:
    message = {
        "body": "claude_code.user_prompt",
        "attributes": {
            "event.timestamp": "2026-01-15T10:00:00.000Z",
            "event.name": "user_prompt",
            "prompt_length": "1",
        },
        "resource": {},
    }
    event = parse_log_event({"id": "1", "message": json.dumps(message)})
    assert event is None
