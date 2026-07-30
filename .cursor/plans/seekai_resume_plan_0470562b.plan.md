---
name: SeekAI Resume Plan
overview: "Build SeekAI — a free, resume-ready video semantic search app: upload → local Whisper transcript → chunk/embed → Qdrant → natural-language search that jumps the player to the matching timestamp. Vite+React SPA frontend, FastAPI backend, SQLAlchemy from day one, SSE job progress, early eval. Text-first MVP; free-tier deploy after local works."
todos:
  - id: phase-1-foundation
    content: Scaffold SeekAI monorepo, Docker Qdrant, FastAPI+SQLAlchemy, upload/queue, FFmpeg, faster-whisper with confidence filter, SSE job status
    status: in_progress
  - id: phase-2-rag
    content: Overlap chunker, BGE embeddings (+ MiniLM A/B), Qdrant search, visible FIFO queue, early 5-query eval harness
    status: pending
  - id: phase-3-frontend
    content: Vite+React+Tailwind upload/library/search UI with SSE progress, queue visibility, timestamp-seeking player
    status: pending
  - id: phase-4-deploy-polish
    content: Direct R2 signed URLs, Supabase via SQLAlchemy URL swap, Vercel/Railway free deploy, expand eval to 20–30 queries
    status: pending
isProject: false
---

# SeekAI — Multimodal Video Semantic Search (Resume Plan)

## Product goal

Ship a polished demo where a recruiter can: upload a short tech talk → watch live progress → type *"database scaling"* → click a result → **video seeks to that moment**. That single loop is the resume flex (RAG + embeddings + chunking + async pipeline + system design).

**Project name:** SeekAI  
**v1 scope:** transcript/text search only (no CLIP/frames yet)  
**Budget:** $0 — open-source models locally + free-tier hosting  
**Hardware note:** Intel UHD only → CPU Whisper (`faster-whisper`); keep demo videos short (≤10–15 min, ≤100 MB). Expect ~3–5 min processing per 10-min video — UX must surface progress, not silent waits.

## Locked tech stack (all free)

| Layer | Choice | Why |
|-------|--------|-----|
| Frontend | **Vite + React + TypeScript + Tailwind** | SPA is enough (no SEO need); simpler than Next.js for a portfolio demo; deploy static to Vercel/Netlify |
| Backend | **Python + FastAPI** | Async I/O, auto `/docs`, strong for ML pipelines |
| ORM | **SQLAlchemy 2.x + Alembic** from day one | Same models for SQLite (local) and Postgres (Supabase); no raw `sqlite3` |
| ASR | **faster-whisper** (`base`, `int8`) | $0, segment timestamps on CPU |
| Embeddings | **Default: `BAAI/bge-small-en-v1.5`**; A/B vs `all-MiniLM-L6-v2` (and optional `all-mpnet-base-v2`) in Phase 2 | Better semantic quality on ~60–100 word chunks at similar CPU cost; keep MiniLM as fallback if RAM is tight |
| Vector DB | **Qdrant** (Docker local → Qdrant Cloud free 1GB) | Open-source; good interview story vs Pinecone |
| Metadata | **SQLite** local → **Supabase Postgres** via `DATABASE_URL` swap | One SQLAlchemy engine; Alembic migrations |
| Media storage | Local `./uploads` → **Cloudflare R2** | Browser plays via **presigned/direct R2 URLs** (not proxied through API) |
| Jobs | In-process **FIFO queue** (local) → **ARQ + Upstash Redis** on deploy | One Whisper job at a time on CPU, but queue is visible; no silent “second upload ignored” |
| Progress | **SSE** (`GET /api/jobs/{id}/events`) + REST snapshot | Real progress for slow CPU Whisper; polling only as SSE fallback |
| Media tools | **FFmpeg** | Mono 16kHz audio extract before Whisper |
| Deploy | **Vercel** (static FE) + **Railway/Render** (API/worker) | Free tiers; no AWS |

**Explicitly out of v1 (stretch later):** OpenAI APIs, CLIP/frame search, word-level captions, Redis locally, auth.

## Architecture

```mermaid
flowchart LR
  UI[Vite React SeekAI UI] -->|upload search| API[FastAPI]
  UI -->|SSE progress| SSE[Job events]
  API --> Queue[FIFO job queue]
  Queue --> Jobs[Worker one at a time]
  Jobs --> FF[FFmpeg audio]
  FF --> Whisper[faster-whisper]
  Whisper --> Filter[Confidence filter]
  Filter --> Chunk[Overlap chunker]
  Chunk --> Embed[BGE embeddings]
  Embed --> Qdrant[Qdrant]
  API --> Meta[(SQLAlchemy SQLite or Supabase)]
  API --> Store[Local disk or R2]
  Store -->|presigned URL| Player[Video player]
  UI -->|seek to t_start| Player
```

**Core data model per chunk (Qdrant payload):** `{ video_id, text, start_time, end_time, avg_logprob }` + vector.

**SQLAlchemy models (day one):** `Video`, `Job` (status, position, stage, progress_pct, error), `EvalQuery` (optional later). Alembic for schema; switch DB with `DATABASE_URL` only.

**Chunking:** 30s windows, 10s overlap — validated early with a ground-truth eval set (not deferred to Phase 4).

## Design decisions addressing known risks

### 1. Slow CPU Whisper → SSE + staged progress
Stages: `queued → extracting_audio → transcribing → chunking → embedding → indexing → ready|failed`.  
Emit SSE events with `{ stage, progress_pct, message, queue_position }`. UI shows a progress bar + stage label + ETA hint (“CPU transcription — often 3–5 min for a 10-min video”). REST `GET /api/jobs/{id}` remains for refresh/reconnect.

