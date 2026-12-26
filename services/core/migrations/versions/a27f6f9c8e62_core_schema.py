"""core schema

Revision ID: a27f6f9c8e62
Revises:
Create Date: 2026-12-26 09:43:49.657806
"""

from alembic import op

revision = "a27f6f9c8e62"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA invoices")
    op.execute("""
            CREATE TABLE invoices.invoice(
                invoice_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
                entity_id text NOT NULL,
                supplier_gstin text NOT NULL,
                document_type text NOT NULL,
                invoice_no_norm text NOT NULL,
                fiscal_year text NOT NULL,
                invoice_no_raw text NOT NULL,
                supplier_name text NOT NULL,
                invoice_date date NOT NULL,
                taxable_amount numeric(14,2) NOT NULL,
                tax_amount numeric(14,2) NOT NULL,
                total_amount numeric(14,2) NOT NULL,
                status text NOT NULL,
                created_at timestamptz NOT NULL DEFAULT now(),
                CONSTRAINT invoice_doc_type_check 
                    CHECK(document_type IN ('INVOICE','CREDIT_NOTE')),
                CONSTRAINT invoice_fiscal_year_format 
                    CHECK (fiscal_year ~ '^[0-9]{4}-[0-9]{2}$'),
                CONSTRAINT invoice_status_check CHECK(status IN ('RECEIVED')),
                CONSTRAINT invoice_unique_check 
                    UNIQUE(entity_id, supplier_gstin, document_type, invoice_no_norm, fiscal_year)
            )
""")
    op.execute("""
CREATE TABLE invoices.invoice_line(
invoice_line_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
                invoice_id uuid NOT NULL,
                entity_id text NOT NULL,
                position INTEGER NOT NULL,
                description text NOT NULL,
                hsn_code text,
                unit text,
                quantity numeric(14,3) NOT NULL,
                unit_price numeric(14,4) NOT NULL,
                line_amount numeric(14,2) NOT NULL,
                created_at timestamptz NOT NULL DEFAULT now(),
                CONSTRAINT invoice_line_position_check CHECK (position > 0),
                CONSTRAINT fk_invoice_line FOREIGN KEY (invoice_id) 
                    REFERENCES invoices.invoice (invoice_id) ON DELETE RESTRICT,
                CONSTRAINT invoice_line_unique_check UNIQUE(invoice_id, position)
                )
""")
    op.execute("CREATE SCHEMA intake")
    op.execute("""
                CREATE TABLE intake.submission(
                    submission_id uuid PRIMARY KEY,
                    entity_id text NOT NULL,
                    source text NOT NULL,
                    object_key text NOT NULL,
                    file_sha256 text NOT NULL,
                    message_id text,
                    message_time timestamptz,
                    invoice_id uuid,
                    status text NOT NULL,
                    created_at timestamptz NOT NULL DEFAULT now(),
                    CONSTRAINT submission_source_check 
                        CHECK (source IN ('EMAIL','EINVOICE')),
                    CONSTRAINT submission_status_check 
                        CHECK (status IN ('RECEIVED','NEEDS_REVIEW', 'LINKED','HELD')),
                    CONSTRAINT fk_submission FOREIGN KEY (invoice_id) 
                        REFERENCES invoices.invoice (invoice_id) ON DELETE RESTRICT
                    )
    """)
    op.execute("CREATE INDEX idx_submission_invoice_id ON intake.submission (invoice_id)")
    op.execute("CREATE INDEX idx_submission_file_sha256 ON intake.submission (file_sha256)")

    op.execute("CREATE SCHEMA outbox")
    op.execute("""
                CREATE TABLE outbox.event(
                    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                    event_id uuid NOT NULL UNIQUE DEFAULT gen_random_uuid(),
                    entity_id text NOT NULL,
                    topic text NOT NULL,
                    message_key text NOT NULL,
                    payload jsonb NOT NULL,
                    schema_version integer NOT NULL,
                    correlation_id uuid NOT NULL,
                    traceparent text,
                    occurred_at timestamptz NOT NULL DEFAULT now(),
                    sent_at timestamptz
                    )
    """)
    op.execute("""
                CREATE INDEX idx_event_sent_id ON outbox.event (id)
                WHERE sent_at IS NULL;
                """)


def downgrade() -> None:
    op.execute("DROP TABLE outbox.event")
    op.execute("DROP SCHEMA outbox")
    op.execute("DROP TABLE intake.submission")
    op.execute("DROP SCHEMA intake")
    op.execute("DROP TABLE invoices.invoice_line")
    op.execute("DROP TABLE invoices.invoice")
    op.execute("DROP SCHEMA invoices")
