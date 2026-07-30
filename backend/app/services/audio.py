from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from app.config import settings


class AudioExtractionError(Exception):
    """Raised when FFmpeg/ffprobe fails or is missing."""


def _require_bin(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise AudioExtractionError(
            f"'{name}' not found on PATH. Install FFmpeg and restart the terminal/API."
        )
    return path


def probe_duration_seconds(media_path: Path) -> float | None:
    """Return media duration in seconds, or None if unavailable."""
    ffprobe = _require_bin("ffprobe")
    cmd = [
        ffprobe,
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "json",
        str(media_path),
    ]
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True,
            timeout=120,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        raise AudioExtractionError(f"ffprobe failed for {media_path.name}") from exc

    data = json.loads(result.stdout or "{}")
    raw = data.get("format", {}).get("duration")
    if raw is None:
        return None
    return float(raw)


def extract_mono_wav(media_path: Path, output_path: Path | None = None) -> Path:
    """
    Extract mono 16 kHz PCM WAV suitable for Whisper.
    Default output is <stem>_16k.wav so we never overwrite the input
    when the upload is already a .wav file.
    """
    ffmpeg = _require_bin("ffmpeg")
    if not media_path.is_file():
        raise AudioExtractionError(f"Media file not found: {media_path}")

    dest = output_path or media_path.with_name(f"{media_path.stem}_16k.wav")
    dest.parent.mkdir(parents=True, exist_ok=True)

    if dest.resolve() == media_path.resolve():
        dest = media_path.with_name(f"{media_path.stem}_16k.wav")

    cmd = [
        ffmpeg,
        "-y",
        "-i",
        str(media_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-c:a",
        "pcm_s16le",
        str(dest),
    ]
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=False,
            timeout=600,
        )
    except subprocess.TimeoutExpired as exc:
        raise AudioExtractionError("FFmpeg timed out while extracting audio") from exc

    if result.returncode != 0 or not dest.is_file():
        stderr = (result.stderr or "").strip().splitlines()
        tail = " | ".join(stderr[-5:]) if stderr else "unknown error"
        raise AudioExtractionError(f"FFmpeg extract failed: {tail}")

    return dest.resolve()


def enforce_duration_limit(duration_seconds: float | None) -> None:
    if duration_seconds is None:
        return
    if duration_seconds > settings.max_duration_seconds:
        minutes = settings.max_duration_seconds / 60
        raise AudioExtractionError(
            f"Media is {duration_seconds:.0f}s; max allowed is {minutes:.0f} minutes"
        )
