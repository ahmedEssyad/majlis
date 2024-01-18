from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from majlis.logging import get_logger
from majlis.settings import get_settings

log = get_logger(__name__)


@dataclass
class SpeakerSegment:
    start: float
    end: float
    speaker: str  # raw label, eg SPEAKER_00


_pipeline = None


def _get_pipeline():
    global _pipeline
    if _pipeline is None:
        from pyannote.audio import Pipeline

        s = get_settings()
        if not s.hf_token:
            raise RuntimeError(
                "MAJLIS_HF_TOKEN is required for diarization "
                "(accept the model's terms on huggingface.co)"
            )
        log.info("diarize.load")
        _pipeline = Pipeline.from_pretrained(
            "pyannote/speaker-diarization-3.1",
            use_auth_token=s.hf_token,
        )
    return _pipeline


def diarization_available() -> bool:
    s = get_settings()
    return s.enable_diarization and bool(s.hf_token)


def diarize(audio: Path, *, num_speakers: int | None = None) -> list[SpeakerSegment]:
    pipe = _get_pipeline()
    kwargs = {}
    if num_speakers is not None:
        kwargs["num_speakers"] = num_speakers
    annotation = pipe(str(audio), **kwargs)
    out: list[SpeakerSegment] = []
    for turn, _, speaker in annotation.itertracks(yield_label=True):
        out.append(SpeakerSegment(start=turn.start, end=turn.end, speaker=speaker))
    return out
