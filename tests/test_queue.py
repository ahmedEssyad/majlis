import pytest

from majlis.states import JobState


@pytest.mark.asyncio
async def test_worker_marks_job_done(monkeypatch, client, wav_bytes):
    r = client.post("/jobs", files={"file": ("a.wav", wav_bytes, "audio/wav")})
    job_id = r.json()["id"]

    from majlis import worker

    await worker.transcribe({"job_try": 1}, job_id)

    got = client.get(f"/jobs/{job_id}").json()
    assert got["status"] == JobState.DONE.value


def test_cancel_unknown_job_404(client):
    r = client.post("/jobs/nope/cancel")
    assert r.status_code == 404
