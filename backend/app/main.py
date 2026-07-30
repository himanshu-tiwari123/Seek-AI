from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text

from app.api.health import router as health_router
from app.api.jobs import router as jobs_router
from app.api.search import router as search_router
from app.api.upload import router as upload_router
from app.api.videos import router as videos_router
from app.config import settings
from app.db.session import Base, engine
from app.pipeline.processor import worker


def _ensure_sqlite_columns() -> None:
    """Lightweight add-column for local SQLite until Alembic is wired."""
    if not settings.database_url.startswith("sqlite"):
        return
    insp = inspect(engine)
    if "videos" not in insp.get_table_names():
        return
    cols = {c["name"] for c in insp.get_columns("videos")}
    alters: list[str] = []
    if "audio_path" not in cols:
        alters.append("ALTER TABLE videos ADD COLUMN audio_path VARCHAR(1024)")
    if "transcript_json" not in cols:
        alters.append("ALTER TABLE videos ADD COLUMN transcript_json TEXT")
    if "chunks_json" not in cols:
        alters.append("ALTER TABLE videos ADD COLUMN chunks_json TEXT")
    if alters:
        with engine.begin() as conn:
            for stmt in alters:
                conn.execute(text(stmt))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    _ensure_sqlite_columns()
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    await worker.start()
    try:
        yield
    finally:
        await worker.stop()


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix="/api")
app.include_router(upload_router, prefix="/api")
app.include_router(videos_router, prefix="/api")
app.include_router(jobs_router, prefix="/api")
app.include_router(search_router, prefix="/api")
