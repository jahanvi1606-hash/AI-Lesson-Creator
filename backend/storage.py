
"""Local storage for lessons, edits, references and QC reports."""

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

DATABASE_PATH = Path(__file__).with_name("lessons.db")


def current_time():
    return datetime.now(timezone.utc).isoformat()


def connect_db():
    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout=15
    )
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    connection = connect_db()

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS lessons (
                id TEXT PRIMARY KEY,
                data TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        connection.commit()
    finally:
        connection.close()


def get_lesson(lesson_id):
    initialize_database()
    connection = connect_db()

    try:
        row = connection.execute(
            "SELECT data FROM lessons WHERE id = ?",
            (lesson_id,)
        ).fetchone()

        if row is None:
            return None

        return json.loads(row["data"])
    finally:
        connection.close()


def save_lesson(lesson):
    """Save a new lesson or update an existing one."""

    if not isinstance(lesson, dict):
        raise ValueError("Lesson must be a dictionary.")

    initialize_database()

    lesson_id = lesson.get("id") or uuid.uuid4().hex
    existing = get_lesson(lesson_id)

    now = current_time()

    if existing:
        saved = {**existing, **lesson}
        created_at = existing["created_at"]
    else:
        saved = dict(lesson)
        created_at = now

    saved["id"] = lesson_id
    saved["created_at"] = created_at
    saved["updated_at"] = now

    connection = connect_db()

    try:
        connection.execute(
            """
            INSERT INTO lessons
                (id, data, created_at, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                data = excluded.data,
                updated_at = excluded.updated_at
            """,
            (
                lesson_id,
                json.dumps(saved, ensure_ascii=False),
                created_at,
                now
            )
        )

        connection.commit()
    finally:
        connection.close()

    return saved


def list_lessons():
    """Retrieve all saved lessons, newest first."""

    initialize_database()
    connection = connect_db()

    try:
        rows = connection.execute(
            """
            SELECT data FROM lessons
            ORDER BY updated_at DESC
            """
        ).fetchall()

        return [
            json.loads(row["data"])
            for row in rows
        ]
    finally:
        connection.close()
