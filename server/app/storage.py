from __future__ import annotations

import json
import sqlite3
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def utc_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


class CouncilStore:
    """Small local SQLite store. A process-local lock protects JSON updates."""

    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=30.0)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA foreign_keys=ON")
        return connection

    def _initialize(self) -> None:
        with self._lock, self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    question TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    payload TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_sessions_updated
                    ON sessions(updated_at DESC);
                CREATE TABLE IF NOT EXISTS preferences (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    payload TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                """
            )

    def save_session(self, session: dict[str, Any]) -> dict[str, Any]:
        payload = json.dumps(session, ensure_ascii=False, separators=(",", ":"))
        with self._lock, self._connect() as connection:
            connection.execute(
                """
                INSERT INTO sessions(id, title, question, created_at, updated_at, payload)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    title=excluded.title,
                    question=excluded.question,
                    updated_at=excluded.updated_at,
                    payload=excluded.payload
                """,
                (
                    session["id"],
                    session["title"],
                    session["question"],
                    session["created_at"],
                    session["updated_at"],
                    payload,
                ),
            )
        return session

    def get_session(self, session_id: str) -> dict[str, Any] | None:
        with self._lock, self._connect() as connection:
            row = connection.execute(
                "SELECT payload FROM sessions WHERE id = ?", (session_id,)
            ).fetchone()
        if not row:
            return None
        return json.loads(row["payload"])

    def list_sessions(self) -> list[dict[str, Any]]:
        with self._lock, self._connect() as connection:
            rows = connection.execute(
                "SELECT payload FROM sessions ORDER BY updated_at DESC"
            ).fetchall()
        return [json.loads(row["payload"]) for row in rows]

    def list_session_ids(self) -> set[str]:
        with self._lock, self._connect() as connection:
            rows = connection.execute("SELECT id FROM sessions").fetchall()
        return {str(row["id"]) for row in rows}

    def delete_session(self, session_id: str) -> bool:
        with self._lock, self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM sessions WHERE id = ?", (session_id,)
            )
            return cursor.rowcount > 0

    def clear_sessions(self) -> int:
        with self._lock, self._connect() as connection:
            cursor = connection.execute("DELETE FROM sessions")
            return max(0, cursor.rowcount)

    def get_preferences(self) -> dict[str, Any] | None:
        with self._lock, self._connect() as connection:
            row = connection.execute(
                "SELECT payload FROM preferences WHERE id = 1"
            ).fetchone()
        return json.loads(row["payload"]) if row else None

    def save_preferences(self, profile: dict[str, Any]) -> dict[str, Any]:
        updated_at = profile.get("updated_at") or utc_now()
        payload = dict(profile)
        payload["updated_at"] = updated_at
        with self._lock, self._connect() as connection:
            connection.execute(
                """
                INSERT INTO preferences(id, payload, updated_at) VALUES (1, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    payload=excluded.payload,
                    updated_at=excluded.updated_at
                """,
                (json.dumps(payload, ensure_ascii=False), updated_at),
            )
        return payload

    def mark_interrupted_sessions(self) -> int:
        """A server restart cannot resume in-flight tasks; mark them truthfully."""
        count = 0
        for session in self.list_sessions():
            if session.get("status") in {"queued", "running"}:
                session["status"] = "failed"
                session["current_stage"] = "failed"
                session["updated_at"] = utc_now()
                session["error"] = (
                    "The local server restarted before this evaluation finished. "
                    "Start a new evaluation to try again."
                )
                session["partial"] = bool(session.get("experts"))
                session["degraded"] = True
                session["degraded_reason"] = "Server restarted while saved run was active."
                session["stop_record"] = {
                    "reason": "server_restart_interrupted",
                    "round": session.get("rounds_completed", 0),
                    "duplicate_requests": 0,
                    "evidence_gain": 0,
                    "terminated_at": utc_now(),
                }
                decisions = session.setdefault("adaptive_decisions", [])
                if not decisions or decisions[-1].get("decision") != "finish":
                    decisions.append(
                        {
                            "id": f"adaptive-interrupted-{session['id']}",
                            "round": session.get("rounds_completed", 0),
                            "decision": "finish",
                            "rationale": (
                                "The saved run was interrupted by a server restart. "
                                "A terminal finish record was added without fabricating missing stages."
                            ),
                            "requests": [],
                            "questions_for_user": [],
                            "is_demo": bool(session.get("is_demo")),
                            "terminal": True,
                            "stop_reason": "server_restart_interrupted",
                        }
                    )
                session.setdefault("events", []).append(
                    {
                        "id": f"evt-{session['id']}-interrupted",
                        "timestamp": utc_now(),
                        "type": "error",
                        "message_zh": "服务在评估完成前重启；未生成的结果不会被伪造。",
                        "message_en": "The server restarted before completion; missing output was not fabricated.",
                    }
                )
                session["is_saved"] = True
                self.save_session(session)
                count += 1
        return count
