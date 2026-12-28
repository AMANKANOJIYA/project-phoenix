"""processed event

Revision ID: 402d19cdb5f9
Revises: a27f6f9c8e62
Create Date: 2026-12-28 09:35:59.250075
"""

from alembic import op

revision = "402d19cdb5f9"
down_revision = "a27f6f9c8e62"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE outbox.processed_event (
            consumer text NOT NULL,
            event_id uuid NOT NULL,
            processed_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (consumer, event_id)
        )
    """)


def downgrade() -> None:
    op.execute("DROP TABLE outbox.processed_event")
