from src.api import handle
from src.db import connect
from src.pricing import discount
from src.report import biggest_customer


def test_order_flow() -> None:
    conn = connect()
    cid = handle(conn, "customer.create", {"name": "An", "email": "an@example.com"})["id"]
    handle(conn, "order.create", {"customer_id": cid, "amount": 6000, "percent": 10})
    handle(conn, "order.create", {"customer_id": cid, "amount": 1000})
    assert handle(conn, "customer.total", {"id": cid}) == {"total": 6900}
    assert handle(conn, "customer.report", {"id": cid}) == {"line": "An: 2 orders, 6900 cents"}


def test_discount() -> None:
    assert discount(1000, 25) == 750


def test_biggest_customer() -> None:
    conn = connect()
    ids = [handle(conn, "customer.create", {"name": n, "email": n})["id"] for n in ("An", "Binh")]
    handle(conn, "order.create", {"customer_id": ids[1], "amount": 100})
    assert biggest_customer(conn, ids) == "Binh"
