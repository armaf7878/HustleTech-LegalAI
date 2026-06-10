from typing import Optional, List
from pydantic import BaseModel, Field


class RetrieveRequest(BaseModel):
    question: str = Field(..., min_length=3)

    search_mode: str = Field(default="dense")

    top_k: int = Field(default=50, ge=1, le=200)
    bm25_top_k: int = Field(default=20, ge=1, le=100)

    min_final_k: int = Field(default=1, ge=1, le=20)
    max_final_k: int = Field(default=5, ge=1, le=20)

    relative_threshold: float = Field(default=0.95, ge=0.0, le=1.0)
    absolute_min_score: float = Field(default=0.45, ge=0.0, le=1.0)

    dense_weight: float = Field(default=0.7, ge=0.0, le=1.0)
    bm25_weight: float = Field(default=0.3, ge=0.0, le=1.0)
    rrf_k: int = Field(default=60, ge=1, le=200)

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

    use_dynamic_rule: bool = False
    config_profile: Optional[str] = None

    results: List[RetrievedArticle]