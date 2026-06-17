from fastapi import APIRouter, HTTPException

from app.schemas.evaluation import RetrievalEvalRequest, RetrievalEvalResponse
from app.services.retrieval_evaluator import RetrievalEvaluator

router = APIRouter(prefix="/api/evaluation", tags=["Evaluation"])

evaluator = RetrievalEvaluator()


@router.post("/retrieval", response_model=RetrievalEvalResponse)
def evaluate_retrieval(request: RetrievalEvalRequest):
    try:
        return evaluator.evaluate(request)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
