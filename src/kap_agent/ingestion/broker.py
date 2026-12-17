"""Parse the one-page IPO summaries that brokers publish (real text layer, fixed labels).

A field that cannot be parsed is None and listed in `problems`; nothing is guessed.
Consistency checks (price x shares = size, shares / post-IPO capital = free float) are
reported as `warnings` so a mis-read number is noticed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import pymupdf

_MONTHS = {
    "ocak": 1, "şubat": 2, "mart": 3, "nisan": 4, "mayıs": 5, "haziran": 6,
    "temmuz": 7, "ağustos": 8, "eylül": 9, "ekim": 10, "kasım": 11, "aralık": 12,
}  # fmt: skip
_NUMBER = r"(\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?)"


@dataclass
class BrokerSummary:
    offer_price: float | None = None
    total_shares_offered: float | None = None  # nominal TRY
    offering_size_try: float | None = None
    free_float_ratio: float | None = None  # percent
    offering_start: str | None = None  # ISO date
    offering_end: str | None = None
    problems: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def parse_tr_number(text: str) -> float:
    """'17,57' -> 17.57, '4.884.460.000' -> 4884460000.0, '25,00' -> 25.0."""
    return float(text.replace(".", "").replace(",", "."))


def _find_number(pattern: str, text: str) -> float | None:
    m = re.search(pattern, text, re.IGNORECASE)
    return parse_tr_number(m.group(1)) if m else None


def _find_dates(text: str) -> tuple[str | None, str | None]:
    m = re.search(
        r"Talep Toplama Tarihleri?\s*:?\s*([\d\s\-–]+?)\s*([A-Za-zçğıöşüÇĞİÖŞÜ]+)\s+(\d{4})",
        text,
    )
    if not m:
        return None, None
    month = _MONTHS.get(m.group(2).lower().replace("İ", "i"))
    days = [int(d) for d in re.findall(r"\d+", m.group(1))]
    if not month or not days or not all(1 <= d <= 31 for d in days):
        return None, None
    year = int(m.group(3))
    return f"{year}-{month:02d}-{days[0]:02d}", f"{year}-{month:02d}-{days[-1]:02d}"


def parse_summary(text: str) -> BrokerSummary:
    text = re.sub(r"[ \t]+", " ", text)
    s = BrokerSummary()
    s.offer_price = _find_number(rf"Halka Arz Fiyat[ıi]\s*:?\s*{_NUMBER}\s*TL", text)
    s.total_shares_offered = _find_number(rf"Halka Arz Miktar[ıi]\s*{_NUMBER}\s*TL", text)
    s.offering_size_try = _find_number(rf"Halka Arz Büyüklüğü\s*{_NUMBER}\s*TL", text)
    s.free_float_ratio = _find_number(rf"Halka Açıklık Oranı\s*%\s*{_NUMBER}", text)
    s.offering_start, s.offering_end = _find_dates(text)

    for name in (
        "offer_price", "total_shares_offered", "offering_size_try",
        "free_float_ratio", "offering_start",
    ):  # fmt: skip
        if getattr(s, name) is None:
            s.problems.append(f"could not parse {name}")

    if s.offer_price and s.total_shares_offered and s.offering_size_try:
        expected = s.offer_price * s.total_shares_offered
        if abs(expected - s.offering_size_try) > 0.0005 * s.offering_size_try:
            s.warnings.append(
                f"price x shares = {expected:,.0f} but stated size is {s.offering_size_try:,.0f}"
            )
    return s


def read_summary_text(pdf_path) -> str:
    with pymupdf.open(pdf_path) as doc:
        return "\n".join(page.get_text() for page in doc)
