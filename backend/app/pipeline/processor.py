"""Pipeline orchestration — runs one FIFO job at a time."""

from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path

from app.db.models import Job, JobStage, JobStatus, Video
from app.db.session import SessionLocal
from app.services import audio as audio_service
from app.services import chunker as chunker_service
from app.services import embeddings as embeddings_service
from app.services import queue as queue_service
from app.services import transcription as transcription_service
from app.services import vector_store as vector_store_service

logger = logging.getLogger(__name__)


def process_job(job_id: str) -> None:
    """Run the current pipeline stages for one job (blocking; call via to_thread)."""
    db = SessionLocal()
    try:
        job = db.get(Job, job_id)
        if job is None:
            return

        video = db.get(Video, job.video_id)
        if video is None:
            queue_service.update_job(
                db,
                job,
                status=JobStatus.failed,
                stage=JobStage.failed,
                progress_pct=100,
                message="Failed",
                error="Video record missing",
            )
            db.commit()
            return

        media_path = Path(video.storage_path)
        try:
            # --- Stage: extracting_audio ---
            queue_service.update_job(
                db,
                job,
                stage=JobStage.extracting_audio,
                progress_pct=10,
                message="Probing media duration…",
            )
            db.commit()

            duration = audio_service.probe_duration_seconds(media_path)
            audio_service.enforce_duration_limit(duration)
            video.duration_seconds = duration

            queue_service.update_job(
                db,
                job,
                progress_pct=20,
                message="Extracting mono 16 kHz WAV…",
            )
            db.commit()

            wav_path = audio_service.extract_mono_wav(media_path)
            video.audio_path = str(wav_path)
            db.commit()
            logger.info("Job %s audio ready at %s", job_id, wav_path)

            # --- Stage: transcribing ---
            queue_service.update_job(
                db,
                job,
                stage=JobStage.transcribing,
                progress_pct=35,
                message="Transcribing with Whisper (CPU — may take a few minutes)…",
            )
            db.commit()

            segments, stats = transcription_service.transcribe_wav(wav_path)
            video.transcript_json = json.dumps(
                [s.to_dict() for s in segments],
                ensure_ascii=False,
            )
            db.commit()
            logger.info("Job %s transcript ready: %s", job_id, stats)

            # --- Stage: chunking ---
            queue_service.update_job(
                db,
                job,
                stage=JobStage.chunking,
                progress_pct=55,
                message="Building overlapping transcript chunks…",
            )
            db.commit()

            chunks = chunker_service.chunk_transcript([s.to_dict() for s in segments])
            chunk_dicts = [c.to_dict() for c in chunks]
            video.chunks_json = json.dumps(chunk_dicts, ensure_ascii=False)
            db.commit()
            logger.info("Job %s chunks ready: %s", job_id, len(chunks))

            # --- Stage: embedding ---
            queue_service.update_job(
                db,
                job,
                stage=JobStage.embedding,
                progress_pct=75,
                message="Embedding chunks (BGE — first run downloads the model)…",
            )
            db.commit()

            vectors = embeddings_service.embed_passages([c.text for c in chunks])

            # --- Stage: indexing ---
            queue_service.update_job(
                db,
                job,
                stage=JobStage.indexing,
                progress_pct=90,
                message="Upserting vectors to Qdrant…",
            )
            db.commit()

            count = vector_store_service.upsert_chunks(
                video_id=video.id,
                chunks=chunk_dicts,
                vectors=vectors,
            )

            queue_service.update_job(
                db,
                job,
                status=JobStatus.ready,
                stage=JobStage.ready,
                progress_pct=100,
                message=f"Ready — indexed {count} chunks",
                error=None,
            )
            db.commit()
            logger.info("Job %s ready (%s vectors)", job_id, count)

        except audio_service.AudioExtractionError as exc:
            queue_service.update_job(
                db,
                job,
                status=JobStatus.failed,
                stage=JobStage.failed,
                progress_pct=100,
                message="Audio extraction failed",
                error=str(exc),
            )
            db.commit()
            logger.warning("Job %s audio failed: %s", job_id, exc)
        except transcription_service.TranscriptionError as exc:
            queue_service.update_job(
                db,
                job,
                status=JobStatus.failed,
                stage=JobStage.failed,
                progress_pct=100,
                message="Transcription failed",
                error=str(exc),
            )
            db.commit()
            logger.warning("Job %s transcription failed: %s", job_id, exc)
        except chunker_service.ChunkingError as exc:
            queue_service.update_job(
                db,
                job,
                status=JobStatus.failed,
                stage=JobStage.failed,
                progress_pct=100,
                message="Chunking failed",
                error=str(exc),
            )
            db.commit()
            logger.warning("Job %s chunking failed: %s", job_id, exc)
        except embeddings_service.EmbeddingError as exc:
            queue_service.update_job(
                db,
                job,
                status=JobStatus.failed,
                stage=JobStage.failed,
                progress_pct=100,
                message="Embedding failed",
                error=str(exc),
            )
            db.commit()
            logger.warning("Job %s embedding failed: %s", job_id, exc)
        except vector_store_service.VectorStoreError as exc:
            queue_service.update_job(
                db,
                job,
                status=JobStatus.failed,
                stage=JobStage.failed,
                progress_pct=100,
                message="Vector indexing failed",
                error=str(exc),
            )
            db.commit()
            logger.warning("Job %s vector store failed: %s", job_id, exc)
        except Exception as exc:  # noqa: BLE001 — surface unexpected errors on the job
            queue_service.update_job(
                db,
                job,
                status=JobStatus.failed,
                stage=JobStage.failed,
                progress_pct=100,
                message="Unexpected pipeline error",
                error=str(exc),
            )
            db.commit()
            logger.exception("Job %s crashed", job_id)

    finally:
        db.close()


class JobWorker:
    """Background FIFO worker: claim one queued job, process, repeat."""

    def __init__(self, poll_seconds: float = 1.0) -> None:
        self.poll_seconds = poll_seconds
        self._task: asyncio.Task | None = None
        self._stop = asyncio.Event()

    async def start(self) -> None:
        if self._task and not self._task.done():
            return
        self._stop.clear()
        self._task = asyncio.create_task(self._loop(), name="seekai-job-worker")
        logger.info("Job worker started")

    async def stop(self) -> None:
        self._stop.set()
        if self._task:
            await self._task
            self._task = None
        logger.info("Job worker stopped")

    async def _loop(self) -> None:
        while not self._stop.is_set():
            job_id = await asyncio.to_thread(self._claim)
            if job_id is None:
                try:
                    await asyncio.wait_for(self._stop.wait(), timeout=self.poll_seconds)
                except TimeoutError:
                    pass
                continue

            await asyncio.to_thread(process_job, job_id)

    def _claim(self) -> str | None:
        db = SessionLocal()
        try:
            job = queue_service.claim_next_job(db)
            if job is None:
                db.rollback()
                return None
            job_id = job.id
            db.commit()
            return job_id
        finally:
            db.close()


worker = JobWorker()
