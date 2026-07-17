"""Reader / flatten tests."""

from __future__ import annotations

from pathlib import Path

from src.infrastructure.readers import (
    count_batches,
    iter_telemetry_events,
    read_employees,
)


def test_count_batches_and_parse(sample_raw_dir: Path) -> None:
    path = sample_raw_dir / "telemetry_logs.jsonl"
    assert count_batches(path) == 1

    results = list(iter_telemetry_events(path))
    assert len(results) == 4
    valid = [e for e, ok in results if ok]
    invalid = [e for e, ok in results if not ok]
    assert len(valid) == 3
    assert len(invalid) == 1
    assert valid[0].user_email == "ada.lovelace@example.com"


def test_read_employees(sample_raw_dir: Path) -> None:
    employees = read_employees(sample_raw_dir / "employees.csv")
    assert len(employees) == 1
    assert employees[0].practice == "Platform"
