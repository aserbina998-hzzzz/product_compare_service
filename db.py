import os
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

MOSCOW_TZ = ZoneInfo("Europe/Moscow")

def get_db_path():
    return os.environ.get("DATABASE_PATH", "data.db")

def get_connection(db_path=None):
    path = db_path or get_db_path()
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def now_moscow_iso():
    return datetime.now(MOSCOW_TZ).isoformat(timespec="seconds")

def init_db(db_path=None):
    conn = get_connection(db_path)
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS comparisons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                product_type TEXT NOT NULL,
                budget_kopecks INTEGER,
                is_demo INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                comparison_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                price_kopecks INTEGER NOT NULL CHECK (price_kopecks >= 0),
                url TEXT DEFAULT '',
                FOREIGN KEY (comparison_id) REFERENCES comparisons(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS criteria (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                comparison_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                unit TEXT NOT NULL,
                direction TEXT NOT NULL CHECK (direction IN ('min', 'max')),
                weight TEXT NOT NULL DEFAULT '1',
                is_price INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (comparison_id) REFERENCES comparisons(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS product_values (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                criterion_id INTEGER NOT NULL,
                value TEXT NOT NULL,
                UNIQUE (product_id, criterion_id),
                FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
                FOREIGN KEY (criterion_id) REFERENCES criteria(id) ON DELETE CASCADE
            );
        """)
        conn.commit()
    finally:
        conn.close()
