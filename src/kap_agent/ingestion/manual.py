"""Human review decisions for fund-use rows, kept in a small CSV that survives re-ingestion.

Columns: ticker, category, decision, pct_min, pct_max, source_file, source_page, note
  confirmed  the machine-read row is right as it is        -> verified, read_method "manual"
  corrected  the row exists but the figure is wrong        -> pct_min/pct_max replace it
  rejected   the row should not exist                      -> dropped
  added      a row the machine missed (needs source_page)  -> inserted
`category` must equal the stored category text (copy it from the review sheet).
"""

from __future__ import annotations

import csv
import logging
from dataclasses import dataclass, replace
from pathlib import Path

from kap_agent.ingestion.fund_use import FundItem

logger = logging.getLogger(__name__)

DECISIONS = {"confirmed", "corrected", "rejected", "added"}


@dataclass(frozen=True)
class ManualEntry:
    ticker: str
    category: str
    decision: str
    pct_min: float | None
    pct_max: float | None
    source_file: str | None
    source_page: int | None
    note: str


@dataclass(frozen=True)
class StoredItem:
    item: FundItem
    verified: bool
    source_page: int | None
    read_method: str | None = None  # None = derive from `verified` (machine readers)
    source_file: str | None = None  # None = the company's default prospectus


def _num(text: str, line: int, name: str) -> float | None:
    text = (text or "").strip().replace(",", ".")
    if not text:
        return None
    try:
        value = float(text)
    except ValueError:
        raise ValueError(f"manual CSV line {line}: {name} is not a number: {text!r}") from None
    if not 0 <= value <= 100:
        raise ValueError(f"manual CSV line {line}: {name} must be between 0 and 100")
    return value


def load_manual(path: Path | None) -> dict[str, list[ManualEntry]]:
    """Read the CSV; a missing file means no manual decisions. Bad rows raise ValueError."""
    entries: dict[str, list[ManualEntry]] = {}
    if path is None or not path.exists():
        return entries
    with path.open(newline="", encoding="utf-8") as fh:
        for line, row in enumerate(csv.DictReader(fh), start=2):
            decision = (row.get("decision") or "").strip().lower()
            if decision not in DECISIONS:
                raise ValueError(f"manual CSV line {line}: unknown decision {decision!r}")
            lo, hi = (
                _num(row.get("pct_min", ""), line, "pct_min"),
                _num(row.get("pct_max", ""), line, "pct_max"),
            )
            if decision in {"corrected", "added"} and (lo is None or hi is None or lo > hi):
                raise ValueError(f"manual CSV line {line}: {decision} needs pct_min <= pct_max")
            page_text = (row.get("source_page") or "").strip()
            if decision == "added" and not page_text.isdigit():
                raise ValueError(f"manual CSV line {line}: added rows need a numeric source_page")
            entries.setdefault((row.get("ticker") or "").strip().upper(), []).append(
                ManualEntry(
                    ticker=(row.get("ticker") or "").strip().upper(),
                    category=(row.get("category") or "").strip(),
                    decision=decision,
                    pct_min=lo,
                    pct_max=hi,
                    source_file=(row.get("source_file") or "").strip() or None,
                    source_page=int(page_text) if page_text.isdigit() else None,
                    note=(row.get("note") or "").strip(),
                )
            )
    return entries


def apply_manual(
    ticker: str, stored: list[StoredItem], entries: list[ManualEntry]
) -> list[StoredItem]:
    """Overlay human decisions on the machine-read rows."""
    by_category = {e.category: e for e in entries if e.decision != "added"}
    used: set[str] = set()
    result: list[StoredItem] = []
    for s in stored:
        entry = by_category.get(s.item.category)
        if entry is None:
            result.append(s)
            continue
        used.add(entry.category)
        if entry.decision == "rejected":
            continue
        item = s.item
        if entry.decision == "corrected":
            item = replace(item, pct_min=entry.pct_min, pct_max=entry.pct_max)
        result.append(replace(s, item=item, verified=True, read_method="manual"))

    for entry in by_category.values():
        if entry.category not in used:
            logger.warning("%s: manual decision matches no row: %r", ticker, entry.category)
    for entry in entries:
        if entry.decision == "added":
            item = FundItem(entry.category, None, entry.pct_min, entry.pct_max, entry.source_page)
            result.append(StoredItem(item, True, entry.source_page, "manual", entry.source_file))
    return result
