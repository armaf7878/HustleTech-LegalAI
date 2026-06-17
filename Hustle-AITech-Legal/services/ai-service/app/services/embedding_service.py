from typing import List

from sentence_transformers import SentenceTransformer

from app.core.config import settings


class EmbeddingService:
    _model = None

    def __init__(self):
        if EmbeddingService._model is None:
            EmbeddingService._model = SentenceTransformer(
                settings.EMBEDDING_MODEL,
                trust_remote_code=True,
            )

        self.model = EmbeddingService._model

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []

        embeddings = self.model.encode(
            texts,
            normalize_embeddings=True,
            show_progress_bar=False,
            batch_size=settings.EMBEDDING_BATCH_SIZE,
        )

        return embeddings.tolist()

    def embed_query(self, query: str) -> List[float]:
        if not query or not query.strip():
            raise ValueError("Query must not be empty")

        embeddings = self.model.encode(
            [query],
            normalize_embeddings=True,
            show_progress_bar=False,
        )

        return embeddings[0].tolist()
