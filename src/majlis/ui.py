from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse

from majlis.repo import get_job, get_transcript, list_jobs

router = APIRouter()
TEMPLATES = Path(__file__).parent / "templates"


def _t(name: str) -> str:
    return (TEMPLATES / name).read_text(encoding="utf-8")


@router.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    return HTMLResponse(_t("index.html"))


@router.get("/ui/jobs", response_class=HTMLResponse)
async def jobs_partial() -> HTMLResponse:
    items = list_jobs(limit=20)
    rows = "".join(
        f'<li class="flex justify-between gap-4 text-sm border border-zinc-800 rounded px-3 py-2">'
        f'<a class="text-emerald-400 hover:underline" href="/ui/jobs/{j["id"]}">{j["id"][:8]}</a>'
        f'<span class="text-zinc-500">{j["filename"]}</span>'
        f'<span class="text-zinc-400">{j["status"]}</span>'
        f"</li>"
        for j in items
    )
    return HTMLResponse(rows or '<li class="text-zinc-500 text-sm">No jobs yet.</li>')


@router.get("/ui/jobs/{job_id}", response_class=HTMLResponse)
async def job_detail(job_id: str) -> HTMLResponse:
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="job not found")
    transcript = get_transcript(job_id) or {}
    aligned = transcript.get("aligned") or []
    def _fmt_ts(t: float) -> str:
        m, s = divmod(int(t), 60)
        return f"{m:02d}:{s:02d}"

    rows = []
    last_speaker = object()
    for seg in aligned:
        sp = seg.get("speaker") or "—"
        new_block = sp != last_speaker
        last_speaker = sp
        rows.append(
            f'<div class="{"mt-4" if new_block else ""}">'
            + (
                f'<div class="text-xs text-emerald-400 font-medium">{sp}</div>'
                if new_block
                else ""
            )
            + f'<div class="flex gap-3 text-sm">'
            f'<span class="text-zinc-600 tabular-nums w-12">{_fmt_ts(seg["start"])}</span>'
            f'<span class="text-zinc-100">{(seg.get("text") or "").strip()}</span>'
            f"</div></div>"
        )
    body_rows = "".join(rows)
    return HTMLResponse(
        _t("job.html")
        .replace("{{job_id}}", job_id)
        .replace("{{status}}", job["status"])
        .replace("{{filename}}", job["filename"])
        .replace("{{language}}", job.get("language") or "")
        .replace("{{transcript}}", body_rows or '<p class="text-zinc-500">Waiting...</p>')
    )
