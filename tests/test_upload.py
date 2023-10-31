def test_upload_creates_job(client, wav_bytes):
    r = client.post(
        "/jobs",
        files={"file": ("clip.wav", wav_bytes, "audio/wav")},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "queued"
    assert body["filename"].endswith(".wav")
    assert "id" in body

    got = client.get(f"/jobs/{body['id']}")
    assert got.status_code == 200
    assert got.json()["id"] == body["id"]


def test_list_jobs_returns_recent(client, wav_bytes):
    for _ in range(3):
        client.post("/jobs", files={"file": ("a.wav", wav_bytes, "audio/wav")})
    r = client.get("/jobs")
    assert r.status_code == 200
    assert len(r.json()["items"]) == 3
