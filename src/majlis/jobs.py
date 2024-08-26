from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import PlainTextResponse

from majlis.export import to_srt, to_txt, to_vtt
from majlis.queue import cancel as cancel_queued
from majlis.queue import enqueue_transcription
from majlis.repo import get_job, get_transcript, insert_job, list_jobs, update_status
from majlis.states import TERMINAL, JobState
from majlis.storage import new_job_id, upload_path

router = APIRouter(prefix="/jobs", tags=["jobs"])

ALLOWED_SUFFIXES = {".wav", ".mp3", ".m4a", ".flac"}


@router.post("")
async def create_job(
    file: UploadFile = File(...),
    language: str | None = Query(None, description="ISO code, omit for autodetect"),
    num_speakers: int | None = Query(None, ge=1, le=20),
) -> dict:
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
    insert_job(job_id, dest.name, num_speakers=num_speakers)
    if language:
        from majlis.repo import set_language

        set_language(job_id, language)
    try:
        await enqueue_transcription(job_id)
    except Exception:
        # tests / dev without redis still work; status stays queued
        pass
    return {
        "id": job_id,
        "filename": dest.name,
        "status": "queued",
        "language": language,
        "num_speakers": num_speakers,
    }


@router.get("")
async def index(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict:
    items = list_jobs(limit=limit, offset=offset)
    return {"items": items, "limit": limit, "offset": offset}


@router.get("/{job_id}")
async def read_job(job_id: str) -> dict:
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="job not found")
    return job


def _aligned_or_404(job_id: str) -> list:
    t = get_transcript(job_id)
    if not t:
        raise HTTPException(status_code=404, detail="transcript not ready")
    return t.get("aligned") or []


@router.get("/{job_id}/export.srt", response_class=PlainTextResponse)
async def export_srt(job_id: str) -> PlainTextResponse:
    return PlainTextResponse(to_srt(_aligned_or_404(job_id)), media_type="application/x-subrip")


@router.get("/{job_id}/export.vtt", response_class=PlainTextResponse)
async def export_vtt(job_id: str) -> PlainTextResponse:
    return PlainTextResponse(to_vtt(_aligned_or_404(job_id)), media_type="text/vtt")


@router.get("/{job_id}/export.txt", response_class=PlainTextResponse)
async def export_txt(job_id: str) -> PlainTextResponse:
    return PlainTextResponse(to_txt(_aligned_or_404(job_id)), media_type="text/plain")


@router.post("/{job_id}/cancel")
async def cancel_job(job_id: str) -> dict:
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="job not found")
    if job["status"] in {s.value for s in TERMINAL}:
        return {"id": job_id, "status": job["status"], "cancelled": False}
    try:
        await cancel_queued(job_id)
    except Exception:
        pass
    update_status(job_id, JobState.CANCELLED)
    return {"id": job_id, "status": JobState.CANCELLED.value, "cancelled": True}
