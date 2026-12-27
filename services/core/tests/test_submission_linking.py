from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from phoenix_core.modules.intake.repository import NewSubmission, link_submission, record_submission
from phoenix_core.modules.invoices.repository import NewInvoice, insert_or_link
from sqlalchemy import Connection, text
from test_insert_or_link import make_invoice


def make_submission(**changes) -> NewSubmission:
    values = {
        "submission_id": uuid4(),
        "entity_id": "ABC",
        "source": "EMAIL",
        "object_key": "ABCDE",
        "file_sha256": "sha256",
        "message_id": "JEEEUJNSADBA",
        "message_time": datetime(2025, 5, 1, tzinfo=UTC),
    }
    return NewSubmission(**(values | changes))


def receive(conn: Connection, submission: NewSubmission, invoice: NewInvoice):
    submission_id = record_submission(conn, submission)
    result = insert_or_link(conn, invoice)
    if submission_id:
        link_submission(conn, submission_id, result.invoice_id, result.outcome)
    return result


def test_same_invoice_twice(conn: Connection):
    invoice = make_invoice()
    first = receive(conn, make_submission(), invoice)
    second = receive(conn, make_submission(), invoice)
    assert second.outcome == "LINKED"
    assert second.invoice_id == first.invoice_id
    rows = conn.execute(text("SELECT status, invoice_id FROM intake.submission")).all()
    assert sorted(row.status for row in rows) == ["LINKED", "LINKED"]
    assert {row.invoice_id for row in rows} == {first.invoice_id}


def test_different_total_is_held(conn: Connection):
    first = receive(conn, make_submission(), make_invoice())
    second = receive(conn, make_submission(), make_invoice(total_amount=Decimal("300000")))
    assert second.outcome == "HELD"
    rows = conn.execute(text("SELECT status, invoice_id FROM intake.submission")).all()
    assert sorted(row.status for row in rows) == ["HELD", "LINKED"]
    assert {row.invoice_id for row in rows} == {first.invoice_id}
