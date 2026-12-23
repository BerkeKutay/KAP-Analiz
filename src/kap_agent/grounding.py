"""Checks that an answer's names and company-figure pairings are backed by what the tools returned.

numbers.py asks "does this figure appear in any source?". Two things slip past that:
  * an invented NAME (a company or term that no source mentions), and
  * a real figure attached to the WRONG COMPANY (it is in the sources, but belongs to another).
Both are checked here, in code, without any model call. They are heuristics with known blind
spots (see `misattributed_numbers` and `unsupported_names`), not proof of correctness.
"""

from __future__ import annotations

import json
import re
import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from kap_agent.ingestion.pages import fold
from kap_agent.numbers import (
    checked_numbers,
    date_parts,
    extract_numbers,
    in_pool,
    ungrounded_numbers,
)

_WORD = re.compile(r"[^\W\d_]+")  # letters only: "Balsu'nun" -> "Balsu", "nun"
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?;])\s+|\n+")
_SHORT_CELL = 80  # only short strings are read as "this row belongs to company X"
# First words of company names that are also ordinary words: not used alone as an alias.
_COMMON_FIRST_WORDS = {"destek"}
# Capitalised words an answer may use without any source naming them.
_ALLOWED = {
    fold(w)
    for w in (
        "Türkiye Turkey Turkish Türk Turk Borsa İstanbul Istanbul Inc Ltd Corp "
        "TL TRY USD EUR IPO SPK KAP SQL RAG OCR PDF BIST MKK GYO GDR ADR NYSE TMSF BDDK NULL NONE "
        "TRUE FALSE JSON Yatırım Name Names Information Details Type Ad Adı Unvan "
        "Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık "
        "January February March April May June July August September October November December "
        "Monday Tuesday Wednesday Thursday Friday Saturday Sunday "
        "Pazartesi Salı Çarşamba Perşembe Cuma Cumartesi Pazar"
    ).split()
}
# Words that turn the capitalised words next to them into a company name.
_FORM_WORDS = {
    fold(w)
    for w in (
        "Holding Inc Ltd Corp Group Grubu Bank Bankası Banka Faktoring GYO Şirketi Company Co "
        "Limited Anonim Sanayi Ticaret Menkul Değerler"
    ).split()
}
_CUE_WORDS = {
    fold(w)
    for w in (
        "company firm underwriter issuer şirket firma şirketi firması aracı kurumu kurum "
        "ticker hisse"
    ).split()
}


def as_text(content: Any) -> str:
    return content if isinstance(content, str) else json.dumps(content, ensure_ascii=False)


@dataclass(frozen=True)
class Issues:
    """What the grounding checks objected to in one answer."""

    numbers: list[str] = field(default_factory=list)  # figure appears in no source
    names: list[str] = field(default_factory=list)  # name appears in no source
    attributions: list[str] = field(default_factory=list)  # figure belongs to another company

    def __bool__(self) -> bool:
        return bool(self.numbers or self.names or self.attributions)

    def describe(self) -> str:
        parts = []
        if self.numbers:
            parts.append("figures found in no source: " + ", ".join(self.numbers))
        if self.names:
            parts.append("names found in no source: " + ", ".join(self.names))
        if self.attributions:
            parts.append("figures given to the wrong company: " + ", ".join(self.attributions))
        return "; ".join(parts)


