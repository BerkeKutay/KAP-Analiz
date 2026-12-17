"""SQLite connections: writable for ingestion, locked-down read-only for the agent."""

from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def connect_rw(path: Path) -> sqlite3.Connection:
    """Open (and create if needed) the database for ingestion, with the schema applied."""
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    return conn


def connect_ro(path: Path) -> sqlite3.Connection:
    """Open the database read-only. SQLite itself rejects any write on this connection."""
    uri = f"{path.resolve().as_uri()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.execute("PRAGMA query_only = ON")  # second lock, in case the URI mode is ever dropped
    return conn
