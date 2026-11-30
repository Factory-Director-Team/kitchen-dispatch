import sqlite3
from contextlib import closing


class DeliveryLedger:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS delivered_orders (
                    order_id TEXT PRIMARY KEY,
                    delivered_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)

    def has_order(self, order_id: str) -> bool:
        with closing(sqlite3.connect(self.path)) as db:
            record = db.execute(
                "SELECT 1 FROM delivered_orders WHERE order_id = ?", (order_id,)
            ).fetchone()
        return record is not None

    def record_order(self, order_id: str) -> None:
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(
                "INSERT OR IGNORE INTO delivered_orders (order_id) VALUES (?)", (order_id,)
            )