### 2. Embedding model quality
Default to **`bge-small-en-v1.5`**. In Phase 2, run the early eval set against MiniLM vs BGE (optional mpnet if machine can handle it); pick the winner for the README and keep the comparison as an interview talking point.

### 3. Bad audio / garbage ASR
Drop Whisper segments below a **confidence threshold** (use `avg_logprob` / `no_speech_prob` from faster-whisper). Configurable via env (`WHISPER_MIN_AVG_LOGPROB`, `WHISPER_MAX_NO_SPEECH_PROB`). Log how many segments were filtered. Empty-after-filter → job `failed` with a clear message.

### 4. SQLite → Supabase is not hand-waved
- SQLAlchemy models + session dependency from Phase 1  
- Alembic migrations committed in repo  
- Local: `sqlite:///./seekai.db`  
- Prod: Supabase Postgres URL  
- No dialect-specific SQL in app code  

### 5. Eval early
In Phase 2: **5 labeled queries** with ground-truth `[t_start, t_end]` on one sample video. Metric: top-1 / top-3 hit if retrieved window overlaps ground truth by ≥50%. Expand to 20–30 in Phase 4. Script: `backend/scripts/eval_search.py`.

### 6. Video serving path (locked)
- **Local:** `GET /api/videos/{id}/stream` (or static mount) for `<video src>`  
- **Prod:** upload to R2 → API returns **presigned GET URL** (or public R2 URL) → browser streams **directly from R2**  
- API never proxies full video bytes in production (latency + free-tier bandwidth)

### 7. Visible FIFO queue (not broken multi-upload UX)
- Upload always accepted → job created with `status=queued` and `queue_position`  
- Worker processes **one job at a time** (CPU reality)  
- UI library/upload view lists all jobs: position, stage, progress  
- Second video never looks “stuck/ignored” — it shows “Queued (#2)”

## Repo layout (keep lean)

```
SeekAI/
  README.md
  docker-compose.yml          # Qdrant only for local
  .env.example
  backend/
    app/                      # FastAPI, SQLAlchemy models, Alembic
    scripts/eval_search.py
    tests/
  frontend/                   # Vite + React + TS + Tailwind
  docs/architecture.md
  fixtures/                   # sample video notes + eval ground truth JSON
```

Key backend modules: `api/upload|search|videos|jobs`, `services/transcription|chunker|embeddings|vector_store|storage|queue`, `pipeline/processor.py`, `db/models.py`.

## Implementation phases

### Phase 1 — Foundation (local)
- Scaffold monorepo + Docker Qdrant
- FastAPI + **SQLAlchemy 2.x + Alembic** (`Video`, `Job`)
- Upload to disk with size/duration caps; create queued job
- FIFO in-process worker (one-at-a-time) + **SSE** job events
- FFmpeg → mono 16kHz audio
- faster-whisper segments + **confidence filter**
- Job stages + progress updates through the pipeline

### Phase 2 — RAG core + early eval
- Overlap chunker + unit tests
- Embed with BGE; A/B script vs MiniLM on eval set
- Qdrant upsert/search with payload filters
- `GET /api/search?q=...` → top-k with timestamps + score + snippet
- **5 ground-truth queries** + `eval_search.py`; fix chunking/embeddings if hits are weak
- Visible queue positions in job API responses

### Phase 3 — Frontend demo UX (Vite + React)
- Pages: Upload, Library (queue + status), Search (player + results)
- Drag-drop upload; **SSE progress** (poll fallback)
- Queue visibility for multiple uploads
- Result click → `video.currentTime = start_time`
- Brand-forward SeekAI UI (not a generic purple dashboard)
- README architecture diagram + demo script

### Phase 4 — Free-tier deploy + resume polish
- Storage adapter: local ↔ R2 with **presigned playback URLs**
- `DATABASE_URL` → Supabase; run Alembic
- Qdrant Cloud; ARQ + Upstash if worker must be separate process
- Deploy static FE (Vercel) + API/worker (Railway/Render)
- Expand eval to 20–30 queries; document free-tier limits
- Stretch only if time: frame sample + CLIP collection

## Resume / interview packaging

**One-liner:** *SeekAI — semantic video search with local Whisper + BGE embeddings in Qdrant; natural-language queries jump to the matching timestamp via a queued async indexing pipeline with live progress.*

Be ready to explain: SSE vs polling for long jobs, FIFO on CPU, confidence filtering, BGE vs MiniLM eval results, chunk overlap, Qdrant vs Pinecone, direct R2 URLs vs API proxy, SQLAlchemy dual-DB, failure modes (music, noise, non-English).

## Constraints baked into the plan

- No paid APIs or paid hosting
- Text-first; CLIP is stretch only
- Short videos for CPU Whisper; UX owns the wait
- Deploy after local happy path works
- Prefer fewer free services that work over many that break demos

## Success criteria (done when)

1. Local: upload (incl. 2nd queued video) → SSE progress → search → player jumps correctly  
2. Low-confidence garbage segments are filtered; empty transcripts fail clearly  
3. Early eval (5 queries) passes a documented hit-rate bar before Phase 3 polish  
4. Deployed: direct R2 playback + same search→seek flow on free tiers  
5. README + architecture doc + `/docs` API + chunker/eval scripts  
6. You can walk the pipeline end-to-end in an interview without hand-waving
