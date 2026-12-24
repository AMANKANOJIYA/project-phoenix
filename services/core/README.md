# core (Python)

The deterministic core (no LLM), one codebase with two entrypoints (D-022):

- `core-api`: `uvicorn phoenix_core.api:app` (only API the frontend calls)
- `core-workers`: `python -m phoenix_core.workers` (consumers, outbox relay, timers, payment runs)

Modules live in `src/phoenix_core/modules/`; each owns one Postgres schema. See each module's docstring for its tier. Migrations: Alembic in `migrations/` (`make migrate`).
