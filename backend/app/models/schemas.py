from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.db.models import JobStage, JobStatus


class VideoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    original_filename: str
    content_type: str | None
    size_bytes: int
    duration_seconds: float | None
    created_at: datetime


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    video_id: str
    status: JobStatus
    stage: JobStage
    progress_pct: int
    queue_position: int | None
    message: str | None
    error: str | None
    created_at: datetime
    updated_at: datetime


class VideoWithJob(VideoOut):
    job: JobOut | None = None


class TranscriptSegmentOut(BaseModel):
    start: float
    end: float
    text: str
    avg_logprob: float
    no_speech_prob: float


class TranscriptOut(BaseModel):
    video_id: str
    segment_count: int
    segments: list[TranscriptSegmentOut]


class ChunkOut(BaseModel):
    index: int
    start_time: float
    end_time: float
    text: str
    segment_count: int


class ChunksOut(BaseModel):
    video_id: str
    chunk_count: int
    chunks: list[ChunkOut]


class UploadResponse(BaseModel):
    video: VideoOut
    job: JobOut


class SearchHit(BaseModel):
    score: float
    video_id: str | None
    chunk_index: int | None
    start_time: float | None
    end_time: float | None
    text: str | None


class SearchResponse(BaseModel):
    query: str
    count: int
    results: list[SearchHit]
