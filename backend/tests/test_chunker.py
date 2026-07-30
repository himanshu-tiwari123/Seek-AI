"""Unit tests for the overlapping transcript chunker."""

from __future__ import annotations

import pytest

from app.services.chunker import ChunkingError, TextChunk, chunk_transcript


def _seg(start: float, end: float, text: str) -> dict:
    return {"start": start, "end": end, "text": text}


def test_single_short_clip_one_chunk():
    segments = [
        _seg(0, 4, "Today we talk about database scaling."),
        _seg(4, 8, "Sharding helps distribute load."),
    ]
    chunks = chunk_transcript(segments, window_seconds=30, overlap_seconds=10)
    assert len(chunks) == 1
    assert isinstance(chunks[0], TextChunk)
    assert chunks[0].index == 0
    assert chunks[0].start_time == 0
    assert chunks[0].end_time == 8
    assert "database scaling" in chunks[0].text
    assert "Sharding" in chunks[0].text
    assert chunks[0].segment_count == 2


def test_overlapping_windows_share_boundary_content():
    # 0-70s of speech in 10s segments → with 30/10 windows, expect multiple chunks
    segments = [
        _seg(0, 10, "one"),
        _seg(10, 20, "two"),
        _seg(20, 30, "three"),
        _seg(30, 40, "four"),
        _seg(40, 50, "five"),
        _seg(50, 60, "six"),
        _seg(60, 70, "seven"),
    ]
    chunks = chunk_transcript(segments, window_seconds=30, overlap_seconds=10)

    assert len(chunks) >= 3
    # First window [0,30): one,two,three
    assert chunks[0].text == "one two three"
    # Second window [20,50): three,four,five  (10s overlap with first)
    assert "three" in chunks[1].text
    assert "four" in chunks[1].text
    assert "five" in chunks[1].text
    # Overlap means "three" appears in both chunk 0 and 1
    assert "three" in chunks[0].text and "three" in chunks[1].text


def test_empty_segments_raise():
    with pytest.raises(ChunkingError, match="No transcript segments"):
        chunk_transcript([])


def test_whitespace_only_segments_raise():
    with pytest.raises(ChunkingError, match="No transcript segments"):
        chunk_transcript([_seg(0, 1, "   ")])


def test_invalid_window_overlap():
    segs = [_seg(0, 5, "hello")]
    with pytest.raises(ChunkingError, match="overlap_seconds must be <"):
        chunk_transcript(segs, window_seconds=10, overlap_seconds=10)


def test_chunk_to_dict_roundtrip_shape():
    chunks = chunk_transcript([_seg(0, 5, "hello world")], window_seconds=30, overlap_seconds=10)
    data = chunks[0].to_dict()
    assert set(data) == {"index", "start_time", "end_time", "text", "segment_count"}
    assert data["text"] == "hello world"
