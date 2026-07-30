from __future__ import annotations

import logging
from dataclasses import asdict, dataclass
from pathlib import Path

from app.config import settings

logger = logging.getLogger(__name__)

_model = None


class TranscriptionError(Exception):
    """Raised when Whisper fails or no usable speech remains after filtering."""


@dataclass
class TranscriptSegment:
    start: float
    end: float
    text: str
    avg_logprob: float
    no_speech_prob: float

    def to_dict(self) -> dict:
        return asdict(self)


def get_whisper_model():
    """Lazy-load once — reloading the model per job is very slow on CPU."""
    global _model
    if _model is None:
        from faster_whisper import WhisperModel

        logger.info(
            "Loading Whisper model=%s compute_type=%s (CPU)",
            settings.whisper_model,
            settings.whisper_compute_type,
        )
        _model = WhisperModel(
            settings.whisper_model,
            device="cpu",
            compute_type=settings.whisper_compute_type,
        )
    return _model


def _passes_confidence(avg_logprob: float, no_speech_prob: float) -> bool:
    return (
        avg_logprob >= settings.whisper_min_avg_logprob
        and no_speech_prob <= settings.whisper_max_no_speech_prob
    )


def transcribe_wav(audio_path: Path) -> tuple[list[TranscriptSegment], dict]:
    """
    Transcribe a WAV and drop low-confidence / non-speech segments.

    Returns (kept_segments, stats) where stats includes raw/kept/filtered counts.
    Raises TranscriptionError if nothing usable remains.
    """
    if not audio_path.is_file():
        raise TranscriptionError(f"Audio file not found: {audio_path}")

    model = get_whisper_model()
    segments_iter, info = model.transcribe(
        str(audio_path),
        language="en",
        vad_filter=True,
        word_timestamps=False,
    )

    raw: list[TranscriptSegment] = []
    kept: list[TranscriptSegment] = []

    for seg in segments_iter:
        text = (seg.text or "").strip()
        item = TranscriptSegment(
            start=float(seg.start),
            end=float(seg.end),
            text=text,
            avg_logprob=float(seg.avg_logprob),
            no_speech_prob=float(seg.no_speech_prob),
        )
        raw.append(item)
        if text and _passes_confidence(item.avg_logprob, item.no_speech_prob):
            kept.append(item)

    stats = {
        "language": getattr(info, "language", None),
        "raw_segments": len(raw),
        "kept_segments": len(kept),
        "filtered_segments": len(raw) - len(kept),
    }
    logger.info(
        "Transcription done for %s: %s",
        audio_path.name,
        stats,
    )

    if not kept:
        raise TranscriptionError(
            "No usable speech after confidence filter "
            f"(raw={stats['raw_segments']}, filtered={stats['filtered_segments']}). "
            "Try clearer speech audio, or relax WHISPER_MIN_AVG_LOGPROB / "
            "WHISPER_MAX_NO_SPEECH_PROB."
        )

    return kept, stats
