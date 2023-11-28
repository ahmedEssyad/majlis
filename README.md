# majlis

Self-hosted transcription with speaker diarization. Whisper + pyannote, glued together.

## Job lifecycle

```
queued → processing → done
                    ↘ failed (retried up to 3x with backoff)
       ↘ cancelled
```

- `POST /jobs` — upload audio (wav/mp3/m4a/flac), returns `{id, status: queued}`
- `GET /jobs/{id}` — poll for status and result
- `GET /jobs` — paginated list, newest first
- `POST /jobs/{id}/cancel` — cancel queued or in-flight job

State transitions are persisted to SQLite and survive restarts. The worker
picks queued jobs off Redis via Arq.
