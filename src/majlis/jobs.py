from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from majlis.settings import get_settings

router = APIRouter(prefix="/jobs", tags=["jobs"])

ALLOWED_SUFFIXES = {".wav", ".mp3", ".m4a", ".flac"}


@router.post("")
async def create_job(file: UploadFile = File(...)) -> dict[str, str]:
    settings = get_settings()
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(
            status_code=415,
            detail=f"unsupported audio type: {suffix or 'unknown'}",
        )
    job_id = uuid.uuid4().hex
    dest = settings.upload_dir / f"{job_id}{suffix}"
    with dest.open("wb") as f:
        while chunk := await file.read(1024 * 1024):
            f.write(chunk)
    return {"id": job_id, "filename": dest.name}
