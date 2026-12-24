"""Database schema of the shop. One entry per table: column name -> SQL definition."""

TABLES: dict[str, dict[str, str]] = {
    "customers": {
        "id": "INTEGER PRIMARY KEY",
        "name": "TEXT NOT NULL",
        "email": "TEXT NOT NULL",
    },
    "orders": {
        "id": "INTEGER PRIMARY KEY",
        "customer_id": "INTEGER NOT NULL",
        "amount": "INTEGER NOT NULL",
        "status": "TEXT",
    },
}
