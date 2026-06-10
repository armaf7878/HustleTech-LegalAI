from fastapi import APIRouter

from app.schemas.retrieval import RetrieveRequest, RetrieveResponse
from app.services.retrieval_service import RetrievalService

router = APIRouter(prefix="/api", tags=["Retrieval"])

retrieval_service = RetrievalService()


@router.post("/retrieve", response_model=RetrieveResponse)
def retrieve(request: RetrieveRequest):
    return retrieval_service.retrieve(request)