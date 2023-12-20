from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from majlis.logging import get_logger

log = get_logger(__name__)

CHUNK_SECONDS = 600  # 10 minutes


def has_ffmpeg() -> bool:
    return shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None


def probe_duration(audio: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(audio),
        ],
        text=True,
    )
    return float(out.strip())


def split(audio: Path, out_dir: Path, chunk_seconds: int = CHUNK_SECONDS) -> list[tuple[float, Path]]:
    """Split audio into chunks. Returns list of (start_offset, chunk_path)."""
    duration = probe_duration(audio)
    if duration <= chunk_seconds:
        return [(0.0, audio)]
    out_dir.mkdir(parents=True, exist_ok=True)
    chunks: list[tuple[float, Path]] = []
    start = 0.0
    idx = 0
    while start < duration:
        out = out_dir / f"chunk_{idx:04d}.wav"
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-ss", str(start), "-t", str(chunk_seconds),
                "-i", str(audio),
                "-ac", "1", "-ar", "16000",
                str(out),
            ],
            check=True,
        )
        chunks.append((start, out))
        start += chunk_seconds
        idx += 1
    log.info("audio.split", chunks=len(chunks), duration=duration)
    return chunks
