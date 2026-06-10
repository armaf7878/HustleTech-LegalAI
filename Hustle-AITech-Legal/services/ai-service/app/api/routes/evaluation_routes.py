from fastapi import APIRouter, HTTPException

from app.schemas.evaluation import RetrievalEvalRequest, RetrievalEvalResponse
from app.services.retrieval_evaluator import RetrievalEvaluator

router = APIRouter(prefix="/api/evaluation", tags=["Evaluation"])

evaluator = RetrievalEvaluator()


@router.post("/retrieval", response_model=RetrievalEvalResponse)
def evaluate_retrieval(request: RetrievalEvalRequest):
    return evaluator.evaluate(request)