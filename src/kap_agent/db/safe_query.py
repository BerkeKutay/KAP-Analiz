"""Run model-written SQL safely.

Defence in depth, strongest layer first:
  1. The connection should be read-only (see connect_ro): SQLite refuses writes itself.
  2. An authorizer allows only reading operations, so ATTACH, PRAGMA, DDL, etc. are denied.
  3. Exactly one statement, and it must start with SELECT or WITH (clear error messages).
  4. A row cap keeps results small; a time cap stops runaway queries.
"""

from __future__ import annotations

import re
import sqlite3
import time
from dataclasses import dataclass
from typing import Any

DEFAULT_MAX_ROWS = 50
DEFAULT_TIMEOUT_S = 5.0
# One value (string/blob) may not exceed this many bytes. Without it a single call such as
# zeroblob(300000000) or printf('%.*c', 200000000, 'a') allocates hundreds of MB in one step,
# which the time limit cannot interrupt.
MAX_VALUE_BYTES = 1_000_000
MAX_SQL_BYTES = 10_000

# Operations a pure read query needs. Everything else is denied.
_ALLOWED_ACTIONS = {
    sqlite3.SQLITE_SELECT,
    sqlite3.SQLITE_READ,
    sqlite3.SQLITE_FUNCTION,
    sqlite3.SQLITE_RECURSIVE,
}
# Skips leading whitespace and comments so "/* hi */ DROP ..." cannot hide its first word.
_LEADING_NOISE = re.compile(r"\A(?:\s+|--[^\n]*(?:\n|\Z)|/\*.*?\*/)*", re.DOTALL)
_FIRST_WORD = re.compile(r"[A-Za-z]+")


class QueryError(Exception):
    """A rejected or failed query. The message is safe and useful to show the model."""


@dataclass(frozen=True)
class QueryResult:
    columns: list[str]
    rows: list[list[Any]]
    truncated: bool  # True when more rows existed than max_rows

    def to_dict(self) -> dict[str, Any]:
        return {"columns": self.columns, "rows": self.rows, "truncated": self.truncated}


def _authorizer(action: int, *_args: Any) -> int:
    return sqlite3.SQLITE_OK if action in _ALLOWED_ACTIONS else sqlite3.SQLITE_DENY


def _check_starts_with_select(sql: str) -> None:
    body = sql[_LEADING_NOISE.match(sql).end() :]
    word = _FIRST_WORD.match(body)
    if not word or word.group().upper() not in {"SELECT", "WITH"}:
        raise QueryError("Only SELECT queries are allowed.")


def _json_safe(value: Any) -> Any:
    return f"<{len(value)} bytes>" if isinstance(value, bytes) else value


def run_select(
    conn: sqlite3.Connection,
    sql: str,
    max_rows: int = DEFAULT_MAX_ROWS,
    timeout_s: float = DEFAULT_TIMEOUT_S,
) -> QueryResult:
    _check_starts_with_select(sql)
    conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, MAX_VALUE_BYTES)
    conn.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, MAX_SQL_BYTES)

    deadline = time.monotonic() + timeout_s
    conn.set_authorizer(_authorizer)
    # Called every 1000 VM steps; returning non-zero aborts the running query.
    conn.set_progress_handler(lambda: int(time.monotonic() > deadline), 1000)
    try:
        cursor = conn.execute(sql)
        fetched = cursor.fetchmany(max_rows + 1)
        columns = [d[0] for d in cursor.description or []]
    except sqlite3.ProgrammingError as exc:
        raise QueryError("Only one SQL statement per query is allowed.") from exc
    except sqlite3.DatabaseError as exc:
        if "not authorized" in str(exc):
            raise QueryError("This operation is not permitted: the database is read-only.") from exc
        if "interrupted" in str(exc):
            raise QueryError(f"Query took longer than {timeout_s:g}s and was stopped.") from exc
        if "too big" in str(exc):
            raise QueryError("A value in this query is too large.") from exc
        raise QueryError(f"SQL error: {exc}") from exc  # e.g. no such column: lets the model retry
    finally:
        conn.set_authorizer(None)
        conn.set_progress_handler(None, 0)

    return QueryResult(
        columns=columns,
        rows=[[_json_safe(v) for v in row] for row in fetched[:max_rows]],
        truncated=len(fetched) > max_rows,
    )
