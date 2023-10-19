from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from majlis.settings import get_settings

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("")
async def create_job(file: UploadFile = File(...)) -> dict[str, str]:
    settings = get_settings()
    job_id = uuid.uuid4().hex
    suffix = Path(file.filename or "audio").suffix or ".bin"
    dest = settings.upload_dir / f"{job_id}{suffix}"
    with dest.open("wb") as f:
        while chunk := await file.read(1024 * 1024):
            f.write(chunk)
    return {"id": job_id, "filename": dest.name}
