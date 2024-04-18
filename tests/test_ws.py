def test_ws_404_for_unknown_job(client):
    with client.websocket_connect("/jobs/does-not-exist/ws") as ws:
        msg = ws.receive_text()
        assert "job not found" in msg


def test_ws_emits_state_for_terminal_job(client, wav_bytes, monkeypatch):
    """If the job is already done, the ws sends one event and closes."""
    r = client.post("/jobs", files={"file": ("a.wav", wav_bytes, "audio/wav")})
    job_id = r.json()["id"]

    from majlis.repo import update_status
    from majlis.states import JobState

    update_status(job_id, JobState.DONE)

    with client.websocket_connect(f"/jobs/{job_id}/ws") as ws:
        msg = ws.receive_json()
        assert msg["stage"] == "done"
        assert msg["percent"] == 1.0
