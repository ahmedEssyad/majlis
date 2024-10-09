# majlis

Self-hosted transcription with speaker diarization. Whisper + pyannote,
glued together with FastAPI, Redis, and a tiny htmx UI. Runs on a $20 VPS.

```
┌────────┐   POST /jobs   ┌────────┐   arq    ┌─────────┐
│ client │ ─────────────▶ │  api   │ ───────▶ │ worker  │
└────────┘                │ (fastapi) │       │ whisper │
     ▲                    └────┬───┘          │ pyannote │
     │                         │              └────┬────┘
     │  WebSocket /ws          │  pubsub           │
     └──────────  Redis  ──────┴───────────────────┘
                  │
                  ▼
              SQLite (jobs + transcripts)
```

## Quick start

```bash
cp .env.example .env  # set MAJLIS_HF_TOKEN if you want speaker labels
docker compose up --build
open http://localhost:8000
```

Drop in a `.wav`, `.mp3`, `.m4a`, or `.flac`. Watch the progress bar fill.
Get back a speaker-labeled transcript with timestamps. Export to SRT,
VTT, or plain text.

## API

| method | path                       | what                          |
|--------|----------------------------|-------------------------------|
| POST   | `/jobs`                    | upload audio, returns job id  |
| GET    | `/jobs`                    | list jobs                     |
| GET    | `/jobs/{id}`               | job status + transcript JSON  |
| POST   | `/jobs/{id}/cancel`        | cancel queued/running job     |
| GET    | `/jobs/{id}/ws`            | WebSocket progress stream     |
| GET    | `/jobs/{id}/events`        | SSE progress fallback         |
| GET    | `/jobs/{id}/export.srt`    | SubRip export                 |
| GET    | `/jobs/{id}/export.vtt`    | WebVTT export                 |
| GET    | `/jobs/{id}/export.txt`    | speaker-grouped plain text    |

`POST /jobs` query params: `language` (ISO code, omit for autodetect),
`num_speakers` (hint, omit for auto).

## Job lifecycle

```
queued → processing → done
                    ↘ failed (retried up to 3x with backoff)
       ↘ cancelled
```

State is persisted to SQLite and survives restarts.

## Whisper model sizes

Numbers from a 10-minute English voice memo on an i5-1240P (CPU, int8).
Switch with `MAJLIS_WHISPER_MODEL`.

| model    | RAM    | speed (x realtime) | WER (rough) |
|----------|--------|--------------------|-------------|
| tiny     | ~0.4 G | ~14x               | high        |
| base     | ~0.6 G | ~9x                | medium      |
| small    | ~1.4 G | ~4x                | good        |
| medium   | ~3.0 G | ~1.5x              | very good   |
| large-v3 | ~6.0 G | ~0.6x              | best        |

For a $20 VPS, `base` is the sweet spot.

## Diarization

Uses [`pyannote/speaker-diarization-3.1`](https://huggingface.co/pyannote/speaker-diarization-3.1).
Accept the model's terms on huggingface.co, mint a token, and pass it as
`MAJLIS_HF_TOKEN`. Without a token, transcription still works — speakers
are just left unlabeled.

Speakers come back as `Speaker 1`, `Speaker 2`, ... in the order they
first speak.

## Realtime progress

Both endpoints emit:

```json
{"job_id": "...", "stage": "transcribing", "percent": 0.42}
```

Stages: `processing`, `transcribing`, `diarizing`, `aligning`, `done`,
`failed`. The `done` event also carries `result.aligned` so the client
doesn't need to refetch.

## Configuration

All env vars are prefixed with `MAJLIS_`. See `src/majlis/settings.py`.

| var                       | default                  |
|---------------------------|--------------------------|
| `MAJLIS_DATA_DIR`         | `./data`                 |
| `MAJLIS_REDIS_URL`        | `redis://localhost:6379/0` |
| `MAJLIS_WHISPER_MODEL`    | `base`                   |
| `MAJLIS_WHISPER_DEVICE`   | `cpu`                    |
| `MAJLIS_HF_TOKEN`         | unset                    |
| `MAJLIS_LOG_LEVEL`        | `INFO`                   |

## Development

```bash
pip install -e '.[dev]'
pytest
ruff check .
```

## What's next

- GPU compute type defaults
- Per-job Whisper model override
- Speaker name editing in the UI
- Webhook on job completion
- S3-compatible storage backend (the protocol is already there)
