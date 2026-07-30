import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Video
from app.db.session import get_db
from app.models.schemas import (
    ChunkOut,
    ChunksOut,
    TranscriptOut,
    TranscriptSegmentOut,
    VideoOut,
)

router = APIRouter(prefix="/videos", tags=["videos"])


@router.get("", response_model=list[VideoOut])
def list_videos(db: Session = Depends(get_db)) -> list[VideoOut]:
    rows = db.scalars(select(Video).order_by(Video.created_at.desc())).all()
    return [VideoOut.model_validate(v) for v in rows]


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
