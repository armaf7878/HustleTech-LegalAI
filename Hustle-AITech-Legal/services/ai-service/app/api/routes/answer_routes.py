from fastapi import APIRouter, HTTPException

from app.schemas.answer import AnswerDraftRequest, AnswerDraftResponse
from app.services.answer_draft_service import AnswerDraftService

router = APIRouter(prefix="/api/answer", tags=["Answer"])

answer_draft_service = AnswerDraftService()


@router.post("/draft", response_model=AnswerDraftResponse)
def create_draft_answer(payload: AnswerDraftRequest):
    try:
        return answer_draft_service.create_draft_answer(
            question=payload.question,
            top_k=payload.top_k,
            final_k=payload.final_k,
            topic_title=payload.topic_title,
            doc_type=payload.doc_type,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
