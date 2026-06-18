from __future__ import annotations
import hashlib
import json
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Optional

from .base import (
    Database, Match, Message, MessageThread, NotificationPrefs,
    Resume, User, VAProfile,
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _uuid() -> str:
    return str(uuid.uuid4())


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 260_000)
    return salt.hex() + ":" + dk.hex()


def verify_password(password: str, stored: str) -> bool:
    salt_hex, dk_hex = stored.split(":")
    salt = bytes.fromhex(salt_hex)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 260_000)
    return dk.hex() == dk_hex


_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id          TEXT PRIMARY KEY,
    email       TEXT UNIQUE NOT NULL,
    password_hash TEXT,
    full_name   TEXT,
    role        TEXT,
    first_name  TEXT,
    last_name   TEXT,
    company     TEXT,
    timezone    TEXT NOT NULL DEFAULT 'UTC',
    created_at  TEXT NOT NULL,
    google_id   TEXT UNIQUE
);

CREATE TABLE IF NOT EXISTS sessions (
    token       TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS va_profiles (
    id              TEXT PRIMARY KEY,
    user_id         TEXT UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title           TEXT,
    rate_per_hour   REAL,
    skills          TEXT NOT NULL DEFAULT '[]',
    availability    TEXT NOT NULL DEFAULT 'available',
    bio             TEXT,
    portfolio       TEXT NOT NULL DEFAULT '[]',
    profile_views   INTEGER NOT NULL DEFAULT 0,
    updated_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS resumes (
    id              TEXT PRIMARY KEY,
    user_id         TEXT UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    basics          TEXT NOT NULL DEFAULT '{}',
    experience      TEXT NOT NULL DEFAULT '[]',
    education       TEXT NOT NULL DEFAULT '[]',
    skills          TEXT NOT NULL DEFAULT '[]',
    certifications  TEXT NOT NULL DEFAULT '[]',
    updated_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS matches (
    id          TEXT PRIMARY KEY,
    va_id       TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    bo_id       TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role_title  TEXT,
    note        TEXT,
    status      TEXT NOT NULL DEFAULT 'pending',
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS message_threads (
    id              TEXT PRIMARY KEY,
    va_id           TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    bo_id           TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    last_message_at TEXT,
    UNIQUE(va_id, bo_id)
);

CREATE TABLE IF NOT EXISTS messages (
    id          TEXT PRIMARY KEY,
    thread_id   TEXT NOT NULL REFERENCES message_threads(id) ON DELETE CASCADE,
    sender_id   TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    content     TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    read        INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS notification_prefs (
    user_id         TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    new_matches     INTEGER NOT NULL DEFAULT 1,
    new_messages    INTEGER NOT NULL DEFAULT 1,
    profile_views   INTEGER NOT NULL DEFAULT 0,
    weekly_digest   INTEGER NOT NULL DEFAULT 1
);
"""


def _row_to_user(row: sqlite3.Row) -> User:
    keys = row.keys()
    return User(
        id=row["id"],
        email=row["email"],
        password_hash=row["password_hash"],
        full_name=row["full_name"],
        role=row["role"],
        first_name=row["first_name"],
        last_name=row["last_name"],
        company=row["company"],
        timezone=row["timezone"],
        created_at=row["created_at"],
        google_id=row["google_id"] if "google_id" in keys else None,
    )


def _row_to_va_profile(row: sqlite3.Row) -> VAProfile:
    return VAProfile(
        id=row["id"],
        user_id=row["user_id"],
        title=row["title"],
        rate_per_hour=row["rate_per_hour"],
        skills=json.loads(row["skills"]),
        availability=row["availability"],
        bio=row["bio"],
        portfolio=json.loads(row["portfolio"]),
        profile_views=row["profile_views"],
        updated_at=row["updated_at"],
    )


def _row_to_resume(row: sqlite3.Row) -> Resume:
    return Resume(
        id=row["id"],
        user_id=row["user_id"],
        basics=json.loads(row["basics"]),
        experience=json.loads(row["experience"]),
        education=json.loads(row["education"]),
        skills=json.loads(row["skills"]),
        certifications=json.loads(row["certifications"]),
        updated_at=row["updated_at"],
    )


def _row_to_match(row: sqlite3.Row) -> Match:
    return Match(
        id=row["id"],
        va_id=row["va_id"],
        bo_id=row["bo_id"],
        role_title=row["role_title"],
        note=row["note"],
        status=row["status"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def _row_to_thread(row: sqlite3.Row) -> MessageThread:
    return MessageThread(
        id=row["id"],
        va_id=row["va_id"],
        bo_id=row["bo_id"],
        last_message_at=row["last_message_at"],
    )


def _row_to_message(row: sqlite3.Row) -> Message:
    return Message(
        id=row["id"],
        thread_id=row["thread_id"],
        sender_id=row["sender_id"],
        content=row["content"],
        created_at=row["created_at"],
        read=bool(row["read"]),
    )


def _row_to_notif_prefs(row: sqlite3.Row) -> NotificationPrefs:
    return NotificationPrefs(
        user_id=row["user_id"],
        new_matches=bool(row["new_matches"]),
        new_messages=bool(row["new_messages"]),
        profile_views=bool(row["profile_views"]),
        weekly_digest=bool(row["weekly_digest"]),
    )


class SQLiteDatabase(Database):
    def __init__(self, db_path: str = "phva.db"):
        self._path = db_path
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._conn.executescript(_SCHEMA)
        # Migration: add google_id column to existing databases
        try:
            self._conn.execute("ALTER TABLE users ADD COLUMN google_id TEXT")
            self._conn.commit()
        except sqlite3.OperationalError:
            pass  # column already exists

    def _db(self) -> sqlite3.Connection:
        return self._conn

    # ── Users ────────────────────────────────────────────────────────────────

    def create_user(self, email: str, password_hash: str, full_name: Optional[str]) -> User:
        user_id = _uuid()
        now = _now()
        self._db().execute(
            "INSERT INTO users(id,email,password_hash,full_name,created_at) VALUES(?,?,?,?,?)",
            (user_id, email.lower(), password_hash, full_name, now),
        )
        self._db().commit()
        return self.get_user_by_id(user_id)  # type: ignore[return-value]

    def get_user_by_email(self, email: str) -> Optional[User]:
        row = self._db().execute(
            "SELECT * FROM users WHERE email=?", (email.lower(),)
        ).fetchone()
        return _row_to_user(row) if row else None

    def get_user_by_id(self, user_id: str) -> Optional[User]:
        row = self._db().execute(
            "SELECT * FROM users WHERE id=?", (user_id,)
        ).fetchone()
        return _row_to_user(row) if row else None

    def get_user_by_google_id(self, google_id: str) -> Optional[User]:
        row = self._db().execute(
            "SELECT * FROM users WHERE google_id=?", (google_id,)
        ).fetchone()
        return _row_to_user(row) if row else None

    def create_google_user(self, email: str, full_name: str, google_id: str) -> User:
        user_id = _uuid()
        now = _now()
        self._db().execute(
            "INSERT INTO users(id,email,password_hash,full_name,google_id,created_at) VALUES(?,?,?,?,?,?)",
            (user_id, email.lower(), None, full_name, google_id, now),
        )
        self._db().commit()
        return self.get_user_by_id(user_id)  # type: ignore[return-value]

    def update_user(self, user_id: str, **fields) -> User:
        allowed = {"email", "password_hash", "full_name", "role", "first_name",
                   "last_name", "company", "timezone", "google_id"}
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return self.get_user_by_id(user_id)  # type: ignore[return-value]
        cols = ", ".join(f"{k}=?" for k in updates)
        self._db().execute(
            f"UPDATE users SET {cols} WHERE id=?",
            (*updates.values(), user_id),
        )
        self._db().commit()
        return self.get_user_by_id(user_id)  # type: ignore[return-value]

    def delete_user(self, user_id: str) -> None:
        self._db().execute("DELETE FROM users WHERE id=?", (user_id,))
        self._db().commit()

    # ── Sessions ─────────────────────────────────────────────────────────────

    def create_session(self, user_id: str) -> str:
        token = _uuid()
        self._db().execute(
            "INSERT INTO sessions(token,user_id,created_at) VALUES(?,?,?)",
            (token, user_id, _now()),
        )
        self._db().commit()
        return token

    def get_session_user_id(self, token: str) -> Optional[str]:
        row = self._db().execute(
            "SELECT user_id FROM sessions WHERE token=?", (token,)
        ).fetchone()
        return row["user_id"] if row else None

    def delete_session(self, token: str) -> None:
        self._db().execute("DELETE FROM sessions WHERE token=?", (token,))
        self._db().commit()

    def delete_all_sessions(self, user_id: str) -> None:
        self._db().execute("DELETE FROM sessions WHERE user_id=?", (user_id,))
        self._db().commit()

    # ── VA Profiles ──────────────────────────────────────────────────────────

    def get_va_profile(self, user_id: str) -> Optional[VAProfile]:
        row = self._db().execute(
            "SELECT * FROM va_profiles WHERE user_id=?", (user_id,)
        ).fetchone()
        return _row_to_va_profile(row) if row else None

    def upsert_va_profile(self, user_id: str, **fields) -> VAProfile:
        existing = self.get_va_profile(user_id)
        now = _now()
        if existing is None:
            profile_id = _uuid()
            self._db().execute(
                """INSERT INTO va_profiles
                   (id,user_id,title,rate_per_hour,skills,availability,bio,portfolio,updated_at)
                   VALUES(?,?,?,?,?,?,?,?,?)""",
                (
                    profile_id, user_id,
                    fields.get("title"),
                    fields.get("rate_per_hour"),
                    json.dumps(fields.get("skills", [])),
                    fields.get("availability", "available"),
                    fields.get("bio"),
                    json.dumps(fields.get("portfolio", [])),
                    now,
                ),
            )
        else:
            allowed = {"title", "rate_per_hour", "skills", "availability", "bio", "portfolio"}
            updates: dict = {}
            for k, v in fields.items():
                if k not in allowed:
                    continue
                updates[k] = json.dumps(v) if k in ("skills", "portfolio") else v
            updates["updated_at"] = now
            cols = ", ".join(f"{k}=?" for k in updates)
            self._db().execute(
                f"UPDATE va_profiles SET {cols} WHERE user_id=?",
                (*updates.values(), user_id),
            )
        self._db().commit()
        return self.get_va_profile(user_id)  # type: ignore[return-value]

    def list_va_profiles(
        self,
        search: Optional[str] = None,
        category: Optional[str] = None,
        available_only: bool = False,
    ) -> list[dict]:
        query = """
            SELECT
                vp.*,
                u.first_name, u.last_name, u.full_name
            FROM va_profiles vp
            JOIN users u ON u.id = vp.user_id
            WHERE u.role = 'va'
        """
        params: list = []

        if available_only:
            query += " AND vp.availability = 'available'"

        if category and category != "all":
            query += " AND LOWER(vp.title) LIKE ?"
            params.append(f"%{category.lower()}%")

        if search:
            term = f"%{search.lower()}%"
            query += " AND (LOWER(u.first_name) LIKE ? OR LOWER(u.last_name) LIKE ? OR LOWER(u.full_name) LIKE ? OR LOWER(vp.title) LIKE ? OR LOWER(vp.skills) LIKE ?)"
            params.extend([term, term, term, term, term])

        rows = self._db().execute(query, params).fetchall()
        result = []
        for row in rows:
            name = f"{row['first_name'] or ''} {row['last_name'] or ''}".strip() or row["full_name"] or "VA"
            initials = "".join(p[0].upper() for p in name.split()[:2]) if name else "VA"
            result.append({
                "id": row["user_id"],
                "name": name,
                "initials": initials,
                "title": row["title"],
                "rate_per_hour": row["rate_per_hour"],
                "skills": json.loads(row["skills"]),
                "availability": row["availability"],
                "bio": row["bio"],
            })
        return result

    def increment_profile_views(self, va_user_id: str) -> None:
        self._db().execute(
            "UPDATE va_profiles SET profile_views = profile_views + 1 WHERE user_id=?",
            (va_user_id,),
        )
        self._db().commit()

    # ── Resumes ──────────────────────────────────────────────────────────────

    def get_resume(self, user_id: str) -> Optional[Resume]:
        row = self._db().execute(
            "SELECT * FROM resumes WHERE user_id=?", (user_id,)
        ).fetchone()
        return _row_to_resume(row) if row else None

    def upsert_resume(self, user_id: str, **fields) -> Resume:
        existing = self.get_resume(user_id)
        now = _now()
        json_fields = {"basics", "experience", "education", "skills", "certifications"}
        if existing is None:
            resume_id = _uuid()
            self._db().execute(
                """INSERT INTO resumes(id,user_id,basics,experience,education,skills,certifications,updated_at)
                   VALUES(?,?,?,?,?,?,?,?)""",
                (
                    resume_id, user_id,
                    json.dumps(fields.get("basics", {})),
                    json.dumps(fields.get("experience", [])),
                    json.dumps(fields.get("education", [])),
                    json.dumps(fields.get("skills", [])),
                    json.dumps(fields.get("certifications", [])),
                    now,
                ),
            )
        else:
            updates: dict = {}
            for k, v in fields.items():
                if k not in json_fields:
                    continue
                updates[k] = json.dumps(v)
            updates["updated_at"] = now
            cols = ", ".join(f"{k}=?" for k in updates)
            self._db().execute(
                f"UPDATE resumes SET {cols} WHERE user_id=?",
                (*updates.values(), user_id),
            )
        self._db().commit()
        return self.get_resume(user_id)  # type: ignore[return-value]

    # ── Matches ──────────────────────────────────────────────────────────────

    def create_match(self, va_id: str, bo_id: str, role_title: Optional[str], note: Optional[str]) -> Match:
        match_id = _uuid()
        now = _now()
        self._db().execute(
            "INSERT INTO matches(id,va_id,bo_id,role_title,note,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
            (match_id, va_id, bo_id, role_title, note, now, now),
        )
        self._db().commit()
        return self.get_match(match_id)  # type: ignore[return-value]

    def get_matches_for_user(self, user_id: str, status: Optional[str] = None) -> list[dict]:
        query = """
            SELECT
                m.*,
                va.first_name AS va_first, va.last_name AS va_last, va.full_name AS va_full,
                bo.first_name AS bo_first, bo.last_name AS bo_last, bo.full_name AS bo_full,
                bo.company AS bo_company
            FROM matches m
            JOIN users va ON va.id = m.va_id
            JOIN users bo ON bo.id = m.bo_id
            WHERE (m.va_id=? OR m.bo_id=?)
        """
        params: list = [user_id, user_id]
        if status:
            query += " AND m.status=?"
            params.append(status)
        query += " ORDER BY m.created_at DESC"

        rows = self._db().execute(query, params).fetchall()
        result = []
        for row in rows:
            va_name = f"{row['va_first'] or ''} {row['va_last'] or ''}".strip() or row["va_full"] or "VA"
            bo_name = row["bo_company"] or f"{row['bo_first'] or ''} {row['bo_last'] or ''}".strip() or row["bo_full"] or "Business"
            result.append({
                "id": row["id"],
                "va_id": row["va_id"],
                "bo_id": row["bo_id"],
                "va_name": va_name,
                "bo_name": bo_name,
                "role_title": row["role_title"],
                "note": row["note"],
                "status": row["status"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
            })
        return result

    def get_match(self, match_id: str) -> Optional[Match]:
        row = self._db().execute(
            "SELECT * FROM matches WHERE id=?", (match_id,)
        ).fetchone()
        return _row_to_match(row) if row else None

    def update_match_status(self, match_id: str, status: str) -> Match:
        self._db().execute(
            "UPDATE matches SET status=?, updated_at=? WHERE id=?",
            (status, _now(), match_id),
        )
        self._db().commit()
        return self.get_match(match_id)  # type: ignore[return-value]

    # ── Message Threads ──────────────────────────────────────────────────────

    def get_or_create_thread(self, va_id: str, bo_id: str) -> MessageThread:
        row = self._db().execute(
            "SELECT * FROM message_threads WHERE va_id=? AND bo_id=?", (va_id, bo_id)
        ).fetchone()
        if row:
            return _row_to_thread(row)
        thread_id = _uuid()
        self._db().execute(
            "INSERT INTO message_threads(id,va_id,bo_id) VALUES(?,?,?)",
            (thread_id, va_id, bo_id),
        )
        self._db().commit()
        return self.get_thread(thread_id)  # type: ignore[return-value]

    def get_threads_for_user(self, user_id: str) -> list[dict]:
        query = """
            SELECT
                mt.*,
                va.first_name AS va_first, va.last_name AS va_last, va.full_name AS va_full,
                bo.first_name AS bo_first, bo.last_name AS bo_last, bo.full_name AS bo_full,
                bo.company AS bo_company,
                (SELECT content FROM messages WHERE thread_id=mt.id ORDER BY created_at DESC LIMIT 1) AS last_msg,
                (SELECT COUNT(*) FROM messages WHERE thread_id=mt.id AND read=0 AND sender_id!=?) AS unread_count
            FROM message_threads mt
            JOIN users va ON va.id = mt.va_id
            JOIN users bo ON bo.id = mt.bo_id
            WHERE mt.va_id=? OR mt.bo_id=?
            ORDER BY mt.last_message_at DESC
        """
        rows = self._db().execute(query, (user_id, user_id, user_id)).fetchall()
        result = []
        for row in rows:
            va_name = f"{row['va_first'] or ''} {row['va_last'] or ''}".strip() or row["va_full"] or "VA"
            bo_name = row["bo_company"] or f"{row['bo_first'] or ''} {row['bo_last'] or ''}".strip() or row["bo_full"] or "Business"
            other_name = bo_name if user_id == row["va_id"] else va_name
            other_initials = "".join(p[0].upper() for p in other_name.split()[:2])
            result.append({
                "id": row["id"],
                "va_id": row["va_id"],
                "bo_id": row["bo_id"],
                "other_name": other_name,
                "other_initials": other_initials,
                "last_message": row["last_msg"],
                "last_message_at": row["last_message_at"],
                "unread_count": row["unread_count"],
            })
        return result

    def get_thread(self, thread_id: str) -> Optional[MessageThread]:
        row = self._db().execute(
            "SELECT * FROM message_threads WHERE id=?", (thread_id,)
        ).fetchone()
        return _row_to_thread(row) if row else None

    # ── Messages ─────────────────────────────────────────────────────────────

    def send_message(self, thread_id: str, sender_id: str, content: str) -> Message:
        msg_id = _uuid()
        now = _now()
        self._db().execute(
            "INSERT INTO messages(id,thread_id,sender_id,content,created_at) VALUES(?,?,?,?,?)",
            (msg_id, thread_id, sender_id, content, now),
        )
        self._db().execute(
            "UPDATE message_threads SET last_message_at=? WHERE id=?",
            (now, thread_id),
        )
        self._db().commit()
        row = self._db().execute("SELECT * FROM messages WHERE id=?", (msg_id,)).fetchone()
        return _row_to_message(row)

    def get_messages(self, thread_id: str) -> list[Message]:
        rows = self._db().execute(
            "SELECT * FROM messages WHERE thread_id=? ORDER BY created_at ASC", (thread_id,)
        ).fetchall()
        return [_row_to_message(r) for r in rows]

    def mark_messages_read(self, thread_id: str, reader_id: str) -> None:
        self._db().execute(
            "UPDATE messages SET read=1 WHERE thread_id=? AND sender_id!=?",
            (thread_id, reader_id),
        )
        self._db().commit()

    # ── Notification Prefs ───────────────────────────────────────────────────

    def get_notification_prefs(self, user_id: str) -> NotificationPrefs:
        row = self._db().execute(
            "SELECT * FROM notification_prefs WHERE user_id=?", (user_id,)
        ).fetchone()
        if row:
            return _row_to_notif_prefs(row)
        # create defaults
        self._db().execute(
            "INSERT INTO notification_prefs(user_id) VALUES(?)", (user_id,)
        )
        self._db().commit()
        return self.get_notification_prefs(user_id)

    def update_notification_prefs(self, user_id: str, **fields) -> NotificationPrefs:
        self.get_notification_prefs(user_id)  # ensure row exists
        allowed = {"new_matches", "new_messages", "profile_views", "weekly_digest"}
        updates = {k: int(bool(v)) for k, v in fields.items() if k in allowed}
        if not updates:
            return self.get_notification_prefs(user_id)
        cols = ", ".join(f"{k}=?" for k in updates)
        self._db().execute(
            f"UPDATE notification_prefs SET {cols} WHERE user_id=?",
            (*updates.values(), user_id),
        )
        self._db().commit()
        return self.get_notification_prefs(user_id)

    # ── Dashboard Stats ──────────────────────────────────────────────────────

    def get_va_stats(self, user_id: str) -> dict:
        profile = self.get_va_profile(user_id)
        resume = self.get_resume(user_id)

        match_counts = self._db().execute(
            "SELECT status, COUNT(*) as cnt FROM matches WHERE va_id=? GROUP BY status",
            (user_id,),
        ).fetchall()
        counts = {row["status"]: row["cnt"] for row in match_counts}

        # Profile strength: rough heuristic based on what's filled in
        strength = 20  # baseline for having an account
        if profile:
            if profile.title:
                strength += 15
            if profile.bio:
                strength += 15
            if profile.skills:
                strength += 15
            if profile.rate_per_hour:
                strength += 10
            if profile.portfolio:
                strength += 10
        if resume:
            if resume.experience:
                strength += 10
            if resume.education:
                strength += 5

        return {
            "profile_views": profile.profile_views if profile else 0,
            "match_requests": sum(counts.values()),
            "pending_requests": counts.get("pending", 0),
            "active_clients": counts.get("accepted", 0),
            "profile_strength": min(strength, 100),
        }
