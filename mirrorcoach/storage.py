"""Local summaries only. Raw frames and landmarks are never persisted."""
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


def save_summary(path, session_id, result):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE IF NOT EXISTS sets (id TEXT PRIMARY KEY, saved_at TEXT, summary TEXT)")
        db.execute("INSERT OR IGNORE INTO sets VALUES (?, ?, ?)",
                   (session_id, datetime.now(timezone.utc).isoformat(), json.dumps(result)))
