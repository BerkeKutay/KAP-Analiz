"""Reading numbers out of text, and checking that an answer's numbers are backed by sources.

Shared by the agent loop (runtime grounding guard) and the evaluation scorers. Pure code, no
model calls.
"""

from __future__ import annotations

import re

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


def checked_numbers(text: str) -> list[tuple[str, list[tuple[float, float]]]]:
    """Numbers in `text` the guard looks at, each with its (value, tolerance) readings."""
    out = []
    for match in _NUMBER.finditer(text):
        readings = _readings(match.group(), text[match.end() :])
        if all(v.is_integer() and abs(v) < MIN_CHECKED for v, _ in readings):
            continue
        out.append((match.group(), readings))
    return out


def value_pool(texts: list[str]) -> set[float]:
    """Every value any reading of any number in the texts can stand for."""
    return {v for text in texts for cands in extract_numbers(text) for v in cands}


def in_pool(readings: list[tuple[float, float]], pool: set[float]) -> bool:
    """True if some reading matches a pool value to the precision it was written with."""
    return any(abs(v - p) <= tol + 1e-9 for v, tol in readings for p in pool)


def ungrounded_numbers(answer: str, sources: list[str]) -> list[str]:
    """Numbers the answer states that appear in none of the given texts.

    `sources` are the question and every tool output of the run. A number is grounded if
    some reading of it matches a source number to the precision it was written with. This
    catches invented figures that the expected-answer checks cannot see; it cannot tell
    whether a grounded number is used correctly (see grounding.py for that). Whole numbers
    up to 10 are skipped (list markers), which is a known blind spot.
    """
    pool = value_pool(sources)
    return [token for token, readings in checked_numbers(answer) if not in_pool(readings, pool)]
