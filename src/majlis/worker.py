from __future__ import annotations

from arq.connections import RedisSettings

from majlis.logging import configure_logging, get_logger
from majlis.repo import update_status
from majlis.settings import get_settings
from majlis.states import JobState

log = get_logger(__name__)


async def transcribe(ctx: dict, job_id: str) -> str:
    log.info("job.start", job_id=job_id)
    update_status(job_id, JobState.PROCESSING)
    # real pipeline lands in later commits
    update_status(job_id, JobState.DONE)
    log.info("job.done", job_id=job_id)
    return job_id


async def startup(ctx: dict) -> None:
    configure_logging()


async def shutdown(ctx: dict) -> None:
    pass


def _redis_settings() -> RedisSettings:
    return RedisSettings.from_dsn(get_settings().redis_url)


class WorkerSettings:
    functions = [transcribe]
    on_startup = startup
    on_shutdown = shutdown
    redis_settings = _redis_settings()
    max_jobs = 2
    job_timeout = 60 * 60
