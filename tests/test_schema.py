import sqlite3

import pytest

from kap_agent.db.connection import connect_rw


@pytest.fixture
def conn(tmp_path):
    c = connect_rw(tmp_path / "t.db")
    c.execute("INSERT INTO companies (ticker, name) VALUES ('AKFIS', 'Akfen Istanbul')")
    c.execute("INSERT INTO ipos (company_id) VALUES (1)")
    yield c
    c.close()


def insert(conn, **kw):
    cols = {"ipo_id": 1, "category": "debt repayment", **kw}
    names = ", ".join(cols)
    marks = ", ".join("?" for _ in cols)
    conn.execute(f"INSERT INTO ipo_fund_usage ({names}) VALUES ({marks})", list(cols.values()))


def test_range_and_provenance_are_stored(conn):
    insert(conn, pct_min=35, pct_max=45, source_page=44, read_method="ocr+vision", verified=1)
    row = conn.execute(
        "SELECT pct_min, pct_max, source_page, read_method, verified FROM ipo_fund_usage"
    ).fetchone()
    assert tuple(row) == (35, 45, 44, "ocr+vision", 1)


def test_unparsed_values_stay_null_and_unverified(conn):
    insert(conn)
    row = conn.execute("SELECT pct_min, pct_max, verified FROM ipo_fund_usage").fetchone()
    assert tuple(row) == (None, None, 0)


@pytest.mark.parametrize(
    "bad",
    [
        {"pct_min": 45, "pct_max": 35},  # inverted range
        {"pct_min": -1, "pct_max": 5},
        {"pct_min": 10, "pct_max": 120},  # more than 100%
        {"pct_min": 10, "pct_max": 10, "verified": 2},
    ],
)
def test_invalid_rows_are_rejected(conn, bad):
    with pytest.raises(sqlite3.IntegrityError):
        insert(conn, **bad)
