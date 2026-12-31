import json
from datetime import date
from decimal import Decimal

import pytest
from phoenix_core.modules.intake.einvoice import parse_einvoice


def sample(number: str = "inv-001/2026-27", doc_type: str = "INV") -> bytes:
    return json.dumps(
        {
            "DocDtls": {"Typ": doc_type, "No": number, "Dt": "05/12/2026"},
            "SellerDtls": {"Gstin": "27ABCDE1234F1Z5", "LglNm": "Ravi Traders"},
            "ValDtls": {
                "AssVal": 1000.1,
                "CgstVal": 0.1,
                "SgstVal": 0.2,
                "IgstVal": 0,
                "TotInvVal": 1000.4,
            },
        }
    ).encode()


def test_parses_the_fields():
    invoice = parse_einvoice(sample(), "ENT-1")

    assert invoice.entity_id == "ENT-1"
    assert invoice.supplier_gstin == "27ABCDE1234F1Z5"
    assert invoice.supplier_name == "Ravi Traders"
    assert invoice.document_type == "INVOICE"
    assert invoice.invoice_no_raw == "inv-001/2026-27"
    assert invoice.invoice_no_norm == "INV-001/26-27"
    assert invoice.invoice_date == date(2026, 12, 5)  # day first, not 12 May
    assert invoice.fiscal_year == "2026-27"


def test_money_is_exact():
    invoice = parse_einvoice(sample(), "ENT-1")

    assert invoice.taxable_amount == Decimal("1000.1")
    assert invoice.tax_amount == Decimal("0.3")  # with floats, 0.1 + 0.2 is not 0.3
    assert invoice.total_amount == Decimal("1000.4")


def test_same_number_written_differently_gives_the_same_key():
    first = parse_einvoice(sample("inv-001/2026-27"), "ENT-1")
    second = parse_einvoice(sample("INV-001/26-27"), "ENT-1")

    assert first.invoice_no_norm == second.invoice_no_norm


def test_credit_note():
    assert parse_einvoice(sample(doc_type="CRN"), "ENT-1").document_type == "CREDIT_NOTE"


def test_unknown_document_type_is_refused():
    with pytest.raises(KeyError):
        parse_einvoice(sample(doc_type="DBN"), "ENT-1")
