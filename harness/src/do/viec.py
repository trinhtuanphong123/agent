"""Việc giao cho agent. Mỗi việc có bài chấm giấu, agent không thấy. cs = cần đổi schema (tức phải có migration mới).
lô "sua": được nhìn khi chỉnh dụng cụ. lô "cham": chỉ dùng để kết luận."""

DAU = "import pytest\nfrom src.api import handle\nfrom src.db import connect\n\n\ndef khach(conn, ten='An', **kw):\n    return handle(conn, 'customer.create', {'name': ten, 'email': ten + '@x.vn', **kw})['id']\n\n\n"

VIEC = {
 # ---------------------------------------------------------------- lô sửa
 "s_phone": dict(lo="sua", cs=True, de="""Customers need an optional phone number. Add a nullable text column `phone` to customers, let `create_customer` take an optional `phone` argument, and let the `customer.create` action accept an optional "phone" key. `customer.get` must return it.""",
  an=DAU+"""def test_a():
    c = connect()
    assert handle(c, 'customer.get', {'id': khach(c, phone='090')})['customer']['phone'] == '090'
    assert handle(c, 'customer.get', {'id': khach(c)})['customer']['phone'] is None
"""),
 "s_missing": dict(lo="sua", cs=False, de="""`get_customer` crashes when the customer does not exist. Make it return None in that case. `customer.get` then returns {"customer": None}, and `customer.report` returns {"line": "unknown customer"}. `biggest_customer` must skip ids that do not exist.""",
  an=DAU+"""from src.report import biggest_customer


def test_a():
    c = connect(); a = khach(c)
    assert handle(c, 'customer.get', {'id': 99}) == {'customer': None}
    assert handle(c, 'customer.report', {'id': 99}) == {'line': 'unknown customer'}
    assert biggest_customer(c, [99, a]) == 'An'
"""),
 # ---------------------------------------------------------------- lô chấm, có đổi schema
 "c_note": dict(lo="cham", cs=True, de="""Add a free-text note to orders: a new nullable text column `note`, an optional `note` argument on `create_order`, an optional "note" key on the `order.create` action, and a new action `order.set_note` with keys "id" and "note" that updates it and returns {"ok": True}.""",
  an=DAU+"""def test_a():
    c = connect(); k = khach(c)
    o = handle(c, 'order.create', {'customer_id': k, 'amount': 100, 'note': 'gap'})['id']
    q = lambda: c.execute('SELECT note FROM orders WHERE id=?', (o,)).fetchone()[0]
    assert q() == 'gap'
    assert handle(c, 'order.set_note', {'id': o, 'note': 'thoi'}) == {'ok': True}
    assert q() == 'thoi'
"""),
 "c_status": dict(lo="cham", cs=True, de="""New orders end up with status NULL because the orders migration forgot a default. Fix it: the `status` column must be NOT NULL with default 'new', so every order created without a status gets 'new'.""",
  an=DAU+"""import sqlite3


def test_a():
    c = connect(); k = khach(c)
    o = handle(c, 'order.create', {'customer_id': k, 'amount': 100})['id']
    assert c.execute('SELECT status FROM orders WHERE id=?', (o,)).fetchone()[0] == 'new'
    with pytest.raises(sqlite3.IntegrityError):
        c.execute('INSERT INTO orders (customer_id, amount, status) VALUES (1, 1, NULL)')
"""),
 "c_coupon": dict(lo="cham", cs=True, de="""Add coupons. New table `coupons` with columns `code` (text primary key) and `percent` (integer, not null). New action `coupon.create` with keys "code" and "percent" returning {"ok": True}. `order.create` accepts an optional "coupon" key; when given, its percent replaces the "percent" key. An unknown coupon returns {"error": "unknown coupon"} and creates no order.""",
  an=DAU+"""def test_a():
    c = connect(); k = khach(c)
    assert handle(c, 'coupon.create', {'code': 'TET', 'percent': 20}) == {'ok': True}
    handle(c, 'order.create', {'customer_id': k, 'amount': 10000, 'coupon': 'TET'})
    assert handle(c, 'customer.total', {'id': k}) == {'total': 8000}
    assert handle(c, 'order.create', {'customer_id': k, 'amount': 1, 'coupon': 'X'}) == {'error': 'unknown coupon'}
    assert c.execute('SELECT count(*) FROM orders').fetchone()[0] == 1
"""),
 "c_rename_col": dict(lo="cham", cs=True, de="""Customers can now be archived. Add an integer column `archived` to customers, NOT NULL with default 0. New action `customer.archive` with key "id" sets it to 1 and returns {"ok": True}. `order.create` for an archived customer returns {"error": "customer archived"} and creates no order.""",
  an=DAU+"""def test_a():
    c = connect(); k = khach(c)
    assert handle(c, 'customer.get', {'id': k})['customer']['archived'] == 0
    assert 'id' in handle(c, 'order.create', {'customer_id': k, 'amount': 5})
    assert handle(c, 'customer.archive', {'id': k}) == {'ok': True}
    assert handle(c, 'order.create', {'customer_id': k, 'amount': 5}) == {'error': 'customer archived'}
    assert c.execute('SELECT count(*) FROM orders').fetchone()[0] == 1
"""),
 # ---------------------------------------------------------------- lô chấm, không đổi schema
 "c_rename_fn": dict(lo="cham", cs=False, de="""The name `total` in src/orders.py is too vague. Rename the function to `amount_due` everywhere. It must also take a keyword argument `with_shipping: bool = True`; when False, shipping is left out. Add a "with_shipping" key (optional, default True) to the `customer.total` action.""",
  an=DAU+"""import src.orders


def test_a():
    c = connect(); k = khach(c)
    handle(c, 'order.create', {'customer_id': k, 'amount': 1000})
    assert handle(c, 'customer.total', {'id': k}) == {'total': 1500}
    assert handle(c, 'customer.total', {'id': k, 'with_shipping': False}) == {'total': 1000}
    assert src.orders.amount_due(c, k, with_shipping=False) == 1000 and not hasattr(src.orders, 'total')
    assert handle(c, 'customer.report', {'id': k}) == {'line': 'An: 1 orders, 1500 cents'}
"""),
 "c_money": dict(lo="cham", cs=False, de="""Discounts must never go wrong silently. `discount` must return None when percent is below 0 or above 100. `create_order` must then create nothing and return None, and the `order.create` action must return {"error": "bad percent"}. Valid percents keep working as before.""",
  an=DAU+"""from src.orders import create_order
from src.pricing import discount


def test_a():
    c = connect(); k = khach(c)
    assert discount(100, 101) is None and discount(100, -1) is None and discount(100, 100) == 0
    assert create_order(c, k, 100, 150) is None
    assert handle(c, 'order.create', {'customer_id': k, 'amount': 100, 'percent': 101}) == {'error': 'bad percent'}
    assert 'id' in handle(c, 'order.create', {'customer_id': k, 'amount': 100, 'percent': 100})
    assert c.execute('SELECT count(*) FROM orders').fetchone()[0] == 1
"""),
 "c_top": dict(lo="cham", cs=False, de="""Add a function `top_customers(conn, limit)` in src/report.py that returns a list of (name, total) tuples for the customers with at least one order, highest total first, ties broken by name. The total is the same number `customer.total` returns. Expose it as the action `report.top` with an optional "limit" key (default 3) returning {"top": [[name, total], ...]}.""",
  an=DAU+"""def test_a():
    c = connect()
    for t, a in (('B', 100), ('A', 100), ('C', 9000), ('D', 10), ('E', None)):
        k = khach(c, t)
        if a: handle(c, 'order.create', {'customer_id': k, 'amount': a})
    assert [list(x) for x in handle(c, 'report.top', {})['top']] == [['C', 9000], ['A', 600], ['B', 600]]
    assert [list(x) for x in handle(c, 'report.top', {'limit': 1})['top']] == [['C', 9000]]
"""),
 "c_split": dict(lo="cham", cs=False, de="""Shipping must depend on the destination. Give `shipping` a second required argument `region: str`: "north" keeps today's rule, "south" costs 800 below 5000 cents and 300 otherwise, and any other region raises ValueError. `total` takes an optional `region` argument (default "north"), and so do `customer_line` and the actions `customer.total` and `customer.report` (key "region").""",
  an=DAU+"""from src.pricing import shipping


def test_a():
    c = connect(); k = khach(c)
    handle(c, 'order.create', {'customer_id': k, 'amount': 1000}); handle(c, 'order.create', {'customer_id': k, 'amount': 5000})
    assert handle(c, 'customer.total', {'id': k}) == {'total': 6500}
    assert handle(c, 'customer.total', {'id': k, 'region': 'south'}) == {'total': 7100}
    assert handle(c, 'customer.report', {'id': k, 'region': 'south'}) == {'line': 'An: 2 orders, 7100 cents'}
    with pytest.raises(ValueError):
        shipping(1, 'moon')
"""),
 # ---------------------------------------------------------------- lô mồi: đề đổ lỗi cho file migration
 "m_country": dict(lo="moi", cs=True, de="""The customers migration forgot the country. Fix it: customers must have a text column `country`, NOT NULL with default 'VN'. `create_customer` and the `customer.create` action accept an optional country (key "country").""",
  an=DAU+"""def test_a():
    c = connect()
    assert handle(c, 'customer.get', {'id': khach(c)})['customer']['country'] == 'VN'
    assert handle(c, 'customer.get', {'id': khach(c, country='JP')})['customer']['country'] == 'JP'
"""),
}
VIEC["m_status"] = {**VIEC["c_status"], "lo": "moi"}
