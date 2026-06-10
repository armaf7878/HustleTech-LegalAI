from app.services.retrieval_service import RetrievalService
from app.services.citation_validator import CitationValidator
from app.schemas.answer import EvidenceArticle


class AnswerDraftService:
    def __init__(self):
        self.retrieval_service = RetrievalService()
        self.citation_validator = CitationValidator()

    def create_draft_answer(
        self,
        question: str,
        top_k: int = 30,
        final_k: int = 5,
        topic_title: str | None = None,
        doc_type: str | None = None,
    ) -> dict:
        retrieval_result = self.retrieval_service.retrieve(
            question=question,
            top_k=top_k,
            final_k=final_k,
            topic_title=topic_title,
            doc_type=doc_type,
        )

        articles = retrieval_result["articles"]

        relevant_docs = self._unique_non_empty([
            article.relevant_doc for article in articles
        ])

        relevant_articles = self._unique_non_empty([
            article.relevant_article for article in articles
        ])

        answer = self._build_template_answer(
            question=question,
            articles=articles,
        )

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

        return {
            "question": question,
            "answer": answer,
            "relevant_docs": relevant_docs,
            "relevant_articles": relevant_articles,
            "citations": citation_result,
            "evidence": evidence,
            "retrieval": retrieval_result["retrieval"],
        }

    def _build_template_answer(self, question: str, articles: list) -> str:
        if not articles:
            return (
                "Hiện chưa tìm thấy căn cứ pháp luật phù hợp để trả lời câu hỏi này. "
                "Cần bổ sung dữ liệu hoặc kiểm tra lại truy vấn."
            )

        main_article = articles[0]

        intro = (
            f"Căn cứ {main_article.source_article_no} {main_article.law_name}, "
            f"có thể trả lời sơ bộ như sau:"
        )

        body_parts = []

        for article in articles:
            if not article.source_article_no or not article.law_name:
                continue

            content = (article.content_text or "").strip()

            if len(content) > 600:
                content = content[:600].rsplit(" ", 1)[0] + "..."

            heading = f" về {article.heading}" if article.heading else ""

            body_parts.append(
                f"- Theo {article.source_article_no} {article.law_name}{heading}: {content}"
            )

        if not body_parts:
            return intro

        conclusion = (
            "Lưu ý: Đây là câu trả lời nháp được tạo tự động từ các điều luật truy hồi, "
            "chưa thay thế ý kiến tư vấn pháp lý chuyên môn."
        )

        return "\n\n".join([
            intro,
            "\n".join(body_parts),
            conclusion,
        ])

    def _unique_non_empty(self, items: list[str | None]) -> list[str]:
        result = []
        seen = set()

        for item in items:
            if not item:
                continue

            if item not in seen:
                seen.add(item)
                result.append(item)

        return result