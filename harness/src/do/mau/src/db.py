"""SQLite connection. The schema comes only from the files in migrations/."""

import sqlite3
from pathlib import Path

MIGRATIONS = Path(__file__).resolve().parent.parent / "migrations"


def connect(path: str = ":memory:") -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    for file in sorted(MIGRATIONS.glob("*.sql")):
        conn.executescript(file.read_text())
    return conn
