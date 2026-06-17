import json
from pathlib import Path
from typing import List, Set

from app.schemas.evaluation import (
    RetrievalEvalRequest,
    RetrievalEvalResponse,
    RetrievalEvalSummary,
    RetrievalEvalCaseResult,
    PredictedArticleEval
)
from app.schemas.retrieval import RetrieveRequest
from app.services.retrieval_service import RetrievalService


class RetrievalEvaluator:
    def __init__(self):
        self.retrieval_service = RetrievalService()

    def evaluate(self, request: RetrievalEvalRequest) -> RetrievalEvalResponse:
        dev_items = self._load_dev_file(request.dev_file)

        case_results: List[RetrievalEvalCaseResult] = []
        effective_search_mode = request.search_mode
        effective_reranker_model = request.reranker_model

        for item in dev_items:
            retrieve_request = RetrieveRequest(
                question=item["question"],

                search_mode=request.search_mode,

                top_k=request.top_k,
                min_final_k=request.min_final_k,
                max_final_k=request.max_final_k,

                relative_threshold=request.relative_threshold,
                absolute_min_score=request.absolute_min_score,

                dense_weight=request.dense_weight,
                bm25_weight=request.bm25_weight,
                rrf_k=request.rrf_k,
                rerank_top_n=request.rerank_top_n,
                rerank_weight=request.rerank_weight,
                reranker_model=request.reranker_model,

                use_dynamic_rule=request.use_dynamic_rule,
            )

            retrieve_response = self.retrieval_service.retrieve(retrieve_request)
            effective_search_mode = retrieve_response.search_mode
            effective_reranker_model = retrieve_response.reranker_model

            predicted_articles = [
                r.relevant_article
                for r in retrieve_response.results
                if r.relevant_article
            ]

            predicted_details = [
                PredictedArticleEval(
                    rank=r.rank,
                    score=r.score,
                    relevant_article=r.relevant_article,
                    law_name=r.law_name,
                    source_article_no=r.source_article_no,
                    heading=r.heading,
                    sources=r.sources,
                    dense_rank=r.dense_rank,
                    bm25_rank=r.bm25_rank,
                    rerank_score=r.rerank_score,
                )
                for r in retrieve_response.results
            ]

            gold_articles = item.get("gold_articles", [])

            precision = self._precision(predicted_articles, gold_articles)
            recall = self._recall(predicted_articles, gold_articles)
            f2 = self._f2(precision, recall)

            hit = self._hit(predicted_articles, gold_articles)
            reciprocal_rank = self._reciprocal_rank(
                predicted_articles,
                gold_articles,
            )

            case_results.append(
                RetrievalEvalCaseResult(
                    id=item.get("id", ""),
                    question=item["question"],

                    gold_articles=gold_articles,
                    predicted_articles=predicted_articles,
                    predicted_details=predicted_details,

                    returned_k=len(predicted_articles),
                    config_profile=retrieve_response.config_profile,
                    precision=round(precision, 4),
                    recall=round(recall, 4),
                    f2=round(f2, 4),

                    hit=hit,
                    reciprocal_rank=round(reciprocal_rank, 4),

                    
                )
            )

        total = len(case_results)

        avg_returned_k = (
            sum(c.returned_k for c in case_results) / total
            if total > 0
            else 0
        )

        macro_precision = (
            sum(c.precision for c in case_results) / total
            if total > 0
            else 0
        )

        macro_recall = (
            sum(c.recall for c in case_results) / total
            if total > 0
            else 0
        )

        macro_f2 = (
            sum(c.f2 for c in case_results) / total
            if total > 0
            else 0
        )

        hit_rate = (
            sum(1 for c in case_results if c.hit) / total
            if total > 0
            else 0
        )

        mrr = (
            sum(c.reciprocal_rank for c in case_results) / total
            if total > 0
            else 0
        )

        summary = RetrievalEvalSummary(
            total=total,

            search_mode=effective_search_mode,

            top_k=request.top_k,
            min_final_k=request.min_final_k,
            max_final_k=request.max_final_k,

            relative_threshold=request.relative_threshold,
            absolute_min_score=request.absolute_min_score,

            dense_weight=request.dense_weight,
            bm25_weight=request.bm25_weight,
            rrf_k=request.rrf_k,
            rerank_top_n=request.rerank_top_n,
            rerank_weight=request.rerank_weight,
            reranker_model=effective_reranker_model,

            use_dynamic_rule=request.use_dynamic_rule,

            avg_returned_k=round(avg_returned_k, 4),

            macro_precision=round(macro_precision, 4),
            macro_recall=round(macro_recall, 4),
            macro_f2=round(macro_f2, 4),

            hit_rate=round(hit_rate, 4),
            mrr=round(mrr, 4),
        )

        return RetrievalEvalResponse(
            summary=summary,
            cases=case_results,
        )

    def _load_dev_file(self, dev_file: str):
        path = Path(dev_file)

        if not path.exists():
            raise FileNotFoundError(f"Dev file not found: {dev_file}")

        with path.open("r", encoding="utf-8") as f:
            return json.load(f)

    def _precision(self, predicted: List[str], gold: List[str]) -> float:
        if not predicted:
            return 0.0

        predicted_set: Set[str] = set(predicted)
        gold_set: Set[str] = set(gold)

        correct = len(predicted_set & gold_set)
        return correct / len(predicted_set)

    def _recall(self, predicted: List[str], gold: List[str]) -> float:
        if not gold:
            return 0.0

        predicted_set: Set[str] = set(predicted)
        gold_set: Set[str] = set(gold)

        correct = len(predicted_set & gold_set)
        return correct / len(gold_set)

    def _f2(self, precision: float, recall: float) -> float:
        if precision == 0 and recall == 0:
            return 0.0

        return (5 * precision * recall) / ((4 * precision) + recall)

    def _hit(self, predicted: List[str], gold: List[str]) -> bool:
        return len(set(predicted) & set(gold)) > 0

    def _reciprocal_rank(self, predicted: List[str], gold: List[str]) -> float:
        gold_set = set(gold)

        for idx, article in enumerate(predicted, start=1):
            if article in gold_set:
                return 1.0 / idx

        return 0.0
