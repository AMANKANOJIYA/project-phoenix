from pathlib import Path

import pytest
from generate import change_number, generate
from phoenix_core.modules.intake.einvoice import parse_einvoice


def read_all(folder: Path) -> dict[str, bytes]:
    return {
        str(path.relative_to(folder)): path.read_bytes()
        for path in folder.rglob("*")
        if path.is_file()
    }


@pytest.mark.parametrize(
    ("variation", "expected"),
    [
        ("exact_copy", "INV-0007/2026-27"),
        ("lower_case", "inv-0007/2026-27"),
        ("short_year", "INV-0007/26-27"),
        ("missing_zeros", "INV-7/2026-27"),
    ],
)
def test_how_the_supplier_changes_the_number(variation, expected):
    assert change_number("INV-0007/2026-27", variation) == expected


def test_twenty_labelled_cases(tmp_path):
    labels = generate(tmp_path)

    assert len(labels) == 20
    assert [row["label"] for row in labels].count("duplicate") == 8
    files = {path.stem for path in (tmp_path / "einvoices").iterdir()}
    assert files == {row["case"] for row in labels}


def test_every_run_gives_the_same_files(tmp_path):
    generate(tmp_path / "first")
    generate(tmp_path / "second")

    assert read_all(tmp_path / "first") == read_all(tmp_path / "second")


def test_exact_copy_is_the_same_file(tmp_path):
    for row in generate(tmp_path):
        if row["variation"] == "exact_copy":
            copy = tmp_path / "einvoices" / f"{row['case']}.json"
            original = tmp_path / "einvoices" / f"{row['duplicate_of']}.json"
            assert copy.read_bytes() == original.read_bytes()


def test_two_vendors_can_use_the_same_number(tmp_path):
    labels = {row["case"]: row for row in generate(tmp_path)}
    invoices = [
        parse_einvoice((tmp_path / "einvoices" / f"{case}.json").read_bytes(), "ENT-1")
        for case in ("case-11", "case-12")
    ]

    assert invoices[0].invoice_no_norm == invoices[1].invoice_no_norm
    assert invoices[0].supplier_gstin != invoices[1].supplier_gstin
    assert labels["case-12"]["label"] == "clean"


def test_unique_key_catches_all_but_missing_zeros(tmp_path):
    """The known gap: a label is the real answer, so the key does not have to find them all."""
    seen, missed, wrong = set(), [], []
    for row in generate(tmp_path):
        raw = (tmp_path / "einvoices" / f"{row['case']}.json").read_bytes()
        invoice = parse_einvoice(raw, "ENT-1")
        assert invoice.taxable_amount + invoice.tax_amount == invoice.total_amount
        key = (
            invoice.entity_id,
            invoice.supplier_gstin,
            invoice.document_type,
            invoice.invoice_no_norm,
            invoice.fiscal_year,
        )
        if key in seen and row["label"] == "clean":
            wrong.append(row["case"])
        if key not in seen and row["label"] == "duplicate":
            missed.append(row["variation"])
        seen.add(key)

    assert wrong == []
    assert missed == ["missing_zeros", "missing_zeros"]
