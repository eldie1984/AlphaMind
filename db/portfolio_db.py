import sqlite3
import os
from utils.schemas import Holding

DB_PATH = os.getenv("DB_PATH", "criptobros.db")


def get_holdings(symbols: list[str] | None = None) -> list[Holding]:
    """Load holdings from SQLite. Optionally filter by symbol list."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    if symbols:
        placeholders = ",".join("?" * len(symbols))
        rows = cur.execute(
            f"SELECT symbol, coingecko_id, quantity, avg_buy_price FROM holdings WHERE symbol IN ({placeholders})",
            symbols,
        ).fetchall()
    else:
        rows = cur.execute(
            "SELECT symbol, coingecko_id, quantity, avg_buy_price FROM holdings"
        ).fetchall()

    conn.close()
    return [dict(row) for row in rows]


def init_db():
    """Create and seed the database if it doesn't exist."""
    conn = sqlite3.connect(DB_PATH)
    schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
    with open(schema_path) as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()
