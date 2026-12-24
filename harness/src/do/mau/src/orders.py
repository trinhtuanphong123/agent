import sqlite3
from typing import Any

from src.pricing import discount, shipping


def create_order(conn: sqlite3.Connection, customer_id: int, amount: int, percent: int = 0) -> int:
    cur = conn.execute(
        "INSERT INTO orders (customer_id, amount) VALUES (?, ?)",
        (customer_id, discount(amount, percent)),
    )
    assert cur.lastrowid is not None
    return cur.lastrowid


def list_orders(conn: sqlite3.Connection, customer_id: int) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM orders WHERE customer_id = ? ORDER BY id", (customer_id,))
    return [dict(r) for r in rows]


def total(conn: sqlite3.Connection, customer_id: int) -> int:
    return sum(o["amount"] + shipping(o["amount"]) for o in list_orders(conn, customer_id))
