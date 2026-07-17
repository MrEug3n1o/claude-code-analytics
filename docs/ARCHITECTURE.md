# Architecture

## Stack choice

| Concern | Choice | Rationale |
|---------|--------|-----------|
| Language | Python 3.12 | Matches the provided generator; one runtime for ETL + UI |
| Warehouse | DuckDB | Analytical SQL, file-backed, zero operational overhead |
| UI | Streamlit + Plotly | Fast interactive persona dashboards |
| Packaging | Docker Compose | Single documented command for evaluators |
| Validation | Pydantic v2 | Typed ingest with clear invalid-row accounting |

Heavier alternatives (React + Postgres + Kafka) were rejected: the dataset is batch/synthetic and benefits more from clear layering than distributed infra.

## Layering (SOLID)

```
Presentation  →  Application  →  Domain
                      ↓
               Infrastructure
```

- **Single Responsibility** — ingest, metrics, UI, and storage are separate modules.
- **Open/Closed** — new insights extend `AnalyticsService` / SQL views without rewriting Streamlit pages’ data access pattern.
- **Liskov / Interface segregation** — presentation depends on `AnalyticsService` methods, not DuckDB details.
- **Dependency inversion** — application orchestrates; `DuckDBStore` is an infrastructure adapter.

### Key components

| Component | Role |
|-----------|------|
| `IngestPipeline` | Idempotent raw → warehouse load |
| `parse_log_event` | Validate/normalize CloudWatch log lines |
| `DuckDBStore` | Schema, bulk load, query execution |
| `AnalyticsService` | Named metrics for all personas |
| Streamlit pages | One job per persona page |

## Data model

1. Flatten JSONL batches → `events` fact table  
2. Load `employees` dimension  
3. Create views: sessions, daily usage, model/tool/error stats  

Join: `events.user_email = employees.email`.

## Error handling

- Malformed JSONL lines are skipped with warnings.
- Invalid events are counted in `IngestReport.events_invalid`.
- Missing raw files fail fast with actionable messages.
- Dashboard shows a clear error if the warehouse is missing.

## Tradeoffs

- **DuckDB file locking** — fine for single-reader Streamlit; not a multi-writer OLTP store.
- **Rebuild-on-ingest** — simplest correctness story for demo scale; swap for incremental loads if streaming is added later.
- **Streamlit multipage** — rapid delivery; a separate API could be added in front of `AnalyticsService` without changing domain logic.
