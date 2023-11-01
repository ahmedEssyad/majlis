def test_rejects_unknown_extension(client):
    r = client.post(
        "/jobs",
        files={"file": ("foo.txt", b"hello", "text/plain")},
    )
    assert r.status_code == 415
    assert "unsupported" in r.json()["detail"]


def test_rejects_no_extension(client):
    r = client.post(
        "/jobs",
        files={"file": ("noext", b"hello", "application/octet-stream")},
    )
    assert r.status_code == 415


def test_get_unknown_job_404(client):
    r = client.get("/jobs/nope")
    assert r.status_code == 404
