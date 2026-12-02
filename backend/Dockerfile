FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.8.3 /uv /uvx /bin/
RUN apt-get update && apt-get install -y --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY backend/pyproject.toml backend/uv.lock ./
COPY backend/app ./app
RUN uv sync --frozen --no-dev
COPY config ./config
COPY data/seed ./seed

ENV PATH="/app/.venv/bin:$PATH" \
    SEED_DIR=/app/seed \
    CALENDAR_MCP_CONFIG=/app/config/calendar_mcp.yaml \
    TZ=Europe/Bucharest

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
