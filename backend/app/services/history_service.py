from __future__ import annotations

import json
import os
import sqlite3
from contextlib import closing
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from typing import Any

from app.core.config import get_settings


def _resolve_db_path() -> Path:
    configured = get_settings().history_db_path.strip()
    if configured:
        return Path(configured).expanduser()

    # Vercel functions have a read-only source filesystem; only /tmp is writable.
    if os.getenv("VERCEL"):
        return Path(tempfile.gettempdir()) / "unified-ai-humanizer" / "history.db"

    return Path(__file__).resolve().parents[1] / "data" / "history.db"


DB_PATH = _resolve_db_path()


def _conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with closing(_conn()) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS history (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                operation_type TEXT NOT NULL,
                filename TEXT,
                mode TEXT,
                style TEXT,
                word_count INTEGER DEFAULT 0,
                status TEXT DEFAULT 'completed',
                summary TEXT,
                metadata_json TEXT
            )
            """
        )
        conn.commit()


def add_history(
    *,
    operation_type: str,
    filename: str | None = None,
    mode: str | None = None,
    style: str | None = None,
    word_count: int = 0,
    status: str = "completed",
    summary: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    init_db()
    item = {
        "id": str(uuid4()),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "operation_type": operation_type,
        "filename": filename,
        "mode": mode,
        "style": style,
        "word_count": word_count,
        "status": status,
        "summary": summary,
        "metadata": metadata or {},
    }
    with closing(_conn()) as conn:
        conn.execute(
            """
            INSERT INTO history (id, created_at, operation_type, filename, mode, style, word_count, status, summary, metadata_json)
            VALUES (:id, :created_at, :operation_type, :filename, :mode, :style, :word_count, :status, :summary, :metadata_json)
            """,
            {**item, "metadata_json": json.dumps(item["metadata"], ensure_ascii=False)},
        )
        conn.commit()
    return item


def list_history(limit: int = 100) -> list[dict[str, Any]]:
    init_db()
    with closing(_conn()) as conn:
        rows = conn.execute(
            "SELECT * FROM history ORDER BY created_at DESC LIMIT ?",
            (max(1, min(limit, 500)),),
        ).fetchall()
    items = []
    for r in rows:
        d = dict(r)
        d["metadata"] = json.loads(d.pop("metadata_json") or "{}")
        items.append(d)
    return items


def get_history(item_id: str) -> dict[str, Any] | None:
    init_db()
    with closing(_conn()) as conn:
        row = conn.execute("SELECT * FROM history WHERE id = ?", (item_id,)).fetchone()
    if not row:
        return None
    d = dict(row)
    d["metadata"] = json.loads(d.pop("metadata_json") or "{}")
    return d


def delete_history(item_id: str) -> bool:
    init_db()
    with closing(_conn()) as conn:
        cur = conn.execute("DELETE FROM history WHERE id = ?", (item_id,))
        conn.commit()
        return cur.rowcount > 0


def clear_history() -> int:
    init_db()
    with closing(_conn()) as conn:
        cur = conn.execute("DELETE FROM history")
        conn.commit()
        return cur.rowcount
