import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Job, Video
from app.db.session import get_db
from app.models.schemas import (
    ChunkOut,
    ChunksOut,
    JobOut,
    TranscriptOut,
    TranscriptSegmentOut,
    VideoOut,
    VideoWithJob,
)
from app.services import queue as queue_service

router = APIRouter(prefix="/videos", tags=["videos"])


@router.get("", response_model=list[VideoOut])
def list_videos(db: Session = Depends(get_db)) -> list[VideoOut]:
    rows = db.scalars(select(Video).order_by(Video.created_at.desc())).all()
    return [VideoOut.model_validate(v) for v in rows]


@router.get("/library", response_model=list[VideoWithJob])
def list_library(db: Session = Depends(get_db)) -> list[VideoWithJob]:
    """Videos with their latest job — used by the library UI."""
    queue_service.refresh_queue_positions(db)
    db.commit()
    videos = db.scalars(select(Video).order_by(Video.created_at.desc())).all()
    items: list[VideoWithJob] = []
    for video in videos:
        job = db.scalars(
            select(Job)
            .where(Job.video_id == video.id)
            .order_by(Job.created_at.desc())
            .limit(1)
        ).first()
        items.append(
            VideoWithJob(
                **VideoOut.model_validate(video).model_dump(),
                job=JobOut.model_validate(job) if job else None,
            )
        )
    return items


@router.get("/{video_id}/media")
def stream_media(video_id: str, db: Session = Depends(get_db)) -> FileResponse:
    """Stream original uploaded media for the player (local disk)."""
    video = db.get(Video, video_id)
    if video is None:
        raise HTTPException(status_code=404, detail="Video not found")
    path = Path(video.storage_path)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Media file missing on disk")
    media_type = video.content_type or "application/octet-stream"
    return FileResponse(
        path,
        media_type=media_type,
        filename=video.original_filename,
        content_disposition_type="inline",
    )


@router.get("/{video_id}", response_model=VideoOut)
def get_video(video_id: str, db: Session = Depends(get_db)) -> VideoOut:
    video = db.get(Video, video_id)
    if video is None:
        raise HTTPException(status_code=404, detail="Video not found")
    return VideoOut.model_validate(video)


@router.get("/{video_id}/transcript", response_model=TranscriptOut)
def get_transcript(video_id: str, db: Session = Depends(get_db)) -> TranscriptOut:
    video = db.get(Video, video_id)
    if video is None:
        raise HTTPException(status_code=404, detail="Video not found")
    if not video.transcript_json:
        raise HTTPException(
            status_code=404,
            detail="Transcript not ready yet (still processing or failed)",
        )

    raw = json.loads(video.transcript_json)
    segments = [TranscriptSegmentOut.model_validate(item) for item in raw]
    return TranscriptOut(
        video_id=video.id,
        segment_count=len(segments),
        segments=segments,
    )


@router.get("/{video_id}/chunks", response_model=ChunksOut)
def get_chunks(video_id: str, db: Session = Depends(get_db)) -> ChunksOut:
    video = db.get(Video, video_id)
    if video is None:
        raise HTTPException(status_code=404, detail="Video not found")
    if not video.chunks_json:
        raise HTTPException(
            status_code=404,
            detail="Chunks not ready yet (still processing or failed)",
        )

    raw = json.loads(video.chunks_json)
    chunks = [ChunkOut.model_validate(item) for item in raw]
    return ChunksOut(
        video_id=video.id,
        chunk_count=len(chunks),
        chunks=chunks,
    )
