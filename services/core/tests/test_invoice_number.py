from datetime import date

import pytest
from phoenix_core.modules.invoices.normaliser import fiscal_year, fuzzy_key, hard_key


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("inv-001/24-25 ", "INV-001/24-25"),
        ("  INV-001/24-25", "INV-001/24-25"),
        ("INV-001/2024-25", "INV-001/24-25"),
        ("INV-001-2024-25", "INV-001-24-25"),
        ("INV-001/2024-2025", "INV-001/24-25"),
        ("PO/1234-5678", "PO/1234-5678"),
        ("INV-001/2024-29", "INV-001/2024-29"),
        ("INV-001/1999-00", "INV-001/99-00"),
        ("INV  001/24-25", "INV 001/24-25"),
        ("INV/2024-25/001", "INV/2024-25/001"),
        ("INV-12024-25", "INV-12024-25"),
        ("INV-001/2009-10", "INV-001/09-10"),
        ("PO/1234-5635", "PO/1234-5635"),
        ("PO/7834-5635", "PO/7834-5635"),
        ("AMC-1-23", "AMC-1-23"),
        ("AMC-12-3", "AMC-12-3"),
    ],
)
def test_hard_key(raw, expected):
    assert hard_key(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("INV-001/2024-25", "INV0012425"),
        ("inv 001 24-25", "INV0012425"),
    ],
)
def test_fuzzy_key(raw, expected):
    assert fuzzy_key(raw) == expected


def test_collision():
    # These are two different invoices, so if the keys matched, we will loose one invoice
    assert hard_key("AMC-1-23") != hard_key("AMC-12-3")


def test_fuzzy_collision():
    assert fuzzy_key("AMC-1-23") == fuzzy_key("AMC-12-3")


def test_blank_number():
    with pytest.raises(ValueError):
        hard_key("   ")


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (date(2026, 3, 31), "2025-26"),
        (date(2026, 4, 1), "2026-27"),
        (date(2026, 1, 15), "2025-26"),
        (date(2009, 1, 1), "2008-09"),
        (date(2099, 4, 1), "2099-00"),
    ],
)
def test_fiscal_year(raw, expected):
    assert fiscal_year(raw) == expected
