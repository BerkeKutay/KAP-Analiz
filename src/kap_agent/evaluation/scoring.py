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

from kap_agent.ui.sources import SourceCard

_NUMBER = re.compile(r"\d[\d.,]*\d|\d")
_SCALES = (  # word after a number -> multiplier (checked on the text right after the token)
    (re.compile(r"\s*(milyar|billion|bn)\b", re.I), 1e9),
    (re.compile(r"\s*(milyon|million|mn)\b", re.I), 1e6),
    (re.compile(r"\s*(bin|thousand)\b", re.I), 1e3),
)


def _interpretations(token: str) -> set[float]:
    """All sensible values of a number token: '2.006' may be 2006 (TR) or 2.006 (EN)."""
    out: set[float] = set()

    def add(text: str) -> None:
        try:
            out.add(float(text))
        except ValueError:
            pass

    has_dot, has_comma = "." in token, "," in token
    if has_dot and has_comma:
        decimal = "." if token.rfind(".") > token.rfind(",") else ","
        thousands = "," if decimal == "." else "."
        add(token.replace(thousands, "").replace(decimal, "."))
        return out
    sep = "." if has_dot else "," if has_comma else ""
    if not sep:
        add(token)
        return out
    parts = token.split(sep)
    if len(parts) > 2:  # 4.884.460.000: the separator can only group thousands
        add("".join(parts))
    else:
        add(f"{parts[0]}.{parts[1]}")  # decimal reading
        if len(parts[1]) == 3:  # 2.006 could also be a grouped 2006
            add("".join(parts))
    return out


def extract_numbers(text: str) -> list[set[float]]:
    """One set of candidate values per number in the text (scaled words included)."""
    found = []
    for m in _NUMBER.finditer(text):
        values = _interpretations(m.group())
        scaled = set()
        for pattern, factor in _SCALES:
            if pattern.match(text, m.end()):
                scaled = {v * factor for v in values}
                break
        found.append(values | scaled)
    return found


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


MIN_CHECKED = 11  # whole numbers up to 10 are list markers and small counts: not checked


def _readings(token: str, tail: str) -> list[tuple[float, float]]:
    """(value, tolerance) readings of a number token as written.

    The tolerance is half a unit of the last digit written, so "2031" must match exactly,
    "17.6" may stand for 17.57, and "4,88 milyar" for anything within 0.005 billion.
    """
    factor = next((f for pattern, f in _SCALES if pattern.match(tail)), 1.0)
    out = []
    for value in _interpretations(token):
        decimals = 0
        if not float(value).is_integer():
            decimals = len(re.split(r"[.,]", token)[-1])
        out.append((value * factor, 0.5 * 10 ** (-decimals) * factor))
    return out


def ungrounded_numbers(answer: str, sources: list[str]) -> list[str]:
    """Numbers the answer states that appear in none of the given texts.

    `sources` are the question and every tool output of the run. A number is grounded if
    some reading of it matches a source number to the precision it was written with. This
    catches invented figures that the expected-answer checks cannot see; it cannot tell
    whether a grounded number is used correctly. Whole numbers up to 10 are skipped (list
    markers), which is a known blind spot.
    """
    pool = {v for text in sources for cands in extract_numbers(text) for v in cands}
    flagged = []
    for match in _NUMBER.finditer(answer):
        readings = _readings(match.group(), answer[match.end() :])
        if all(v.is_integer() and abs(v) < MIN_CHECKED for v, _ in readings):
            continue
        if any(abs(v - p) <= tol + 1e-9 for v, tol in readings for p in pool):
            continue
        flagged.append(match.group())
    return flagged
