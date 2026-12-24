import sqlite3
from typing import Any

from src.customers import create_customer, get_customer
from src.orders import create_order, total
from src.report import customer_line


def handle(conn: sqlite3.Connection, action: str, data: dict[str, Any]) -> dict[str, Any]:
    if action == "customer.create":
        return {"id": create_customer(conn, data["name"], data["email"])}
    if action == "customer.get":
        return {"customer": get_customer(conn, data["id"])}
    if action == "order.create":
        return {"id": create_order(conn, data["customer_id"], data["amount"], data.get("percent", 0))}
    if action == "customer.total":
        return {"total": total(conn, data["id"])}
    if action == "customer.report":
        return {"line": customer_line(conn, data["id"])}
    return {"error": f"unknown action {action}"}
