from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID

from sqlalchemy import Connection, text

DocumentType = Literal["INVOICE", "CREDIT_NOTE"]
Status = Literal["RECEIVED"]


@dataclass(frozen=True)
class NewInvoice:
    entity_id: str
    supplier_gstin: str
    document_type: DocumentType
    invoice_no_norm: str
    fiscal_year: str
    invoice_no_raw: str
    supplier_name: str
    invoice_date: date
    taxable_amount: Decimal
    tax_amount: Decimal
    total_amount: Decimal
    status: Status


def insert_invoice(conn: Connection, invoice: NewInvoice) -> UUID | None:
    return conn.execute(
        text(
            """
            INSERT INTO invoices.invoice (entity_id, supplier_gstin, document_type,
            invoice_no_norm,fiscal_year,invoice_no_raw,supplier_name, invoice_date,
            taxable_amount, tax_amount,total_amount,status )
            VALUES (:entity_id, :supplier_gstin, :document_type,
            :invoice_no_norm,:fiscal_year,:invoice_no_raw,:supplier_name, :invoice_date,
            :taxable_amount,:tax_amount, :total_amount, :status)
            ON CONFLICT (entity_id, supplier_gstin, document_type, invoice_no_norm, fiscal_year)
            DO NOTHING
            RETURNING invoice_id
"""
        ),
        vars(invoice),
    ).scalar_one_or_none()


@dataclass(frozen=True)
class ExistingInvoice:
    invoice_id: UUID
    total_amount: Decimal
    tax_amount: Decimal
    taxable_amount: Decimal
    invoice_date: date


def find_invoice(conn: Connection, invoice: NewInvoice) -> ExistingInvoice:
    row = conn.execute(
        text("""
            SELECT invoice_id, total_amount, tax_amount, taxable_amount, invoice_date
            FROM invoices.invoice
            WHERE entity_id = :entity_id
              AND supplier_gstin = :supplier_gstin
              AND document_type = :document_type
              AND invoice_no_norm = :invoice_no_norm
              AND fiscal_year = :fiscal_year
        """),
        vars(invoice),
    ).one()
    return ExistingInvoice(
        row.invoice_id, row.total_amount, row.tax_amount, row.taxable_amount, row.invoice_date
    )


Outcome = Literal["LINKED", "HELD"]


@dataclass(frozen=True)
class LinkResult:
    invoice_id: UUID
    outcome: Outcome


def insert_or_link(conn: Connection, invoice: NewInvoice) -> LinkResult:
    new_id: UUID | None = insert_invoice(conn, invoice)
    if new_id is not None:
        return LinkResult(invoice_id=new_id, outcome="LINKED")
    exsiting: ExistingInvoice = find_invoice(conn, invoice)
    if (
        (exsiting.total_amount == invoice.total_amount)
        and (exsiting.taxable_amount == invoice.taxable_amount)
        and (exsiting.tax_amount == invoice.tax_amount)
        and (exsiting.invoice_date == invoice.invoice_date)
    ):
        return LinkResult(invoice_id=exsiting.invoice_id, outcome="LINKED")
    return LinkResult(invoice_id=exsiting.invoice_id, outcome="HELD")
