from __future__ import annotations

from typing import Any

from app.core.config import settings
from app.schemas.retrieval import RetrieveRequest, RetrievedArticle, RetrieveResponse
from app.services.embedding_service import EmbeddingService
from app.services.qdrant_service import QdrantService
from app.services.reranker_service import RerankerService


class RetrievalService:
    DENSE_MODES = {"dense", "legacy", "legacy_dense", "baseline"}
    RERANK_MODES = {"dense_rerank", "rerank", "rerank_dense"}
    LEGACY_SPARSE_MODES = {"hybrid", "bm25", "fts", "sparse"}

    def __init__(self):
        self.embedding_service = EmbeddingService()
        self.qdrant_service = QdrantService()
        self._rerankers: dict[str, RerankerService] = {}

    def retrieve(self, request: RetrieveRequest) -> RetrieveResponse:
        effective_mode, profile = self._resolve_mode(request.search_mode)
        top_k = request.top_k or settings.RETRIEVAL_TOP_K

        query_vector = self.embedding_service.embed_query(request.question)
        raw_results = self._dense_search(
            request=request,
            query_vector=query_vector,
            top_k=top_k,
        )
        candidates = self._group_by_relevant_article(raw_results)

        rerank_top_n = 0
        rerank_weight = 0.0
        reranker_model = None
        if effective_mode == "dense_rerank":
            rerank_top_n = request.rerank_top_n or settings.RERANK_TOP_N
            rerank_weight = request.rerank_weight
            reranker_model = request.reranker_model or settings.RERANKER_MODEL
            candidates = self._rerank(
                question=request.question,
                candidates=candidates,
                top_n=rerank_top_n,
                weight=rerank_weight,
                model_name=reranker_model,
            )

        selected_results = self._dynamic_cutoff(
            results=candidates,
            min_k=request.min_final_k,
            max_k=request.max_final_k,
            relative_threshold=request.relative_threshold,
            absolute_min_score=request.absolute_min_score,
        )

        final_articles = [
            self._to_article(item, rank=index)
            for index, item in enumerate(selected_results, start=1)
        ]

        return RetrieveResponse(
            question=request.question,
            search_mode=effective_mode,
            top_k=top_k,
            bm25_top_k=request.bm25_top_k,
            min_final_k=request.min_final_k,
            max_final_k=request.max_final_k,
            returned_k=len(final_articles),
            relative_threshold=request.relative_threshold,
            absolute_min_score=request.absolute_min_score,
            dense_weight=request.dense_weight,
            bm25_weight=request.bm25_weight,
            rrf_k=request.rrf_k,
            rerank_top_n=rerank_top_n,
            rerank_weight=rerank_weight,
            reranker_model=reranker_model,
            use_dynamic_rule=request.use_dynamic_rule,
            config_profile=profile,
            results=final_articles,
        )

    def _resolve_mode(self, requested_mode: str) -> tuple[str, str]:
        mode = (requested_mode or settings.RETRIEVAL_SEARCH_MODE).strip().lower()
        if mode in self.DENSE_MODES:
            return "dense", "dense_baseline"
        if mode in self.RERANK_MODES:
            return "dense_rerank", "dense_rerank_finetuned_v1"
        if mode in self.LEGACY_SPARSE_MODES:
            return "dense_rerank", f"legacy_{mode}_redirected_to_dense_rerank"
        raise ValueError(
            "Unsupported search_mode. Use dense_rerank or dense. "
            "Legacy hybrid/bm25/fts values are accepted and redirected."
        )

    def _dense_search(
        self,
        *,
        request: RetrieveRequest,
        query_vector: list[float],
        top_k: int,
    ) -> list[dict[str, Any]]:
        points = self.qdrant_service.search(
            query_vector=query_vector,
            limit=top_k,
            topic_title=request.topic_title,
            doc_type=request.doc_type,
        )

        results: list[dict[str, Any]] = []
        for rank, point in enumerate(points, start=1):
            results.append(
                {
                    "id": str(point.id),
                    "score": float(point.score),
                    "payload": point.payload or {},
                    "raw_matches": 1,
                    "dense_rank": rank,
                    "bm25_rank": None,
                    "dense_score": float(point.score),
                    "bm25_score": None,
                    "rerank_score": None,
                    "sources": ["dense"],
                }
            )
        return results

    def _group_by_relevant_article(
        self,
        raw_results: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        grouped: dict[str, dict[str, Any]] = {}

        for item in raw_results:
            payload = item.get("payload") or {}
            key = (
                payload.get("relevant_article")
                or payload.get("article_id")
                or str(item.get("id"))
            )
            existing = grouped.get(key)
            if existing is None:
                grouped[key] = dict(item)
                continue

            existing["raw_matches"] = int(existing.get("raw_matches") or 1) + 1
            if float(item.get("dense_score") or 0.0) > float(
                existing.get("dense_score") or 0.0
            ):
                merged = dict(item)
                merged["raw_matches"] = existing["raw_matches"]
                grouped[key] = merged

        output = list(grouped.values())
        output.sort(
            key=lambda item: float(item.get("dense_score") or item.get("score") or 0.0),
            reverse=True,
        )
        return output

    def _rerank(
        self,
        *,
        question: str,
        candidates: list[dict[str, Any]],
        top_n: int,
        weight: float,
        model_name: str,
    ) -> list[dict[str, Any]]:
        output = [dict(item) for item in candidates]
        rerank_count = min(top_n, len(output))
        if rerank_count <= 0 or weight <= 0:
            return output

        reranker = self._rerankers.get(model_name)
        if reranker is None:
            reranker = RerankerService(model_name)
            self._rerankers[model_name] = reranker

        rerank_slice = output[:rerank_count]
        raw_scores = reranker.score(question, rerank_slice)
        normalized_scores = self._normalize_scores(raw_scores)

        for item, raw_score, normalized_score in zip(
            rerank_slice,
            raw_scores,
            normalized_scores,
        ):
            dense_score = float(item.get("dense_score") or item.get("score") or 0.0)
            item["rerank_score"] = raw_score
            item["score"] = dense_score + weight * (normalized_score - 0.5)
            if "rerank" not in item.setdefault("sources", []):
                item["sources"].append("rerank")

        for item in output[rerank_count:]:
            item["score"] = float(item.get("dense_score") or item.get("score") or 0.0)

        output.sort(key=lambda item: float(item.get("score") or 0.0), reverse=True)
        return output

    def _normalize_scores(self, scores: list[float]) -> list[float]:
        if not scores:
            return []
        minimum = min(scores)
        maximum = max(scores)
        if maximum <= minimum:
            return [0.5 for _ in scores]
        return [(score - minimum) / (maximum - minimum) for score in scores]

    def _dynamic_cutoff(
        self,
        *,
        results: list[dict[str, Any]],
        min_k: int,
        max_k: int,
        relative_threshold: float,
        absolute_min_score: float,
    ) -> list[dict[str, Any]]:
        if not results:
            return []

        sorted_results = sorted(
            results,
            key=lambda item: float(item.get("score") or 0.0),
            reverse=True,
        )
        top_score = float(sorted_results[0].get("score") or 0.0)
        threshold = max(top_score * relative_threshold, absolute_min_score)

        selected = [
            item
            for item in sorted_results[:max_k]
            if float(item.get("score") or 0.0) >= threshold
        ]
        if len(selected) < min_k:
            selected = sorted_results[:min_k]
        return selected[:max_k]

    def _to_article(self, item: dict[str, Any], *, rank: int) -> RetrievedArticle:
        payload = item.get("payload") or {}
        return RetrievedArticle(
            rank=rank,
            score=round(float(item.get("score") or 0.0), 6),
            article_id=payload.get("article_id"),
            law_id=payload.get("law_id"),
            law_name=payload.get("law_name"),
            doc_type=payload.get("doc_type"),
            source_article_no=payload.get("source_article_no"),
            relevant_doc=payload.get("relevant_doc"),
            relevant_article=payload.get("relevant_article"),
            topic_title=payload.get("topic_title"),
            subject_title=payload.get("subject_title"),
            chapter_title=payload.get("chapter_title"),
            heading=payload.get("phapdien_article_heading")
            or payload.get("heading")
            or payload.get("phapdien_article_title"),
            content_text=payload.get("content_text"),
            source_url=payload.get("source_url"),
            raw_matches=int(item.get("raw_matches") or 1),
            dense_rank=item.get("dense_rank"),
            bm25_rank=None,
            dense_score=item.get("dense_score"),
            bm25_score=None,
            rerank_score=item.get("rerank_score"),
            sources=item.get("sources") or [],
        )
