import sqlite3
from typing import Any


def create_customer(conn: sqlite3.Connection, name: str, email: str) -> int:
    cur = conn.execute("INSERT INTO customers (name, email) VALUES (?, ?)", (name, email))
    assert cur.lastrowid is not None
    return cur.lastrowid


def get_customer(conn: sqlite3.Connection, customer_id: int) -> dict[str, Any]:
    row = conn.execute("SELECT * FROM customers WHERE id = ?", (customer_id,)).fetchone()
    return dict(row)
