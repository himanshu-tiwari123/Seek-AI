from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.db.models import Video
from app.db.session import get_db
from app.models.schemas import JobOut, UploadResponse, VideoOut
from app.services import queue as queue_service
from app.services import storage as storage_service

router = APIRouter(tags=["upload"])


@router.post("/upload", response_model=UploadResponse)
async def upload_video(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> UploadResponse:
    try:
        stored_name, path, size = await storage_service.save_upload(file)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    video = Video(
        filename=stored_name,
        original_filename=file.filename or stored_name,
        content_type=file.content_type,
        size_bytes=size,
        storage_path=str(path),
    )
    db.add(video)
    db.flush()

    job = queue_service.enqueue_job(db, video)
    db.commit()
    db.refresh(video)
    db.refresh(job)

    return UploadResponse(
        video=VideoOut.model_validate(video),
        job=JobOut.model_validate(job),
    )
