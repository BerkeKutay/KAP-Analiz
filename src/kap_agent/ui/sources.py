"""Turn an agent run's tool steps into source cards for the chat page.

A card is only built from what a tool actually returned. Nothing is inferred or invented,
so every card on screen can be traced back to a step in the trace.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from kap_agent.agent.loop import Step

DOC_TOOL = "search_documents"
DB_TOOLS = ("run_sql", "get_company_info")


@dataclass(frozen=True)
class SourceCard:
    kind: str  # "document" | "database"
    title: str  # e.g. "MOPAS_izahname.pdf, p.35" or "SQL query"
    company: str | None = None  # ticker, for documents
    page: int | None = None
    section: str | None = None
    reader: str | None = None  # "ocr" | "vision" (documents only)
    quotes: tuple[str, ...] = ()  # verbatim passages or evidence quotes
    detail: str | None = None  # the SQL text / company name for database cards


def split_source(source: str) -> tuple[str, int | None]:
    """'FILE.pdf, p.35' -> ('FILE.pdf', 35). Unparseable pages stay None."""
    name, sep, page = source.rpartition(", p.")
    if not sep:
        return source, None
    return name, int(page) if page.isdigit() else None


def _document_cards(content: Any) -> list[SourceCard]:
    if not isinstance(content, dict):
        return []
    cards = []
    for item in content.get("evidence", []):
        quotes = tuple(item.get("quotes", ()))
        cards.append(_doc_card(item, quotes))
    for item in content.get("results", []):
        text = item.get("text")
        cards.append(_doc_card(item, (text,) if text else ()))
    return cards


def _doc_card(item: dict[str, Any], quotes: tuple[str, ...]) -> SourceCard:
    source = str(item.get("source", ""))
    name, page = split_source(source)
    return SourceCard(
        kind="document",
        title=source,
        company=item.get("company") or name.split("_")[0] or None,
        page=page,
        section=item.get("section"),
        reader=item.get("reader"),
        quotes=quotes,
    )


def collect_sources(steps: list[Step]) -> list[SourceCard]:
    """All source cards of a run, in tool-call order, duplicates (same source+quotes) removed."""
    cards: list[SourceCard] = []
    seen: set[tuple[str, tuple[str, ...]]] = set()
    for step in steps:
        if step.is_error:
            continue
        if step.tool == DOC_TOOL:
            found = _document_cards(step.result)
        elif step.tool == "run_sql":
            found = [
                SourceCard(
                    kind="database", title="SQL query", detail=str(step.args.get("query", ""))
                )
            ]
        elif step.tool == "get_company_info":
            found = [
                SourceCard(
                    kind="database",
                    title="Company record",
                    detail=str(step.args.get("company", "")),
                )
            ]
        else:
            continue
        for card in found:
            key = (card.title + (card.detail or ""), card.quotes)
            if key not in seen:
                seen.add(key)
                cards.append(card)
    return cards
