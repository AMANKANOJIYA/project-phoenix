from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal
from threading import Barrier
from time import sleep

from phoenix_core.modules.invoices.repository import NewInvoice, insert_or_link
from sqlalchemy import Connection, Engine, text


def make_invoice(**changes) -> NewInvoice:
    values = {
        "entity_id": "ABC",
        "supplier_gstin": "27ABCDE1234F1Z5",
        "document_type": "INVOICE",
        "invoice_no_norm": "INV-001/25-26",
        "fiscal_year": "2025-26",
        "invoice_no_raw": "INV-001/2025-26",
        "supplier_name": "RAVI",
        "invoice_date": date(2025, 5, 1),
        "taxable_amount": Decimal("1000.00"),
        "tax_amount": Decimal("180.23"),
        "total_amount": Decimal("1180.23"),
        "status": "RECEIVED",
    }
    return NewInvoice(**(values | changes))


def test_same_invoice_twice(conn: Connection):
    first = insert_or_link(conn, make_invoice())
    second = insert_or_link(conn, make_invoice())
    assert second.outcome == "LINKED"
    assert second.invoice_id == first.invoice_id


def test_different_total_is_held(conn: Connection):
    first = insert_or_link(conn, make_invoice())
    second = insert_or_link(conn, make_invoice(total_amount=Decimal("300000")))
    assert second.outcome == "HELD"
    assert second.invoice_id == first.invoice_id


def test_two_workers_same_invoice(engine: Engine):
    barrier = Barrier(2)

    def worker():
        with engine.begin() as conn:
            barrier.wait(timeout=5)
            result = insert_or_link(conn, make_invoice())
            sleep(0.2)
            return result

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(worker) for _ in range(2)]
        first, second = [future.result(timeout=10) for future in futures]

    assert first.outcome == "LINKED"
    assert second.outcome == "LINKED"
    assert first.invoice_id == second.invoice_id
    with engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM invoices.invoice")).scalar_one() == 1
