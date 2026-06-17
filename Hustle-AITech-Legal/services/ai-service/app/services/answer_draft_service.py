from app.core.config import settings
from app.schemas.answer import EvidenceArticle
from app.schemas.retrieval import RetrieveRequest
from app.services.citation_validator import CitationValidator
from app.services.retrieval_service import RetrievalService


class AnswerDraftService:
    def __init__(self):
        self.retrieval_service = RetrievalService()
        self.citation_validator = CitationValidator()

    def create_draft_answer(
        self,
        question: str,
        top_k: int = settings.RETRIEVAL_TOP_K,
        final_k: int = settings.RETRIEVAL_MAX_FINAL_K,
        topic_title: str | None = None,
        doc_type: str | None = None,
    ) -> dict:
        retrieval_result = self.retrieval_service.retrieve(
            RetrieveRequest(
                question=question,
                search_mode=settings.RETRIEVAL_SEARCH_MODE,
                top_k=top_k,
                min_final_k=settings.RETRIEVAL_MIN_FINAL_K,
                max_final_k=final_k,
                relative_threshold=settings.RETRIEVAL_RELATIVE_THRESHOLD,
                absolute_min_score=settings.RETRIEVAL_ABSOLUTE_MIN_SCORE,
                rerank_top_n=settings.RERANK_TOP_N,
                rerank_weight=settings.RERANK_WEIGHT,
                topic_title=topic_title,
                doc_type=doc_type,
            )
        )
        articles = retrieval_result.results

        relevant_docs = self._unique_non_empty(
            [article.relevant_doc for article in articles]
        )
        relevant_articles = self._unique_non_empty(
            [article.relevant_article for article in articles]
        )
        answer = self._build_template_answer(articles)
        citation_result = self.citation_validator.validate(
            answer=answer,
            expected_articles=relevant_articles,
        )

        evidence = [
            EvidenceArticle(
                rank=article.rank,
                score=article.score,
                article_id=article.article_id,
                relevant_doc=article.relevant_doc,
                relevant_article=article.relevant_article,
                law_name=article.law_name,
                source_article_no=article.source_article_no,
                heading=article.heading,
                content_text=article.content_text,
                source_url=article.source_url,
            )
            for article in articles
        ]

        retrieval_metadata = retrieval_result.model_dump(exclude={"results"})
        return {
            "question": question,
            "answer": answer,
            "relevant_docs": relevant_docs,
            "relevant_articles": relevant_articles,
            "citations": citation_result,
            "evidence": evidence,
            "retrieval": retrieval_metadata,
        }

    def _build_template_answer(self, articles: list) -> str:
        if not articles:
            return (
                "Chưa xác định được căn cứ pháp luật đủ rõ từ hệ thống truy xuất. "
                "Cần rà soát thêm văn bản liên quan trước khi áp dụng."
            )

        citations = []
        headings = []
        for article in articles[:5]:
            if article.source_article_no and article.law_name:
                citations.append(f"{article.source_article_no} {article.law_name}")
            elif article.source_article_no:
                citations.append(article.source_article_no)
            if article.heading:
                headings.append(article.heading.strip())

        answer = "Các căn cứ pháp luật liên quan gồm: " + "; ".join(citations) + "."
        if headings:
            answer += " Các căn cứ này điều chỉnh: " + "; ".join(headings[:5]) + "."
        return " ".join(answer.split())

    def _unique_non_empty(self, items: list[str | None]) -> list[str]:
        output = []
        seen = set()
        for item in items:
            if item and item not in seen:
                seen.add(item)
                output.append(item)
        return output
