---
name: claude-telemetry-analyst
description: >-
  Analyze Claude Code telemetry in this repo: CloudWatch JSONL schema, employee
  joins, DuckDB warehouse views, and AnalyticsService metrics. Use when querying
  the dataset, adding dashboards/insights, debugging ingest, or explaining usage
  patterns for product decisions.
---

# Claude Telemetry Analyst

## When to use

- Exploring or querying `telemetry_logs.jsonl` / `analytics.duckdb`
- Adding a metric, view, or Streamlit chart
- Explaining cost, tools, models, errors, or adoption

## Raw data layout

| File | Format | Role |
|------|--------|------|
| `data/raw/telemetry_logs.jsonl` | JSONL CloudWatch batches | Fact source |
| `data/raw/employees.csv` | CSV | Dimension: practice, level, location |

Each JSONL line is a batch:

```json
{
  "messageType": "DATA_MESSAGE",
  "logGroup": "/claude-code/telemetry",
  "logEvents": [{"id": "...", "timestamp": 0, "message": "{...otel event...}"}],
  "year": 2026, "month": 1, "day": 15
}
```

Parsed `message` fields:

- `body` — event type
- `attributes` — metrics + `session.id`, `user.email`, model/tokens/cost/tools
- `resource` — host/OS/service metadata

### Event types

| `body` | Key attributes |
|--------|----------------|
| `claude_code.user_prompt` | `prompt_length` (prompt redacted) |
| `claude_code.api_request` | `model`, tokens, `cost_usd`, `duration_ms` |
| `claude_code.tool_decision` | `tool_name`, `decision`, `source` |
| `claude_code.tool_result` | `tool_name`, `success`, `duration_ms` |
| `claude_code.api_error` | `error`, `status_code`, `model`, `attempt` |

**Join key:** `attributes["user.email"]` ↔ `employees.email`.

## Warehouse

Path: `data/warehouse/analytics.duckdb` (or `WAREHOUSE_PATH`).

Tables: `events`, `employees`  
Views: `v_sessions`, `v_daily_usage`, `v_model_stats`, `v_tool_stats`, `v_error_stats`, `v_user_enrichment`

Rebuild:

```bash
python -m src.application.ingest
```

## Preferred analysis path

1. Prefer `AnalyticsService` methods over ad-hoc SQL from the UI.
2. If adding a metric: implement it on `AnalyticsService`, reuse in Streamlit + docs.
3. For exploratory SQL in a shell:

```bash
python -c "import duckdb; c=duckdb.connect('data/warehouse/analytics.duckdb'); print(c.execute('SELECT event_type, COUNT(*) FROM events GROUP BY 1').fetchdf())"
```

### Example queries

Active users and cost by practice:

```sql
SELECT practice, COUNT(DISTINCT user_email) AS users, SUM(total_cost_usd) AS cost
FROM v_sessions
GROUP BY 1
ORDER BY cost DESC;
```

Tool accept rate:

```sql
SELECT tool_name,
       SUM(accepts)::DOUBLE / NULLIF(SUM(decisions), 0) AS accept_rate
FROM v_tool_stats
GROUP BY 1
ORDER BY SUM(decisions) DESC;
```

Model spend:

```sql
SELECT model, SUM(total_cost_usd) AS cost, SUM(request_count) AS requests
FROM v_model_stats
GROUP BY 1
ORDER BY cost DESC;
```

## Adding a new insight (checklist)

1. Decide grain (day / session / user / model / tool).
2. Add or extend a SQL view in `sql/views.sql` if reusable.
3. Add a named method on `AnalyticsService` (implement in the matching module under `src/application/analytics/`, then expose via the facade).
4. Wire a chart on the appropriate persona page under `src/presentation/pages/`.
5. Add a focused pytest covering the metric with a tiny fixture DB.
6. Document the metric name in this skill if it becomes a core KPI.

## Core KPIs

See `src/domain/metrics.py`: `active_users`, `session_count`, `total_cost_usd`, `total_tokens`, `avg_session_cost`, `tool_accept_rate`, `api_error_rate`, `cache_read_ratio`.

## Personas

| Persona | Page | Focus |
|---------|------|-------|
| Engineering Manager | `1_Engineering_Manager.py` | Adoption, session depth, top users |
| Product / Platform | `2_Product_Platform.py` | Models, tools, errors, cache |
| FinOps | `3_FinOps.py` | Spend, cost drivers, z-score anomalies |
