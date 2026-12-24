import sqlite3

import pytest

from kap_agent.db.connection import connect_ro, connect_rw
from kap_agent.db.safe_query import QueryError, run_select


@pytest.fixture
def db_path(tmp_path):
    path = tmp_path / "test.db"
    conn = connect_rw(path)
    conn.executemany(
        "INSERT INTO companies (ticker, name, sector) VALUES (?, ?, ?)",
        [("AAA", "Alpha", "Food"), ("BBB", "Beta", "Energy"), ("CCC", "Gamma", None)],
    )
    conn.commit()
    conn.close()
    return path


@pytest.fixture
def ro(db_path):
    conn = connect_ro(db_path)
    yield conn
    conn.close()


def count_companies(db_path) -> int:
    conn = sqlite3.connect(db_path)
    try:
        return conn.execute("SELECT count(*) FROM companies").fetchone()[0]
    finally:
        conn.close()


def test_select_returns_columns_and_rows(ro):
    result = run_select(ro, "SELECT ticker, sector FROM companies ORDER BY ticker")
    assert result.columns == ["ticker", "sector"]
    assert result.rows == [["AAA", "Food"], ["BBB", "Energy"], ["CCC", None]]
    assert result.truncated is False


def test_with_clause_and_trailing_semicolon_are_allowed(ro):
    result = run_select(ro, "WITH t AS (SELECT ticker FROM companies) SELECT count(*) FROM t;")
    assert result.rows == [[3]]


WRITE_QUERIES = [
    "INSERT INTO companies (ticker, name) VALUES ('X', 'X')",
    "UPDATE companies SET name = 'hacked'",
    "DELETE FROM companies",
    "DROP TABLE companies",
    "CREATE TABLE evil (x INTEGER)",
    "ALTER TABLE companies ADD COLUMN y TEXT",
    "REPLACE INTO companies (ticker, name) VALUES ('AAA', 'x')",
    "ATTACH DATABASE ':memory:' AS other",
    "PRAGMA writable_schema = ON",
    "VACUUM",
    "/* harmless */ DROP TABLE companies",
    "-- comment\nDELETE FROM companies",
    "  \n\t delete from companies",
]


@pytest.mark.parametrize("sql", WRITE_QUERIES)
def test_write_and_admin_queries_are_rejected(ro, db_path, sql):
    with pytest.raises(QueryError):
        run_select(ro, sql)
    assert count_companies(db_path) == 3


def test_multiple_statements_are_rejected(ro, db_path):
    with pytest.raises(QueryError, match="one SQL statement"):
        run_select(ro, "SELECT 1; DELETE FROM companies")
    assert count_companies(db_path) == 3


def test_cte_that_hides_a_delete_is_rejected(ro, db_path):
    with pytest.raises(QueryError):
        run_select(ro, "WITH x AS (SELECT 1) DELETE FROM companies")
    assert count_companies(db_path) == 3


def test_authorizer_alone_blocks_writes_on_a_writable_connection(db_path):
    # Layer 2 must hold even if the read-only connection layer were ever bypassed.
    conn = connect_rw(db_path)
    with pytest.raises(QueryError):
        run_select(conn, "WITH x AS (SELECT 1) DELETE FROM companies")
    conn.close()
    assert count_companies(db_path) == 3


def test_readonly_connection_refuses_direct_writes(ro):
    with pytest.raises(sqlite3.OperationalError):
        ro.execute("DELETE FROM companies")


def test_row_limit_truncates_and_flags_it(ro):
    result = run_select(ro, "SELECT ticker FROM companies ORDER BY ticker", max_rows=2)
    assert result.rows == [["AAA"], ["BBB"]]
    assert result.truncated is True


def test_runaway_query_is_stopped(ro):
    endless = (
        "WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM r) SELECT count(*) FROM r"
    )
    with pytest.raises(QueryError, match="longer than"):
        run_select(ro, endless, timeout_s=0.2)


def test_sql_errors_are_returned_as_readable_messages(ro):
    with pytest.raises(QueryError, match="no such column"):
        run_select(ro, "SELECT nope FROM companies")


def test_connection_is_reusable_after_a_rejected_query(ro):
    with pytest.raises(QueryError):
        run_select(ro, "PRAGMA table_info(companies)")
    assert run_select(ro, "SELECT count(*) FROM companies").rows == [[3]]


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT length(hex(zeroblob(300000000)))",
        "SELECT hex(randomblob(50000000))",
        "SELECT replace(hex(zeroblob(1000000)), '0', 'abcdefgh')",
    ],
)
def test_huge_values_are_refused_instead_of_allocated(ro, sql):
    from kap_agent.db.safe_query import QueryError, run_select

    with pytest.raises(QueryError, match="too large"):
        run_select(ro, sql)


def test_oversized_statement_is_refused(ro):
    from kap_agent.db.safe_query import QueryError, run_select

    with pytest.raises(QueryError):
        run_select(ro, "SELECT 1 WHERE 1 IN (" + ",".join(["1"] * 8000) + ")")
