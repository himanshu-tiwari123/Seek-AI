# SeekAI

Semantic video search — upload a video, index its transcript, search in natural language, and jump to the matching timestamp.

> Built with free, local-first tooling (no paid APIs required).

## Stack (v1)

| Layer | Tech |
|-------|------|
| Frontend | Vite + React + TypeScript + Tailwind |
| Backend | FastAPI + SQLAlchemy |
| ASR | faster-whisper (local, CPU) |
| Embeddings | BGE-small (local) |
| Vector DB | **Qdrant Cloud free tier** (no Docker needed) |
| Jobs | FIFO queue + polling progress UI |

## Prerequisites

- Python 3.11+
- Node 20+
- FFmpeg on PATH
- Free [Qdrant Cloud](https://cloud.qdrant.io) cluster (URL + API key)

## Qdrant Cloud setup (free)

1. Sign up at https://cloud.qdrant.io  
2. Create a free cluster  
3. Copy **Cluster URL** and **API key** into `backend/.env`:

```env
QDRANT_URL=https://xxxxx.aws.cloud.qdrant.io:6333
QDRANT_API_KEY=your_key_here
QDRANT_COLLECTION=seekai_chunks
```

## Run locally

**Terminal 1 — API**

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000
```

**Terminal 2 — UI**

```powershell
cd frontend
npm install
npm run dev
```

Open http://127.0.0.1:5173  

Flow: **Upload** → watch progress → **Library** → **Search** → click a result → player seeks.

## Current status

**Backend pipeline:** upload → extract → Whisper → chunk → BGE embed → Qdrant → ready → search  
**Frontend:** Home, Upload, Library, Search + timestamp seek player  
**Eval:** `fixtures/` + `backend/scripts/eval_search.py`

## Git commit

```powershell
git add .
git commit -m "Add SeekAI Vite React UI with upload library and seek-to-timestamp search"
git push origin main
```


## Image Screenshots

<img width="1919" height="1079" alt="Screenshot 2026-07-31 165435" src="https://github.com/user-attachments/assets/50aa903a-3294-4d5b-93ac-368c4adaad4b" />

<img width="1919" height="1079" alt="Screenshot 2026-07-31 165446" src="https://github.com/user-attachments/assets/b3764076-1da6-4e57-8df6-1ae07d4b12f4" />

<img width="1902" height="1078" alt="Screenshot 2026-07-31 165425" src="https://github.com/user-attachments/assets/1ed38c7d-d7a0-44ed-b451-9fb4ba7bd899" />

<img width="1916" height="1079" alt="Screenshot 2026-07-31 165405" src="https://github.com/user-attachments/assets/9f6884b0-26cb-4d5a-adeb-d6aee1535d0c" />



