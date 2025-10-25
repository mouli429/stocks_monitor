from __future__ import annotations

import sqlite3
import os
import time
from typing import Dict, List, Optional, Tuple

SCHEMA = """
CREATE TABLE IF NOT EXISTS tracked (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  symbol TEXT NOT NULL UNIQUE,
  name TEXT
);

CREATE TABLE IF NOT EXISTS price_cache (
  symbol TEXT PRIMARY KEY,
  price REAL,
  change_pct REAL,
  currency TEXT,
  updated_at INTEGER
);
"""


def _connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str) -> None:
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    with _connect(db_path) as conn:
        conn.executescript(SCHEMA)
        conn.commit()


def add_stock(db_path: str, symbol: str, name: Optional[str] = None) -> bool:
    symbol = symbol.upper().strip()
    with _connect(db_path) as conn:
        try:
            conn.execute("INSERT INTO tracked(symbol, name) VALUES(?, ?)", (symbol, name))
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False


def list_stocks(db_path: str) -> List[Dict]:
    with _connect(db_path) as conn:
        rows = conn.execute("SELECT id, symbol, name FROM tracked ORDER BY symbol").fetchall()
        return [dict(r) for r in rows]


def remove_stock(db_path: str, symbol: str) -> bool:
    with _connect(db_path) as conn:
        cur = conn.execute("DELETE FROM tracked WHERE symbol = ?", (symbol.upper().strip(),))
        conn.commit()
        return cur.rowcount > 0

# Simple price cache helpers

def get_cached_price(db_path: str, symbol: str, ttl_seconds: int = 60) -> Optional[Dict]:
    now = int(time.time())
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT symbol, price, change_pct, currency, updated_at FROM price_cache WHERE symbol = ?",
            (symbol.upper().strip(),),
        ).fetchone()
        if not row:
            return None
        data = dict(row)
        if now - int(data["updated_at"]) <= ttl_seconds:
            return data
        return None


def set_cached_price(db_path: str, symbol: str, price: float, change_pct: float, currency: str) -> None:
    now = int(time.time())
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT INTO price_cache(symbol, price, change_pct, currency, updated_at) VALUES(?,?,?,?,?) "
            "ON CONFLICT(symbol) DO UPDATE SET price=excluded.price, change_pct=excluded.change_pct, currency=excluded.currency, updated_at=excluded.updated_at",
            (symbol.upper().strip(), price, change_pct, currency, now),
        )
        conn.commit()
