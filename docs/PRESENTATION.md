# Presentation — Claude Code Usage Analytics

Slide-style narrative for walkthroughs.

---

## 1. Problem

Claude Code emits rich telemetry (prompts, API requests, tools, errors). Product, eng managers, and FinOps need clear answers:

- Who adopts it, and how deeply?
- Which models/tools dominate?
- Where does cost and risk concentrate?

---

## 2. Approach

1. **Generate** realistic synthetic telemetry (provided generator).  
2. **Ingest** with validation into DuckDB.  
3. **Serve** persona dashboards via Streamlit.  
4. **Tune** Cursor with rules + a telemetry analysis skill so the agent can extend insights reproducibly.

One command: `docker compose up --build`.

---

## 3. Architecture

Generator → raw JSONL/CSV → Pydantic validation → DuckDB views → `AnalyticsService` → Streamlit (EM / Product / FinOps).

SOLID layering keeps UI free of SQL and ingest free of chart code.

---

## 4. Findings to demo (after generate + ingest)

Open the dashboard and show:

1. **Home KPIs** — users, sessions, cost, error rate, cache ratio.  
2. **Engineering Manager** — practice/level adoption; power users.  
3. **Product / Platform** — model mix; tool accept/reject; top errors.  
4. **FinOps** — spend by model/practice; z-score cost anomalies.

Typical product takeaways from this dataset shape:

- Haiku-like models drive request volume; Opus/Sonnet drive cost.  
- Read/Bash dominate tool usage; accept rate reflects automation vs user rejection.  
- Cache read tokens dwarf input tokens — cache efficiency is a first-class cost lever.

---

## 5. Agent setup (graded)

- `AGENTS.md` — constraints and map  
- `.cursor/rules/*` — architecture enforcement  
- `.cursor/skills/claude-telemetry-analyst` — schema, joins, query patterns, “add an insight” checklist  

Plain chat without committed config would not satisfy the assignment; this repo ships a reproducible agent build.

---

## 6. What I would do next

- Thin FastAPI over `AnalyticsService` for programmatic access  
- Incremental ingest + partitioning for larger corpora  
- Stronger anomaly models (seasonal baselines, per-user outliers)
