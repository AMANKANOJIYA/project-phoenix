import json
from datetime import datetime
from decimal import Decimal

from phoenix_core.modules.invoices.normaliser import fiscal_year, hard_key
from phoenix_core.modules.invoices.repository import NewInvoice

DOCUMENT_TYPES = {"INV": "INVOICE", "CRN": "CREDIT_NOTE"}


def parse_einvoice(raw: bytes, entity_id: str) -> NewInvoice:
    data = json.loads(raw, parse_float=Decimal, parse_int=Decimal)
    document = data["DocDtls"]
    seller = data["SellerDtls"]
    values = data["ValDtls"]
    invoice_date = datetime.strptime(document["Dt"], "%d/%m/%Y").date()
    return NewInvoice(
        entity_id=entity_id,
        supplier_gstin=seller["Gstin"],
        supplier_name=seller["LglNm"],
        document_type=DOCUMENT_TYPES[document["Typ"]],
        invoice_no_raw=document["No"],
        invoice_date=invoice_date,
        taxable_amount=values["AssVal"],
        total_amount=values["TotInvVal"],
        status="RECEIVED",
        invoice_no_norm=hard_key(document["No"]),
        fiscal_year=fiscal_year(invoice_date),
        tax_amount=values["CgstVal"] + values["SgstVal"] + values["IgstVal"],
    )
