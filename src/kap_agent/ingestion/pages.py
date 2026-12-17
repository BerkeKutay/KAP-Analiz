"""Find the prospectus pages most likely to hold fund-use and price information.

Only keyword scoring on the OCR text, no network and no LLM: the result is a short
candidate list per company that a human (and later a vision model) can check.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

_FOLD = str.maketrans("çğıöşüâîû", "cgiosuaiu")


def fold(text: str) -> str:
    """Lowercase and drop Turkish diacritics so OCR variants and I/İ differences still match."""
    return text.replace("İ", "i").replace("I", "ı").lower().translate(_FOLD)


# (pattern, weight). Patterns run on folded text; OCR noise is why they are a little loose.
STRONG = 3  # a page needs at least one signal this heavy, or it is only incidental mention

FUND_USE_SIGNALS = (
    (re.compile(r"gelir\w* kullan[a-z]*m yer"), 6),
    (re.compile(r"fon kullan[a-z]*m yeri"), 5),
    (re.compile(r"(halka arz )?gelir\w* kullan[a-z]*m"), 4),
    (re.compile(r"kullan[a-z]*m yuzde"), 4),
    (re.compile(r"kullan[a-z]*m alan"), 2),
    (re.compile(r"isletme sermayesi"), 1),
    (re.compile(r"(finansal )?borc\w* (kapat|odeme|azalt)"), 1),
)
PRICE_SIGNALS = (
    (re.compile(r"halka arz fiyat"), 5),
    (re.compile(r"satis fiyat"), 3),
    (re.compile(r"talep toplama"), 2),
    (re.compile(r"payin (nominal )?deger"), 1),
    (re.compile(r"aracı kurum|araci kurum"), 1),
    (re.compile(r"halka arz buyuklug"), 3),
)
_PERCENT = re.compile(r"%\s*\w?\d|\d\s*%")
_MONEY = re.compile(r"\d[\d.,]*\s*(tl|try|₺)\b")


@dataclass(frozen=True)
class Candidate:
    company: str
    kind: str  # 'fund_use' | 'price'
    page: int
    score: float
    hits: tuple[str, ...]


def score_page(text: str, kind: str) -> tuple[float, tuple[str, ...]]:
    folded = fold(text)
    signals = FUND_USE_SIGNALS if kind == "fund_use" else PRICE_SIGNALS
    score = 0.0
    hits = []
    for pattern, weight in signals:
        n = len(pattern.findall(folded))
        if n:
            score += weight * min(n, 3)  # cap so one repeated phrase cannot dominate
            hits.append(pattern.pattern)
    if not any(w >= STRONG and p.pattern in hits for p, w in signals):
        return 0.0, ()
    # A page that names the topic AND carries numbers is far more likely to hold the data.
    numbers = _PERCENT.findall(folded) if kind == "fund_use" else _MONEY.findall(folded)
    score += min(len(numbers), 6)
    return score, tuple(hits)


def find_candidates(text_dir: Path, top: int = 4) -> list[Candidate]:
    """Rank pages of every <text_dir>/<name>/page_NNNN.txt folder for both kinds."""
    out: list[Candidate] = []
    for company_dir in sorted(p for p in text_dir.iterdir() if p.is_dir()):
        for kind in ("fund_use", "price"):
            scored = []
            for f in sorted(company_dir.glob("page_*.txt")):
                score, hits = score_page(f.read_text(encoding="utf-8"), kind)
                if score > 0:
                    scored.append(Candidate(company_dir.name, kind, int(f.stem[5:]), score, hits))
            scored.sort(key=lambda c: (-c.score, c.page))
            out.extend(scored[:top])
    return out
