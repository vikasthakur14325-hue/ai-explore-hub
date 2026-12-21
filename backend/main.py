"""FastAPI backend for AI Explore Hub — AI Tools Explorer, Reviews & Live Admin Caller."""

from __future__ import annotations

import csv
import io
import json
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, status
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.db import (
    create_auth_session,
    create_notification,
    db_session,
    get_user_by_token,
    hash_password,
    init_db,
    serialize_tool,
    utc_now_iso,
    verify_password,
)
from backend.events import broker
from backend.seed_data import seed_database

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"

ACTIVE_SESSION_TIMEOUT_SECONDS = 45
MAX_HEARTBEAT_DELTA_SECONDS = 15


def format_duration(seconds: int) -> str:
    seconds = max(0, int(seconds))
    hrs, rem = divmod(seconds, 3600)
    mins, secs = divmod(rem, 60)
    if hrs > 0:
        return f"{hrs}h {mins}m {secs}s"
    if mins > 0:
        return f"{mins}m {secs:02d}s"
    return f"{secs}s"


def summarize_user_agent(ua: str) -> str:
    ua_l = (ua or "").lower()
    device = "Mobile" if any(k in ua_l for k in ("iphone", "android", "mobile")) else "Desktop"
    browser = "Browser"
    if "edg/" in ua_l:
        browser = "Edge"
    elif "chrome/" in ua_l and "edg/" not in ua_l:
        browser = "Chrome"
    elif "firefox/" in ua_l:
        browser = "Firefox"
    elif "safari/" in ua_l and "chrome/" not in ua_l:
        browser = "Safari"
    return f"{device} · {browser}"


def extract_bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None
    parts = authorization.split(" ", 1)
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1].strip() or None
    return authorization.strip() or None


def expire_stale_visits(conn: Any) -> None:
    cutoff = (datetime.now(timezone.utc) - timedelta(seconds=ACTIVE_SESSION_TIMEOUT_SECONDS)).isoformat()
    conn.execute(
        """
        UPDATE tool_visits
        SET is_active = 0,
            ended_at = COALESCE(ended_at, last_heartbeat_at)
        WHERE is_active = 1 AND last_heartbeat_at < ?
        """,
        (cutoff,),
    )


def serialize_user(row: Any) -> dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "role_title": row["role_title"],
        "organization": row["organization"],
        "is_admin": bool(row["is_admin"]),
        "created_at": row["created_at"],
        "last_seen_at": row["last_seen_at"],
    }


def get_optional_user(authorization: str | None = Header(default=None)) -> dict[str, Any] | None:
    token = extract_bearer_token(authorization)
    if not token:
        return None
    with db_session() as conn:
        row = get_user_by_token(conn, token)
        if not row:
            return None
        return serialize_user(row) | {"token": token, "session_user_agent": row["session_user_agent"]}


