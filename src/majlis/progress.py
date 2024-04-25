from __future__ import annotations

import json
from enum import StrEnum
from typing import Any

import redis.asyncio as redis_async
import redis as redis_sync
from pydantic import BaseModel

from majlis.settings import get_settings


class Stage(StrEnum):
    PROCESSING = "processing"
    TRANSCRIBING = "transcribing"
    DIARIZING = "diarizing"
    ALIGNING = "aligning"
    DONE = "done"
    FAILED = "failed"


class ProgressEvent(BaseModel):
    job_id: str
    stage: str  # processing | transcribing | diarizing | aligning | done | failed
    percent: float  # 0.0 .. 1.0
    message: str | None = None


def _channel(job_id: str) -> str:
    return f"majlis:progress:{job_id}"


class ProgressEmitter:
    """Sync redis publisher used inside the worker."""

    def __init__(self, job_id: str):
        self.job_id = job_id
        self._client = redis_sync.from_url(get_settings().redis_url, decode_responses=True)

    def emit(self, stage: str, percent: float, **extra: Any) -> None:
        msg = {"job_id": self.job_id, "stage": stage, "percent": percent, **extra}
        try:
            self._client.publish(_channel(self.job_id), json.dumps(msg))
        except Exception:
            # progress is best-effort; never break the job for it
            pass

    def final(self, payload: dict[str, Any]) -> None:
        # only ship the aligned view over the wire — the raw segments
        # are big and clients almost never need them in the stream
        result = {"language": payload.get("language"), "aligned": payload.get("aligned", [])}
        msg = {"job_id": self.job_id, "stage": "done", "percent": 1.0, "result": result}
        try:
            self._client.publish(_channel(self.job_id), json.dumps(msg))
        except Exception:
            pass

    def fail(self, error: str) -> None:
        msg = {"job_id": self.job_id, "stage": "failed", "percent": 1.0, "error": error}
        try:
            self._client.publish(_channel(self.job_id), json.dumps(msg))
        except Exception:
            pass


async def subscribe(job_id: str):
    """Async generator that yields parsed progress dicts."""
    client = redis_async.from_url(get_settings().redis_url, decode_responses=True)
    pubsub = client.pubsub()
    await pubsub.subscribe(_channel(job_id))
    try:
        async for raw in pubsub.listen():
            if raw is None or raw.get("type") != "message":
                continue
            try:
                yield json.loads(raw["data"])
            except json.JSONDecodeError:
                continue
    finally:
        await pubsub.unsubscribe(_channel(job_id))
        await pubsub.aclose()
        await client.aclose()
