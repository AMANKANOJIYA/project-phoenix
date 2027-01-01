"""Generator v0 (W1-11): demo vendors, POs, GRNs and e-invoice JSON with ground-truth labels.

Run `make seed`. Every run writes the same bytes, so results can be compared between runs.
A label is the real answer, not what the code does today: a duplicate that the system
misses is still labelled as a duplicate.

Tier: scaffold. Labels are reviewed by Aman.
"""

import csv
import json
import random
import re
from datetime import date, timedelta
from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[2] / "data" / "generated"
BUYER_STATE = "27"
GST_RATE = 18
CLEAN_CASES = 12
# Case 12 uses the number of case 11, but from another vendor: two real bills, so still clean.
SHARED_NUMBER = {12: 11}

# GSTINs have the right shape but are made up. The first two digits are the state.
VENDORS = [
    {"vendor_id": "V-01", "gstin": "27TESTA0001F1Z5", "name": "Ravi Traders"},
    {"vendor_id": "V-02", "gstin": "27TESTB0002F1Z5", "name": "Sahyadri Packaging"},
    {"vendor_id": "V-03", "gstin": "29TESTC0003F1Z5", "name": "Deccan Steel Works"},
    {"vendor_id": "V-04", "gstin": "24TESTD0004F1Z5", "name": "Sabarmati Chemicals"},
]
ITEMS = [
    {"description": "Corrugated box", "hsn": "48191010", "price": 50},
    {"description": "Steel bracket", "hsn": "73269099", "price": 200},
    {"description": "Cleaning solvent", "hsn": "38140010", "price": 400},
]

# What the supplier changed when sending the same bill again: (variation, clean case copied).
DUPLICATES = [
    ("exact_copy", 1),
    ("exact_copy", 2),
    ("lower_case", 3),
    ("lower_case", 4),
    ("short_year", 5),
    ("short_year", 6),
    ("missing_zeros", 7),
    ("missing_zeros", 8),
]


def change_number(number: str, variation: str) -> str:
    if variation == "exact_copy":
        return number
    if variation == "lower_case":
        return number.lower()
    if variation == "short_year":
        return number.replace("/2026-27", "/26-27")
    if variation == "missing_zeros":
        return re.sub(r"-0+", "-", number)
    raise ValueError(f"unknown variation: {variation}")


def make_order(case: int, rng: random.Random) -> tuple[dict, dict]:
    """One purchase order, and the goods receipt showing that all of it arrived."""
    ordered_on = date(2026, 11, 2) + timedelta(days=case)
    order = {
        "po_number": f"PO-{case:04d}",
        "vendor_id": VENDORS[(case - 1) % len(VENDORS)]["vendor_id"],
        "order_date": ordered_on.isoformat(),
        "item": rng.choice(ITEMS),
        "quantity": rng.randrange(10, 101, 10),
    }
    receipt = {
        "grn_number": f"GRN-{case:04d}",
        "po_number": order["po_number"],
        "received_date": (ordered_on + timedelta(days=7)).isoformat(),
        "quantity_received": order["quantity"],
    }
    return order, receipt


def make_einvoice(number: str, order: dict, receipt: dict) -> dict:
    """The bill for one order, using the GST e-invoice field names."""
    vendor = next(v for v in VENDORS if v["vendor_id"] == order["vendor_id"])
    item = order["item"]
    invoice_date = date.fromisoformat(receipt["received_date"]) + timedelta(days=2)
    taxable = item["price"] * order["quantity"]
    tax = taxable * GST_RATE // 100
    # Same state: the tax is split into CGST and SGST. Another state: it is all IGST.
    same_state = vendor["gstin"].startswith(BUYER_STATE)
    return {
        "Version": "1.1",
        "DocDtls": {"Typ": "INV", "No": number, "Dt": invoice_date.strftime("%d/%m/%Y")},
        "SellerDtls": {"Gstin": vendor["gstin"], "LglNm": vendor["name"]},
        "BuyerDtls": {"Gstin": f"{BUYER_STATE}TESTZ9999F1Z5", "LglNm": "Phoenix Demo Ltd"},
        "ItemList": [
            {
                "SlNo": "1",
                "PrdDesc": item["description"],
                "HsnCd": item["hsn"],
                "Qty": order["quantity"],
                "UnitPrice": item["price"],
                "AssAmt": taxable,
                "GstRt": GST_RATE,
                "TotItemVal": taxable + tax,
            }
        ],
        "ValDtls": {
            "AssVal": taxable,
            "CgstVal": tax // 2 if same_state else 0,
            "SgstVal": tax // 2 if same_state else 0,
            "IgstVal": 0 if same_state else tax,
            "TotInvVal": taxable + tax,
        },
        "RefDtls": {"ContrDtls": [{"PORefr": order["po_number"]}]},
    }


def generate(output: Path) -> list[dict]:
    rng = random.Random(42)  # fixed, so that every run gives the same data
    orders, receipts, invoices, labels = [], [], [], []

    def add_case(invoice: dict, label: str, duplicate_of: str, variation: str) -> None:
        invoices.append(invoice)
        labels.append(
            {
                "case": f"case-{len(invoices):02d}",
                "invoice_no": invoice["DocDtls"]["No"],
                "label": label,
                "duplicate_of": duplicate_of,
                "variation": variation,
            }
        )

    for case in range(1, CLEAN_CASES + 1):
        order, receipt = make_order(case, rng)
        orders.append(order)
        receipts.append(receipt)
        number = f"INV-{SHARED_NUMBER.get(case, case):04d}/2026-27"
        variation = "same_number_other_vendor" if case in SHARED_NUMBER else ""
        add_case(make_einvoice(number, order, receipt), "clean", "", variation)

    for variation, original in DUPLICATES:
        first = invoices[original - 1]
        number = change_number(first["DocDtls"]["No"], variation)
        copy = first | {"DocDtls": first["DocDtls"] | {"No": number}}
        add_case(copy, "duplicate", f"case-{original:02d}", variation)

    write_json(output / "vendors.json", VENDORS)
    write_json(output / "purchase_orders.json", orders)
    write_json(output / "goods_receipts.json", receipts)
    for label, invoice in zip(labels, invoices, strict=True):
        write_json(output / "einvoices" / f"{label['case']}.json", invoice)
    with (output / "labels.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=labels[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(labels)
    return labels


def write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    labels = generate(OUTPUT)
    duplicates = sum(row["label"] == "duplicate" for row in labels)
    print(f"{len(labels)} cases: {len(labels) - duplicates} clean, {duplicates} duplicate")
    print(f"written to {OUTPUT}")
