from __future__ import annotations

import logging

from app.config import settings

logger = logging.getLogger(__name__)

_model = None

# BGE asymmetric retrieval: prefix queries, not passages
BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


class EmbeddingError(Exception):
    """Raised when embedding generation fails."""


def get_embedding_model():
    """Lazy-load once — model download + load is expensive on CPU."""
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer

        logger.info("Loading embedding model=%s (CPU)", settings.embedding_model)
        _model = SentenceTransformer(settings.embedding_model)
    return _model


def embedding_dim() -> int:
    model = get_embedding_model()
    return int(model.get_sentence_embedding_dimension())


def embed_passages(texts: list[str]) -> list[list[float]]:
    """Embed document/chunk texts (no BGE query prefix)."""
    if not texts:
        return []
    try:
        model = get_embedding_model()
        vectors = model.encode(
            texts,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return [v.tolist() for v in vectors]
    except Exception as exc:  # noqa: BLE001
        raise EmbeddingError(f"Failed to embed passages: {exc}") from exc


def embed_query(text: str) -> list[float]:
    """Embed a search query (with BGE instruction prefix)."""
    query = (text or "").strip()
    if not query:
        raise EmbeddingError("Query text is empty")
    try:
        model = get_embedding_model()
        prefixed = f"{BGE_QUERY_PREFIX}{query}"
        vector = model.encode(
            prefixed,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return vector.tolist()
    except EmbeddingError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise EmbeddingError(f"Failed to embed query: {exc}") from exc
