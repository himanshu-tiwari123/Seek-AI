import re
import uuid
from pathlib import Path

from fastapi import UploadFile

from app.config import settings

# Keep uploads to formats we can later feed into FFmpeg / Whisper
ALLOWED_EXTENSIONS = {".mp4", ".webm", ".mov", ".mkv", ".mp3", ".wav", ".m4a", ".ogg"}


def _safe_stem(name: str) -> str:
    stem = Path(name).stem
    cleaned = re.sub(r"[^\w\-]+", "_", stem, flags=re.UNICODE).strip("_")
    return cleaned[:80] or "upload"


def ensure_upload_dir() -> Path:
    path = Path(settings.upload_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path


def validate_extension(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise ValueError(f"Unsupported file type '{ext}'. Allowed: {allowed}")
    return ext


def max_upload_bytes() -> int:
    return settings.max_upload_mb * 1024 * 1024


async def save_upload(file: UploadFile) -> tuple[str, Path, int]:
    """
    Stream upload to disk under upload_dir.
    Returns (stored_filename, absolute_path, size_bytes).
    """
    if not file.filename:
        raise ValueError("Missing filename")

    ext = validate_extension(file.filename)
    stored_name = f"{uuid.uuid4()}_{_safe_stem(file.filename)}{ext}"
    dest = ensure_upload_dir() / stored_name

    size = 0
    limit = max_upload_bytes()
    try:
        with dest.open("wb") as out:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > limit:
                    raise ValueError(
                        f"File exceeds max upload size of {settings.max_upload_mb} MB"
                    )
                out.write(chunk)
    except Exception:
        if dest.exists():
            dest.unlink(missing_ok=True)
        raise

    return stored_name, dest.resolve(), size
