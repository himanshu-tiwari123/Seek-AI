from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Job, JobStage, JobStatus, Video


def refresh_queue_positions(db: Session) -> None:
    """
    Assign 1-based positions to jobs waiting in queue (oldest first).
    Processing/ready/failed jobs get queue_position = None.
    """
    waiting = db.scalars(
        select(Job)
        .where(Job.status == JobStatus.queued)
        .order_by(Job.created_at.asc())
    ).all()

    for index, job in enumerate(waiting, start=1):
        job.queue_position = index
        job.message = f"Queued (#{index})" if index > 1 else "Queued (#1) — next up"

    # Clear position on anything no longer queued
    others = db.scalars(
        select(Job).where(Job.status != JobStatus.queued)
    ).all()
    for job in others:
        if job.queue_position is not None:
            job.queue_position = None

    db.flush()


def enqueue_job(db: Session, video: Video) -> Job:
    """Create a queued job for a video and refresh visible queue positions."""
    job = Job(
        video_id=video.id,
        status=JobStatus.queued,
        stage=JobStage.queued,
        progress_pct=0,
        message="Queued",
    )
    db.add(job)
    db.flush()
    refresh_queue_positions(db)
    return job


def claim_next_job(db: Session) -> Job | None:
    """
    Atomically claim the oldest queued job for processing (FIFO, one at a time).
    Returns None if the queue is empty.
    """
    job = db.scalars(
        select(Job)
        .where(Job.status == JobStatus.queued)
        .order_by(Job.created_at.asc())
        .limit(1)
    ).first()
    if job is None:
        return None

    job.status = JobStatus.processing
    job.stage = JobStage.extracting_audio
    job.progress_pct = 5
    job.queue_position = None
    job.message = "Starting audio extraction…"
    job.error = None
    db.flush()
    refresh_queue_positions(db)
    return job


def update_job(
    db: Session,
    job: Job,
    *,
    status: JobStatus | None = None,
    stage: JobStage | None = None,
    progress_pct: int | None = None,
    message: str | None = None,
    error: str | None = None,
) -> None:
    if status is not None:
        job.status = status
    if stage is not None:
        job.stage = stage
    if progress_pct is not None:
        job.progress_pct = progress_pct
    if message is not None:
        job.message = message
    if error is not None:
        job.error = error
    db.flush()


def list_jobs(db: Session) -> list[Job]:
    return list(db.scalars(select(Job).order_by(Job.created_at.desc())).all())


def get_job(db: Session, job_id: str) -> Job | None:
    return db.get(Job, job_id)
