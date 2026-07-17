-- Core warehouse tables. Idempotent rebuild via DROP/CREATE in the repository.

CREATE TABLE IF NOT EXISTS employees (
    email VARCHAR PRIMARY KEY,
    full_name VARCHAR NOT NULL,
    practice VARCHAR NOT NULL,
    level VARCHAR NOT NULL,
    location VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS events (
    event_id VARCHAR PRIMARY KEY,
    event_type VARCHAR NOT NULL,
    event_name VARCHAR NOT NULL,
    event_timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
    session_id VARCHAR NOT NULL,
    user_email VARCHAR NOT NULL,
    user_id VARCHAR,
    organization_id VARCHAR,
    account_uuid VARCHAR,
    terminal_type VARCHAR,
    os_type VARCHAR,
    host_name VARCHAR,
    service_version VARCHAR,
    model VARCHAR,
    input_tokens INTEGER,
    output_tokens INTEGER,
    cache_read_tokens INTEGER,
    cache_creation_tokens INTEGER,
    cost_usd DOUBLE,
    duration_ms INTEGER,
    tool_name VARCHAR,
    decision VARCHAR,
    decision_source VARCHAR,
    success BOOLEAN,
    prompt_length INTEGER,
    error_message VARCHAR,
    status_code VARCHAR,
    attempt INTEGER,
    tool_result_size_bytes INTEGER,
    year INTEGER,
    month INTEGER,
    day INTEGER
);

CREATE INDEX IF NOT EXISTS idx_events_timestamp ON events(event_timestamp);
CREATE INDEX IF NOT EXISTS idx_events_session ON events(session_id);
CREATE INDEX IF NOT EXISTS idx_events_user ON events(user_email);
CREATE INDEX IF NOT EXISTS idx_events_type ON events(event_type);
