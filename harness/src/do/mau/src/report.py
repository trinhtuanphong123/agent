import sqlite3

from src.customers import get_customer
from src.orders import list_orders, total


def customer_line(conn: sqlite3.Connection, customer_id: int) -> str:
    customer = get_customer(conn, customer_id)
    count = len(list_orders(conn, customer_id))
    return f"{customer['name']}: {count} orders, {total(conn, customer_id)} cents"


def biggest_customer(conn: sqlite3.Connection, ids: list[int]) -> str:
    best = max(ids, key=lambda i: total(conn, i))
    return str(get_customer(conn, best)["name"])
