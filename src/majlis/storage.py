from __future__ import annotations

import uuid
from pathlib import Path

from majlis.settings import get_settings


def new_job_id() -> str:
    return uuid.uuid4().hex


def upload_path(job_id: str, suffix: str) -> Path:
    return get_settings().upload_dir / f"{job_id}{suffix}"
