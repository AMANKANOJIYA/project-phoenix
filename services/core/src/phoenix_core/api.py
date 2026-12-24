"""core-api: the only HTTP API the frontend calls."""

import psycopg
from fastapi import FastAPI, Response
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

from phoenix_core.settings import get_settings
from phoenix_core.telemetry import setup_tracing

setup_tracing("core-api")
app = FastAPI(title="Phoenix core-api", version="0.0.0")
FastAPIInstrumentor.instrument_app(app)


@app.get("/healthz")
def healthz() -> dict[str, str]:
    """Liveness: the process is up."""
    return {"status": "ok", "service": "core-api"}


@app.get("/readyz")
def readyz(response: Response) -> dict[str, str]:
    """Readiness: Postgres is reachable."""
    try:
        with psycopg.connect(get_settings().database_url, connect_timeout=2) as conn:
            conn.execute("SELECT 1")
    except psycopg.Error as exc:
        response.status_code = 503
        return {"status": "unavailable", "postgres": type(exc).__name__}
    return {"status": "ready", "postgres": "ok"}