class CompanyDirectory:
    """Known companies, and a way to spot which ones a piece of text talks about."""

    def __init__(self, companies: Iterable[tuple[str, str]] = ()) -> None:
        self.tickers: list[str] = []
        self._aliases: dict[tuple[str, ...], str] = {}
        self._name_words: set[str] = set()  # every word of every known company name
        for ticker, name in companies:
            self.tickers.append(ticker)
            words = [fold(w) for w in _WORD.findall(name)]
            self._name_words.update(words)
            self._aliases[(fold(ticker),)] = ticker
            if words and words[0] not in _COMMON_FIRST_WORDS:
                self._aliases.setdefault((words[0],), ticker)
            if len(words) > 1:
                self._aliases.setdefault((words[0], words[1]), ticker)

    @classmethod
    def from_db(cls, db_path: Path) -> CompanyDirectory:
        """Read tickers and names; an unreadable database gives an empty directory."""
        try:
            conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
            try:
                return cls(conn.execute("SELECT ticker, name FROM companies").fetchall())
            finally:
                conn.close()
        except sqlite3.Error:
            return cls()

    def __bool__(self) -> bool:
        return bool(self._aliases)

    def is_alias(self, word: str) -> bool:
        return (fold(word),) in self._aliases

    def knows_word(self, word: str) -> bool:
        """Is this a ticker or a word of a known company's name?"""
        folded = fold(word)
        return folded in self._name_words or (folded,) in self._aliases

    def mentioned(self, text: str) -> set[str]:
        """Tickers of companies named in the text. A name must be capitalised (as in prose)."""
        words = _WORD.findall(text)
        found = set()
        for i, word in enumerate(words):
            if not word[0].isupper():
                continue
            key = (fold(word),)
            if key in self._aliases:
                found.add(self._aliases[key])
            if i + 1 < len(words):
                pair = (fold(word), fold(words[i + 1]))
                if pair in self._aliases:
                    found.add(self._aliases[pair])
        return found


class Evidence:
    """Everything the model was allowed to rely on: the question and the tool results it saw."""

    def __init__(self, question: str, directory: CompanyDirectory | None = None) -> None:
        self.directory = directory or CompanyDirectory()
        self.texts: list[str] = [question]
        self._tokens: set[str] = set()
        self._free: set[float] = set()  # figures not tied to any company (question, sums, ...)
        self._by_company: dict[str, set[float]] = {}
        self._add(question, frozenset())  # the question is already in `texts`

    def _add(self, text: str, companies: frozenset[str]) -> None:
        self._tokens.update(fold(w) for w in _WORD.findall(text))
        values = {v for cands in extract_numbers(text) for v in cands} | date_parts(text)
        if companies:
            for c in companies:
                self._by_company.setdefault(c, set()).update(values)
        else:
            self._free |= values

    def add_result(self, content: Any) -> None:
        """Record a tool result the model was shown, splitting it into per-company pieces."""
        self.texts.append(as_text(content))
        for companies, text in _units(content, self.directory, frozenset()):
            self._add(text, companies)

    def add_text(self, text: str) -> None:
        self.texts.append(text)
        self._add(text, frozenset())

    def mentions_word(self, folded: str) -> bool:
        """Is this word (or a suffixed/shortened form of it) used in any source?"""
        if folded in self._tokens:
            return True
        return any(
            len(t) >= 5 and len(folded) >= 5 and (t.startswith(folded) or folded.startswith(t))
            for t in self._tokens
        )

    def company_values(self, ticker: str) -> set[float]:
        return self._by_company.get(ticker, set()) | self._free

    def other_values(self, ticker: str) -> set[float]:
        return {v for t, vals in self._by_company.items() if t != ticker for v in vals}


def _units(node: Any, directory: CompanyDirectory, inherited: frozenset[str]):
    """Yield (companies, text) for each dict/list/row in a tool result.

    A row or object belongs to the companies named in its short text cells (ticker, name);
    nested parts inherit that. Long text (a passage) is never scanned for names: it may talk
    about another company than the one it was filed under.
    """
    if not isinstance(node, dict | list):
        yield inherited, str(node)
        return
    items = node.items() if isinstance(node, dict) else enumerate(node)
    scalars, children = [], []
    own = set(inherited)
    for _key, value in items:
        if isinstance(value, dict | list):
            children.append(value)
            continue
        scalars.append(json.dumps(value, ensure_ascii=False) if value is None else str(value))
        if isinstance(value, str) and len(value) <= _SHORT_CELL:
            own |= directory.mentioned(value)
    own_set = frozenset(own)
    if scalars:
        yield own_set, " ".join(scalars)
    for child in children:
        yield from _units(child, directory, own_set)


