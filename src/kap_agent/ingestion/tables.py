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
        # heading words or typical row labels; continuation pages have only the rows
        (
            re.compile(
                r"ozet finansal|finansal durum tablosu|bilanco|kar veya zarar|gelir tablosu"
                r"|nakit akis|toplam varlik|toplam kaynak|donen varlik|duran varlik"
                r"|net donem kar|hasilat"
            ),
            4,
        ),
        (re.compile(r"toplam (varlik|kaynak|yukumluluk)|brut kar|esas faaliyet"), 2),
        (re.compile(r"satis gelir|ozkaynak"), 2),
    ),
    "board": (
        (re.compile(r"yonetim kurulu uye|yonetim kurulu (baskan|uyeleri)"), 4),
        (re.compile(r"gorev suresi|goreve baslama|bagimsiz uye"), 2),
    ),
    "segments": (
        (
            re.compile(
                r"segment|(satis|gelir|hasilat)\w* (dagilim|kirilim)|sektorel (dagilim|kirilim)"
                r"|urun (bazinda|gruplar|kategori)|yurt ?ici\b.{0,25}yurt ?disi"
            ),
            4,
        ),
        (re.compile(r"faaliyet alan\w* gore|bolgesel|ihracat"), 2),
    ),
    "debt": (
        (re.compile(r"finansal borc|banka kredi|kredi borc|borclanma"), 3),
        (re.compile(r"vade|faiz oran|teminat"), 2),
    ),
}
MIN_WEIGHT = 6
HEAD_LINES = 10  # a topic named in the first lines is a heading; later it may be a passing remark
MIN_NUMBER_LINES = 0.3  # share of lines carrying at least two numbers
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


def _number_line_share(text: str) -> float:
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if not lines:
        return 0.0
    return sum(len(_NUMBER.findall(ln)) >= 2 for ln in lines) / len(lines)


def classify_page(text: str) -> dict[str, float]:
    """Score per kind for one page; empty when it is not table-like or names no topic.

    The first signal of a kind is its main topic words. It must appear in the first
    HEAD_LINES lines (a heading) or at least twice on the page, so a passing mention in
    prose does not make the page a candidate.
    """
    numbers, lines = table_likeness(text)
    if numbers < 20 or lines == 0 or _number_line_share(text) < MIN_NUMBER_LINES:
        return {}
    folded = fold(text)
    head = fold("\n".join(text.splitlines()[:HEAD_LINES]))
    out: dict[str, float] = {}
    for kind, signals in TABLE_KINDS.items():
        main = signals[0][0]
        if not main.search(head) and len(main.findall(folded)) < 2:
            continue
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


# What is worth a vision read (see docs/findings-log.md 1.8): numbers whose errors matter.
# Board and debt pages stay as searchable text: board tables are mostly names (Tesseract reads
# words well) and debt pages are mostly prose, so a vision read adds little for its cost.
SEND_ALL = ("shareholders", "segments")
SEND_TOP_PER_COMPANY = {"financials": 6}
NATIVE_TEXT = ("CITAS_part1", "CITAS_part2")  # real text layer: already exact, never send


def build_send_list(candidates: list[TableCandidate]) -> list[TableCandidate]:
    """Pick the pages a vision model should read, at most one entry per (company, page)."""
    chosen: dict[tuple[str, int], TableCandidate] = {}
    pool = [c for c in candidates if c.company not in NATIVE_TEXT]
    for c in pool:
        if c.kind in SEND_ALL:
            chosen.setdefault((c.company, c.page), c)
    for kind, top in SEND_TOP_PER_COMPANY.items():
        for company in sorted({c.company for c in pool}):
            ranked = sorted(
                (c for c in pool if c.company == company and c.kind == kind),
                key=lambda c: (-c.score, c.page),
            )
            for c in ranked[:top]:
                chosen.setdefault((c.company, c.page), c)
    return sorted(chosen.values(), key=lambda c: (c.company, c.page))
