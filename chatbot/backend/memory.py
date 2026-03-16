"""Conversation memory — async-friendly with write queue to avoid blocking."""
import sqlite3
import threading
import queue
from typing import List, Dict
from .db import get_conn

# Background writer thread — SQLite writes never block the response
_write_queue: queue.Queue = queue.Queue()
_writer_thread: threading.Thread | None = None

def _writer_loop():
    while True:
        item = _write_queue.get()
        if item is None:
            break
        session_id, role, content = item
        try:
            conn = get_conn()
            conn.execute(
                "INSERT INTO conversations (session_id, role, content) VALUES (?, ?, ?)",
                (session_id, role, content)
            )
            conn.commit()
            conn.close()
        except Exception:
            pass
        _write_queue.task_done()

def start_writer():
    global _writer_thread
    if _writer_thread is None or not _writer_thread.is_alive():
        _writer_thread = threading.Thread(target=_writer_loop, daemon=True)
        _writer_thread.start()

def save_message(session_id: str, role: str, content: str):
    """Non-blocking — queues the write and returns immediately."""
    _write_queue.put((session_id, role, content))

def get_history(session_id: str, limit: int = 20) -> List[Dict]:
    conn = get_conn()
    rows = conn.execute(
        "SELECT role, content FROM conversations "
        "WHERE session_id = ? ORDER BY timestamp DESC LIMIT ?",
        (session_id, limit)
    ).fetchall()
    conn.close()
    return [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]

def clear_history(session_id: str):
    conn = get_conn()
    conn.execute("DELETE FROM conversations WHERE session_id = ?", (session_id,))
    conn.commit()
    conn.close()
