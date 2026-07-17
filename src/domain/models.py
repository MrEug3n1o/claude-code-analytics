"""Domain entities for Claude Code telemetry."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EventType(str, Enum):
    USER_PROMPT = "claude_code.user_prompt"
    API_REQUEST = "claude_code.api_request"
    TOOL_DECISION = "claude_code.tool_decision"
    TOOL_RESULT = "claude_code.tool_result"
    API_ERROR = "claude_code.api_error"


class Employee(BaseModel):
    """Employee dimension row."""

    model_config = ConfigDict(str_strip_whitespace=True)

    email: str
    full_name: str
    practice: str
    level: str
    location: str


class TelemetryEvent(BaseModel):
    """Normalized telemetry event ready for warehouse load."""

    model_config = ConfigDict(str_strip_whitespace=True)

    event_id: str
    event_type: EventType
    event_name: str
    event_timestamp: datetime
    session_id: str
    user_email: str
    user_id: str | None = None
    organization_id: str | None = None
    account_uuid: str | None = None
    terminal_type: str | None = None
    os_type: str | None = None
    host_name: str | None = None
    service_version: str | None = None
    model: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    cache_read_tokens: int | None = None
    cache_creation_tokens: int | None = None
    cost_usd: float | None = None
    duration_ms: int | None = None
    tool_name: str | None = None
    decision: str | None = None
    decision_source: str | None = None
    success: bool | None = None
    prompt_length: int | None = None
    error_message: str | None = None
    status_code: str | None = None
    attempt: int | None = None
    tool_result_size_bytes: int | None = None
    year: int | None = None
    month: int | None = None
    day: int | None = None
    raw_attributes: dict[str, Any] = Field(default_factory=dict)

    @field_validator("event_timestamp", mode="before")
    @classmethod
    def parse_timestamp(cls, value: Any) -> Any:
        if isinstance(value, datetime):
            return value
        if isinstance(value, str):
            # Generator uses millisecond precision with trailing Z
            normalized = value.replace("Z", "+00:00")
            if "." in normalized:
                # Ensure fromisoformat can parse fractional seconds
                return datetime.fromisoformat(normalized)
            return datetime.fromisoformat(normalized)
        return value


class IngestReport(BaseModel):
    """Summary of an ingest run."""

    batches_read: int = 0
    events_parsed: int = 0
    events_valid: int = 0
    events_invalid: int = 0
    employees_loaded: int = 0
