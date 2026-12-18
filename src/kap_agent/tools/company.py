"""get_company_info: one call returns everything we know about a company."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from kap_agent.db.connection import connect_ro
from kap_agent.ingestion.pages import fold
from kap_agent.llm.base import ToolSpec
from kap_agent.tools.base import Tool, ToolError

_IPO_FIELDS = (
    "offer_price",
    "total_shares_offered",
    "offering_size_try",
    "free_float_ratio",
    "offering_start",
    "offering_end",
    "intermediary",
)


def resolve_company(conn: sqlite3.Connection, query: str) -> sqlite3.Row:
    """Find one company by ticker or (part of) its name, ignoring case and Turkish letters."""
    wanted = fold(query).strip()
    if not wanted:
        raise ToolError("Give a company name or ticker.")
    companies = conn.execute("SELECT id, ticker, name, sector FROM companies").fetchall()

    exact = [c for c in companies if fold(c["ticker"]) == wanted]
    if exact:
        return exact[0]
    matches = [c for c in companies if wanted in fold(c["name"])]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        options = "; ".join(f"{c['ticker']} ({c['name']})" for c in matches)
        raise ToolError(f"'{query}' matches several companies: {options}. Use the ticker.")
    known = ", ".join(f"{c['ticker']} ({c['name']})" for c in companies)
    raise ToolError(f"No company matches '{query}'. Known companies: {known}")


def _company_info(conn: sqlite3.Connection, query: str) -> dict[str, Any]:
    company = resolve_company(conn, query)
    ipo = conn.execute("SELECT * FROM ipos WHERE company_id=?", (company["id"],)).fetchone()
    info: dict[str, Any] = {
        "ticker": company["ticker"],
        "name": company["name"],
        "sector": company["sector"],
        "ipo": None,
        "fund_usage": [],
        "documents": [],
    }
    if ipo is not None:
        info["ipo"] = {f: ipo[f] for f in _IPO_FIELDS}
        info["ipo_source"] = ipo["terms_source"]  # where the IPO terms were read from
        info["ipo_missing_fields"] = [f for f in _IPO_FIELDS if ipo[f] is None]
        info["fund_usage"] = [
            dict(r)
            for r in conn.execute(
                "SELECT category, category_en, pct_min, pct_max, verified, source_file, "
                "source_page FROM ipo_fund_usage WHERE ipo_id=? ORDER BY id",
                (ipo["id"],),
            )
        ]
    info["documents"] = [
        dict(r)
        for r in conn.execute(
            "SELECT source_type, file_path, page_count FROM documents WHERE company_id=? "
            "ORDER BY id",
            (company["id"],),
        )
    ]
    if not info["fund_usage"]:
        info["fund_usage_note"] = "No usable use-of-proceeds data for this company."
    return info


def make_company_info_tool(db_path: Path) -> Tool:
    spec = ToolSpec(
        name="get_company_info",
        description=(
            "Get everything known about one company in one call: sector, IPO terms (price in "
            "TRY per share, offering size in TRY, free float percent, dates), use of proceeds "
            "(percent ranges; verified=1 means confirmed by two independent readings or by a "
            "human check, 0 means a single machine reading) and the source documents. "
            "A null field means the figure is not known: say so, do not guess. Prefer this over "
            "run_sql when the question is about one company. Accepts the ticker (e.g. MOPAS) or a "
            "name (e.g. 'Mopaş')."
        ),
        parameters={
            "type": "object",
            "properties": {"company": {"type": "string", "description": "Ticker or company name"}},
            "required": ["company"],
        },
    )

    def run(company: str) -> dict[str, Any]:
        conn = connect_ro(db_path)
        conn.row_factory = sqlite3.Row
        try:
            return _company_info(conn, company)
        finally:
            conn.close()

    return Tool(spec, run)
