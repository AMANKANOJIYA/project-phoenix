-- Runs once, when the Postgres volume is first created.
-- Schemas and tables come from Alembic migrations in services/core (W1-03), not from here.
CREATE EXTENSION IF NOT EXISTS vector;
CREATE DATABASE phoenix_test;
\connect phoenix_test
CREATE EXTENSION IF NOT EXISTS vector;
