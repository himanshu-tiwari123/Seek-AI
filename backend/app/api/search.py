from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.schemas import SearchHit, SearchResponse
from app.services import embeddings as embeddings_service
from app.services import vector_store as vector_store_service

router = APIRouter(tags=["search"])


@router.get("/search", response_model=SearchResponse)
def search(
    q: str = Query(..., min_length=1, description="Natural language query"),
    limit: int = Query(5, ge=1, le=20),
    video_id: str | None = Query(None, description="Optional filter to one video"),
    db: Session = Depends(get_db),
) -> SearchResponse:
    _ = db  # reserved for joining video metadata later
    try:
        query_vector = embeddings_service.embed_query(q)
        hits = vector_store_service.search(
            query_vector=query_vector,
            limit=limit,
            video_id=video_id,
        )
    except embeddings_service.EmbeddingError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except vector_store_service.VectorStoreError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return SearchResponse(
        query=q,
        count=len(hits),
        results=[SearchHit.model_validate(h) for h in hits],
    )
