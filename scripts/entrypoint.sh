#!/usr/bin/env bash
set -euo pipefail

RAW_DATA_DIR="${RAW_DATA_DIR:-/data/raw}"
WAREHOUSE_PATH="${WAREHOUSE_PATH:-/data/warehouse/analytics.duckdb}"
NUM_USERS="${NUM_USERS:-80}"
NUM_SESSIONS="${NUM_SESSIONS:-2000}"
DAYS="${DAYS:-60}"
SEED="${SEED:-42}"

mkdir -p "${RAW_DATA_DIR}" "$(dirname "${WAREHOUSE_PATH}")"

TELEMETRY_PATH="${RAW_DATA_DIR}/telemetry_logs.jsonl"
EMPLOYEES_PATH="${RAW_DATA_DIR}/employees.csv"

if [[ ! -f "${TELEMETRY_PATH}" || ! -f "${EMPLOYEES_PATH}" ]]; then
  echo "==> Generating synthetic Claude Code telemetry..."
  python /app/claude_code_telemetry/generate_fake_data.py \
    --num-users "${NUM_USERS}" \
    --num-sessions "${NUM_SESSIONS}" \
    --days "${DAYS}" \
    --seed "${SEED}" \
    --output-dir "${RAW_DATA_DIR}"
else
  echo "==> Reusing existing raw data in ${RAW_DATA_DIR}"
fi

echo "==> Ingesting into DuckDB warehouse..."
python -m src.application.ingest

echo "==> Starting Streamlit dashboard on :8501"
exec streamlit run src/presentation/app.py \
  --server.port "${STREAMLIT_SERVER_PORT:-8501}" \
  --server.address "${STREAMLIT_SERVER_ADDRESS:-0.0.0.0}" \
  --browser.gatherUsageStats false
