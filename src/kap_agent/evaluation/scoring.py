"""Scorers that decide, in plain code, whether an answer is right.

Everything here is deterministic and never calls a model. What code cannot judge reliably
(is this a proper refusal? is a paraphrase correct?) is left to the LLM judge, which is a
separate, clearly labelled step.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Any

from kap_agent.numbers import (  # noqa: F401  (re-exported for callers and tests)
    extract_numbers,
    ungrounded_numbers,
)
from kap_agent.ui.sources import SourceCard


def _close(a: float, b: float, rel_tol: float) -> bool:
    return abs(a - b) <= rel_tol * max(abs(b), 1e-9)


def score_number(answer: str, any_of: list[float], rel_tol: float = 0.005) -> bool:
    """True if some number in the answer is within tolerance of an expected value."""
    return any(
        _close(v, expected, rel_tol)
        for candidates in extract_numbers(answer)
        for v in candidates
        for expected in any_of
    )


_FOLD = str.maketrans("ıİşŞğĞüÜöÖçÇ", "iissgguuoocc")


def fold(text: str) -> str:
    """Lowercase, Turkish letters to ASCII, accents removed: for forgiving substring checks."""
    text = text.translate(_FOLD).lower()
    text = unicodedata.normalize("NFKD", text)
    return "".join(c for c in text if not unicodedata.combining(c))


def score_facts(answer: str, all_of: list[list[str]]) -> bool:
    """Every group needs at least one alternative. Plain numbers must match a whole number
    (so '10' does not match '100'); other alternatives match as folded substrings."""
    folded = fold(answer)
    numbers = {v for candidates in extract_numbers(answer) for v in candidates}
    for group in all_of:
        ok = False
        for alt in group:
            if re.fullmatch(r"\d+(\.\d+)?", alt):
                ok = float(alt) in numbers
            else:
                ok = fold(alt) in folded
            if ok:
                break
        if not ok:
            return False
    return True


# Phrases of an answer that finds the figure but declines to commit to it ("cannot be verified").
# They are matched on folded text. The ordinary OCR disclaimer ("doğrulanmadı", "unverified",
# "not verified") is NOT a hedge: the answer still states the figure.
_HEDGES = (
    "dogrulanamam",  # doğrulanamamaktadır / doğrulanamamıştır
    "dogrulanamiyor",
    "dogrulanamaz",
    "dogrulanamad",
    "belirlenemem",
    "belirlenemiyor",
    "tespit edilemem",
    "tespit edilemiyor",
    "net olarak okunamam",
    "kesin olarak bilinmiyor",
    "cannot be verified",
    "can't be verified",
    "cannot be determined",
    "could not be determined",
    "cannot be confirmed",
    "unable to determine",
    "unable to verify",
    "unable to confirm",
    "not possible to determine",
    "not possible to verify",
)


def is_hedged(answer: str) -> bool:
    """True if the answer says the figure cannot be verified/determined (a non-answer).

    Meant for questions that DO have an answer: a refusal on a trap question is correct and must
    not be judged with this. A phrase list is a heuristic: it misses other wordings.
    """
    folded = fold(answer)
    return any(h in folded for h in _HEDGES)


@dataclass(frozen=True)
class SourceHit:
    hit: bool
    matched: str | None = None  # which acceptable source was found, for the report


def _basename(path: str) -> str:
    return path.rsplit("/", 1)[-1]


def score_sources(
    cards: list[SourceCard], acceptable: list[dict[str, Any]], page_slack: int = 1
) -> SourceHit:
    """Did the answer's tools actually touch an acceptable source?

    `{"db": true}` is met by any database card. A document spec needs a card for that file
    on one of its pages, give or take `page_slack` (a table can spill onto the next page).
    """
    for spec in acceptable:
        if spec.get("db") and any(c.kind == "database" for c in cards):
            return SourceHit(True, "database")
        file = spec.get("file")
        if not file:
            continue
        for card in cards:
            if card.kind != "document" or card.page is None:
                continue
            if _basename(card.title.rpartition(", p.")[0]) != _basename(file):
                continue
            if any(abs(card.page - p) <= page_slack for p in spec["pages"]):
                return SourceHit(True, f"{file} p.{card.page}")
    return SourceHit(False)


_TR_WORDS = frozenset(
    "ve bir için olan ile değil kadar şirket halka arz yüzde bulunmaktadır ancak veya "
    "nedir kaç hangi var yok göre ise de da bu şu olarak tarafından".split()
)
_EN_WORDS = frozenset(
    "the and of is for with was are which that this to in by not no any has have according".split()
)
_TR_CHARS = re.compile(r"[çğıöşüÇĞİÖŞÜ]")


def detect_language(text: str) -> str | None:
    """'tr', 'en' or None when the text is too short or mixed to tell (never guessed).

    Only lowercase-initial words vote: capitalised words are mostly company names
    (Çitlekçi, Mağazacılık) that would make an English answer look Turkish. Text in
    backticks, in parentheses with a file name or in italics (quoted terms) is ignored.
    """
    cleaned = re.sub(r"`[^`]*`|\(\s*[^)]*\.pdf[^)]*\)|\*[^*\n]+\*|\([^)]*\)", " ", text)
    words = [w for w in re.findall(r"[^\W\d_]+", cleaned) if w[0].islower()]
    tr = sum(w in _TR_WORDS for w in words) + sum(bool(_TR_CHARS.search(w)) for w in words) / 3
    en = sum(w in _EN_WORDS for w in words)
    if tr + en < 2 or tr == en:
        return None
    return "tr" if tr > en else "en"
