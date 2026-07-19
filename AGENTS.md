# AGENTS.md — Claude Code Analytics

Instructions for AI agents working in this repository.

## Goal

Maintain an end-to-end analytics platform: synthetic Claude Code telemetry → validated ingest → DuckDB warehouse → Streamlit persona dashboards.

## One-command demo

```bash
docker compose up --build
```

Dashboard: http://localhost:8501

## Local development

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
python claude_code_telemetry/generate_fake_data.py --output-dir data/raw --num-users 40 --num-sessions 400
python -m src.application.ingest
streamlit run src/presentation/app.py
ruff check .
ruff format .
pytest
```

## Architecture map

| Layer | Path | Responsibility |
|-------|------|----------------|
| Domain | `src/domain/` | Entities, metric contracts — no I/O |
| Application | `src/application/` | `IngestPipeline`, `AnalyticsService` (facade over query modules in `analytics/`) |
| Infrastructure | `src/infrastructure/` | JSONL/CSV readers, validators, DuckDB |
| Presentation | `src/presentation/` | Streamlit only; call `AnalyticsService` |
| SQL | `sql/` | Schema + analytical views |
| Generator | `claude_code_telemetry/` | Synthetic CloudWatch-style JSONL |

**Dependency rule:** presentation → application → domain. Infrastructure implements I/O used by application. Streamlit must never import readers or embed ad-hoc SQL.

## Implementation rules

1. Small modules with a single responsibility — no god scripts. Keep metric SQL in focused query modules under `src/application/analytics/`; expose named methods via the `AnalyticsService` facade.
2. All SQL lives in `sql/` or `DuckDBStore` / analytics query modules — not in UI widgets.
3. Ingest is idempotent (rebuild tables on each run).
4. Validate events with Pydantic; count invalid rows in `IngestReport`.
5. Metrics are named methods on `AnalyticsService` (and documented in the skill).
6. No secrets in git — use `.env` / `.env.example` only.
7. Prefer extending `AnalyticsService` (and its query modules) over duplicating queries in pages.
8. Keep the tree Ruff-clean (`ruff check .`); public functions need type annotations and Google-style docstrings.

## Dataset facts

- Raw files: `data/raw/telemetry_logs.jsonl`, `data/raw/employees.csv`
- Warehouse: `data/warehouse/analytics.duckdb`
- Event types: `claude_code.user_prompt`, `api_request`, `tool_decision`, `tool_result`, `api_error`
- Join key: `events.user_email` = `employees.email`

## Agent skill

Use the project skill `.cursor/skills/claude-telemetry-analyst/SKILL.md` when analyzing the dataset, adding metrics, or writing DuckDB queries.
