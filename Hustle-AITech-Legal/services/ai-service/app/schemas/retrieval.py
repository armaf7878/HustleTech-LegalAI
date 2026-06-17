from typing import List, Optional

from pydantic import BaseModel, Field

from app.core.config import settings


class RetrieveRequest(BaseModel):
    question: str = Field(..., min_length=3)

    search_mode: str = Field(default=settings.RETRIEVAL_SEARCH_MODE)

    top_k: int = Field(default=settings.RETRIEVAL_TOP_K, ge=1, le=300)
    bm25_top_k: int = Field(default=20, ge=1, le=100)

    min_final_k: int = Field(default=settings.RETRIEVAL_MIN_FINAL_K, ge=1, le=20)
    max_final_k: int = Field(default=settings.RETRIEVAL_MAX_FINAL_K, ge=1, le=20)

    relative_threshold: float = Field(
        default=settings.RETRIEVAL_RELATIVE_THRESHOLD,
        ge=0.0,
        le=1.0,
    )
    absolute_min_score: float = Field(
        default=settings.RETRIEVAL_ABSOLUTE_MIN_SCORE,
        ge=0.0,
        le=1.0,
    )

    dense_weight: float = Field(default=0.7, ge=0.0, le=1.0)
    bm25_weight: float = Field(default=0.3, ge=0.0, le=1.0)
    rrf_k: int = Field(default=60, ge=1, le=200)

    rerank_top_n: int = Field(default=settings.RERANK_TOP_N, ge=0, le=100)
    rerank_weight: float = Field(default=settings.RERANK_WEIGHT, ge=0.0, le=1.0)
    reranker_model: Optional[str] = None

    use_dynamic_rule: bool = Field(default=False)

    topic_title: Optional[str] = None
    doc_type: Optional[str] = None


class RetrievedArticle(BaseModel):
    rank: int
    score: float

    article_id: Optional[str] = None
    law_id: Optional[str] = None
    law_name: Optional[str] = None
    doc_type: Optional[str] = None
    source_article_no: Optional[str] = None

    relevant_doc: Optional[str] = None
    relevant_article: Optional[str] = None

    topic_title: Optional[str] = None
    subject_title: Optional[str] = None
    chapter_title: Optional[str] = None
    heading: Optional[str] = None

    content_text: Optional[str] = None
    source_url: Optional[str] = None

    raw_matches: int = 1

    dense_rank: Optional[int] = None
    bm25_rank: Optional[int] = None
    dense_score: Optional[float] = None
    bm25_score: Optional[float] = None
    rerank_score: Optional[float] = None
    sources: Optional[List[str]] = None


class RetrieveResponse(BaseModel):
    question: str

    search_mode: str

    top_k: int
    bm25_top_k: Optional[int] = None

    min_final_k: int
    max_final_k: int
    returned_k: int

    relative_threshold: float
    absolute_min_score: float

    dense_weight: Optional[float] = None
    bm25_weight: Optional[float] = None
    rrf_k: Optional[int] = None
    rerank_top_n: Optional[int] = None
    rerank_weight: Optional[float] = None
    reranker_model: Optional[str] = None

    use_dynamic_rule: bool = False
    config_profile: Optional[str] = None

    results: List[RetrievedArticle]
