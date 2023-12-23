from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from majlis.logging import get_logger
from majlis.settings import get_settings

log = get_logger(__name__)


@dataclass
class Word:
    start: float
    end: float
    text: str
    probability: float = 0.0


@dataclass
class Segment:
    start: float
    end: float
    text: str
    words: list[Word]

    def to_dict(self) -> dict[str, Any]:
        return {
            "start": self.start,
            "end": self.end,
            "text": self.text,
            "words": [asdict(w) for w in self.words],
        }


@dataclass
class TranscriptResult:
    language: str
    duration: float
    segments: list[Segment]

    def to_dict(self) -> dict[str, Any]:
        return {
            "language": self.language,
            "duration": self.duration,
            "segments": [s.to_dict() for s in self.segments],
        }


_model = None


def _get_model():
    global _model
    if _model is None:
        from faster_whisper import WhisperModel

        s = get_settings()
        log.info("whisper.load", model=s.whisper_model, device=s.whisper_device)
        _model = WhisperModel(
            s.whisper_model,
            device=s.whisper_device,
            compute_type=s.whisper_compute_type,
        )
    return _model


def _shift(seg: Segment, offset: float) -> Segment:
    return Segment(
        start=seg.start + offset,
        end=seg.end + offset,
        text=seg.text,
        words=[
            Word(start=w.start + offset, end=w.end + offset, text=w.text, probability=w.probability)
            for w in seg.words
        ],
    )


def merge_results(parts: list[tuple[float, "TranscriptResult"]]) -> "TranscriptResult":
    if not parts:
        return TranscriptResult(language="", duration=0.0, segments=[])
    language = parts[0][1].language
    segments: list[Segment] = []
    duration = 0.0
    for offset, r in parts:
        for s in r.segments:
            segments.append(_shift(s, offset))
        duration = max(duration, offset + r.duration)
    return TranscriptResult(language=language, duration=duration, segments=segments)


def transcribe_file(
    audio: Path,
    *,
    language: str | None = None,
    on_progress=None,
) -> TranscriptResult:
    model = _get_model()
    segments_iter, info = model.transcribe(
        str(audio),
        language=language,
        word_timestamps=True,
        vad_filter=True,
    )
    segments: list[Segment] = []
    for seg in segments_iter:
        words = [
            Word(start=w.start, end=w.end, text=w.word, probability=getattr(w, "probability", 0.0))
            for w in (seg.words or [])
        ]
        segments.append(
            Segment(start=seg.start, end=seg.end, text=seg.text.strip(), words=words)
        )
        if on_progress and info.duration:
            on_progress(min(seg.end / info.duration, 1.0))
    return TranscriptResult(
        language=info.language,
        duration=info.duration,
        segments=segments,
    )
