from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
)

from app.core.config import settings


class QdrantService:
    def __init__(self):
        self.client = QdrantClient(
            url=settings.QDRANT_URL,
            timeout=settings.QDRANT_TIMEOUT,
        )
        self.collection_name = settings.QDRANT_COLLECTION

    def recreate_collection(self, vector_size: int):
        self.client.recreate_collection(
            collection_name=self.collection_name,
            vectors_config=VectorParams(
                size=vector_size,
                distance=Distance.COSINE,
            ),
        )

    def upsert_points(self, points: list[PointStruct]):
        if not points:
            return

        self.client.upsert(
            collection_name=self.collection_name,
            points=points,
        )

    def count_points(self) -> int:
        result = self.client.count(
            collection_name=self.collection_name,
            exact=True,
        )
        return result.count

    def search(
        self,
        query_vector: list[float],
        limit: int = 10,
        topic_title: str | None = None,
        doc_type: str | None = None,
    ):
        must_conditions = []

        if topic_title:
            must_conditions.append(
                FieldCondition(
                    key="topic_title",
                    match=MatchValue(value=topic_title),
                )
            )

        if doc_type:
            must_conditions.append(
                FieldCondition(
                    key="doc_type",
                    match=MatchValue(value=doc_type),
                )
            )

        query_filter = None
        if must_conditions:
            query_filter = Filter(must=must_conditions)

        result = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            query_filter=query_filter,
            limit=limit,
            with_payload=True,
            with_vectors=False,
        )

        return result.points
