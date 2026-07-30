# SeekAI

Semantic video search — upload a video, index its transcript, search in natural language, and jump to the matching timestamp.

> Resume / learning project. Built with free, local-first tooling (no paid APIs required).

## Stack (v1)

| Layer | Tech |
|-------|------|
| Frontend | Vite + React + TypeScript + Tailwind |
| Backend | FastAPI + SQLAlchemy + Alembic |
| ASR | faster-whisper (local, CPU) |
| Embeddings | BGE-small (local) |
| Vector DB | Qdrant |
| Jobs | FIFO queue + SSE progress |

## Prerequisites

- Python 3.11+ (you have 3.13)
- Node 20+
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) — for local Qdrant *(not installed yet)*
- [FFmpeg](https://ffmpeg.org/download.html) on PATH *(not installed yet)*

## Project layout

```
SeekAI/
  backend/     # FastAPI API + processing pipeline
  frontend/    # Vite React app (added in a later step)
  docs/        # Architecture notes
  fixtures/    # Sample eval ground-truth later
```

## Current status

**Step 1 done:** backend scaffold + Docker Compose for Qdrant + config/ORM skeleton.  
**Step 2 done:** upload API + Video/Job records + visible FIFO queue positions.  
**Step 3 done:** FIFO background worker + FFmpeg mono 16 kHz WAV extract + job stage updates.  
**Step 4 done:** faster-whisper transcription + confidence filter; `GET /api/videos/{id}/transcript`.  
**Step 5 done:** overlapping chunker (30s / 10s overlap) + unit tests; `GET /api/videos/{id}/chunks`.

Pipeline now pauses at ~65% after chunking (*embeddings come next*).

```bash
cd backend
.\.venv\Scripts\activate
pip install pytest
pytest tests/test_chunker.py -v
```

Next step: BGE embeddings + Qdrant indexing.
## Quick start (backend only, for now)

```bash
# 1. Start Qdrant (needs Docker Desktop installed)
docker compose up -d

# 2. Backend venv + deps
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt

# 3. Copy env and run
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

Open http://127.0.0.1:8000/docs for the interactive API docs.
