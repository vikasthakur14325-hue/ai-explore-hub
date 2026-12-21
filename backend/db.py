"""SQLite persistence layer, schema initialization, and auth helpers."""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Generator

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "ai_explore.db"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        200_000,
    ).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    if not stored_hash or "$" not in stored_hash:
        return False
    salt, expected = stored_hash.split("$", 1)
    actual = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        200_000,
    ).hex()
    return hmac.compare_digest(actual, expected)


def get_connection() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), timeout=15.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def db_session() -> Generator[sqlite3.Connection, None, None]:
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with db_session() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role_title TEXT NOT NULL DEFAULT 'AI Explorer',
                organization TEXT NOT NULL DEFAULT '',
                is_admin INTEGER NOT NULL DEFAULT 0,
                is_demo INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                last_seen_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS auth_sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                user_agent TEXT NOT NULL DEFAULT '',
                ip_address TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                last_active_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS tools (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                tagline TEXT NOT NULL,
                category TEXT NOT NULL,
                pricing TEXT NOT NULL,
                website_url TEXT NOT NULL,
                monogram TEXT NOT NULL,
                accent_color TEXT NOT NULL,
                secondary_color TEXT NOT NULL,
                description TEXT NOT NULL,
                best_for_json TEXT NOT NULL,
                utilization_steps_json TEXT NOT NULL,
                prompt_formula TEXT NOT NULL,
                pro_tips_json TEXT NOT NULL,
                mistakes_to_avoid_json TEXT NOT NULL,
                sample_prompts_json TEXT NOT NULL,
                difficulty TEXT NOT NULL DEFAULT 'Beginner Friendly',
                featured INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tool_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                rating INTEGER NOT NULL CHECK(rating >= 1 AND rating <= 5),
                ease_rating INTEGER NOT NULL DEFAULT 4 CHECK(ease_rating >= 1 AND ease_rating <= 5),
                title TEXT NOT NULL,
                comment TEXT NOT NULL,
                tip_from_user TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(tool_id, user_id),
                FOREIGN KEY (tool_id) REFERENCES tools (id) ON DELETE CASCADE,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS bookmarks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                tool_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(user_id, tool_id),
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
                FOREIGN KEY (tool_id) REFERENCES tools (id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS tool_visits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                tool_id INTEGER NOT NULL,
                started_at TEXT NOT NULL,
                last_heartbeat_at TEXT NOT NULL,
                ended_at TEXT,
                duration_seconds INTEGER NOT NULL DEFAULT 0,
                is_active INTEGER NOT NULL DEFAULT 1,
                source TEXT NOT NULL DEFAULT 'explorer',
                device_info TEXT NOT NULL DEFAULT '',
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
                FOREIGN KEY (tool_id) REFERENCES tools (id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                severity TEXT NOT NULL DEFAULT 'info',
                user_id INTEGER,
                tool_id INTEGER,
                visit_id INTEGER,
                title TEXT NOT NULL,
                message TEXT NOT NULL,
                meta_json TEXT NOT NULL DEFAULT '{}',
                is_read INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE SET NULL,
                FOREIGN KEY (tool_id) REFERENCES tools (id) ON DELETE SET NULL,
                FOREIGN KEY (visit_id) REFERENCES tool_visits (id) ON DELETE SET NULL
            );

            CREATE INDEX IF NOT EXISTS idx_tool_visits_user ON tool_visits(user_id);
            CREATE INDEX IF NOT EXISTS idx_tool_visits_tool ON tool_visits(tool_id);
            CREATE INDEX IF NOT EXISTS idx_tool_visits_active ON tool_visits(is_active, last_heartbeat_at);
            CREATE INDEX IF NOT EXISTS idx_reviews_tool ON reviews(tool_id);
            CREATE INDEX IF NOT EXISTS idx_notifications_created ON notifications(created_at DESC);
            CREATE INDEX IF NOT EXISTS idx_notifications_read ON notifications(is_read);
            """
        )


def serialize_tool(
    row: sqlite3.Row,
    *,
    avg_rating: float = 0.0,
    review_count: int = 0,
    visit_count: int = 0,
    total_time_seconds: int = 0,
    user_time_seconds: int = 0,
    is_bookmarked: bool = False,
    include_guide: bool = False,
) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": row["id"],
        "slug": row["slug"],
        "name": row["name"],
        "tagline": row["tagline"],
        "category": row["category"],
        "pricing": row["pricing"],
        "website_url": row["website_url"],
        "monogram": row["monogram"],
        "accent_color": row["accent_color"],
        "secondary_color": row["secondary_color"],
        "description": row["description"],
        "best_for": json.loads(row["best_for_json"]),
        "difficulty": row["difficulty"],
        "featured": bool(row["featured"]),
        "avg_rating": round(avg_rating, 2),
        "review_count": review_count,
        "visit_count": visit_count,
        "total_time_seconds": total_time_seconds,
        "user_time_seconds": user_time_seconds,
        "is_bookmarked": is_bookmarked,
    }
    if include_guide:
        data.update(
            {
                "utilization_steps": json.loads(row["utilization_steps_json"]),
                "prompt_formula": row["prompt_formula"],
                "pro_tips": json.loads(row["pro_tips_json"]),
                "mistakes_to_avoid": json.loads(row["mistakes_to_avoid_json"]),
                "sample_prompts": json.loads(row["sample_prompts_json"]),
            }
        )
    return data


def create_notification(
    conn: sqlite3.Connection,
    *,
    event_type: str,
    title: str,
    message: str,
    severity: str = "info",
    user_id: int | None = None,
    tool_id: int | None = None,
    visit_id: int | None = None,
    meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    now = utc_now_iso()
    meta_dict = meta or {}
    cursor = conn.execute(
        """
        INSERT INTO notifications
            (event_type, severity, user_id, tool_id, visit_id, title, message, meta_json, is_read, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
        """,
        (
            event_type,
            severity,
            user_id,
            tool_id,
            visit_id,
            title,
            message,
            json.dumps(meta_dict, ensure_ascii=False),
            now,
        ),
    )
    return {
        "id": cursor.lastrowid,
        "event_type": event_type,
        "severity": severity,
        "user_id": user_id,
        "tool_id": tool_id,
        "visit_id": visit_id,
        "title": title,
        "message": message,
        "meta": meta_dict,
        "is_read": False,
        "created_at": now,
    }


def create_auth_session(
    conn: sqlite3.Connection,
    user_id: int,
    user_agent: str = "",
    ip_address: str = "",
) -> str:
    token = secrets.token_urlsafe(32)
    now = utc_now_iso()
    conn.execute(
        """
        INSERT INTO auth_sessions (token, user_id, user_agent, ip_address, created_at, last_active_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (token, user_id, user_agent[:280], ip_address[:80], now, now),
    )
    conn.execute("UPDATE users SET last_seen_at = ? WHERE id = ?", (now, user_id))
    return token


def get_user_by_token(conn: sqlite3.Connection, token: str | None) -> sqlite3.Row | None:
    if not token:
        return None
    row = conn.execute(
        """
        SELECT u.*, s.token AS session_token, s.user_agent AS session_user_agent, s.ip_address AS session_ip
        FROM auth_sessions s
        JOIN users u ON u.id = s.user_id
        WHERE s.token = ?
        """,
        (token,),
    ).fetchone()
    return row
