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

## Whisper model sizes

Numbers from a 10-minute English voice memo on an i5-1240P (CPU, int8).
Your mileage will vary. Switch with `MAJLIS_WHISPER_MODEL`.

| model    | RAM    | speed (x realtime) | WER (rough) |
|----------|--------|--------------------|-------------|
| tiny     | ~0.4 G | ~14x               | high        |
| base     | ~0.6 G | ~9x                | medium      |
| small    | ~1.4 G | ~4x                | good        |
| medium   | ~3.0 G | ~1.5x              | very good   |
| large-v3 | ~6.0 G | ~0.6x              | best        |

For a $20 VPS, `base` is the sweet spot.
