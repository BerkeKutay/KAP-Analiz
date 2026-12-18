"""run_sql: let the model query the IPO database (read-only, see db/safe_query.py)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from kap_agent.db.connection import connect_ro
from kap_agent.db.safe_query import QueryError, run_select
from kap_agent.llm.base import ToolSpec
from kap_agent.tools.base import Tool, ToolError

_GUIDE = """Run ONE read-only SQLite SELECT query against the database of Turkish IPOs \
(halka arz) and return rows. Use it for facts: prices, offering sizes, free float, dates, \
use of proceeds, sectors, and for comparing companies.

Conventions:
- A NULL value means the figure is not known or could not be read: say so, never guess it.
- offer_price is TRY per share; total_shares_offered is nominal TRY; offering_size_try is \
offer_price x shares in TRY; free_float_ratio is a percent (25.0 means 25%).
- ipos.terms_source is the file the price/size/float/date figures come from (cite it).
- ipo_fund_usage: each row is one use of the proceeds. pct_min/pct_max is a range in percent \
(equal when a single value is stated). verified = 1 means the figure was confirmed (two \
independent readings of the scanned page agreed, or a person checked it against the \
PDF); verified = 0 \
means a single machine reading, mention that caveat. \
source_file and source_page tell where the figure is printed: cite them.
- category is the Turkish text from the prospectus; category_en is a short English label.
- A company with no ipo_fund_usage rows has no usable use-of-proceeds data.
- Results are limited to 50 rows. Use LIKE or lower() for text matching; tickers are upper case.
- Only SELECT/WITH is allowed; write statements are rejected.

Database schema:
"""


def describe_database(db_path: Path) -> str:
    """Schema text plus row counts, read from the database itself so it never goes stale."""
    conn = connect_ro(db_path)
    try:
        tables = conn.execute(
            "SELECT name, sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' "
            "ORDER BY name"
        ).fetchall()
        parts = []
        for name, sql in tables:
            count = conn.execute(f'SELECT count(*) FROM "{name}"').fetchone()[0]
            parts.append(f"{sql}\n-- {name}: {count} rows")
        return "\n\n".join(parts)
    finally:
        conn.close()


def make_run_sql_tool(db_path: Path) -> Tool:
    spec = ToolSpec(
        name="run_sql",
        description=_GUIDE + describe_database(db_path),
        parameters={
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "A single SELECT (or WITH ... SELECT) statement.",
                }
            },
            "required": ["query"],
        },
    )

    def run(query: str) -> dict[str, Any]:
        # A fresh read-only connection per call: nothing is shared between calls or threads.
        conn = connect_ro(db_path)
        try:
            return run_select(conn, query).to_dict()
        except QueryError as exc:
            raise ToolError(str(exc)) from None
        finally:
            conn.close()

    return Tool(spec, run)
