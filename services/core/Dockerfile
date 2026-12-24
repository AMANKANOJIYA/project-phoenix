# Build context: repository root (uv workspace).
FROM python:3.13-slim
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PROJECT_ENVIRONMENT=/opt/venv PATH="/opt/venv/bin:$PATH"
WORKDIR /app
COPY pyproject.toml uv.lock ./
COPY services ./services
RUN uv sync --frozen --no-dev --package phoenix-core
WORKDIR /app/services/core
EXPOSE 8000
CMD ["uvicorn", "phoenix_core.api:app", "--host", "0.0.0.0", "--port", "8000"]
