"""Compare vision-extracted fund-use items against the tesseract text of the same pages.

Verdict per item:
  agree     the OCR text states the same percentage(s) on a line about the same category
  conflict  the OCR text states different percentage(s) on such a line
  silent    no readable percentage next to the category (OCR garbled it or lost the line)

Only `agree` can lead to verified=1. `silent` and `conflict` go to manual review.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from kap_agent.ingestion.fund_use import FundItem
from kap_agent.ingestion.pages import fold

Verdict = Literal["agree", "conflict", "silent"]

_STEM_LEN = 5  # words are cut to this many letters, so "yatirim" and "yatirimlarinda" match
_MIN_WORD = 3  # short acronyms such as "GES" must count: they often tell items apart
_STOP = {
    "icin", "olarak", "yoluyla", "ile", "ve", "veya", "yapilacak", "olan", "gelen",
    "ila", "bir", "her", "tum", "gibi", "kadar", "gore", "ise",
}  # fmt: skip
# "%35-%45", "% 35 ila %45", "35 - 45 %"
_RANGE = re.compile(r"%?\s*(\d{1,3})\s*(?:-|–|—|ila|ile)\s*%?\s*(\d{1,3})\s*%?")
# A bare figure at the end of a table row counts only if it is a clean integer after a space:
# "“010" or "“5" are garbled "%10" / "%5" and must not be trusted.
_TRAILING_NUMBER = re.compile(r"(?<!\S)([1-9]\d{0,2})\s*$")
_FIGURE_LINE_MAX = 12
_PERCENT_ONLY = re.compile(r"^\s*%\s*(\d{1,3})\s*$")
_SINGLE = re.compile(r"%\s*(\d{1,3})|(\d{1,3})\s*%")


@dataclass(frozen=True)
class ItemVerdict:
    category: str
    pct_min: float | None
    pct_max: float | None
    verdict: Verdict
    evidence: str  # the OCR line that decided it (empty for silent)


def category_stems(category: str) -> set[str]:
    words = re.findall(r"[a-z]+", fold(category))
    return {w[:_STEM_LEN] for w in words if len(w) >= _MIN_WORD and w not in _STOP}


def _percents_in(line: str) -> list[tuple[float, float]]:
    """(min, max) pairs stated on a folded line; a single value gives (v, v)."""
    found = []
    for m in _RANGE.finditer(line):
        lo, hi = float(m.group(1)), float(m.group(2))
        if "%" in m.group(0) and lo <= hi <= 100:
            found.append((lo, hi))
    if not found:
        for m in _SINGLE.finditer(line):
            v = float(m.group(1) or m.group(2))
            if v <= 100:
                found.append((v, v))
    return found


def judge_item(
    item: FundItem, ocr_lines: list[str], distinct: set[str] | None = None
) -> ItemVerdict:
    def verdict(v: Verdict, evidence: str = "") -> ItemVerdict:
        return ItemVerdict(item.category, item.pct_min, item.pct_max, v, evidence)

    if item.pct_min is None or item.pct_max is None:
        return verdict("silent")
    stems = category_stems(item.category)
    if not stems:
        return verdict("silent")

    folded = [fold(ln) for ln in ocr_lines]
    # A line only counts if it shares at least two of the category's words: a lone generic
    # word such as "finansman" or "yatirim" must not tie a line to the wrong item.
    needed = min(2, len(stems))
    # A stem must start a word: the acronym "ges" must not match inside other words.
    patterns = {stem: re.compile(r"\b" + re.escape(stem)) for stem in stems}
    overlaps = [sum(bool(p.search(line)) for p in patterns.values()) for line in folded]
    if distinct:  # the line must also contain a word that sets this item apart from the others
        overlaps = [
            o if any(patterns[d].search(ln) for d in distinct if d in patterns) else 0
            for o, ln in zip(overlaps, folded, strict=True)
        ]
    best = max(overlaps, default=0)
    if best < needed:
        return verdict("silent")

    wanted = (item.pct_min, item.pct_max)
    is_range = item.pct_min != item.pct_max
    conflict_line = ""
    partial = False
    for i, line in enumerate(folded):
        if overlaps[i] < needed:
            continue
        # Own line first. Only if it states no percentage at all do we look at the next line
        # (wrapped table cell); otherwise a neighbouring bullet's number could be mistaken.
        pairs = _percents_in(line)
        if not pairs:
            # Table rows often print the figure without "%" at the end of the line.
            tail = _TRAILING_NUMBER.search(line)
            if tail and float(tail.group(1)) <= 100:
                pairs = [(float(tail.group(1)),) * 2]
        if not pairs and i + 1 < len(folded) and len(folded[i + 1].strip()) <= _FIGURE_LINE_MAX:
            pairs = _percents_in(folded[i + 1])  # wrapped cell: next line is just a figure
        if wanted in pairs:
            return verdict("agree", ocr_lines[i].strip())
        if is_range and any(p[0] == p[1] and p[0] in wanted for p in pairs):
            partial = True  # only one end of the range was readable: not a contradiction
        elif pairs and not conflict_line:
            conflict_line = ocr_lines[i].strip()
    if partial or not conflict_line:
        return verdict("silent")
    return verdict("conflict", conflict_line)


def _percent_column_matches(items: tuple[FundItem, ...], lines: list[str]) -> bool:
    """Tesseract often reads a table column by column: category lines, then "%40 %30 %30".

    True if, somewhere, consecutive percent-only lines equal the items' single values in
    order (optionally followed by the 100 total).
    """
    if len(items) < 2 or any(i.pct_min is None or i.pct_min != i.pct_max for i in items):
        return False
    want = [float(i.pct_min) for i in items]  # type: ignore[arg-type]
    run: list[float] = []
    for line in [*lines, ""]:
        m = _PERCENT_ONLY.match(line)
        if m:
            run.append(float(m.group(1)))
            continue
        if run[: len(want)] == want and run[len(want) :] in ([], [100.0]):
            return True
        run = []
    return False


def judge_items(items: tuple[FundItem, ...], ocr_text: str) -> list[ItemVerdict]:
    lines = ocr_text.splitlines()
    # Words shared by several items ("proje", "finansman") cannot tell the items apart.
    all_stems = [category_stems(i.category) for i in items]
    verdicts = []
    for k, item in enumerate(items):
        others = set().union(*(st for j, st in enumerate(all_stems) if j != k))
        distinct = all_stems[k] - others
        verdicts.append(judge_item(item, lines, distinct))
    if _percent_column_matches(items, lines):
        evidence = "percent column in the same order as the categories"
        verdicts = [
            v
            if v.verdict == "agree"
            else ItemVerdict(v.category, v.pct_min, v.pct_max, "agree", evidence)
            for v in verdicts
        ]
    return verdicts
