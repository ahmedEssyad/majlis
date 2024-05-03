from __future__ import annotations

from arq.connections import RedisSettings

import json

from majlis.logging import configure_logging, get_logger
from majlis.repo import get_job, update_status, update_transcript
from majlis.settings import get_settings
from majlis.states import JobState
from majlis.align import align, relabel_speakers, to_dict as aligned_to_dict
from majlis.audio import has_ffmpeg, split
from majlis.diarize import diarization_available, diarize
from majlis.progress import ProgressEmitter
from majlis.transcribe import merge_results, transcribe_file

log = get_logger(__name__)


async def transcribe(ctx: dict, job_id: str) -> str:
    attempt = ctx.get("job_try", 1)
    log.info("job.start", job_id=job_id, attempt=attempt)
    update_status(job_id, JobState.PROCESSING)
    progress = ProgressEmitter(job_id)
    progress.emit("processing", 0.0)
    try:
        job = get_job(job_id)
        if not job:
            raise RuntimeError(f"job {job_id} not in db")
        audio = get_settings().upload_dir / job["filename"]
        progress.emit("transcribing", 0.05)
        if has_ffmpeg():
            chunks = split(audio, get_settings().data_dir / "chunks" / job_id)
            parts = []
            n = len(chunks)
            for i, (offset, p) in enumerate(chunks):
                parts.append((offset, transcribe_file(p, language=job.get("language"))))
                progress.emit("transcribing", 0.05 + 0.6 * ((i + 1) / n))
            result = merge_results(parts)
        else:
            result = transcribe_file(audio, language=job.get("language"))
            progress.emit("transcribing", 0.65)
        payload = result.to_dict()
        speakers = []
        if diarization_available():
            progress.emit("diarizing", 0.7)
            try:
                speakers = diarize(audio, num_speakers=job.get("num_speakers"))
            except Exception as e:
                log.warning("diarize.failed", job_id=job_id, error=str(e))
        progress.emit("aligning", 0.9)
        aligned = relabel_speakers(align(result, speakers))
        payload["aligned"] = aligned_to_dict(aligned)
        update_transcript(job_id, json.dumps(payload), result.language)
        update_status(job_id, JobState.DONE)
        progress.final(payload)
    except Exception as e:
        log.error("job.error", job_id=job_id, error=str(e), attempt=attempt)
        update_status(job_id, JobState.FAILED, error=str(e))
        progress.fail(str(e))
        raise
    log.info("job.done", job_id=job_id)
    return job_id


async def startup(ctx: dict) -> None:
    configure_logging()


async def shutdown(ctx: dict) -> None:
    pass


def _redis_settings() -> RedisSettings:
    return RedisSettings.from_dsn(get_settings().redis_url)


def _backoff(job_try: int) -> float:
    # 30s, 60s, 120s — capped
    return min(30 * (2 ** (job_try - 1)), 600)


class WorkerSettings:
    functions = [transcribe]
    on_startup = startup
    on_shutdown = shutdown
    redis_settings = _redis_settings()
    max_jobs = 2
    job_timeout = 60 * 60
    max_tries = 3
    retry_jobs = True

    @staticmethod
    async def on_job_start(ctx: dict) -> None:
        pass

    @staticmethod
    def get_retry_delay(job_try: int) -> float:
        return _backoff(job_try)
