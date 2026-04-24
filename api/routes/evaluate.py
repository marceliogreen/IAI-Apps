from __future__ import annotations

from fastapi import APIRouter, HTTPException

from api.models import EvaluateRequest, EvaluateResponse
from api.services import runner


router = APIRouter(prefix="/api", tags=["evaluate"])


@router.post("/evaluate", response_model=EvaluateResponse, summary="Evaluate placement under perturbation")
def evaluate(request: EvaluateRequest) -> EvaluateResponse:
    """Run one simulator evaluation for a placement and perturbation vector."""
    try:
        data = runner.evaluate(request.placement, request.perturbation)
        return EvaluateResponse.model_validate(data)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to evaluate scenario: {exc}") from exc
