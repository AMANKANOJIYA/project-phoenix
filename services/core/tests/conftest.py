"""Shared fixtures for tests that need a real Postgres.

`conn`:   one connection whose work is rolled back after the test. Use this by default.
`engine`: for tests that need several connections and real commits, such as races.
"""

from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import Connection, Engine, create_engine, make_url, text
from sqlalchemy.exc import OperationalError

CORE_DIR = Path(__file__).resolve().parents[1]
TABLES = (
    "invoices.invoice, invoices.invoice_line, intake.submission, "
    "outbox.event, outbox.processed_event"
)


class _TestSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    test_database_url: str = "postgresql://phoenix:phoenix-dev@localhost:5432/phoenix_test"


@pytest.fixture(scope="session")
def _migrated_engine() -> Iterator[Engine]:
    """Rebuild the test schema once per run, by migrating down and up again."""
    url = make_url(_TestSettings().test_database_url)
    # These fixtures delete data, so refuse any database that is not clearly a test one.
    if not (url.database or "").endswith("_test"):
        pytest.fail(f"Refusing to run tests against database {url.database!r}")

    engine = create_engine(
        url.set(drivername="postgresql+psycopg"), connect_args={"connect_timeout": 5}
    )
    try:
        engine.connect().close()
    except OperationalError as error:
        pytest.fail(f"Test Postgres is not reachable. Run `make up` first.\n{error}")

    config = Config(str(CORE_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(CORE_DIR / "migrations"))
    with pytest.MonkeyPatch.context() as patch:
        # migrations/env.py reads DATABASE_URL, so point it at the test database.
        patch.setenv("DATABASE_URL", url.render_as_string(hide_password=False))
        command.downgrade(config, "base")
        command.upgrade(config, "head")

    yield engine
    engine.dispose()


@pytest.fixture
def engine(_migrated_engine: Engine) -> Engine:
    """An engine over empty tables."""
    with _migrated_engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {TABLES}"))
    return _migrated_engine


@pytest.fixture
def conn(engine: Engine) -> Iterator[Connection]:
    """A connection whose transaction is rolled back after the test."""
    with engine.connect() as connection:
        transaction = connection.begin()
        yield connection
        transaction.rollback()
