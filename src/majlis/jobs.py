from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from majlis.repo import get_job, insert_job
from majlis.storage import new_job_id, upload_path

router = APIRouter(prefix="/jobs", tags=["jobs"])

ALLOWED_SUFFIXES = {".wav", ".mp3", ".m4a", ".flac"}


@router.post("")
async def create_job(file: UploadFile = File(...)) -> dict[str, str]:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(
            status_code=415,
            detail=f"unsupported audio type: {suffix or 'unknown'}",
        )
    job_id = new_job_id()
    dest = upload_path(job_id, suffix)
    with dest.open("wb") as f:
        while chunk := await file.read(1024 * 1024):
            f.write(chunk)
    insert_job(job_id, dest.name)
    return {"id": job_id, "filename": dest.name, "status": "queued"}


@router.get("/{job_id}")
async def read_job(job_id: str) -> dict:
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="job not found")
    return job
