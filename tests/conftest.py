import os
import tempfile
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _isolate_data_dir(monkeypatch):
    tmp = Path(tempfile.mkdtemp(prefix="majlis-test-"))
    monkeypatch.setenv("MAJLIS_DATA_DIR", str(tmp))
    monkeypatch.setenv("MAJLIS_UPLOAD_DIR", str(tmp / "uploads"))
    monkeypatch.setenv("MAJLIS_DB_PATH", str(tmp / "majlis.db"))
    # Reset cached settings.
    import majlis.settings as s

    s._settings = None
    yield
    s._settings = None


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from majlis.app import create_app

    return TestClient(create_app())


@pytest.fixture
def wav_bytes() -> bytes:
    # minimal valid WAV header + 1 sample of silence
    import struct
    sample_rate = 8000
    n = 8000  # 1 second
    data = b"\x00\x00" * n
    header = b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVE"
    fmt = b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, sample_rate, sample_rate * 2, 2, 16)
    chunk = b"data" + struct.pack("<I", len(data)) + data
    return header + fmt + chunk