def require_user(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    user = get_optional_user(authorization)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Please sign in to continue.")
    return user


def require_admin(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    user = get_optional_user(authorization)
    if not user or not user["is_admin"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin authentication required.")
    return user


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    seed_database()
    yield


app = FastAPI(title="AI Explore Hub", version="1.0.0", lifespan=lifespan)


# ---------------------------------------------------------------------------
# Pydantic Models
# ---------------------------------------------------------------------------


class RegisterPayload(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    email: str = Field(..., min_length=5, max_length=160)
    password: str = Field(..., min_length=4, max_length=120)
    role_title: str = Field(default="AI Explorer", max_length=80)
    organization: str = Field(default="", max_length=100)


class LoginPayload(BaseModel):
    email: str = Field(..., min_length=5, max_length=160)
    password: str = Field(..., min_length=1, max_length=120)


class ReviewPayload(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    ease_rating: int = Field(default=4, ge=1, le=5)
    title: str = Field(..., min_length=3, max_length=120)
    comment: str = Field(..., min_length=5, max_length=1500)
    tip_from_user: str = Field(default="", max_length=400)


class TrackStartPayload(BaseModel):
    tool_slug: str
    source: str = Field(default="explorer", max_length=40)


class TrackHeartbeatPayload(BaseModel):
    visit_id: int
    delta_seconds: int = Field(default=5, ge=0, le=60)
    is_visible: bool = True


class CopyPromptPayload(BaseModel):
    prompt_label: str = Field(default="Sample Prompt", max_length=120)


# ---------------------------------------------------------------------------
# HTML Page Routes
# ---------------------------------------------------------------------------


@app.get("/", response_class=HTMLResponse)
async def serve_explorer_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/admin", response_class=HTMLResponse)
async def serve_admin_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "admin.html")


@app.get("/api/health")
async def health_check() -> dict[str, Any]:
    with db_session() as conn:
        tool_count = conn.execute("SELECT COUNT(*) AS c FROM tools").fetchone()["c"]
    return {"status": "ok", "tools_count": tool_count, "time": utc_now_iso()}


# ---------------------------------------------------------------------------
# User Auth Endpoints
# ---------------------------------------------------------------------------


@app.post("/api/auth/register")
async def register_user(payload: RegisterPayload, request: Request) -> dict[str, Any]:
    email = payload.email.strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")

    now = utc_now_iso()
    ua = request.headers.get("user-agent", "")
    ip = request.client.host if request.client else ""
    device_label = summarize_user_agent(ua)

    with db_session() as conn:
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail="An account with this email already exists. Please sign in.")

        cursor = conn.execute(
            """
            INSERT INTO users
                (name, email, password_hash, role_title, organization, is_admin, is_demo, created_at, last_seen_at)
            VALUES (?, ?, ?, ?, ?, 0, 0, ?, ?)
            """,
            (
                payload.name.strip(),
                email,
                hash_password(payload.password),
                payload.role_title.strip() or "AI Explorer",
                payload.organization.strip(),
                now,
                now,
            ),
        )
        user_id = cursor.lastrowid
        token = create_auth_session(conn, user_id, user_agent=ua, ip_address=ip)
        user_row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()

        notif = create_notification(
            conn,
            event_type="user_joined",
            severity="caller",
            user_id=user_id,
            title=f"New explorer joined: {user_row['name']}",
            message=f"{user_row['name']} ({user_row['role_title']}) signed up from {device_label}.",
            meta={
                "user_name": user_row["name"],
                "user_email": user_row["email"],
                "role_title": user_row["role_title"],
                "organization": user_row["organization"],
                "device": device_label,
            },
        )

    await broker.publish("notification", notif)
    return {"token": token, "user": serialize_user(user_row)}


@app.post("/api/auth/login")
async def login_user(payload: LoginPayload, request: Request) -> dict[str, Any]:
    email = payload.email.strip().lower()
    ua = request.headers.get("user-agent", "")
    ip = request.client.host if request.client else ""
    device_label = summarize_user_agent(ua)

    with db_session() as conn:
        user_row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if not user_row or not verify_password(payload.password, user_row["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid email or password.")

        token = create_auth_session(conn, user_row["id"], user_agent=ua, ip_address=ip)
        notif = None
        if not user_row["is_admin"]:
            notif = create_notification(
                conn,
                event_type="user_joined",
                severity="info",
                user_id=user_row["id"],
                title=f"Explorer online: {user_row['name']}",
                message=f"{user_row['name']} ({user_row['email']}) signed in from {device_label}.",
                meta={
                    "user_name": user_row["name"],
                    "user_email": user_row["email"],
                    "role_title": user_row["role_title"],
                    "organization": user_row["organization"],
                    "device": device_label,
                },
            )

    if notif:
        await broker.publish("notification", notif)
    return {"token": token, "user": serialize_user(user_row)}


@app.post("/api/auth/logout")
async def logout_user(authorization: str | None = Header(default=None)) -> dict[str, str]:
    token = extract_bearer_token(authorization)
    if token:
        with db_session() as conn:
            conn.execute("DELETE FROM auth_sessions WHERE token = ?", (token,))
    return {"status": "signed_out"}


@app.get("/api/auth/me")
async def get_me(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    return {"user": {k: v for k, v in user.items() if k not in ("token", "session_user_agent")}}


# ---------------------------------------------------------------------------
# Catalog, Playbooks, Bookmarks & Reviews
# ---------------------------------------------------------------------------


@app.get("/api/tools")
async def list_tools(
    category: str = Query(default="All"),
    pricing: str = Query(default="All"),
    search: str = Query(default=""),
    sort: str = Query(default="featured"),
    user: dict[str, Any] | None = Depends(get_optional_user),
) -> dict[str, Any]:
    user_id = user["id"] if user else None
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT
                t.*,
                COALESCE(r.avg_rating, 0.0) AS avg_rating,
                COALESCE(r.review_count, 0) AS review_count,
                COALESCE(v.visit_count, 0) AS visit_count,
                COALESCE(v.total_time_seconds, 0) AS total_time_seconds
            FROM tools t
            LEFT JOIN (
                SELECT tool_id, AVG(rating) AS avg_rating, COUNT(*) AS review_count
                FROM reviews
                GROUP BY tool_id
            ) r ON r.tool_id = t.id
            LEFT JOIN (
                SELECT tool_id, COUNT(*) AS visit_count, SUM(duration_seconds) AS total_time_seconds
                FROM tool_visits
                GROUP BY tool_id
            ) v ON v.tool_id = t.id
            ORDER BY t.featured DESC, t.name ASC
            """
        ).fetchall()

        user_times: dict[int, int] = {}
        bookmarked_ids: set[int] = set()
        if user_id:
            for tr in conn.execute(
                "SELECT tool_id, SUM(duration_seconds) AS total FROM tool_visits WHERE user_id = ? GROUP BY tool_id",
                (user_id,),
            ).fetchall():
                user_times[tr["tool_id"]] = tr["total"] or 0
            for br in conn.execute("SELECT tool_id FROM bookmarks WHERE user_id = ?", (user_id,)).fetchall():
                bookmarked_ids.add(br["tool_id"])

        categories_rows = conn.execute("SELECT DISTINCT category FROM tools ORDER BY category ASC").fetchall()
        categories = ["All"] + [r["category"] for r in categories_rows]

    q = search.strip().lower()
    tools: list[dict[str, Any]] = []
    for row in rows:
        if category != "All" and row["category"] != category:
            continue
        if pricing != "All" and row["pricing"] != pricing:
            continue
        if q:
            haystack = " ".join(
                [row["name"], row["tagline"], row["category"], row["description"], row["best_for_json"]]
            ).lower()
            if q not in haystack:
                continue
        tools.append(
            serialize_tool(
                row,
                avg_rating=row["avg_rating"],
                review_count=row["review_count"],
                visit_count=row["visit_count"],
                total_time_seconds=row["total_time_seconds"],
                user_time_seconds=user_times.get(row["id"], 0),
                is_bookmarked=row["id"] in bookmarked_ids,
                include_guide=False,
            )
        )

    if sort == "rating":
        tools.sort(key=lambda t: (t["avg_rating"], t["review_count"]), reverse=True)
    elif sort == "popular":
        tools.sort(key=lambda t: (t["total_time_seconds"], t["visit_count"]), reverse=True)
    elif sort == "name":
        tools.sort(key=lambda t: t["name"].lower())
    elif sort == "reviews":
        tools.sort(key=lambda t: (t["review_count"], t["avg_rating"]), reverse=True)
    else:
        tools.sort(key=lambda t: (t["featured"], t["avg_rating"], t["review_count"]), reverse=True)

    return {"tools": tools, "categories": categories, "total_count": len(tools)}


@app.get("/api/tools/{slug}")
async def get_tool_detail(
    slug: str,
    user: dict[str, Any] | None = Depends(get_optional_user),
) -> dict[str, Any]:
    user_id = user["id"] if user else None
    with db_session() as conn:
        row = conn.execute(
            """
            SELECT
                t.*,
                COALESCE(r.avg_rating, 0.0) AS avg_rating,
                COALESCE(r.review_count, 0) AS review_count,
                COALESCE(v.visit_count, 0) AS visit_count,
                COALESCE(v.total_time_seconds, 0) AS total_time_seconds
            FROM tools t
            LEFT JOIN (
                SELECT tool_id, AVG(rating) AS avg_rating, COUNT(*) AS review_count
                FROM reviews
                GROUP BY tool_id
            ) r ON r.tool_id = t.id
            LEFT JOIN (
                SELECT tool_id, COUNT(*) AS visit_count, SUM(duration_seconds) AS total_time_seconds
                FROM tool_visits
                GROUP BY tool_id
            ) v ON v.tool_id = t.id
            WHERE t.slug = ?
            """,
            (slug,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="AI tool not found.")

        user_time = 0
        is_bookmarked = False
        if user_id:
            tr = conn.execute(
                "SELECT COALESCE(SUM(duration_seconds), 0) AS total FROM tool_visits WHERE user_id = ? AND tool_id = ?",
                (user_id, row["id"]),
            ).fetchone()
            user_time = tr["total"] if tr else 0
            bm = conn.execute(
                "SELECT id FROM bookmarks WHERE user_id = ? AND tool_id = ?",
                (user_id, row["id"]),
            ).fetchone()
            is_bookmarked = bm is not None

        reviews_rows = conn.execute(
            """
            SELECT r.*, u.name AS user_name, u.role_title AS user_role, u.organization AS user_org
            FROM reviews r
            JOIN users u ON u.id = r.user_id
            WHERE r.tool_id = ?
            ORDER BY r.updated_at DESC
            """,
            (row["id"],),
        ).fetchall()

        reviews = [
            {
                "id": rr["id"],
                "user_id": rr["user_id"],
                "user_name": rr["user_name"],
                "user_role": rr["user_role"],
                "user_org": rr["user_org"],
                "rating": rr["rating"],
                "ease_rating": rr["ease_rating"],
                "title": rr["title"],
                "comment": rr["comment"],
                "tip_from_user": rr["tip_from_user"],
                "created_at": rr["created_at"],
                "updated_at": rr["updated_at"],
                "is_mine": user_id == rr["user_id"] if user_id else False,
            }
            for rr in reviews_rows
        ]

    tool_data = serialize_tool(
        row,
        avg_rating=row["avg_rating"],
        review_count=row["review_count"],
        visit_count=row["visit_count"],
        total_time_seconds=row["total_time_seconds"],
        user_time_seconds=user_time,
        is_bookmarked=is_bookmarked,
        include_guide=True,
    )
    tool_data["reviews"] = reviews
    return {"tool": tool_data}


@app.post("/api/tools/{slug}/reviews")
async def submit_review(
    slug: str,
    payload: ReviewPayload,
    user: dict[str, Any] = Depends(require_user),
) -> dict[str, Any]:
    now = utc_now_iso()
    with db_session() as conn:
        tool = conn.execute("SELECT id, name, slug FROM tools WHERE slug = ?", (slug,)).fetchone()
        if not tool:
            raise HTTPException(status_code=404, detail="AI tool not found.")

        existing = conn.execute(
            "SELECT id FROM reviews WHERE tool_id = ? AND user_id = ?",
            (tool["id"], user["id"]),
        ).fetchone()

        if existing:
            conn.execute(
                """
                UPDATE reviews
                SET rating = ?, ease_rating = ?, title = ?, comment = ?, tip_from_user = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    payload.rating,
                    payload.ease_rating,
                    payload.title.strip(),
                    payload.comment.strip(),
                    payload.tip_from_user.strip(),
                    now,
                    existing["id"],
                ),
            )
            review_id = existing["id"]
            action_word = "updated a review"
        else:
            cursor = conn.execute(
                """
                INSERT INTO reviews
                    (tool_id, user_id, rating, ease_rating, title, comment, tip_from_user, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    tool["id"],
                    user["id"],
                    payload.rating,
                    payload.ease_rating,
                    payload.title.strip(),
                    payload.comment.strip(),
                    payload.tip_from_user.strip(),
                    now,
                    now,
                ),
            )
            review_id = cursor.lastrowid
            action_word = "posted a review"

        # Calculate user's time on this tool for rich admin context
        time_row = conn.execute(
            "SELECT COALESCE(SUM(duration_seconds), 0) AS total FROM tool_visits WHERE user_id = ? AND tool_id = ?",
            (user["id"], tool["id"]),
        ).fetchone()
        total_time_on_tool = time_row["total"] if time_row else 0

        notif = create_notification(
            conn,
            event_type="review_submitted",
            severity="success",
            user_id=user["id"],
            tool_id=tool["id"],
            title=f"New {payload.rating}-star review on {tool['name']}",
            message=f"{user['name']} {action_word} on {tool['name']}: \"{payload.title.strip()}\" (spent {format_duration(total_time_on_tool)}).",
            meta={
                "user_name": user["name"],
                "user_email": user["email"],
                "role_title": user["role_title"],
                "tool_name": tool["name"],
                "tool_slug": tool["slug"],
                "rating": payload.rating,
                "review_title": payload.title.strip(),
                "duration_seconds": total_time_on_tool,
            },
        )

    await broker.publish("notification", notif)
    return {"status": "saved", "review_id": review_id}


@app.post("/api/tools/{slug}/bookmark")
async def toggle_bookmark(slug: str, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    with db_session() as conn:
        tool = conn.execute("SELECT id, name FROM tools WHERE slug = ?", (slug,)).fetchone()
        if not tool:
            raise HTTPException(status_code=404, detail="AI tool not found.")

        existing = conn.execute(
            "SELECT id FROM bookmarks WHERE user_id = ? AND tool_id = ?",
            (user["id"], tool["id"]),
        ).fetchone()

        if existing:
            conn.execute("DELETE FROM bookmarks WHERE id = ?", (existing["id"],))
            return {"bookmarked": False}

        conn.execute(
            "INSERT INTO bookmarks (user_id, tool_id, created_at) VALUES (?, ?, ?)",
            (user["id"], tool["id"], utc_now_iso()),
        )
        notif = create_notification(
            conn,
            event_type="tool_bookmarked",
            severity="info",
            user_id=user["id"],
            tool_id=tool["id"],
            title=f"Bookmarked: {tool['name']}",
            message=f"{user['name']} saved {tool['name']} to their personal toolkit.",
            meta={
                "user_name": user["name"],
                "user_email": user["email"],
                "tool_name": tool["name"],
            },
        )

    await broker.publish("notification", notif)
    return {"bookmarked": True}


@app.post("/api/tools/{slug}/copy-prompt")
async def log_prompt_copy(
    slug: str,
    payload: CopyPromptPayload,
    user: dict[str, Any] = Depends(require_user),
) -> dict[str, Any]:
    with db_session() as conn:
        tool = conn.execute("SELECT id, name FROM tools WHERE slug = ?", (slug,)).fetchone()
        if not tool:
            raise HTTPException(status_code=404, detail="AI tool not found.")
        notif = create_notification(
            conn,
            event_type="prompt_copied",
            severity="info",
            user_id=user["id"],
            tool_id=tool["id"],
            title=f"Prompt copied from {tool['name']}",
            message=f"{user['name']} copied the \"{payload.prompt_label}\" template from {tool['name']}.",
            meta={
                "user_name": user["name"],
                "user_email": user["email"],
                "tool_name": tool["name"],
                "prompt_label": payload.prompt_label,
            },
        )

    await broker.publish("notification", notif)
    return {"status": "logged"}


@app.get("/api/my/activity")
async def get_my_activity(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    with db_session() as conn:
        explored = conn.execute(
            """
            SELECT
                t.slug, t.name, t.category, t.monogram, t.accent_color, t.secondary_color,
                COUNT(v.id) AS visits,
                COALESCE(SUM(v.duration_seconds), 0) AS total_seconds,
                MAX(v.last_heartbeat_at) AS last_explored_at
            FROM tool_visits v
            JOIN tools t ON t.id = v.tool_id
            WHERE v.user_id = ?
            GROUP BY t.id
            ORDER BY total_seconds DESC
            """,
            (user["id"],),
        ).fetchall()

        reviews = conn.execute(
            """
            SELECT r.id, r.rating, r.title, r.comment, r.updated_at, t.name AS tool_name, t.slug AS tool_slug
            FROM reviews r
            JOIN tools t ON t.id = r.tool_id
            WHERE r.user_id = ?
            ORDER BY r.updated_at DESC
            """,
            (user["id"],),
        ).fetchall()

        bookmarks = conn.execute(
            """
            SELECT t.slug, t.name, t.category, t.monogram, t.accent_color, t.secondary_color, b.created_at
            FROM bookmarks b
            JOIN tools t ON t.id = b.tool_id
            WHERE b.user_id = ?
            ORDER BY b.created_at DESC
            """,
            (user["id"],),
        ).fetchall()

    total_seconds = sum(r["total_seconds"] for r in explored)
    return {
        "summary": {
            "tools_explored": len(explored),
            "total_time_seconds": total_seconds,
            "reviews_written": len(reviews),
            "bookmarks_count": len(bookmarks),
        },
        "explored_tools": [dict(r) for r in explored],
        "reviews": [dict(r) for r in reviews],
        "bookmarks": [dict(r) for r in bookmarks],
    }


# ---------------------------------------------------------------------------
# Time Tracking & Live Caller Event Endpoints
# ---------------------------------------------------------------------------


@app.post("/api/tracking/start")
async def start_tool_visit(
    payload: TrackStartPayload,
    request: Request,
    user: dict[str, Any] = Depends(require_user),
) -> dict[str, Any]:
    now = utc_now_iso()
    device_label = summarize_user_agent(request.headers.get("user-agent", ""))
    with db_session() as conn:
        expire_stale_visits(conn)
        tool = conn.execute("SELECT id, name, slug, category FROM tools WHERE slug = ?", (payload.tool_slug,)).fetchone()
        if not tool:
            raise HTTPException(status_code=404, detail="AI tool not found.")

        # Close any previously active visit for this user cleanly
        conn.execute(
            """
            UPDATE tool_visits
            SET is_active = 0, ended_at = ?
            WHERE user_id = ? AND is_active = 1
            """,
            (now, user["id"]),
        )

        cursor = conn.execute(
            """
            INSERT INTO tool_visits
                (user_id, tool_id, started_at, last_heartbeat_at, duration_seconds, is_active, source, device_info)
            VALUES (?, ?, ?, ?, 0, 1, ?, ?)
            """,
            (user["id"], tool["id"], now, now, payload.source, device_label),
        )
        visit_id = cursor.lastrowid
        conn.execute("UPDATE users SET last_seen_at = ? WHERE id = ?", (now, user["id"]))

        # Total historical time for this user on this tool
        total_row = conn.execute(
            "SELECT COALESCE(SUM(duration_seconds), 0) AS total FROM tool_visits WHERE user_id = ? AND tool_id = ?",
            (user["id"], tool["id"]),
        ).fetchone()
        cumulative_time = total_row["total"] if total_row else 0

        notif = create_notification(
            conn,
            event_type="tool_opened",
            severity="caller",
            user_id=user["id"],
            tool_id=tool["id"],
            visit_id=visit_id,
            title=f"{user['name']} is exploring {tool['name']}",
            message=f"{user['name']} ({user['email']}) opened {tool['name']} · {tool['category']} on {device_label}.",
            meta={
                "user_name": user["name"],
                "user_email": user["email"],
                "role_title": user["role_title"],
                "organization": user["organization"],
                "tool_name": tool["name"],
                "tool_slug": tool["slug"],
                "category": tool["category"],
                "device": device_label,
                "visit_id": visit_id,
                "duration_seconds": 0,
                "cumulative_tool_seconds": cumulative_time,
            },
        )

    await broker.publish("notification", notif)
    await broker.publish(
        "live_update",
        {
            "action": "started",
            "visit_id": visit_id,
            "user_id": user["id"],
            "user_name": user["name"],
            "user_email": user["email"],
            "role_title": user["role_title"],
            "tool_name": tool["name"],
            "tool_slug": tool["slug"],
            "duration_seconds": 0,
            "device": device_label,
        },
    )
    return {"visit_id": visit_id, "cumulative_tool_seconds": cumulative_time}


@app.post("/api/tracking/heartbeat")
async def heartbeat_tool_visit(
    payload: TrackHeartbeatPayload,
    user: dict[str, Any] = Depends(require_user),
) -> dict[str, Any]:
    now = utc_now_iso()
    safe_delta = min(max(0, payload.delta_seconds), MAX_HEARTBEAT_DELTA_SECONDS) if payload.is_visible else 0

    with db_session() as conn:
        visit = conn.execute(
            """
            SELECT v.*, t.name AS tool_name, t.slug AS tool_slug
            FROM tool_visits v
            JOIN tools t ON t.id = v.tool_id
            WHERE v.id = ? AND v.user_id = ?
            """,
            (payload.visit_id, user["id"]),
        ).fetchone()
        if not visit:
            raise HTTPException(status_code=404, detail="Visit session not found.")

        new_duration = visit["duration_seconds"] + safe_delta
        conn.execute(
            """
            UPDATE tool_visits
            SET duration_seconds = ?, last_heartbeat_at = ?, is_active = 1
            WHERE id = ?
            """,
            (new_duration, now, visit["id"]),
        )
        conn.execute("UPDATE users SET last_seen_at = ? WHERE id = ?", (now, user["id"]))

    await broker.publish(
        "live_update",
        {
            "action": "heartbeat",
            "visit_id": visit["id"],
            "user_id": user["id"],
            "user_name": user["name"],
            "user_email": user["email"],
            "role_title": user["role_title"],
            "tool_name": visit["tool_name"],
            "tool_slug": visit["tool_slug"],
            "duration_seconds": new_duration,
            "is_visible": payload.is_visible,
        },
    )
    return {"visit_id": visit["id"], "duration_seconds": new_duration}


@app.post("/api/tracking/end")
async def end_tool_visit(request: Request, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    """Close a tool exploration session. Accepts JSON or sendBeacon text payloads."""
    raw_body = await request.body()
    try:
        body = json.loads(raw_body.decode("utf-8")) if raw_body else {}
    except (UnicodeDecodeError, json.JSONDecodeError):
        body = {}

    visit_id = body.get("visit_id")
    delta_seconds = min(max(0, int(body.get("delta_seconds", 0) or 0)), MAX_HEARTBEAT_DELTA_SECONDS)
    token = extract_bearer_token(authorization) or body.get("token")

    if not visit_id or not token:
        return {"status": "ignored"}

    now = utc_now_iso()
    notif = None
    live_payload = None

    with db_session() as conn:
        user_row = get_user_by_token(conn, token)
        if not user_row:
            return {"status": "ignored"}

        visit = conn.execute(
            """
            SELECT v.*, t.name AS tool_name, t.slug AS tool_slug
            FROM tool_visits v
            JOIN tools t ON t.id = v.tool_id
            WHERE v.id = ? AND v.user_id = ?
            """,
            (int(visit_id), user_row["id"]),
        ).fetchone()
        if not visit:
            return {"status": "ignored"}

        final_duration = visit["duration_seconds"] + (delta_seconds if visit["is_active"] else 0)
        already_closed = visit["is_active"] == 0

        conn.execute(
            """
            UPDATE tool_visits
            SET duration_seconds = ?, last_heartbeat_at = ?, ended_at = ?, is_active = 0
            WHERE id = ?
            """,
            (final_duration, now, now, visit["id"]),
        )
        conn.execute("UPDATE users SET last_seen_at = ? WHERE id = ?", (now, user_row["id"]))

        if not already_closed and final_duration >= 2:
            notif = create_notification(
                conn,
                event_type="tool_closed",
                severity="info",
                user_id=user_row["id"],
                tool_id=visit["tool_id"],
                visit_id=visit["id"],
                title=f"Session ended: {visit['tool_name']}",
                message=f"{user_row['name']} spent {format_duration(final_duration)} exploring {visit['tool_name']}.",
                meta={
                    "user_name": user_row["name"],
                    "user_email": user_row["email"],
                    "role_title": user_row["role_title"],
                    "tool_name": visit["tool_name"],
                    "tool_slug": visit["tool_slug"],
                    "duration_seconds": final_duration,
                },
            )
        live_payload = {
            "action": "ended",
            "visit_id": visit["id"],
            "user_id": user_row["id"],
            "duration_seconds": final_duration,
        }

    if notif:
        await broker.publish("notification", notif)
    if live_payload:
        await broker.publish("live_update", live_payload)
    return {"status": "ended", "duration_seconds": final_duration}


# ---------------------------------------------------------------------------
# Admin Auth, Analytics, Caller Stream & Moderation Endpoints
# ---------------------------------------------------------------------------


class AdminSetupPayload(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    email: str = Field(..., min_length=5, max_length=160)
    password: str = Field(..., min_length=6, max_length=120)


@app.get("/api/admin/status")
async def admin_status() -> dict[str, bool]:
    with db_session() as conn:
        count = conn.execute("SELECT COUNT(*) AS c FROM users WHERE is_admin = 1").fetchone()["c"]
    return {"admin_exists": count > 0}


@app.post("/api/admin/setup")
async def admin_setup(payload: AdminSetupPayload, request: Request) -> dict[str, Any]:
    """Allow creating the first admin account with the owner's own email (locked once an admin exists)."""
    email = payload.email.strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")

    now = utc_now_iso()
    ua = request.headers.get("user-agent", "")
    ip = request.client.host if request.client else ""
    with db_session() as conn:
        existing_admin = conn.execute("SELECT COUNT(*) AS c FROM users WHERE is_admin = 1").fetchone()["c"]
        if existing_admin > 0:
            raise HTTPException(status_code=403, detail="Admin account is already configured. Please sign in.")

        existing_user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if existing_user:
            # Upgrade existing owner account to admin with the chosen password & name
            conn.execute(
                """
                UPDATE users
                SET name = ?, password_hash = ?, role_title = 'Administrator', is_admin = 1, last_seen_at = ?
                WHERE id = ?
                """,
                (payload.name.strip(), hash_password(payload.password), now, existing_user["id"]),
            )
            admin_id = existing_user["id"]
        else:
            cursor = conn.execute(
                """
                INSERT INTO users
                    (name, email, password_hash, role_title, organization, is_admin, is_demo, created_at, last_seen_at)
                VALUES (?, ?, ?, 'Administrator', 'AI Explore Hub', 1, 0, ?, ?)
                """,
                (payload.name.strip(), email, hash_password(payload.password), now, now),
            )
            admin_id = cursor.lastrowid

        token = create_auth_session(conn, admin_id, user_agent=ua, ip_address=ip)
        admin_row = conn.execute("SELECT * FROM users WHERE id = ?", (admin_id,)).fetchone()

    return {"token": token, "admin": serialize_user(admin_row)}


@app.post("/api/admin/login")
async def admin_login(payload: LoginPayload, request: Request) -> dict[str, Any]:
    email = payload.email.strip().lower()
    ua = request.headers.get("user-agent", "")
    ip = request.client.host if request.client else ""
    with db_session() as conn:
        user_row = conn.execute("SELECT * FROM users WHERE email = ? AND is_admin = 1", (email,)).fetchone()
        if not user_row or not verify_password(payload.password, user_row["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid admin credentials.")
        token = create_auth_session(conn, user_row["id"], user_agent=ua, ip_address=ip)
    return {"token": token, "admin": serialize_user(user_row)}


@app.post("/api/admin/logout")
async def admin_logout(authorization: str | None = Header(default=None)) -> dict[str, str]:
    token = extract_bearer_token(authorization)
    if token:
        with db_session() as conn:
            conn.execute("DELETE FROM auth_sessions WHERE token = ?", (token,))
    return {"status": "signed_out"}


@app.get("/api/admin/me")
async def admin_me(admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    return {"admin": {k: v for k, v in admin.items() if k not in ("token", "session_user_agent")}}


@app.get("/api/admin/stream")
async def admin_event_stream(token: str = Query(...)) -> StreamingResponse:
    """Real-time Server-Sent Events stream for Admin Caller notifications."""
    with db_session() as conn:
        user_row = get_user_by_token(conn, token)
        if not user_row or not user_row["is_admin"]:
            raise HTTPException(status_code=403, detail="Admin token required for stream.")

    queue = await broker.subscribe()
    return StreamingResponse(
        broker.stream(queue),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/api/admin/overview")
async def admin_overview(_: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    with db_session() as conn:
        expire_stale_visits(conn)
        kpis = conn.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM users WHERE is_admin = 0) AS total_users,
                (SELECT COUNT(*) FROM users WHERE is_admin = 0 AND is_demo = 0) AS live_registered_users,
                (SELECT COUNT(*) FROM tools) AS total_tools,
                (SELECT COUNT(*) FROM tool_visits) AS total_visits,
                (SELECT COALESCE(SUM(duration_seconds), 0) FROM tool_visits) AS total_time_seconds,
                (SELECT COUNT(*) FROM tool_visits WHERE is_active = 1) AS active_now,
                (SELECT COUNT(*) FROM reviews) AS total_reviews,
                (SELECT COALESCE(AVG(rating), 0) FROM reviews) AS avg_rating,
                (SELECT COUNT(*) FROM notifications WHERE is_read = 0) AS unread_notifications
            """
        ).fetchone()

        top_tools = conn.execute(
            """
            SELECT
                t.id, t.slug, t.name, t.category, t.monogram, t.accent_color, t.secondary_color,
                COUNT(DISTINCT v.user_id) AS unique_users,
                COUNT(v.id) AS visits,
                COALESCE(SUM(v.duration_seconds), 0) AS total_seconds,
                (SELECT COUNT(*) FROM reviews r WHERE r.tool_id = t.id) AS review_count,
                (SELECT COALESCE(AVG(r.rating), 0) FROM reviews r WHERE r.tool_id = t.id) AS avg_rating
            FROM tools t
            LEFT JOIN tool_visits v ON v.tool_id = t.id
            GROUP BY t.id
            ORDER BY total_seconds DESC, visits DESC
            LIMIT 8
            """
        ).fetchall()

        category_stats = conn.execute(
            """
            SELECT
                t.category,
                COUNT(DISTINCT t.id) AS tool_count,
                COALESCE(SUM(v.duration_seconds), 0) AS total_seconds,
                COUNT(v.id) AS visits
            FROM tools t
            LEFT JOIN tool_visits v ON v.tool_id = t.id
            GROUP BY t.category
            ORDER BY total_seconds DESC
            """
        ).fetchall()

    return {
        "kpis": {
            "total_users": kpis["total_users"],
            "live_registered_users": kpis["live_registered_users"],
            "total_tools": kpis["total_tools"],
            "total_visits": kpis["total_visits"],
            "total_time_seconds": kpis["total_time_seconds"],
            "active_now": kpis["active_now"],
            "total_reviews": kpis["total_reviews"],
            "avg_rating": round(kpis["avg_rating"] or 0, 2),
            "unread_notifications": kpis["unread_notifications"],
        },
        "top_tools": [dict(r) for r in top_tools],
        "category_stats": [dict(r) for r in category_stats],
    }


@app.get("/api/admin/live-sessions")
async def admin_live_sessions(_: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    with db_session() as conn:
        expire_stale_visits(conn)
        rows = conn.execute(
            """
            SELECT
                v.id AS visit_id,
                v.user_id,
                v.started_at,
                v.last_heartbeat_at,
                v.duration_seconds,
                v.device_info,
                u.name AS user_name,
                u.email AS user_email,
                u.role_title,
                u.organization,
                t.name AS tool_name,
                t.slug AS tool_slug,
                t.category,
                t.monogram,
                t.accent_color,
                t.secondary_color
            FROM tool_visits v
            JOIN users u ON u.id = v.user_id
            JOIN tools t ON t.id = v.tool_id
            WHERE v.is_active = 1
            ORDER BY v.last_heartbeat_at DESC
            """
        ).fetchall()
    return {"sessions": [dict(r) for r in rows]}


@app.get("/api/admin/users")
async def admin_users(
    search: str = Query(default=""),
    _: dict[str, Any] = Depends(require_admin),
) -> dict[str, Any]:
    q = f"%{search.strip().lower()}%"
    with db_session() as conn:
        expire_stale_visits(conn)
        rows = conn.execute(
            """
            SELECT
                u.id, u.name, u.email, u.role_title, u.organization, u.is_demo, u.created_at, u.last_seen_at,
                COUNT(DISTINCT v.tool_id) AS tools_explored,
                COUNT(v.id) AS total_visits,
                COALESCE(SUM(v.duration_seconds), 0) AS total_time_seconds,
                (SELECT COUNT(*) FROM reviews r WHERE r.user_id = u.id) AS reviews_count,
                (SELECT COUNT(*) FROM bookmarks b WHERE b.user_id = u.id) AS bookmarks_count,
                (SELECT COUNT(*) FROM tool_visits av WHERE av.user_id = u.id AND av.is_active = 1) AS active_visits,
                (
                    SELECT t2.name FROM tool_visits v2
                    JOIN tools t2 ON t2.id = v2.tool_id
                    WHERE v2.user_id = u.id
                    ORDER BY v2.last_heartbeat_at DESC
                    LIMIT 1
                ) AS last_tool_name
            FROM users u
            LEFT JOIN tool_visits v ON v.user_id = u.id
            WHERE u.is_admin = 0
              AND (LOWER(u.name) LIKE ? OR LOWER(u.email) LIKE ? OR LOWER(u.role_title) LIKE ? OR LOWER(u.organization) LIKE ?)
            GROUP BY u.id
            ORDER BY active_visits DESC, u.last_seen_at DESC
            """,
            (q, q, q, q),
        ).fetchall()
    return {"users": [dict(r) for r in rows]}


@app.get("/api/admin/users/{user_id}")
async def admin_user_detail(user_id: int, _: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    with db_session() as conn:
        expire_stale_visits(conn)
        user_row = conn.execute(
            """
            SELECT id, name, email, role_title, organization, is_demo, created_at, last_seen_at
            FROM users WHERE id = ? AND is_admin = 0
            """,
            (user_id,),
        ).fetchone()
        if not user_row:
            raise HTTPException(status_code=404, detail="User not found.")

        per_tool = conn.execute(
            """
            SELECT
                t.slug, t.name, t.category, t.monogram, t.accent_color, t.secondary_color,
                COUNT(v.id) AS visits,
                COALESCE(SUM(v.duration_seconds), 0) AS total_seconds,
                MAX(v.is_active) AS is_currently_active,
                MAX(v.last_heartbeat_at) AS last_explored_at
            FROM tool_visits v
            JOIN tools t ON t.id = v.tool_id
            WHERE v.user_id = ?
            GROUP BY t.id
            ORDER BY total_seconds DESC
            """,
            (user_id,),
        ).fetchall()

        visit_log = conn.execute(
            """
            SELECT
                v.id, v.started_at, v.ended_at, v.last_heartbeat_at,
                v.duration_seconds, v.is_active, v.device_info,
                t.name AS tool_name, t.category, t.slug AS tool_slug
            FROM tool_visits v
            JOIN tools t ON t.id = v.tool_id
            WHERE v.user_id = ?
            ORDER BY v.started_at DESC
            LIMIT 40
            """,
            (user_id,),
        ).fetchall()

        reviews = conn.execute(
            """
            SELECT r.id, r.rating, r.ease_rating, r.title, r.comment, r.tip_from_user, r.updated_at, t.name AS tool_name
            FROM reviews r
            JOIN tools t ON t.id = r.tool_id
            WHERE r.user_id = ?
            ORDER BY r.updated_at DESC
            """,
            (user_id,),
        ).fetchall()

        bookmarks = conn.execute(
            """
            SELECT t.name, t.category, t.slug, b.created_at
            FROM bookmarks b
            JOIN tools t ON t.id = b.tool_id
            WHERE b.user_id = ?
            ORDER BY b.created_at DESC
            """,
            (user_id,),
        ).fetchall()

    total_time = sum(r["total_seconds"] for r in per_tool)
    return {
        "user": dict(user_row),
        "summary": {
            "tools_explored": len(per_tool),
            "total_time_seconds": total_time,
            "total_visits": sum(r["visits"] for r in per_tool),
            "reviews_count": len(reviews),
            "bookmarks_count": len(bookmarks),
        },
        "per_tool": [dict(r) for r in per_tool],
        "visit_log": [dict(r) for r in visit_log],
        "reviews": [dict(r) for r in reviews],
        "bookmarks": [dict(r) for r in bookmarks],
    }


@app.get("/api/admin/notifications")
async def admin_notifications(
    unread_only: bool = Query(default=False),
    event_type: str = Query(default="all"),
    limit: int = Query(default=60, ge=1, le=200),
    _: dict[str, Any] = Depends(require_admin),
) -> dict[str, Any]:
    clauses: list[str] = []
    params: list[Any] = []
    if unread_only:
        clauses.append("is_read = 0")
    if event_type != "all":
        clauses.append("event_type = ?")
        params.append(event_type)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with db_session() as conn:
        rows = conn.execute(
            f"""
            SELECT * FROM notifications
            {where_sql}
            ORDER BY id DESC
            LIMIT ?
            """,
            (*params, limit),
        ).fetchall()
        unread_count = conn.execute("SELECT COUNT(*) AS c FROM notifications WHERE is_read = 0").fetchone()["c"]

    items = [
        {
            "id": r["id"],
            "event_type": r["event_type"],
            "severity": r["severity"],
            "user_id": r["user_id"],
            "tool_id": r["tool_id"],
            "visit_id": r["visit_id"],
            "title": r["title"],
            "message": r["message"],
            "meta": json.loads(r["meta_json"] or "{}"),
            "is_read": bool(r["is_read"]),
            "created_at": r["created_at"],
        }
        for r in rows
    ]
    return {"notifications": items, "unread_count": unread_count}


@app.post("/api/admin/notifications/read-all")
async def mark_all_notifications_read(_: dict[str, Any] = Depends(require_admin)) -> dict[str, str]:
    with db_session() as conn:
        conn.execute("UPDATE notifications SET is_read = 1 WHERE is_read = 0")
    return {"status": "ok"}


@app.post("/api/admin/notifications/{notif_id}/read")
async def mark_notification_read(notif_id: int, _: dict[str, Any] = Depends(require_admin)) -> dict[str, str]:
    with db_session() as conn:
        conn.execute("UPDATE notifications SET is_read = 1 WHERE id = ?", (notif_id,))
    return {"status": "ok"}


@app.get("/api/admin/reviews")
async def admin_list_reviews(_: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT
                r.id, r.rating, r.ease_rating, r.title, r.comment, r.tip_from_user, r.updated_at,
                u.id AS user_id, u.name AS user_name, u.email AS user_email,
                t.name AS tool_name, t.slug AS tool_slug, t.category
            FROM reviews r
            JOIN users u ON u.id = r.user_id
            JOIN tools t ON t.id = r.tool_id
            ORDER BY r.updated_at DESC
            """
        ).fetchall()
    return {"reviews": [dict(r) for r in rows]}


@app.delete("/api/admin/reviews/{review_id}")
async def admin_delete_review(review_id: int, _: dict[str, Any] = Depends(require_admin)) -> dict[str, str]:
    with db_session() as conn:
        cur = conn.execute("DELETE FROM reviews WHERE id = ?", (review_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Review not found.")
    return {"status": "deleted"}


@app.get("/api/admin/export/activity.csv")
async def admin_export_activity_csv(token: str = Query(...)) -> StreamingResponse:
    with db_session() as conn:
        user_row = get_user_by_token(conn, token)
        if not user_row or not user_row["is_admin"]:
            raise HTTPException(status_code=403, detail="Admin token required.")
        rows = conn.execute(
            """
            SELECT
                u.name AS user_name,
                u.email AS user_email,
                u.role_title,
                u.organization,
                t.name AS tool_name,
                t.category,
                v.started_at,
                v.ended_at,
                v.duration_seconds,
                v.is_active,
                v.device_info
            FROM tool_visits v
            JOIN users u ON u.id = v.user_id
            JOIN tools t ON t.id = v.tool_id
            ORDER BY v.started_at DESC
            """
        ).fetchall()

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "User Name",
            "Email",
            "Role",
            "Organization",
            "AI Tool",
            "Category",
            "Started At (UTC)",
            "Ended At (UTC)",
            "Time Spent (Seconds)",
            "Time Spent (Formatted)",
            "Currently Active",
            "Device",
        ]
    )
    for r in rows:
        writer.writerow(
            [
                r["user_name"],
                r["user_email"],
                r["role_title"],
                r["organization"],
                r["tool_name"],
                r["category"],
                r["started_at"],
                r["ended_at"] or "",
                r["duration_seconds"],
                format_duration(r["duration_seconds"]),
                "Yes" if r["is_active"] else "No",
                r["device_info"],
            ]
        )
    buffer.seek(0)
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="ai_explore_activity.csv"'},
    )


# Mount static files last so API routes take priority
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
