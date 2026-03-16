"""SQLite database setup for conversation memory and order storage."""
import sqlite3
import os
from dotenv import load_dotenv

load_dotenv()
DB_PATH = os.getenv("DB_PATH", "chatbot/data/chatbot.db")

def get_conn():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.executescript("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS orders (
            order_id TEXT PRIMARY KEY,
            customer_id TEXT,
            product TEXT,
            category TEXT,
            quantity INTEGER,
            sales REAL,
            status TEXT DEFAULT 'Processing',
            order_date TEXT,
            shipping_cost REAL,
            payment_method TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_session ON conversations(session_id);
        CREATE INDEX IF NOT EXISTS idx_customer ON orders(customer_id);
    """)
    conn.commit()
    conn.close()
