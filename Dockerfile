FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY src ./src
COPY sql ./sql
COPY claude_code_telemetry ./claude_code_telemetry
COPY scripts ./scripts
COPY .streamlit ./.streamlit

RUN pip install --upgrade pip && pip install .

RUN chmod +x /app/scripts/entrypoint.sh

EXPOSE 8501

ENTRYPOINT ["/app/scripts/entrypoint.sh"]
