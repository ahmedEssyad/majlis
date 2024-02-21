from majlis.align import align, relabel_speakers
from majlis.diarize import SpeakerSegment
from majlis.transcribe import Segment, TranscriptResult, Word


def _word(s, e, text):
    return Word(start=s, end=e, text=text, probability=1.0)


def test_alignment_splits_by_speaker():
    transcript = TranscriptResult(
        language="en",
        duration=4.0,
        segments=[
            Segment(
                start=0.0,
                end=4.0,
                text="hi how are you",
                words=[
                    _word(0.0, 0.5, "hi "),
                    _word(0.5, 1.5, "how "),
                    _word(2.0, 3.0, "are "),
                    _word(3.0, 4.0, "you"),
                ],
            )
        ],
    )
    speakers = [
        SpeakerSegment(start=0.0, end=1.5, speaker="SPEAKER_00"),
        SpeakerSegment(start=1.6, end=4.0, speaker="SPEAKER_01"),
    ]
    aligned = relabel_speakers(align(transcript, speakers))
    assert len(aligned) == 2
    assert aligned[0].speaker == "Speaker 1"
    assert aligned[1].speaker == "Speaker 2"
    assert aligned[0].text == "hi how"
    assert aligned[1].text == "are you"


def test_alignment_no_speakers_passes_through():
    transcript = TranscriptResult(
        language="en",
        duration=1.0,
        segments=[Segment(0.0, 1.0, "hello", [_word(0.0, 1.0, "hello")])],
    )
    aligned = relabel_speakers(align(transcript, []))
    assert len(aligned) == 1
    assert aligned[0].speaker is None
