from majlis.transcribe import Segment, TranscriptResult, Word, merge_results


def test_merge_results_shifts_offsets():
    a = TranscriptResult(
        language="en",
        duration=5.0,
        segments=[Segment(0.0, 4.0, "hello", [Word(0.0, 1.0, "hello", 1.0)])],
    )
    b = TranscriptResult(
        language="en",
        duration=3.0,
        segments=[Segment(0.0, 2.0, "world", [Word(0.0, 1.0, "world", 1.0)])],
    )
    merged = merge_results([(0.0, a), (5.0, b)])
    assert merged.duration == 8.0
    assert merged.segments[0].start == 0.0
    assert merged.segments[1].start == 5.0
    assert merged.segments[1].words[0].start == 5.0


def test_merge_empty():
    r = merge_results([])
    assert r.segments == []
    assert r.duration == 0.0


def test_transcribe_smoke(monkeypatch, tmp_path, wav_bytes):
    """Stub the whisper model to keep the test offline-friendly."""
    from majlis import transcribe

    class FakeModel:
        def transcribe(self, path, language=None, word_timestamps=True, vad_filter=True):
            class Info:
                duration = 1.0
                language = "en"

            class FakeWord:
                def __init__(self, s, e, w):
                    self.start, self.end, self.word, self.probability = s, e, w, 0.9

            class FakeSeg:
                start = 0.0
                end = 1.0
                text = " hi there"
                words = [FakeWord(0.0, 0.5, "hi"), FakeWord(0.5, 1.0, "there")]

            return iter([FakeSeg()]), Info()

    monkeypatch.setattr(transcribe, "_get_model", lambda: FakeModel())

    audio = tmp_path / "a.wav"
    audio.write_bytes(wav_bytes)
    result = transcribe.transcribe_file(audio)
    assert result.language == "en"
    assert len(result.segments) == 1
    assert result.segments[0].text == "hi there"
    assert len(result.segments[0].words) == 2
