
from typing import Any
from pydantic import BaseModel, Field


class AnswerDraftRequest(BaseModel):
    question: str = Field(..., min_length=2)
    top_k: int = Field(default=30, ge=1, le=100)
    final_k: int = Field(default=5, ge=1, le=20)

    topic_title: str | None = None
    doc_type: str | None = None


class CitationCheckResult(BaseModel):
    valid: bool
    mentioned_articles: list[str]
    expected_articles: list[str]
    missing_articles: list[str]
    extra_articles: list[str]


class EvidenceArticle(BaseModel):
    rank: int
    score: float
    article_id: str | None = None
    relevant_doc: str | None = None
    relevant_article: str | None = None
    law_name: str | None = None
    source_article_no: str | None = None
    heading: str | None = None
    content_text: str | None = None
    source_url: str | None = None


class AnswerDraftResponse(BaseModel):
    question: str
    answer: str

    relevant_docs: list[str]
    relevant_articles: list[str]

    citations: CitationCheckResult
    evidence: list[EvidenceArticle]

    retrieval: dict[str, Any]