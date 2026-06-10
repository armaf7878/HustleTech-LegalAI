from typing import List, Optional
from pydantic import BaseModel, Field


class RetrievalEvalRequest(BaseModel):
    dev_file: str = Field(
        default="data/evaluation/retrieval_dev_current_8000_hard.json"
    )

    search_mode: str = Field(default="dense")

    top_k: int = Field(default=50, ge=1, le=200)
    min_final_k: int = Field(default=1, ge=1, le=20)
    max_final_k: int = Field(default=5, ge=1, le=20)

    relative_threshold: float = Field(default=0.95, ge=0.0, le=1.0)
    absolute_min_score: float = Field(default=0.45, ge=0.0, le=1.0)

    dense_weight: float = Field(default=0.6, ge=0.0, le=1.0)
    bm25_weight: float = Field(default=0.4, ge=0.0, le=1.0)
    rrf_k: int = Field(default=60, ge=1, le=200)

    use_dynamic_rule: bool = Field(default=False)


class RetrievalEvalSummary(BaseModel):
    total: int

    search_mode: str

    top_k: int
    min_final_k: int
    max_final_k: int

    relative_threshold: float
    absolute_min_score: float

    dense_weight: Optional[float] = None
    bm25_weight: Optional[float] = None
    rrf_k: Optional[int] = None

    use_dynamic_rule: bool = False

    avg_returned_k: float

    macro_precision: float
    macro_recall: float
    macro_f2: float

    hit_rate: float
    mrr: float


class PredictedArticleEval(BaseModel):
    rank: int
    score: float
    relevant_article: Optional[str] = None
    law_name: Optional[str] = None
    source_article_no: Optional[str] = None
    heading: Optional[str] = None
    sources: Optional[List[str]] = None
    dense_rank: Optional[int] = None
    bm25_rank: Optional[int] = None


class RetrievalEvalCaseResult(BaseModel):
    id: str
    question: str

    gold_articles: List[str]
    predicted_articles: List[str]
    predicted_details: List[PredictedArticleEval] = []

    returned_k: int
    config_profile: Optional[str] = None

    precision: float
    recall: float
    f2: float

    hit: bool
    reciprocal_rank: float


class RetrievalEvalResponse(BaseModel):
    summary: RetrievalEvalSummary
    cases: List[RetrievalEvalCaseResult]