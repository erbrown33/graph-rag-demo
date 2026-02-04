"""Evaluation endpoints for RAG response quality."""

from fastapi import APIRouter, Depends

from app.api.deps import get_evaluation_service
from app.models.schemas import EvaluationRequest, EvaluationResult
from app.services.evaluation import EvaluationService

router = APIRouter(tags=["evaluation"])


@router.post("/evaluate", response_model=EvaluationResult)
async def evaluate_response(
    request: EvaluationRequest,
    evaluation: EvaluationService = Depends(get_evaluation_service),
) -> EvaluationResult:
    """Evaluate a RAG response for accuracy and hallucinations."""
    return await evaluation.evaluate_response(
        query=request.query,
        response=request.response,
        context=request.context,
        ground_truth=request.ground_truth,
    )
