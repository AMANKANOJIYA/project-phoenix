import re
from datetime import date


def hard_key(raw: str) -> str:
    raw = " ".join(raw.split()).upper()
    if not raw:
        raise ValueError("Key is blank")
    raw_regex = re.search(r"(?<!\d)((?:19|20)\d{2})-(((?:19|20)\d{2})|(\d{2}))$", raw)
    if raw_regex is None:
        return raw
    y1 = raw_regex.group(1)
    y2 = raw_regex.group(2)
    start = raw[: raw_regex.start()]
    if (int(y1) + 1) % 100 == (int(y2)) % 100:
        start = start + y1[-2:] + "-" + y2[-2:]
        return start
    return raw


def fuzzy_key(raw: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", hard_key(raw))


def fiscal_year(invoice_date: date) -> str:
    year = invoice_date.year
    if invoice_date.month >= 4:
        year = year + 1
    return f"{year - 1}-{year % 100:02d}"
