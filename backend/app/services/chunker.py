from __future__ import annotations

from dataclasses import asdict, dataclass

from app.config import settings


class ChunkingError(Exception):
    """Raised when segments cannot be turned into usable chunks."""


@dataclass
class TranscriptSegmentLike:
    """Minimal segment shape the chunker needs (duck-typed from Whisper output)."""

    start: float
    end: float
    text: str


@dataclass
class TextChunk:
    index: int
    start_time: float
    end_time: float
    text: str
    segment_count: int

    def to_dict(self) -> dict:
        return asdict(self)


def _normalize_segments(
    segments: list[TranscriptSegmentLike] | list[dict],
) -> list[TranscriptSegmentLike]:
    normalized: list[TranscriptSegmentLike] = []
    for item in segments:
        if isinstance(item, dict):
            text = (item.get("text") or "").strip()
            start = float(item["start"])
            end = float(item["end"])
        else:
            text = (item.text or "").strip()
            start = float(item.start)
            end = float(item.end)
        if not text:
            continue
        if end < start:
            start, end = end, start
        normalized.append(TranscriptSegmentLike(start=start, end=end, text=text))
    normalized.sort(key=lambda s: (s.start, s.end))
    return normalized


def chunk_transcript(
    segments: list[TranscriptSegmentLike] | list[dict],
    *,
    window_seconds: float | None = None,
    overlap_seconds: float | None = None,
) -> list[TextChunk]:
    """
    Build overlapping time-window chunks from transcript segments.

    Default: 30s windows with 10s overlap (step = 20s).
    A segment is included in a window if it overlaps [window_start, window_end).
    """
    window = (
        settings.chunk_window_seconds if window_seconds is None else window_seconds
    )
    overlap = (
        settings.chunk_overlap_seconds if overlap_seconds is None else overlap_seconds
    )

    if window <= 0:
        raise ChunkingError("window_seconds must be > 0")
    if overlap < 0:
        raise ChunkingError("overlap_seconds must be >= 0")
    if overlap >= window:
        raise ChunkingError("overlap_seconds must be < window_seconds")

    segs = _normalize_segments(segments)
    if not segs:
        raise ChunkingError("No transcript segments to chunk")

    timeline_end = max(s.end for s in segs)
    step = window - overlap
    chunks: list[TextChunk] = []

    window_start = 0.0
    # Include a final partial window that still covers remaining speech
    while window_start < timeline_end:
        window_end = window_start + window
        overlapping = [
            s for s in segs if s.start < window_end and s.end > window_start
        ]
        if overlapping:
            text = " ".join(s.text for s in overlapping).strip()
            if text:
                chunks.append(
                    TextChunk(
                        index=len(chunks),
                        start_time=overlapping[0].start,
                        end_time=overlapping[-1].end,
                        text=text,
                        segment_count=len(overlapping),
                    )
                )

        # Stop if this window already covers the end (avoid tiny trailing dupes)
        if window_end >= timeline_end:
            break
        window_start += step

    if not chunks:
        raise ChunkingError("Chunking produced no non-empty chunks")

    return chunks
