from fastapi import APIRouter, Query

from app.services.embedding_service import EmbeddingService
from app.services.qdrant_service import QdrantService

router = APIRouter(prefix="/api/search", tags=["Search"])

embedding_service = EmbeddingService()
qdrant_service = QdrantService()


@router.get("/count")
def count_points():
    return {
        "collection": qdrant_service.collection_name,
        "count": qdrant_service.count_points(),
    }


@router.get("/semantic")
def semantic_search(
    q: str = Query(..., min_length=2),
    limit: int = Query(default=5, ge=1, le=20),
    topic_title: str | None = None,
    doc_type: str | None = None,
):
    query_vector = embedding_service.embed_texts([q])[0]

    results = qdrant_service.search(
        query_vector=query_vector,
        limit=limit,
        topic_title=topic_title,
        doc_type=doc_type,
    )

    items = []

    for result in results:
        payload = result.payload or {}

        items.append({
            "score": result.score,
            "article_id": payload.get("article_id"),
            "relevant_article": payload.get("relevant_article"),
            "relevant_doc": payload.get("relevant_doc"),
            "law_name": payload.get("law_name"),
            "doc_type": payload.get("doc_type"),
            "source_article_no": payload.get("source_article_no"),
            "topic_title": payload.get("topic_title"),
            "heading": payload.get("phapdien_article_heading"),
            "content_preview": (payload.get("content_text") or "")[:500],
            "source_url": payload.get("source_url"),
        })

    return {
        "query": q,
        "limit": limit,
        "items": items,
    }