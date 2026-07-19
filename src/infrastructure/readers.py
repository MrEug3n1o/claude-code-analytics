"""File readers for raw telemetry JSONL and employees CSV."""

from __future__ import annotations

import csv
import json
import logging
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from src.domain.models import Employee, TelemetryEvent
from src.infrastructure.validators import parse_employee_row, parse_log_event

logger = logging.getLogger(__name__)


def iter_telemetry_batches(path: Path) -> Iterator[dict[str, Any]]:
    """Yield CloudWatch-style log batches from a JSONL file."""
    if not path.exists():
        raise FileNotFoundError(f"Telemetry file not found: {path}")

    with path.open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError as exc:
                logger.warning("Skipping malformed JSONL line %s: %s", line_no, exc)


def iter_telemetry_events(path: Path) -> Iterator[tuple[TelemetryEvent | None, bool]]:
    """Yield ``(event_or_none, was_valid)`` for each ``logEvents`` entry."""
    for batch in iter_telemetry_batches(path):
        year = batch.get("year")
        month = batch.get("month")
        day = batch.get("day")
        for log_event in batch.get("logEvents") or []:
            event = parse_log_event(log_event, year=year, month=month, day=day)
            yield event, event is not None


def read_employees(path: Path) -> list[Employee]:
    """Load and validate the employees dimension CSV."""
    if not path.exists():
        raise FileNotFoundError(f"Employees file not found: {path}")

    employees: list[Employee] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            employee = parse_employee_row(row)
            if employee is not None:
                employees.append(employee)
    return employees


def count_batches(path: Path) -> int:
    """Count CloudWatch batches in a telemetry JSONL file (full scan)."""
    return sum(1 for _ in iter_telemetry_batches(path))
