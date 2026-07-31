from __future__ import annotations

import logging
import uuid
from typing import Any

from qdrant_client import QdrantClient
from qdrant_client.http import models as qm

from app.config import settings
from app.services import embeddings as embeddings_service

logger = logging.getLogger(__name__)

_client: QdrantClient | None = None


class VectorStoreError(Exception):
    """Raised when Qdrant operations fail."""


def get_client() -> QdrantClient:
    global _client
    if _client is None:
        kwargs: dict[str, Any] = {"url": settings.qdrant_url, "timeout": 60}
        if settings.qdrant_api_key:
            kwargs["api_key"] = settings.qdrant_api_key
        try:
            _client = QdrantClient(**kwargs)
        except Exception as exc:  # noqa: BLE001
            raise VectorStoreError(
                f"Cannot connect to Qdrant at {settings.qdrant_url}: {exc}"
            ) from exc
    return _client


def _point_id(video_id: str, chunk_index: int) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{video_id}:{chunk_index}"))


def _ensure_payload_indexes(client: QdrantClient, collection_name: str) -> None:
    """
    Qdrant Cloud requires a payload index before filtering on a field.
    Safe to call repeatedly — ignores 'already exists' errors.
    """
    try:
        client.create_payload_index(
            collection_name=collection_name,
            field_name="video_id",
            field_schema=qm.PayloadSchemaType.KEYWORD,
        )
        logger.info("Ensured payload index video_id on %s", collection_name)
    except Exception as exc:  # noqa: BLE001
        msg = str(exc).lower()
        if "already" in msg or "exists" in msg:
            return
        logger.warning("create_payload_index(video_id) on %s: %s", collection_name, exc)


def ensure_collection(vector_size: int | None = None) -> None:
    """Create the chunks collection if needed, and ensure filter indexes exist."""
    client = get_client()
    name = settings.qdrant_collection
    size = vector_size or embeddings_service.embedding_dim()

    try:
        exists = client.collection_exists(name)
    except Exception as exc:  # noqa: BLE001
        raise VectorStoreError(
            "Qdrant is unreachable. Set QDRANT_URL + QDRANT_API_KEY "
            f"(Qdrant Cloud free tier). Details: {exc}"
        ) from exc

    if not exists:
        client.create_collection(
            collection_name=name,
            vectors_config=qm.VectorParams(size=size, distance=qm.Distance.COSINE),
        )
        logger.info("Created Qdrant collection=%s dim=%s", name, size)

    _ensure_payload_indexes(client, name)


def delete_video_points(video_id: str) -> None:
    """Remove any existing vectors for this video (safe re-index)."""
    client = get_client()
    try:
        client.delete(
            collection_name=settings.qdrant_collection,
            points_selector=qm.FilterSelector(
                filter=qm.Filter(
                    must=[
                        qm.FieldCondition(
                            key="video_id",
                            match=qm.MatchValue(value=video_id),
                        )
                    ]
                )
            ),
        )
    except Exception as exc:  # noqa: BLE001
        # Collection may be empty / filter index missing on first run — ignore soft fails
        logger.warning("delete_video_points(%s): %s", video_id, exc)


def upsert_chunks(
    *,
    video_id: str,
    chunks: list[dict],
    vectors: list[list[float]],
) -> int:
    """Upsert chunk vectors with timestamp metadata. Returns point count."""
    if len(chunks) != len(vectors):
        raise VectorStoreError("chunks and vectors length mismatch")

    ensure_collection(vector_size=len(vectors[0]) if vectors else None)
    delete_video_points(video_id)

    points: list[qm.PointStruct] = []
    for chunk, vector in zip(chunks, vectors, strict=True):
        idx = int(chunk["index"])
        points.append(
            qm.PointStruct(
                id=_point_id(video_id, idx),
                vector=vector,
                payload={
                    "video_id": video_id,
                    "chunk_index": idx,
                    "start_time": float(chunk["start_time"]),
                    "end_time": float(chunk["end_time"]),
                    "text": chunk["text"],
                    "segment_count": int(chunk.get("segment_count", 0)),
                },
            )
        )

    if not points:
        return 0

    client = get_client()
    client.upsert(collection_name=settings.qdrant_collection, points=points)
    logger.info("Upserted %s points for video_id=%s", len(points), video_id)
    return len(points)


def search(
    *,
    query_vector: list[float],
    limit: int = 5,
    video_id: str | None = None,
) -> list[dict]:
    """Semantic search; optional filter by video_id."""
    ensure_collection(vector_size=len(query_vector))
    client = get_client()

    query_filter = None
    if video_id:
        query_filter = qm.Filter(
            must=[
                qm.FieldCondition(
                    key="video_id",
                    match=qm.MatchValue(value=video_id),
                )
            ]
        )

    try:
        response = client.query_points(
            collection_name=settings.qdrant_collection,
            query=query_vector,
            query_filter=query_filter,
            limit=limit,
            with_payload=True,
        )
    except Exception as exc:  # noqa: BLE001
        raise VectorStoreError(f"Qdrant search failed: {exc}") from exc

    hits: list[dict] = []
    for hit in response.points:
        payload = hit.payload or {}
        hits.append(
            {
                "score": float(hit.score or 0.0),
                "video_id": payload.get("video_id"),
                "chunk_index": payload.get("chunk_index"),
                "start_time": payload.get("start_time"),
                "end_time": payload.get("end_time"),
                "text": payload.get("text"),
            }
        )
    return hits
