# Claude Code Usage Analytics Platform

End-to-end analytics for Claude Code telemetry: ingest CloudWatch-style JSONL, load a DuckDB warehouse, and explore interactive Streamlit dashboards for Engineering Manager, Product/Platform, and FinOps personas.

## Quick start

```bash
docker compose up --build
```

Open **http://localhost:8501**.

On first start the container generates synthetic data, runs ingest, and launches the dashboard. Data persists in the `analytics-data` Docker volume.

Optional overrides (see [`.env.example`](.env.example)):

```bash
cp .env.example .env
# edit NUM_USERS / NUM_SESSIONS / DAYS / SEED
docker compose up --build
```

## Local development

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

python claude_code_telemetry/generate_fake_data.py \
  --output-dir data/raw --num-users 40 --num-sessions 400 --days 30

python -m src.application.ingest
streamlit run src/presentation/app.py
ruff check .
ruff format .
pytest
```

## Architecture (summary)

```
Generator → data/raw → IngestPipeline (validate) → DuckDB → AnalyticsService → Streamlit
```

| Layer | Location |
|-------|----------|
| Domain | `src/domain/` |
| Application | `src/application/` |
| Infrastructure | `src/infrastructure/` |
| Presentation | `src/presentation/` |
| SQL | `sql/` |

Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Agent setup (reproduce)

This assignment includes a committed Cursor agent configuration:

| Artifact | Path |
|----------|------|
| Agent instructions | [`AGENTS.md`](AGENTS.md) |
| Architecture rules | [`.cursor/rules/analytics-architecture.mdc`](.cursor/rules/analytics-architecture.mdc) |
| Python conventions | [`.cursor/rules/python-conventions.mdc`](.cursor/rules/python-conventions.mdc) |
| Dataset skill | [`.cursor/skills/claude-telemetry-analyst/SKILL.md`](.cursor/skills/claude-telemetry-analyst/SKILL.md) |

**Reproduce:** clone the repo, open it in Cursor. Project rules and the `claude-telemetry-analyst` skill load automatically. No API keys are required for local DuckDB analysis. Use `.env.example` for configuration; never commit `.env`.

Ask the agent things like: *“Using the telemetry skill, summarize cost by practice from the warehouse.”*

## Dashboards

- **Home** — KPI overview and daily trends  
- **Engineering Manager** — adoption by practice/level, session depth, top users  
- **Product / Platform** — model mix, tool accept rates, errors, cache efficiency  
- **FinOps** — spend drivers and daily cost anomalies (z-score)

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Presentation](docs/PRESENTATION.md)
- [LLM usage](docs/LLM_USAGE.md)
- [Telemetry generator](claude_code_telemetry/README.md)

## Lint and tests

```bash
ruff check .
ruff format --check .
pytest -q
```
