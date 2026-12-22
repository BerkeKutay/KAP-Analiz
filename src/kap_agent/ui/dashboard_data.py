"""Read-only data for the dashboard page. No model calls: everything comes from SQLite."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from kap_agent.db.connection import connect_ro

IPO_SQL = """
SELECT c.ticker, c.name, c.sector, i.offer_price, i.total_shares_offered,
       i.free_float_ratio, i.offering_start, i.offering_end, i.offering_size_try
FROM companies c LEFT JOIN ipos i ON i.company_id = c.id
ORDER BY c.ticker
"""

FUND_SQL = """
SELECT c.ticker, f.category, f.category_en, f.pct_min, f.pct_max, f.verified,
       f.source_file, f.source_page
FROM ipo_fund_usage f JOIN ipos i ON i.id = f.ipo_id JOIN companies c ON c.id = i.company_id
ORDER BY c.ticker, f.pct_max DESC
"""


def _frame(db_path: Path, sql: str) -> pd.DataFrame:
    conn = connect_ro(db_path)
    try:
        return pd.read_sql_query(sql, conn)
    finally:
        conn.close()


def load_ipos(db_path: Path) -> pd.DataFrame:
    df = _frame(db_path, IPO_SQL)
    df["offering_size_m"] = df["offering_size_try"] / 1e6  # millions of TRY, for readable axes
    return df


def load_fund_usage(db_path: Path) -> pd.DataFrame:
    df = _frame(db_path, FUND_SQL)
    df["label"] = df["category_en"].fillna(df["category"])
    df["pct"] = df["pct_max"].fillna(df["pct_min"])
    df["range"] = df.apply(
        lambda r: (
            f"{r.pct_min:g}-{r.pct_max:g}%"
            if pd.notna(r.pct_min) and pd.notna(r.pct_max) and r.pct_min != r.pct_max
            else f"{r.pct:g}%"
        ),
        axis=1,
    )
    df["status"] = df["verified"].map({1: "verified", 0: "unverified"})
    return df
