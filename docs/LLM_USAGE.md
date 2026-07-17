# LLM / agent usage

## Tooling

| Item | Detail |
|------|--------|
| Primary agent | Cursor (project rules + skill) |
| Skill | `.cursor/skills/claude-telemetry-analyst` |
| Rules | `.cursor/rules/analytics-architecture.mdc`, `python-conventions.mdc` |
| Instructions | `AGENTS.md` |

No API keys are required for local analysis. Configuration uses environment variables (`.env.example`).

## What the agent produced

With human direction from the technical assignment and an agreed architecture plan, the agent implemented:

- Project scaffolding (`pyproject.toml`, Docker Compose, entrypoint)
- Domain / application / infrastructure / presentation layers
- SQL schema and analytical views
- Streamlit multi-persona dashboards
- Pytest suite
- Agent skill, rules, and documentation (`README`, architecture, presentation)

The synthetic data generator under `claude_code_telemetry/` was provided as assignment input (not authored in this pass).

## How the tuned setup helped

- The **telemetry skill** encodes event schema, join keys, KPI names, and an “add insight” checklist so queries stay consistent with the warehouse.
- **Architecture rules** keep Streamlit off raw SQL and preserve SOLID boundaries when extending features.
- **`AGENTS.md`** gives any agent the one-command run path and layer map immediately.

## Ownership

Every line in the submission is owned by the candidate: architecture choices (Python + DuckDB + Streamlit), metrics definitions, persona framing, and validation strategy were directed and reviewed, not blindly accepted.