def _sentence_initial(text: str, start: int) -> bool:
    i = start - 1
    while i >= 0 and text[i] in " \t*_\"“‘('[":
        i -= 1
    return i < 0 or text[i] in ".!?\n|#>-•–—"  # not ":": a label is followed by a name


def _name_candidates(answer: str, evidence: Evidence) -> list[str]:
    """Words that read as the name of a company or ticker: the ones worth checking.

    Plain capitalised words are NOT checked: tables, labels and title-case phrases ("Offering
    Terms", "Kaynak") would make far too many false alarms, and a blocked correct answer is
    worse than a missed invented word. Only these shapes count:
      * capitalised words right before a company-form word ("Xyz Holding", "Abc Gıda A.Ş."),
      * capitalised words right after a cue word ("company Xyz", "Xyz şirketi" reversed too),
      * unknown all-caps words of 4-6 letters (tickers such as "ZETAFIN").
    Known companies, and the known tickers, are never candidates.
    """
    words = list(_WORD.finditer(answer))
    found: list[str] = []

    def add(m: re.Match[str]) -> None:
        word = m.group()
        if len(word) >= 3 and word[0].isupper() and word not in found:
            found.append(word)

    for i, m in enumerate(words):
        folded = fold(m.group())
        if folded in _FORM_WORDS:  # the run of capitalised words just before it
            j = i - 1
            run = []
            while (
                j >= 0
                and words[j].group()[0].isupper()
                and answer[words[j].end() : words[j + 1].start()] == " "
            ):
                run.append(words[j])
                j -= 1
            if len(run) > 1 and _sentence_initial(answer, run[-1].start()):
                run.pop()  # an ordinary word that starts the sentence ("Aracı Alnus Holding")
            for member in run:
                add(member)
        if (
            folded in _CUE_WORDS
            and i + 1 < len(words)
            and answer[m.end() : words[i + 1].start()] == " "
        ):
            add(words[i + 1])
        if m.group().isupper() and 4 <= len(m.group()) <= 6:
            add(m)
    return found


def unsupported_names(answer: str, evidence: Evidence) -> list[str]:
    """Company-like names the answer uses that no source mentions (see `_name_candidates`).

    Blind spots, accepted on purpose: an invented name that has no company-form word or cue
    next to it, a name at the start of a sentence, and a real name used for the wrong thing.
    """
    return [
        word
        for word in _name_candidates(answer, evidence)
        if not evidence.directory.knows_word(word)
        and (folded := fold(word)) not in _ALLOWED
        and folded not in _FORM_WORDS
        and not evidence.mentions_word(folded)
    ]


def misattributed_numbers(answer: str, evidence: Evidence) -> list[str]:
    """Figures that are in the sources, but only under a different company than the one named.

    Looks at one sentence at a time and only when it names exactly one known company. A
    figure passes if the sources give it for that company or for no company at all. Blind
    spots: sentences naming several companies (or none), pronouns ("that company"), and a
    figure that two companies happen to share.
    """
    directory = evidence.directory
    flagged: list[str] = []
    for sentence in _SENTENCE_SPLIT.split(answer):
        companies = directory.mentioned(sentence)
        if len(companies) != 1:
            continue
        (ticker,) = companies
        own, others = evidence.company_values(ticker), evidence.other_values(ticker)
        for token, readings in checked_numbers(sentence):
            if not in_pool(readings, own) and in_pool(readings, others):
                label = f"{token} ({ticker})"
                if label not in flagged:
                    flagged.append(label)
    return flagged


def check_answer(answer: str, evidence: Evidence) -> Issues:
    """Run all three grounding checks on a final answer."""
    return Issues(
        numbers=ungrounded_numbers(answer, evidence.texts),
        names=unsupported_names(answer, evidence),
        attributions=misattributed_numbers(answer, evidence),
    )
