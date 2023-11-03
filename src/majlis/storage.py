from __future__ import annotations

import shutil
import uuid
from pathlib import Path
from typing import BinaryIO, Protocol

from majlis.settings import get_settings


class Storage(Protocol):
    def write(self, job_id: str, suffix: str, src: BinaryIO) -> Path: ...
    def path(self, job_id: str, suffix: str) -> Path: ...


class LocalStorage:
    def __init__(self, base: Path):
        self.base = base

    def path(self, job_id: str, suffix: str) -> Path:
        return self.base / f"{job_id}{suffix}"

    def write(self, job_id: str, suffix: str, src: BinaryIO) -> Path:
        dest = self.path(job_id, suffix)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("wb") as f:
            shutil.copyfileobj(src, f, length=1024 * 1024)
        return dest


def new_job_id() -> str:
    return uuid.uuid4().hex


def get_storage() -> Storage:
    return LocalStorage(get_settings().upload_dir)


def upload_path(job_id: str, suffix: str) -> Path:
    return get_storage().path(job_id, suffix)
