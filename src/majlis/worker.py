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
from majlis.transcribe import merge_results, transcribe_file

log = get_logger(__name__)


async def transcribe(ctx: dict, job_id: str) -> str:
    attempt = ctx.get("job_try", 1)
    log.info("job.start", job_id=job_id, attempt=attempt)
    update_status(job_id, JobState.PROCESSING)
    try:
        job = get_job(job_id)
        if not job:
            raise RuntimeError(f"job {job_id} not in db")
        audio = get_settings().upload_dir / job["filename"]
        if has_ffmpeg():
            chunks = split(audio, get_settings().data_dir / "chunks" / job_id)
            parts = [
                (offset, transcribe_file(p, language=job.get("language")))
                for offset, p in chunks
            ]
            result = merge_results(parts)
        else:
            result = transcribe_file(audio, language=job.get("language"))
        payload = result.to_dict()
        speakers = []
        if diarization_available():
            try:
                speakers = diarize(audio, num_speakers=job.get("num_speakers"))
            except Exception as e:
                log.warning("diarize.failed", job_id=job_id, error=str(e))
        aligned = relabel_speakers(align(result, speakers))
        payload["aligned"] = aligned_to_dict(aligned)
        update_transcript(job_id, json.dumps(payload), result.language)
        update_status(job_id, JobState.DONE)
    except Exception as e:
        log.error("job.error", job_id=job_id, error=str(e), attempt=attempt)
        update_status(job_id, JobState.FAILED, error=str(e))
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
