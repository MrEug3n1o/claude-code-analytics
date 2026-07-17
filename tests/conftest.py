"""Shared pytest fixtures with a tiny synthetic warehouse."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from src.application.ingest import IngestPipeline
from src.config import Settings
from src.infrastructure.duckdb_store import DuckDBStore


def _event_message(
    *,
    body: str,
    event_name: str,
    ts: str,
    session_id: str,
    email: str,
    extra: dict | None = None,
) -> str:
    attrs = {
        "event.timestamp": ts,
        "organization.id": "org-1",
        "session.id": session_id,
        "terminal.type": "vscode",
        "user.account_uuid": "acc-1",
        "user.email": email,
        "user.id": "user-1",
        "event.name": event_name,
    }
    if extra:
        attrs.update(extra)
    payload = {
        "body": body,
        "attributes": attrs,
        "scope": {"name": "com.anthropic.claude_code.events", "version": "2.1.63"},
        "resource": {
            "host.arch": "arm64",
            "host.name": "host-1",
            "os.type": "darwin",
            "os.version": "24.0",
            "service.name": "claude-code-None",
            "service.version": "2.1.63",
        },
    }
    return json.dumps(payload)


@pytest.fixture
def sample_raw_dir(tmp_path: Path) -> Path:
    raw = tmp_path / "raw"
    raw.mkdir()

    ts = "2026-01-15T10:00:00.000Z"
    session_id = "sess-1"
    email = "ada.lovelace@example.com"

    events = [
        {
            "id": "1",
            "timestamp": int(
                datetime(2026, 1, 15, 10, 0, tzinfo=timezone.utc).timestamp() * 1000
            ),
            "message": _event_message(
                body="claude_code.user_prompt",
                event_name="user_prompt",
                ts=ts,
                session_id=session_id,
                email=email,
                extra={"prompt": "<REDACTED>", "prompt_length": "120"},
            ),
        },
        {
            "id": "2",
            "timestamp": int(
                datetime(2026, 1, 15, 10, 0, 5, tzinfo=timezone.utc).timestamp() * 1000
            ),
            "message": _event_message(
                body="claude_code.api_request",
                event_name="api_request",
                ts="2026-01-15T10:00:05.000Z",
                session_id=session_id,
                email=email,
                extra={
                    "model": "claude-haiku-4-5-20251001",
                    "input_tokens": "100",
                    "output_tokens": "50",
                    "cache_read_tokens": "1000",
                    "cache_creation_tokens": "10",
                    "cost_usd": "0.01",
                    "duration_ms": "500",
                },
            ),
        },
        {
            "id": "3",
            "timestamp": int(
                datetime(2026, 1, 15, 10, 0, 6, tzinfo=timezone.utc).timestamp() * 1000
            ),
            "message": _event_message(
                body="claude_code.tool_decision",
                event_name="tool_decision",
                ts="2026-01-15T10:00:06.000Z",
                session_id=session_id,
                email=email,
                extra={
                    "tool_name": "Read",
                    "decision": "accept",
                    "source": "config",
                },
            ),
        },
        {
            "id": "bad",
            "timestamp": 0,
            "message": '{"body": "unknown.event", "attributes": {}}',
        },
    ]

    batch = {
        "messageType": "DATA_MESSAGE",
        "owner": "123",
        "logGroup": "/claude-code/telemetry",
        "logStream": "otel-collector",
        "subscriptionFilters": ["logs-to-s3"],
        "logEvents": events,
        "year": 2026,
        "month": 1,
        "day": 15,
    }

    (raw / "telemetry_logs.jsonl").write_text(json.dumps(batch) + "\n", encoding="utf-8")
    (raw / "employees.csv").write_text(
        "email,full_name,practice,level,location\n"
        "ada.lovelace@example.com,Ada Lovelace,Platform,L5,UK\n",
        encoding="utf-8",
    )
    return raw


@pytest.fixture
def settings(tmp_path: Path, sample_raw_dir: Path) -> Settings:
    warehouse = tmp_path / "warehouse" / "analytics.duckdb"
    root = Path(__file__).resolve().parent.parent
    return Settings(
        raw_data_dir=sample_raw_dir,
        warehouse_path=warehouse,
        project_root=root,
    )


@pytest.fixture
def ingested_store(settings: Settings) -> DuckDBStore:
    report = IngestPipeline(settings).run()
    assert report.events_valid == 3
    assert report.events_invalid == 1
    store = DuckDBStore(
        settings.warehouse_path,
        settings.schema_sql_path,
        settings.views_sql_path,
    )
    yield store
    store.close()
