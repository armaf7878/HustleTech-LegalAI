from typing import Any, Dict, List, Optional

from app.services.qdrant_service import QdrantService
from app.services.bm25_service import BM25Service
from app.services.sqlite_fts_service import SQLiteFTSService

class HybridSearchService:
    def __init__(self):
        self.qdrant_service = QdrantService()
        self.bm25_service = SQLiteFTSService()

    def search(
        self,
        question: str,
        query_vector: List[float],
        top_k: int = 50,
        bm25_top_k: int = 20,
        dense_weight: float = 0.7,
        bm25_weight: float = 0.3,
        rrf_k: int = 60,
        topic_title: Optional[str] = None,
        doc_type: Optional[str] = None,
        allow_sparse_only: bool = False,
        sparse_only_penalty: float = 0.1,
        sparse_only_max_rank: int = 1,
    ) -> List[Dict[str, Any]]:
        dense_points = self.qdrant_service.search(
            query_vector=query_vector,
            limit=top_k,
            topic_title=topic_title,
            doc_type=doc_type,
        )

        dense_results = self._normalize_qdrant_points(dense_points)

        bm25_results = self.bm25_service.search(
            query=question,
            limit=bm25_top_k,
            topic_title=topic_title,
            doc_type=doc_type,
        )

        return self._rrf_fusion(
            dense_results=dense_results,
            bm25_results=bm25_results,
            dense_weight=dense_weight,
            bm25_weight=bm25_weight,
            rrf_k=rrf_k,
            allow_sparse_only=allow_sparse_only,
            sparse_only_penalty=sparse_only_penalty,
            sparse_only_max_rank=sparse_only_max_rank,
        )

    def _normalize_qdrant_points(self, points) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []

        for rank, point in enumerate(points, start=1):
            payload = point.payload or {}

            results.append({
                "id": str(point.id),
                "score": float(point.score),
                "payload": payload,
                "source": "dense",
                "dense_rank": rank,
                "bm25_rank": None,
                "dense_score": float(point.score),
                "bm25_score": None,
                "sources": ["dense"],
            })

        return results

    def _get_key(self, item: Dict[str, Any]) -> str:
        payload = item.get("payload") or {}

        return (
            payload.get("relevant_article")
            or payload.get("article_id")
            or str(item.get("id"))
        )
    # 0.46 RRF FUSION
    # def _rrf_fusion(
    #     self,
    #     dense_results: List[Dict[str, Any]],
    #     bm25_results: List[Dict[str, Any]],
    #     dense_weight: float = 0.7,
    #     bm25_weight: float = 0.3,
    #     rrf_k: int = 60,
    # ) -> List[Dict[str, Any]]:
    #     fused: Dict[str, Dict[str, Any]] = {}

    #     def add_results(
    #         results: List[Dict[str, Any]],
    #         source_name: str,
    #         weight: float,
    #     ) -> None:
    #         for rank, item in enumerate(results, start=1):
    #             key = self._get_key(item)
    #             payload = item.get("payload") or {}

    #             rrf_score = weight * (1.0 / (rrf_k + rank))

    #             if key not in fused:
    #                 fused[key] = {
    #                     "id": item.get("id"),
    #                     "score": 0.0,
    #                     "payload": payload,
    #                     "raw_matches": 0,
    #                     "dense_rank": None,
    #                     "bm25_rank": None,
    #                     "dense_score": None,
    #                     "bm25_score": None,
    #                     "sources": [],
    #                 }

    #             fused[key]["score"] += rrf_score
    #             fused[key]["raw_matches"] += 1

    #             if source_name not in fused[key]["sources"]:
    #                 fused[key]["sources"].append(source_name)

    #             if source_name == "dense":
    #                 fused[key]["dense_rank"] = rank
    #                 fused[key]["dense_score"] = float(item.get("score", 0.0))

    #                 if payload.get("content_text"):
    #                     fused[key]["payload"] = payload

    #             if source_name == "bm25":
    #                 fused[key]["bm25_rank"] = rank
    #                 fused[key]["bm25_score"] = float(item.get("score", 0.0))

    #                 if not fused[key]["payload"].get("content_text"):
    #                     fused[key]["payload"] = payload

    #     add_results(dense_results, "dense", dense_weight)
    #     add_results(bm25_results, "bm25", bm25_weight)

    #     output = list(fused.values())
    #     output.sort(key=lambda x: x["score"], reverse=True)

    #     return output

    def _rrf_fusion(
        self,
        dense_results: List[Dict[str, Any]],
        bm25_results: List[Dict[str, Any]],
        dense_weight: float = 0.95,
        bm25_weight: float = 0.05,
        rrf_k: int = 60,
        allow_sparse_only: bool = False,
        sparse_only_penalty: float = 0.1,
        sparse_only_max_rank: int = 1,
    ) -> List[Dict[str, Any]]:
        fused: Dict[str, Dict[str, Any]] = {}

        dense_keys = {self._get_key(item) for item in dense_results}

        def add_results(
            results: List[Dict[str, Any]],
            source_name: str,
            weight: float,
        ) -> None:
            for rank, item in enumerate(results, start=1):
                key = self._get_key(item)
                payload = item.get("payload") or {}

                if source_name == "bm25" and key not in dense_keys:
                    if not allow_sparse_only:
                        continue

                    if rank > sparse_only_max_rank:
                        continue

                    effective_weight = weight * sparse_only_penalty
                else:
                    effective_weight = weight

                rrf_score = effective_weight * (1.0 / (rrf_k + rank))

                if key not in fused:
                    fused[key] = {
                        "id": item.get("id"),
                        "score": 0.0,
                        "payload": payload,
                        "raw_matches": 0,
                        "dense_rank": None,
                        "bm25_rank": None,
                        "dense_score": None,
                        "bm25_score": None,
                        "sources": [],
                    }

                fused[key]["score"] += rrf_score
                fused[key]["raw_matches"] += 1

                if source_name not in fused[key]["sources"]:
                    fused[key]["sources"].append(source_name)

                if source_name == "dense":
                    fused[key]["dense_rank"] = rank
                    fused[key]["dense_score"] = float(item.get("score", 0.0))

                    if payload.get("content_text"):
                        fused[key]["payload"] = payload

                if source_name == "bm25":
                    fused[key]["bm25_rank"] = rank
                    fused[key]["bm25_score"] = float(item.get("score", 0.0))

                    if not fused[key]["payload"].get("content_text"):
                        fused[key]["payload"] = payload

        add_results(dense_results, "dense", dense_weight)
        add_results(bm25_results, "bm25", bm25_weight)

        output = list(fused.values())
        output.sort(key=lambda x: x["score"], reverse=True)

        return output