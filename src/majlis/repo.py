from __future__ import annotations

from typing import Any

from majlis.db import get_conn


def insert_job(job_id: str, filename: str, num_speakers: int | None = None) -> None:
    with get_conn() as c:
        c.execute(
            "INSERT INTO jobs (id, filename, num_speakers) VALUES (?, ?, ?)",
            (job_id, filename, num_speakers),
        )


def get_job(job_id: str) -> dict[str, Any] | None:
    with get_conn() as c:
        row = c.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return dict(row) if row else None


def list_jobs(limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
    with get_conn() as c:
        rows = c.execute(
            "SELECT * FROM jobs ORDER BY created_at DESC LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
        return [dict(r) for r in rows]


def set_language(job_id: str, language: str) -> None:
    with get_conn() as c:
        c.execute("UPDATE jobs SET language = ? WHERE id = ?", (language, job_id))


def update_status(job_id: str, status: str, error: str | None = None) -> None:
    with get_conn() as c:
        c.execute(
            "UPDATE jobs SET status = ?, error = ?, updated_at = datetime('now') WHERE id = ?",
            (status, error, job_id),
        )


def get_transcript(job_id: str) -> dict | None:
    import json

    job = get_job(job_id)
    if not job or not job.get("transcript_json"):
        return None
    return json.loads(job["transcript_json"])


def update_transcript(job_id: str, transcript_json: str, language: str | None) -> None:
    with get_conn() as c:
        c.execute(
            "UPDATE jobs SET transcript_json = ?, language = ?, "
            "updated_at = datetime('now') WHERE id = ?",
            (transcript_json, language, job_id),
        )
