from __future__ import annotations

from arq.connections import RedisSettings

from majlis.logging import configure_logging
from majlis.settings import get_settings


async def transcribe(ctx: dict, job_id: str) -> str:
    # placeholder; real pipeline lands in later commits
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
