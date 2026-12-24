"""Alembic environment. Migrations are raw SQL via op.execute (explicit constraints, D-012).
W1-03 adds the first revision: intake.submission, invoices.invoice(+lines), outbox.event."""

from alembic import context
from phoenix_core.settings import get_settings
from sqlalchemy import create_engine


def _url() -> str:
    return get_settings().database_url.replace("postgresql://", "postgresql+psycopg://", 1)


def run_migrations_online() -> None:
    engine = create_engine(_url())
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=None)
        with context.begin_transaction():
            context.run_migrations()


run_migrations_online()
