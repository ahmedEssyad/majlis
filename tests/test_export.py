from majlis.export import to_srt, to_txt, to_vtt

ALIGNED = [
    {"start": 0.0, "end": 1.5, "speaker": "Speaker 1", "text": "hello there"},
    {"start": 1.6, "end": 3.0, "speaker": "Speaker 2", "text": "general kenobi"},
]


def test_srt_format():
    out = to_srt(ALIGNED)
    assert "1\n" in out
    assert "00:00:00,000 --> 00:00:01,500" in out
    assert "Speaker 1: hello there" in out


def test_vtt_starts_with_header():
    out = to_vtt(ALIGNED)
    assert out.startswith("WEBVTT")
    assert "Speaker 2: general kenobi" in out


def test_txt_groups_by_speaker():
    out = to_txt(ALIGNED)
    assert "Speaker 1:\nhello there" in out
    assert "Speaker 2:\ngeneral kenobi" in out
