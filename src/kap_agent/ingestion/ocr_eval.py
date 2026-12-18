"""Measure OCR accuracy against a known-good reference text.

Used on pages that have a real text layer: render the page to an image, OCR it, and compare
with the text layer. Native pages are cleaner than real scans, so results are a lower bound
on the error rate of scanned documents.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass

_EDGE = ".,;:()[]{}\"'“”’‘«»–—-!?*"
_FOLD = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
# Typographic apostrophes and the degree sign (a common OCR reading of one) all become "'".
_APOSTROPHE = str.maketrans({"’": "'", "‘": "'", "´": "'", "`": "'", "′": "'", "°": "'"})
# Digital-signature metadata that sits in the text layer but is not printed content.
_SIGNATURE = re.compile(r"^(\d{4}[.\-/]\d{2}[.\-/]\d{2}|\d{2}:\d{2}:\d{2}|[+-]\d{2}'\d{2})$")


def tokens(text: str) -> list[str]:
    """Whitespace tokens with surrounding punctuation removed, lower-cased (Turkish aware)."""
    text = text.translate(_APOSTROPHE).replace("İ", "i").replace("I", "ı").lower()
    out = []
    for raw in text.split():
        tok = raw.strip(_EDGE)
        if tok:
            out.append(tok)
    return out


def edit_distance(a: list[str], b: list[str]) -> int:
    """Levenshtein distance between two token lists (rolling rows, O(len(a)*len(b)))."""
    if not a:
        return len(b)
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def _recall(ref: list[str], hyp: list[str]) -> float | None:
    """Share of reference tokens that also appear in the hypothesis (order ignored)."""
    if not ref:
        return None
    found = sum((Counter(ref) & Counter(hyp)).values())
    return found / len(ref)


@dataclass(frozen=True)
class PageScore:
    ref_tokens: int
    wer: float  # word error rate: edit distance / reference length
    word_recall: float  # reference words found exactly
    word_recall_no_diacritics: (
        float  # same, ignoring ç ğ ı ö ş ü (shows how many errors are accents)
    )
    numeric_tokens: int
    numeric_recall: float | None  # tokens containing a digit, found exactly
    percent_tokens: int  # tokens such as %25 or %120'si
    percent_recall: float | None  # of those, found exactly (the % sign is easy to misread)


def score_page(reference: str, hypothesis: str) -> PageScore | None:
    ref, hyp = tokens(reference), tokens(hypothesis)
    if not ref:
        return None
    ref_nd = [t.translate(_FOLD) for t in ref]
    hyp_nd = [t.translate(_FOLD) for t in hyp]
    ref_num = [t for t in ref if re.search(r"\d", t) and not _SIGNATURE.match(t)]
    ref_pct = [t for t in ref_num if t.startswith("%")]
    return PageScore(
        ref_tokens=len(ref),
        wer=edit_distance(ref, hyp) / len(ref),
        word_recall=_recall(ref, hyp) or 0.0,
        word_recall_no_diacritics=_recall(ref_nd, hyp_nd) or 0.0,
        numeric_tokens=len(ref_num),
        numeric_recall=_recall(ref_num, hyp),
        percent_tokens=len(ref_pct),
        percent_recall=_recall(ref_pct, hyp),
    )


def aggregate(scores: list[PageScore]) -> dict[str, float]:
    """Token-weighted averages over pages."""
    total = sum(s.ref_tokens for s in scores)
    num_total = sum(s.numeric_tokens for s in scores)
    pct_total = sum(s.percent_tokens for s in scores)
    return {
        "pages": len(scores),
        "tokens": total,
        "wer": sum(s.wer * s.ref_tokens for s in scores) / total,
        "word_recall": sum(s.word_recall * s.ref_tokens for s in scores) / total,
        "word_recall_no_diacritics": sum(s.word_recall_no_diacritics * s.ref_tokens for s in scores)
        / total,
        "numeric_tokens": num_total,
        "numeric_recall": (
            sum((s.numeric_recall or 0.0) * s.numeric_tokens for s in scores) / num_total
            if num_total
            else float("nan")
        ),
        "percent_tokens": pct_total,
        "percent_recall": (
            sum((s.percent_recall or 0.0) * s.percent_tokens for s in scores) / pct_total
            if pct_total
            else float("nan")
        ),
    }
