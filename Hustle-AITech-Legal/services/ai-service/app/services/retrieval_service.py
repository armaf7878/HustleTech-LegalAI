from typing import List, Dict, Any

from app.schemas.retrieval import RetrieveRequest, RetrieveResponse, RetrievedArticle
from app.services.embedding_service import EmbeddingService
from app.services.qdrant_service import QdrantService
from app.services.bm25_service import BM25Service
from app.services.sqlite_fts_service import SQLiteFTSService
from app.services.hybrid_search_service import HybridSearchService

# Nếu bạn đã tạo dynamic rule service trước đó thì giữ import này.
try:
    from app.services.retrieval_config_service import RetrievalConfigService
except Exception:
    RetrievalConfigService = None


class RetrievalService:
    def __init__(self):
        self.embedding_service = EmbeddingService()
        self.qdrant_service = QdrantService()
        self.bm25_service = SQLiteFTSService()
        self.hybrid_search_service = HybridSearchService()

        self.config_service = RetrievalConfigService() if RetrievalConfigService else None

    def retrieve(self, request: RetrieveRequest) -> RetrieveResponse:
        config = self._resolve_config(request)

        print("[RETRIEVAL CONFIG]", config)

        search_mode = config["search_mode"]

        query_vector = None
        if search_mode in ["dense", "hybrid"]:
            query_vector = self.embedding_service.embed_query(request.question)

        if search_mode == "dense":
            raw_results = self._dense_search(
                request=request,
                query_vector=query_vector,
                top_k=config["top_k"],
            )

        elif search_mode == "bm25":
            raw_results = self._bm25_search(
                request=request,
                top_k=config["top_k"],
            )

        elif search_mode == "hybrid":
            raw_results = self.hybrid_search_service.search(
                question=request.question,
                query_vector=query_vector,
                top_k=config["top_k"],
                bm25_top_k=config["bm25_top_k"],
                dense_weight=config["dense_weight"],
                bm25_weight=config["bm25_weight"],
                rrf_k=config["rrf_k"],
                topic_title=request.topic_title,
                doc_type=request.doc_type,
            )

        else:
            raise ValueError(
                f"Unsupported search_mode='{search_mode}'. Use dense, bm25, or hybrid."
            )

        grouped_results = self._group_by_relevant_article(raw_results)
        # 0.46 SCORE
        # selected_results = self._dynamic_cutoff(
        #     results=grouped_results,
        #     min_k=config["min_final_k"],
        #     max_k=config["max_final_k"],
        #     relative_threshold=config["relative_threshold"],
        #     absolute_min_score=config["absolute_min_score"],
        # )

        if search_mode == "hybrid":
            dense_guard_results = [
                item for item in grouped_results
                if item.get("dense_rank") is not None
            ]

            dense_guard_results.sort(
                key=lambda x: x.get("dense_rank") or 999999
            )

            dense_selected = self._dynamic_cutoff_by_dense_score(
                results=dense_guard_results,
                min_k=config["min_final_k"],
                max_k=config["max_final_k"],
                relative_threshold=0.95,
                absolute_min_score=0.45,
            )

            selected_results = self._dense_guarded_hybrid_select(
                dense_selected=dense_selected,
                hybrid_results=grouped_results,
                min_k=config["min_final_k"],
                max_k=config["max_final_k"],
            )
        else:
            selected_results = self._dynamic_cutoff(
                results=grouped_results,
                min_k=config["min_final_k"],
                max_k=config["max_final_k"],
                relative_threshold=config["relative_threshold"],
                absolute_min_score=config["absolute_min_score"],
            )

        final_articles: List[RetrievedArticle] = []

        for idx, item in enumerate(selected_results, start=1):
            payload = item["payload"]

            final_articles.append(
                RetrievedArticle(
                    rank=idx,
                    score=round(float(item["score"]), 6),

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

                    raw_matches=item.get("raw_matches", 1),

                    dense_rank=item.get("dense_rank"),
                    bm25_rank=item.get("bm25_rank"),
                    dense_score=item.get("dense_score"),
                    bm25_score=item.get("bm25_score"),
                    sources=item.get("sources"),
                )
            )

        return RetrieveResponse(
            question=request.question,

            search_mode=search_mode,

            top_k=config["top_k"],
            bm25_top_k=config.get("bm25_top_k"),
            min_final_k=config["min_final_k"],
            max_final_k=config["max_final_k"],
            returned_k=len(final_articles),

            relative_threshold=config["relative_threshold"],
            absolute_min_score=config["absolute_min_score"],

            dense_weight=config.get("dense_weight"),
            bm25_weight=config.get("bm25_weight"),
            rrf_k=config.get("rrf_k"),

            use_dynamic_rule=request.use_dynamic_rule,
            config_profile=config.get("profile"),

            results=final_articles,
        )

    def _resolve_config(self, request: RetrieveRequest) -> Dict[str, Any]:
        """
        Resolve config:
        - Nếu không dùng dynamic rule: lấy config từ request.
        - Nếu dùng dynamic rule và đã có RetrievalConfigService: để service chọn threshold/max_k.
        - Với hybrid, absolute_min_score nên là 0.0 vì score là RRF, không còn cosine 0.xx.
        """

        base_config = {
            "search_mode": request.search_mode,
            "top_k": request.top_k,
            "bm25_top_k": request.bm25_top_k,
            "min_final_k": request.min_final_k,
            "max_final_k": request.max_final_k,
            "relative_threshold": request.relative_threshold,
            "absolute_min_score": request.absolute_min_score,
            "dense_weight": request.dense_weight,
            "bm25_weight": request.bm25_weight,
            "rrf_k": request.rrf_k,
            "profile": "manual_config",
        }

        if request.use_dynamic_rule and self.config_service:
            dynamic_config = self.config_service.choose_config(
                question=request.question,
                top_k=request.top_k,
                min_final_k=request.min_final_k,
                max_final_k=request.max_final_k,
                relative_threshold=request.relative_threshold,
                absolute_min_score=request.absolute_min_score,
                use_dynamic_rule=True,
            )

            # Dynamic rule chỉ quyết định cutoff, không quyết định search_mode/hybrid params.
            base_config.update({
                "top_k": dynamic_config.get("top_k", request.top_k),
                "min_final_k": dynamic_config.get("min_final_k", request.min_final_k),
                "max_final_k": dynamic_config.get("max_final_k", request.max_final_k),
                "relative_threshold": dynamic_config.get(
                    "relative_threshold",
                    request.relative_threshold,
                ),
                "absolute_min_score": dynamic_config.get(
                    "absolute_min_score",
                    request.absolute_min_score,
                ),
                "profile": dynamic_config.get("profile", "dynamic_rule"),
            })

        # Hybrid RRF score nhỏ, không dùng absolute 0.45.
        if base_config["search_mode"] == "hybrid":
            if request.absolute_min_score == 0.45:
                base_config["absolute_min_score"] = 0.0

        return base_config

    def _dense_search(
        self,
        request: RetrieveRequest,
        query_vector: List[float],
        top_k: int,
    ) -> List[Dict[str, Any]]:
        points = self.qdrant_service.search(
            query_vector=query_vector,
            limit=top_k,
            topic_title=request.topic_title,
            doc_type=request.doc_type,
        )

        results: List[Dict[str, Any]] = []

        for point in points:
            results.append({
                "id": str(point.id),
                "score": float(point.score),
                "payload": point.payload or {},
                "source": "dense",
                "raw_matches": 1,
                "dense_rank": None,
                "bm25_rank": None,
                "dense_score": float(point.score),
                "bm25_score": None,
                "sources": ["dense"],
            })

        return results

    def _bm25_search(
        self,
        request: RetrieveRequest,
        top_k: int,
    ) -> List[Dict[str, Any]]:
        results = self.bm25_service.search(
            query=request.question,
            limit=top_k,
            topic_title=request.topic_title,
            doc_type=request.doc_type,
        )

        normalized: List[Dict[str, Any]] = []

        for rank, item in enumerate(results, start=1):
            normalized.append({
                "id": item.get("id"),
                "score": float(item.get("score", 0.0)),
                "payload": item.get("payload") or {},
                "source": "bm25",
                "raw_matches": 1,
                "dense_rank": None,
                "bm25_rank": rank,
                "dense_score": None,
                "bm25_score": float(item.get("score", 0.0)),
                "sources": ["bm25"],
            })

        return normalized

    def _group_by_relevant_article(
        self,
        raw_results: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        grouped: Dict[str, Dict[str, Any]] = {}

        for item in raw_results:
            payload = item.get("payload") or {}

            key = (
                payload.get("relevant_article")
                or payload.get("article_id")
                or str(item.get("id"))
            )

            score = float(item.get("score", 0.0))

            if key not in grouped:
                grouped[key] = {
                    "id": item.get("id"),
                    "score": score,
                    "payload": payload,
                    "raw_matches": item.get("raw_matches", 1),
                    "dense_rank": item.get("dense_rank"),
                    "bm25_rank": item.get("bm25_rank"),
                    "dense_score": item.get("dense_score"),
                    "bm25_score": item.get("bm25_score"),
                    "sources": item.get("sources", []),
                }
            else:
                grouped[key]["raw_matches"] += item.get("raw_matches", 1)

                # Nếu cùng article xuất hiện nhiều nguồn thì merge debug info.
                existing_sources = grouped[key].get("sources") or []
                for source in item.get("sources", []):
                    if source not in existing_sources:
                        existing_sources.append(source)
                grouped[key]["sources"] = existing_sources

                if grouped[key].get("dense_rank") is None and item.get("dense_rank") is not None:
                    grouped[key]["dense_rank"] = item.get("dense_rank")

                if grouped[key].get("bm25_rank") is None and item.get("bm25_rank") is not None:
                    grouped[key]["bm25_rank"] = item.get("bm25_rank")

                if grouped[key].get("dense_score") is None and item.get("dense_score") is not None:
                    grouped[key]["dense_score"] = item.get("dense_score")

                if grouped[key].get("bm25_score") is None and item.get("bm25_score") is not None:
                    grouped[key]["bm25_score"] = item.get("bm25_score")

                # Với dense/bm25 riêng: lấy score cao nhất.
                # Với hybrid: raw_results đã fusion sẵn, thường không bị duplicate.
                if score > grouped[key]["score"]:
                    grouped[key]["score"] = score
                    grouped[key]["payload"] = payload

        results = list(grouped.values())
        results.sort(key=lambda x: x["score"], reverse=True)

        return results

    def _dynamic_cutoff(
        self,
        results: List[Dict[str, Any]],
        min_k: int = 1,
        max_k: int = 5,
        relative_threshold: float = 0.95,
        absolute_min_score: float = 0.45,
    ) -> List[Dict[str, Any]]:
        if not results:
            return []

        results = sorted(results, key=lambda x: x["score"], reverse=True)

        top_score = float(results[0]["score"])
        threshold = max(top_score * relative_threshold, absolute_min_score)

        selected = []

        for item in results:
            if len(selected) >= max_k:
                break

            if float(item["score"]) >= threshold:
                selected.append(item)

        if len(selected) < min_k:
            selected = results[:min_k]

        return selected
    
    def _dynamic_cutoff_by_dense_score(
        self,
        results: List[Dict[str, Any]],
        min_k: int = 1,
        max_k: int = 5,
        relative_threshold: float = 0.95,
        absolute_min_score: float = 0.45,
    ) -> List[Dict[str, Any]]:
        if not results:
            return []

        results = sorted(
            results,
            key=lambda x: float(x.get("dense_score") or 0.0),
            reverse=True,
        )

        top_score = float(results[0].get("dense_score") or 0.0)
        threshold = max(top_score * relative_threshold, absolute_min_score)

        selected = []

        for item in results:
            if len(selected) >= max_k:
                break

            dense_score = float(item.get("dense_score") or 0.0)

            if dense_score >= threshold:
                selected.append(item)

        if len(selected) < min_k:
            selected = results[:min_k]

        return selected[:max_k]
    
    def _get_result_key(self, item: Dict[str, Any]) -> str:
        payload = item.get("payload") or {}

        return (
            payload.get("relevant_article")
            or payload.get("article_id")
            or str(item.get("id"))
        )


    def _dense_guarded_hybrid_select(
        self,
        dense_selected: List[Dict[str, Any]],
        hybrid_results: List[Dict[str, Any]],
        min_k: int = 1,
        max_k: int = 5,
    ) -> List[Dict[str, Any]]:
        if not dense_selected:
            return self._hybrid_safe_cutoff(
                results=hybrid_results,
                min_k=min_k,
                max_k=max_k,
            )

        hybrid_by_key = {
            self._get_result_key(item): item
            for item in hybrid_results
        }

        guarded = []

        for dense_item in dense_selected:
            key = self._get_result_key(dense_item)
            hybrid_item = hybrid_by_key.get(key)

            if hybrid_item:
                # Giữ payload/sources/debug info từ hybrid,
                # nhưng KHÔNG cho hybrid loại bỏ item dense đã chọn.
                merged = dict(hybrid_item)

                # Score chính vẫn ưu tiên dense_score để tránh RRF làm lệch quá mạnh.
                dense_score = float(hybrid_item.get("dense_score") or dense_item.get("dense_score") or 0.0)

                # Boost nhẹ nếu item cũng xuất hiện trong FTS.
                bm25_rank = hybrid_item.get("bm25_rank")
                boost = 0.0

                if bm25_rank is not None:
                    boost = 0.0001 * (1.0 / max(int(bm25_rank), 1))

                merged["score"] = dense_score + boost
                guarded.append(merged)
            else:
                guarded.append(dense_item)

        guarded.sort(
            key=lambda x: float(x.get("score") or 0.0),
            reverse=True,
        )

        return guarded[:max_k]