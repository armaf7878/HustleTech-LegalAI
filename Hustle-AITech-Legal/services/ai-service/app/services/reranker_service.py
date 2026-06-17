from __future__ import annotations

from typing import Any

import numpy as np
import torch
from sentence_transformers import CrossEncoder

from app.core.config import settings


class RerankerService:
    _models: dict[str, CrossEncoder] = {}

    def __init__(self, model_name: str | None = None):
        self.model_name = model_name or settings.RERANKER_MODEL
        if settings.TORCH_THREADS > 0:
            torch.set_num_threads(settings.TORCH_THREADS)

    @property
    def model(self) -> CrossEncoder:
        if self.model_name not in self._models:
            self._models[self.model_name] = CrossEncoder(self.model_name)
        return self._models[self.model_name]

    def score(
        self,
        question: str,
        candidates: list[dict[str, Any]],
        *,
        max_chars: int | None = None,
    ) -> list[float]:
        if not candidates:
            return []

        text_limit = max_chars or settings.RERANK_MAX_CHARS
        pairs = [
            (question, self._candidate_text(item, max_chars=text_limit))
            for item in candidates
        ]
        scores = self.model.predict(
            pairs,
            batch_size=settings.RERANK_BATCH_SIZE,
            show_progress_bar=False,
        )
        return [float(value) for value in np.asarray(scores).reshape(-1)]

    def _candidate_text(self, item: dict[str, Any], *, max_chars: int) -> str:
        payload = item.get("payload") or {}
        parts = [
            payload.get("law_id"),
            payload.get("law_name"),
            payload.get("source_article_no"),
            payload.get("phapdien_article_heading")
            or payload.get("heading")
            or payload.get("phapdien_article_title"),
            payload.get("source_note_text"),
            payload.get("content_text"),
        ]
        text = ". ".join(
            str(value).replace("\n", " ").replace("\t", " ").strip()
            for value in parts
            if value
        )
        return " ".join(text.split())[:max_chars]
