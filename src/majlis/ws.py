from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse

from majlis.logging import get_logger
from majlis.progress import subscribe
from majlis.repo import get_job

router = APIRouter()
log = get_logger(__name__)


@router.websocket("/jobs/{job_id}/ws")
async def job_ws(ws: WebSocket, job_id: str) -> None:
    await ws.accept()
    job = get_job(job_id)
    if not job:
        await ws.send_text(json.dumps({"error": "job not found"}))
        await ws.close(code=4404)
        return
    # If job is already terminal, just send the current state and bail.
    if job["status"] in {"done", "failed", "cancelled"}:
        await ws.send_text(json.dumps({"stage": job["status"], "percent": 1.0}))
        await ws.close()
        return
    try:
        async for msg in subscribe(job_id):
            try:
                await ws.send_text(json.dumps(msg))
            except (WebSocketDisconnect, RuntimeError):
                # client gone — stop forwarding
                break
            if msg.get("stage") in {"done", "failed", "cancelled"}:
                break
    except WebSocketDisconnect:
        log.info("ws.disconnect", job_id=job_id)
    except asyncio.CancelledError:
        raise
    except Exception as e:
        log.warning("ws.error", job_id=job_id, error=str(e))
    finally:
        try:
            await ws.close()
        except Exception:
            pass


@router.get("/jobs/{job_id}/events")
async def job_sse(job_id: str) -> StreamingResponse:
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="job not found")

    async def gen():
        if job["status"] in {"done", "failed", "cancelled"}:
            yield f"data: {json.dumps({'stage': job['status'], 'percent': 1.0})}\n\n"
            return
        try:
            async for msg in subscribe(job_id):
                yield f"data: {json.dumps(msg)}\n\n"
                if msg.get("stage") in {"done", "failed", "cancelled"}:
                    break
        except asyncio.CancelledError:
            raise

    return StreamingResponse(gen(), media_type="text/event-stream")
