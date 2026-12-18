"""Find pages that hold the table types an analyst asks about (local, keyword scoring).

A page is a candidate for a kind when it names the topic (heading signals) AND looks like a
table (many numbers over many short lines). No network, no LLM: the output is a list a human
reviews before any page image is sent anywhere.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from kap_agent.ingestion.pages import fold

# kind -> [(pattern on folded text, weight)]; a page needs total weight >= MIN_WEIGHT
TABLE_KINDS: dict[str, tuple[tuple[re.Pattern[str], int], ...]] = {
    "shareholders": (
        (re.compile(r"ortaklik yapisi|ortaklarin?\b.{0,20}(pay|sermaye)|pay sahipler"), 4),
        (re.compile(r"sermaye\w* (pay|oran)|sermayedeki pay"), 2),
        (re.compile(r"halka arz oncesi|halka arz sonrasi"), 3),
    ),
    "financials": (
        (re.compile(r"ozet finansal|finansal durum tablosu|bilanco"), 4),
        (re.compile(r"kar veya zarar|gelir tablosu|nakit akis"), 4),
        (re.compile(r"toplam varlik|toplam kaynak|donen varlik|duran varlik"), 2),
        (re.compile(r"net donem kar|hasilat|satis gelir"), 2),
    ),
    "board": (
        (re.compile(r"yonetim kurulu uye|yonetim kurulu (baskan|uyeleri)"), 4),
        (re.compile(r"gorev suresi|goreve baslama|bagimsiz uye"), 2),
    ),
    "segments": (
        (re.compile(r"(satis|gelir)\w* (dagilim|kirilim)|segment"), 4),
        (re.compile(r"faaliyet alan\w* gore|urun grubu|bolgesel"), 2),
    ),
    "debt": (
        (re.compile(r"finansal borc|banka kredi|kredi borc|borclanma"), 3),
        (re.compile(r"vade|faiz oran|teminat"), 2),
    ),
}
MIN_WEIGHT = 6
_NUMBER = re.compile(r"\d[\d.,]*")


@dataclass(frozen=True)
class TableCandidate:
    company: str
    kind: str
    page: int
    score: float
    numbers: int


def table_likeness(text: str) -> tuple[int, int]:
    """(numbers, non-empty lines). Tables have many numbers per line."""
    lines = [ln for ln in text.splitlines() if ln.strip()]
    return len(_NUMBER.findall(text)), len(lines)


def classify_page(text: str) -> dict[str, float]:
    """Score per kind for one page; empty when it is not table-like or names no topic."""
    numbers, lines = table_likeness(text)
    if numbers < 20 or lines == 0 or numbers / lines < 0.8:
        return {}
    folded = fold(text)
    out: dict[str, float] = {}
    for kind, signals in TABLE_KINDS.items():
        weight = sum(w * min(len(p.findall(folded)), 3) for p, w in signals if p.search(folded))
        if weight >= MIN_WEIGHT:
            out[kind] = weight + min(numbers / 20, 5)
    return out


def find_table_pages(text_dir: Path) -> list[TableCandidate]:
    out: list[TableCandidate] = []
    for company_dir in sorted(p for p in text_dir.iterdir() if p.is_dir()):
        for f in sorted(company_dir.glob("page_*.txt")):
            text = f.read_text(encoding="utf-8")
            for kind, score in classify_page(text).items():
                out.append(
                    TableCandidate(
                        company_dir.name, kind, int(f.stem[5:]), score, table_likeness(text)[0]
                    )
                )
    return out
