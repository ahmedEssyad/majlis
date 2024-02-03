from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from majlis.diarize import SpeakerSegment
from majlis.transcribe import TranscriptResult, Word


@dataclass
class AlignedWord:
    start: float
    end: float
    text: str
    speaker: str | None


@dataclass
class AlignedSegment:
    start: float
    end: float
    speaker: str | None
    text: str
    words: list[AlignedWord]


def _speaker_at(t: float, segs: list[SpeakerSegment]) -> str | None:
    # pick the diarization segment with the largest overlap around t
    best: SpeakerSegment | None = None
    for s in segs:
        if s.start <= t <= s.end:
            return s.speaker
        # otherwise track the nearest
        if best is None or abs(((s.start + s.end) / 2) - t) < abs(
            ((best.start + best.end) / 2) - t
        ):
            best = s
    return best.speaker if best else None


def align(transcript: TranscriptResult, speakers: list[SpeakerSegment]) -> list[AlignedSegment]:
    aligned: list[AlignedSegment] = []
    for seg in transcript.segments:
        words: list[AlignedWord] = []
        for w in seg.words:
            mid = (w.start + w.end) / 2
            sp = _speaker_at(mid, speakers) if speakers else None
            words.append(AlignedWord(start=w.start, end=w.end, text=w.text, speaker=sp))
        # split segment by speaker runs
        if not words:
            mid = (seg.start + seg.end) / 2
            sp = _speaker_at(mid, speakers) if speakers else None
            aligned.append(AlignedSegment(seg.start, seg.end, sp, seg.text, []))
            continue
        run: list[AlignedWord] = [words[0]]
        for w in words[1:]:
            if w.speaker == run[-1].speaker:
                run.append(w)
            else:
                aligned.append(_collapse(run))
                run = [w]
        aligned.append(_collapse(run))
    return aligned


def _collapse(run: list[AlignedWord]) -> AlignedSegment:
    text = "".join(w.text for w in run).strip()
    return AlignedSegment(
        start=run[0].start,
        end=run[-1].end,
        speaker=run[0].speaker,
        text=text,
        words=run,
    )


def relabel_speakers(segs: list[AlignedSegment]) -> list[AlignedSegment]:
    """Replace raw labels (SPEAKER_00 ...) with 'Speaker 1', 'Speaker 2', ...
    in order of first appearance."""
    mapping: dict[str, str] = {}
    out: list[AlignedSegment] = []
    for s in segs:
        if s.speaker and s.speaker not in mapping:
            mapping[s.speaker] = f"Speaker {len(mapping) + 1}"
        new_speaker = mapping.get(s.speaker) if s.speaker else None
        new_words = [
            AlignedWord(
                start=w.start,
                end=w.end,
                text=w.text,
                speaker=mapping.get(w.speaker) if w.speaker else None,
            )
            for w in s.words
        ]
        out.append(
            AlignedSegment(
                start=s.start,
                end=s.end,
                speaker=new_speaker,
                text=s.text,
                words=new_words,
            )
        )
    return out


def to_dict(segs: list[AlignedSegment]) -> list[dict[str, Any]]:
    return [
        {
            "start": s.start,
            "end": s.end,
            "speaker": s.speaker,
            "text": s.text,
            "words": [
                {"start": w.start, "end": w.end, "text": w.text, "speaker": w.speaker}
                for w in s.words
            ],
        }
        for s in segs
    ]


# kept for type checkers
_ = Word
