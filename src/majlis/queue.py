from __future__ import annotations

from arq import create_pool
from arq.connections import ArqRedis, RedisSettings

from majlis.settings import get_settings

_pool: ArqRedis | None = None


async def get_pool() -> ArqRedis:
    global _pool
    if _pool is None:
        _pool = await create_pool(RedisSettings.from_dsn(get_settings().redis_url))
    return _pool


async def enqueue_transcription(job_id: str) -> None:
    pool = await get_pool()
    await pool.enqueue_job("transcribe", job_id, _job_id=f"transcribe:{job_id}")


async def cancel(job_id: str) -> bool:
    pool = await get_pool()
    return bool(await pool.zrem("arq:queue", f"transcribe:{job_id}"))
